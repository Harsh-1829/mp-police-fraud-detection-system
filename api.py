"""
Real-time Suspicious Transaction Detection API
FastAPI service for police departments to detect fraud in real-time
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Optional
import joblib
import pandas as pd
import numpy as np
from datetime import datetime
import sqlite3
import json
import os
from feature_engineering import FeatureEngineer

# Initialize FastAPI app
app = FastAPI(
    title="Police Financial Crime Detection API",
    description="Real-time suspicious transaction detection for law enforcement",
    version="1.0.0"
)

# Global variables for models
models = {}
scalers = {}
feature_engineer = None

class Transaction(BaseModel):
    transaction_id: str
    customer_id: str
    amount: float
    merchant_category: str
    location: str
    payment_channel: str
    device_id: str
    timestamp: Optional[str] = None

class TransactionBatch(BaseModel):
    transactions: List[Transaction]

class AlertResponse(BaseModel):
    transaction_id: str
    fraud_probability: float
    risk_level: str
    recommended_action: str
    explanation: List[str]
    timestamp: str

def load_models():
    """Load all trained models and scalers"""
    global models, scalers, feature_engineer
    
    try:
        # Load models
        models['xgboost'] = joblib.load('models/xgboost_model.pkl')
        models['random_forest'] = joblib.load('models/random_forest_model.pkl')
        models['isolation_forest'] = joblib.load('models/isolation_forest_model.pkl')
        
        # Load scalers
        scalers['supervised'] = joblib.load('models/supervised_scaler.pkl')
        scalers['unsupervised'] = joblib.load('models/unsupervised_scaler.pkl')
        
        # Load feature engineer
        feature_engineer = joblib.load('models/feature_engineer.pkl')
        
        print("Models loaded successfully!")
        return True
    except Exception as e:
        print(f"Error loading models: {e}")
        return False

def create_alert(transaction_data: dict, fraud_prob: float, risk_level: str, explanation: list):
    """Create alert in database"""
    try:
        conn = sqlite3.connect('police_alerts.db')
        cursor = conn.cursor()
        
        # Create tables if they don't exist
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                fraud_probability REAL,
                risk_level TEXT,
                status TEXT DEFAULT 'PENDING',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                assigned_officer TEXT,
                explanation TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                customer_id TEXT,
                amount REAL,
                merchant_category TEXT,
                location TEXT,
                payment_channel TEXT,
                device_id TEXT,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fraud_probability REAL,
                risk_level TEXT
            )
        ''')
        
        # Insert alert
        cursor.execute('''
            INSERT INTO alerts (transaction_id, fraud_probability, risk_level, explanation)
            VALUES (?, ?, ?, ?)
        ''', (transaction_data['transaction_id'], fraud_prob, risk_level, json.dumps(explanation)))
        
        # Log transaction
        cursor.execute('''
            INSERT INTO transactions_log 
            (transaction_id, customer_id, amount, merchant_category, location, 
             payment_channel, device_id, fraud_probability, risk_level)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            transaction_data['transaction_id'],
            transaction_data['customer_id'],
            transaction_data['amount'],
            transaction_data['merchant_category'],
            transaction_data['location'],
            transaction_data['payment_channel'],
            transaction_data['device_id'],
            fraud_prob,
            risk_level
        ))
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        print(f"Database error: {e}")

@app.on_event("startup")
async def startup_event():
    """Initialize the application"""
    print("Starting Police Financial Crime Detection API...")
    success = load_models()
    if success:
        print("API ready for fraud detection!")
    else:
        print("Warning: Some models failed to load")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Police Financial Crime Detection API",
        "status": "operational",
        "version": "1.0.0"
    }

@app.post("/analyze", response_model=AlertResponse)
async def analyze_transaction(transaction: Transaction):
    """Analyze a single transaction for fraud"""
    try:
        # Convert to dict
        trans_dict = transaction.dict()
        if not trans_dict.get('timestamp'):
            trans_dict['timestamp'] = datetime.now().isoformat()
        
        # Create DataFrame
        df = pd.DataFrame([trans_dict])
        
        # Feature engineering
        if feature_engineer:
            features = feature_engineer.transform(df)
        else:
            # Basic feature engineering if model not loaded
            features = df[['amount']].copy()
            features['amount_log'] = np.log1p(df['amount'])
        
        # Scale features
        if 'supervised' in scalers:
            features_scaled = scalers['supervised'].transform(features)
        else:
            features_scaled = features
        
        # Predict with ensemble
        fraud_probs = []
        
        if 'xgboost' in models:
            prob = models['xgboost'].predict_proba(features_scaled)[0][1]
            fraud_probs.append(prob)
        
        if 'random_forest' in models:
            prob = models['random_forest'].predict_proba(features_scaled)[0][1]
            fraud_probs.append(prob)
        
        # Average probability
        if fraud_probs:
            avg_prob = np.mean(fraud_probs)
        else:
            # Fallback rule-based detection
            avg_prob = 0.1
            if trans_dict['amount'] > 5000:
                avg_prob += 0.3
            if trans_dict['merchant_category'] in ['wire_transfer', 'crypto_exchange']:
                avg_prob += 0.4
            if 'foreign' in trans_dict['location'].lower():
                avg_prob += 0.2
        
        # Determine risk level
        if avg_prob >= 0.7:
            risk_level = "HIGH"
            action = "IMMEDIATE_INVESTIGATION"
        elif avg_prob >= 0.4:
            risk_level = "MEDIUM"
            action = "REVIEW_REQUIRED"
        else:
            risk_level = "LOW"
            action = "MONITOR"
        
        # Generate explanation
        explanation = []
        if trans_dict['amount'] > 5000:
            explanation.append(f"Large transaction amount: ${trans_dict['amount']:,.2f}")
        if trans_dict['merchant_category'] in ['wire_transfer', 'crypto_exchange']:
            explanation.append(f"High-risk merchant category: {trans_dict['merchant_category']}")
        if avg_prob > 0.5:
            explanation.append("AI model detected suspicious patterns")
        if not explanation:
            explanation.append("Transaction appears normal")
        
        # Create alert if high risk
        if risk_level in ['HIGH', 'MEDIUM']:
            create_alert(trans_dict, avg_prob, risk_level, explanation)
        
        return AlertResponse(
            transaction_id=trans_dict['transaction_id'],
            fraud_probability=avg_prob,
            risk_level=risk_level,
            recommended_action=action,
            explanation=explanation,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/batch_analyze")
async def batch_analyze(batch: TransactionBatch):
    """Analyze multiple transactions"""
    results = []
    for transaction in batch.transactions:
        try:
            result = await analyze_transaction(transaction)
            results.append(result)
        except Exception as e:
            results.append({
                "transaction_id": transaction.transaction_id,
                "error": str(e)
            })
    
    return {"results": results, "total_processed": len(results)}

@app.get("/alerts")
async def get_alerts(limit: int = 50, risk_level: Optional[str] = None):
    """Get recent alerts"""
    try:
        conn = sqlite3.connect('police_alerts.db')
        
        query = "SELECT * FROM alerts"
        params = []
        
        if risk_level:
            query += " WHERE risk_level = ?"
            params.append(risk_level)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.cursor()
        cursor.execute(query, params)
        
        columns = [description[0] for description in cursor.description]
        alerts = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return {"alerts": alerts}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/status")
async def get_system_status():
    """Get system status and statistics"""
    try:
        conn = sqlite3.connect('police_alerts.db')
        cursor = conn.cursor()
        
        # Count alerts by risk level
        cursor.execute('SELECT risk_level, COUNT(*) FROM alerts GROUP BY risk_level')
        risk_counts = dict(cursor.fetchall())
        
        # Count by status
        cursor.execute('SELECT status, COUNT(*) FROM alerts GROUP BY status')
        status_counts = dict(cursor.fetchall())
        
        # Daily transaction count
        cursor.execute('SELECT COUNT(*) FROM transactions_log WHERE DATE(processed_at) = DATE("now")')
        daily_transactions = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "high_risk_alerts": risk_counts.get('HIGH', 0),
            "medium_risk_alerts": risk_counts.get('MEDIUM', 0),
            "pending_investigations": status_counts.get('PENDING', 0),
            "confirmed_fraud_cases": status_counts.get('RESOLVED', 0),
            "daily_transactions_processed": daily_transactions,
            "system_status": "operational"
        }
        
    except Exception as e:
        return {
            "high_risk_alerts": 0,
            "medium_risk_alerts": 0,
            "pending_investigations": 0,
            "confirmed_fraud_cases": 0,
            "daily_transactions_processed": 0,
            "system_status": "error",
            "error": str(e)
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
