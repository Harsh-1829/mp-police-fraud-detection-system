"""
Fake Bank API for MP Police Fraud Detection System
Simulates a real bank's transaction history API for testing and demonstration
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import json
import random
from datetime import datetime, timedelta
import uuid
import sqlite3
import pandas as pd

app = FastAPI(
    title="MP Bank Transaction History API",
    description="Simulated bank API for police fraud investigation",
    version="1.0.0"
)

class TransactionHistoryRequest(BaseModel):
    transaction_id: str
    police_badge_id: str
    investigation_case_id: str

class BankTransaction(BaseModel):
    transaction_id: str
    customer_id: str
    account_number: str
    amount: float
    transaction_type: str
    merchant_name: str
    merchant_category: str
    location: str
    latitude: float
    longitude: float
    timestamp: str
    card_type: str
    device_id: str
    ip_address: str
    is_successful: bool

class CustomerProfile(BaseModel):
    customer_id: str
    account_number: str
    name: str
    phone: str
    email: str
    address: str
    account_opened_date: str
    account_status: str
    risk_score: float

class FakeBankDatabase:
    def __init__(self):
        self.conn = sqlite3.connect('fake_bank.db', check_same_thread=False)
        self.setup_database()
        self.populate_sample_data()
    
    def setup_database(self):
        """Setup fake bank database schema"""
        cursor = self.conn.cursor()
        
        # Customer accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bank_customers (
                customer_id TEXT PRIMARY KEY,
                account_number TEXT UNIQUE,
                name TEXT,
                phone TEXT,
                email TEXT,
                address TEXT,
                account_opened_date TEXT,
                account_status TEXT,
                risk_score REAL
            )
        ''')
        
        # Transaction history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bank_transactions (
                transaction_id TEXT PRIMARY KEY,
                customer_id TEXT,
                account_number TEXT,
                amount REAL,
                transaction_type TEXT,
                merchant_name TEXT,
                merchant_category TEXT,
                location TEXT,
                latitude REAL,
                longitude REAL,
                timestamp TEXT,
                card_type TEXT,
                device_id TEXT,
                ip_address TEXT,
                is_successful INTEGER,
                FOREIGN KEY (customer_id) REFERENCES bank_customers (customer_id)
            )
        ''')
        
        # Location frequency tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS location_frequency (
                customer_id TEXT,
                location TEXT,
                latitude REAL,
                longitude REAL,
                transaction_count INTEGER,
                last_transaction_date TEXT,
                frequency_score REAL,
                PRIMARY KEY (customer_id, location)
            )
        ''')
        
        self.conn.commit()
    
    def populate_sample_data(self):
        """Populate with realistic Indian banking data"""
        cursor = self.conn.cursor()
        
        # Check if data already exists
        cursor.execute('SELECT COUNT(*) FROM bank_customers')
        if cursor.fetchone()[0] > 0:
            return
        
        # Clear existing data
        cursor.execute('DELETE FROM bank_transactions')
        cursor.execute('DELETE FROM bank_customers')
        cursor.execute('DELETE FROM location_frequency')
        
        # Indian cities with coordinates
        indian_locations = [
            ("Mumbai, Maharashtra", 19.0760, 72.8777),
            ("Delhi, Delhi", 28.7041, 77.1025),
            ("Bangalore, Karnataka", 12.9716, 77.5946),
            ("Hyderabad, Telangana", 17.3850, 78.4867),
            ("Chennai, Tamil Nadu", 13.0827, 80.2707),
            ("Kolkata, West Bengal", 22.5726, 88.3639),
            ("Pune, Maharashtra", 18.5204, 73.8567),
            ("Ahmedabad, Gujarat", 23.0225, 72.5714),
            ("Jaipur, Rajasthan", 26.9124, 75.7873),
            ("Surat, Gujarat", 21.1702, 72.8311),
            ("Lucknow, Uttar Pradesh", 26.8467, 80.9462),
            ("Kanpur, Uttar Pradesh", 26.4499, 80.3319),
            ("Nagpur, Maharashtra", 21.1458, 79.0882),
            ("Indore, Madhya Pradesh", 22.7196, 75.8577),
            ("Bhopal, Madhya Pradesh", 23.2599, 77.4126)
        ]
        
        # Generate customers
        customers = []
        for i in range(1, 501):  # 500 customers
            customer = {
                'customer_id': f'CUST_{i:04d}',
                'account_number': f'ACC_{random.randint(100000000, 999999999)}',
                'name': f'Customer {i}',
                'phone': f'+91{random.randint(7000000000, 9999999999)}',
                'email': f'customer{i}@email.com',
                'address': random.choice(indian_locations)[0],
                'account_opened_date': (datetime.now() - timedelta(days=random.randint(30, 1095))).isoformat(),
                'account_status': random.choice(['ACTIVE', 'ACTIVE', 'ACTIVE', 'SUSPENDED']),
                'risk_score': round(random.uniform(0.1, 0.9), 2)
            }
            customers.append(customer)
        
        # Insert customers
        cursor.executemany('''
            INSERT INTO bank_customers 
            (customer_id, account_number, name, phone, email, address, account_opened_date, account_status, risk_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', [(c['customer_id'], c['account_number'], c['name'], c['phone'], c['email'], 
               c['address'], c['account_opened_date'], c['account_status'], c['risk_score']) for c in customers])
        
        # Generate transactions for each customer
        merchant_categories = [
            'grocery_stores', 'gas_stations', 'restaurants', 'online_retail',
            'atm_withdrawal', 'wire_transfer', 'crypto_exchange', 'shopping_mall',
            'medical', 'education', 'utilities', 'entertainment'
        ]
        
        transaction_types = ['DEBIT', 'CREDIT', 'TRANSFER', 'WITHDRAWAL', 'DEPOSIT']
        card_types = ['Visa', 'MasterCard', 'Rupay', 'American Express']
        
        transactions = []
        for customer in customers:
            # Generate 20-100 transactions per customer
            num_transactions = random.randint(20, 100)
            customer_locations = random.sample(indian_locations, min(3, len(indian_locations)))
            
            for j in range(num_transactions):
                location_data = random.choice(customer_locations)
                
                transaction = {
                    'transaction_id': f'TXN_{customer["customer_id"]}_{j:03d}',
                    'customer_id': customer['customer_id'],
                    'account_number': customer['account_number'],
                    'amount': round(random.uniform(50, 50000), 2),
                    'transaction_type': random.choice(transaction_types),
                    'merchant_name': f'Merchant_{random.randint(1, 1000)}',
                    'merchant_category': random.choice(merchant_categories),
                    'location': location_data[0],
                    'latitude': location_data[1] + random.uniform(-0.1, 0.1),
                    'longitude': location_data[2] + random.uniform(-0.1, 0.1),
                    'timestamp': (datetime.now() - timedelta(days=random.randint(1, 90), 
                                                           hours=random.randint(0, 23),
                                                           minutes=random.randint(0, 59))).isoformat(),
                    'card_type': random.choice(card_types),
                    'device_id': f'DEV_{random.randint(10000, 99999)}',
                    'ip_address': f'{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}',
                    'is_successful': random.choice([1, 1, 1, 0])  # 75% success rate
                }
                transactions.append(transaction)
        
        # Insert transactions
        cursor.executemany('''
            INSERT INTO bank_transactions 
            (transaction_id, customer_id, account_number, amount, transaction_type, merchant_name,
             merchant_category, location, latitude, longitude, timestamp, card_type, device_id, ip_address, is_successful)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', [(t['transaction_id'], t['customer_id'], t['account_number'], t['amount'], t['transaction_type'],
               t['merchant_name'], t['merchant_category'], t['location'], t['latitude'], t['longitude'],
               t['timestamp'], t['card_type'], t['device_id'], t['ip_address'], t['is_successful']) for t in transactions])
        
        # Calculate location frequencies
        self.calculate_location_frequencies()
        
        self.conn.commit()
        print(f"Populated fake bank with {len(customers)} customers and {len(transactions)} transactions")
    
    def calculate_location_frequencies(self):
        """Calculate location frequency patterns for each customer"""
        cursor = self.conn.cursor()
        
        # Calculate location frequencies
        cursor.execute('''
            INSERT OR REPLACE INTO location_frequency 
            (customer_id, location, latitude, longitude, transaction_count, last_transaction_date, frequency_score)
            SELECT 
                customer_id,
                location,
                AVG(latitude) as latitude,
                AVG(longitude) as longitude,
                COUNT(*) as transaction_count,
                MAX(timestamp) as last_transaction_date,
                CAST(COUNT(*) AS REAL) / (
                    SELECT COUNT(*) FROM bank_transactions bt2 
                    WHERE bt2.customer_id = bt1.customer_id
                ) as frequency_score
            FROM bank_transactions bt1
            GROUP BY customer_id, location
        ''')
        
        self.conn.commit()
    
    def get_transaction_by_id(self, transaction_id: str):
        """Get specific transaction by ID"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM bank_transactions WHERE transaction_id = ?', (transaction_id,))
        
        row = cursor.fetchone()
        if not row:
            return None
        
        columns = [description[0] for description in cursor.description]
        return dict(zip(columns, row))
    
    def get_customer_transaction_history(self, customer_id: str, days_back: int = 90):
        """Get complete transaction history for a customer"""
        cursor = self.conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()
        
        cursor.execute('''
            SELECT * FROM bank_transactions 
            WHERE customer_id = ? AND timestamp >= ?
            ORDER BY timestamp DESC
        ''', (customer_id, cutoff_date))
        
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_location_frequency_analysis(self, customer_id: str):
        """Get location frequency analysis for fraud detection"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT * FROM location_frequency 
            WHERE customer_id = ?
            ORDER BY frequency_score DESC
        ''', (customer_id,))
        
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        return [dict(zip(columns, row)) for row in rows]

# Initialize fake bank database
fake_bank_db = FakeBankDatabase()

@app.get("/")
async def root():
    return {
        "message": "MP Bank Transaction History API",
        "status": "operational",
        "version": "1.0.0",
        "endpoints": ["/transaction/{transaction_id}", "/customer/{customer_id}/history", "/location-analysis/{customer_id}"]
    }

@app.get("/transaction/{transaction_id}")
async def get_transaction_details(transaction_id: str, police_badge_id: str = None):
    """Get transaction details by transaction ID (for police investigation)"""
    
    if not police_badge_id:
        raise HTTPException(status_code=401, detail="Police badge ID required for access")
    
    transaction = fake_bank_db.get_transaction_by_id(transaction_id)
    
    if not transaction:
        raise HTTPException(status_code=404, detail=f"Transaction {transaction_id} not found")
    
    # Get customer info
    cursor = fake_bank_db.conn.cursor()
    cursor.execute('SELECT * FROM bank_customers WHERE customer_id = ?', (transaction['customer_id'],))
    customer_row = cursor.fetchone()
    
    if customer_row:
        customer_columns = [description[0] for description in cursor.description]
        customer_info = dict(zip(customer_columns, customer_row))
    else:
        customer_info = {}
    
    return {
        "transaction": transaction,
        "customer_profile": customer_info,
        "access_granted_to": police_badge_id,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/customer/{customer_id}/history")
async def get_customer_history(customer_id: str, police_badge_id: str = None, days_back: int = 90):
    """Get complete transaction history for a customer (police access only)"""
    
    if not police_badge_id:
        raise HTTPException(status_code=401, detail="Police badge ID required for access")
    
    # Get transaction history
    history = fake_bank_db.get_customer_transaction_history(customer_id, days_back)
    
    if not history:
        raise HTTPException(status_code=404, detail=f"No transaction history found for customer {customer_id}")
    
    # Get location frequency analysis
    location_analysis = fake_bank_db.get_location_frequency_analysis(customer_id)
    
    return {
        "customer_id": customer_id,
        "transaction_history": history,
        "location_frequency_analysis": location_analysis,
        "total_transactions": len(history),
        "analysis_period_days": days_back,
        "access_granted_to": police_badge_id,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/location-analysis/{customer_id}")
async def get_location_fraud_analysis(customer_id: str, suspicious_location: str, police_badge_id: str = None):
    """Analyze if a transaction location is suspicious based on customer's history"""
    
    if not police_badge_id:
        raise HTTPException(status_code=401, detail="Police badge ID required for access")
    
    # Get customer's location patterns
    location_patterns = fake_bank_db.get_location_frequency_analysis(customer_id)
    
    if not location_patterns:
        return {
            "customer_id": customer_id,
            "suspicious_location": suspicious_location,
            "risk_assessment": "HIGH",
            "reason": "No historical location data available",
            "recommendation": "INVESTIGATE_IMMEDIATELY"
        }
    
    # Check if suspicious location matches any known patterns
    known_locations = [loc['location'] for loc in location_patterns]
    is_known_location = any(suspicious_location.lower() in loc.lower() for loc in known_locations)
    
    # Calculate risk based on location frequency
    if is_known_location:
        # Find the matching location
        matching_location = next((loc for loc in location_patterns 
                                if suspicious_location.lower() in loc['location'].lower()), None)
        
        if matching_location:
            frequency_score = matching_location['frequency_score']
            if frequency_score > 0.3:  # Customer frequently transacts here
                risk_level = "LOW"
                reason = f"Customer frequently transacts in this location ({frequency_score:.1%} of transactions)"
                recommendation = "NORMAL_MONITORING"
            elif frequency_score > 0.1:
                risk_level = "MEDIUM"
                reason = f"Customer occasionally transacts here ({frequency_score:.1%} of transactions)"
                recommendation = "ENHANCED_MONITORING"
            else:
                risk_level = "HIGH"
                reason = f"Customer rarely transacts here ({frequency_score:.1%} of transactions)"
                recommendation = "MANUAL_REVIEW"
        else:
            risk_level = "MEDIUM"
            reason = "Location partially matches known patterns"
            recommendation = "ENHANCED_MONITORING"
    else:
        risk_level = "HIGH"
        reason = "Transaction location not found in customer's historical patterns"
        recommendation = "INVESTIGATE_IMMEDIATELY"
    
    return {
        "customer_id": customer_id,
        "suspicious_location": suspicious_location,
        "risk_assessment": risk_level,
        "reason": reason,
        "recommendation": recommendation,
        "historical_locations": location_patterns[:5],  # Top 5 frequent locations
        "analysis_timestamp": datetime.now().isoformat(),
        "access_granted_to": police_badge_id
    }

@app.post("/bulk-lookup")
async def bulk_transaction_lookup(transaction_ids: List[str], police_badge_id: str = None):
    """Bulk lookup for multiple transaction IDs"""
    
    if not police_badge_id:
        raise HTTPException(status_code=401, detail="Police badge ID required for access")
    
    results = []
    for txn_id in transaction_ids:
        transaction = fake_bank_db.get_transaction_by_id(txn_id)
        if transaction:
            results.append(transaction)
    
    return {
        "requested_transactions": len(transaction_ids),
        "found_transactions": len(results),
        "transactions": results,
        "access_granted_to": police_badge_id,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/customer/{customer_id}/risk-profile")
async def get_customer_risk_profile(customer_id: str, police_badge_id: str = None):
    """Get comprehensive risk profile for a customer"""
    
    if not police_badge_id:
        raise HTTPException(status_code=401, detail="Police badge ID required for access")
    
    # Get customer info
    cursor = fake_bank_db.conn.cursor()
    cursor.execute('SELECT * FROM bank_customers WHERE customer_id = ?', (customer_id,))
    customer_row = cursor.fetchone()
    
    if not customer_row:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    
    # Get recent transaction patterns
    recent_transactions = fake_bank_db.get_customer_transaction_history(customer_id, 30)
    location_patterns = fake_bank_db.get_location_frequency_analysis(customer_id)
    
    # Calculate risk indicators
    total_amount_30d = sum(t['amount'] for t in recent_transactions)
    avg_transaction_amount = total_amount_30d / len(recent_transactions) if recent_transactions else 0
    unique_locations = len(set(t['location'] for t in recent_transactions))
    failed_transactions = len([t for t in recent_transactions if not t['is_successful']])
    
    risk_indicators = {
        "high_value_transactions": len([t for t in recent_transactions if t['amount'] > 10000]),
        "international_transactions": len([t for t in recent_transactions if 'foreign' in t['location'].lower()]),
        "failed_transaction_rate": failed_transactions / len(recent_transactions) if recent_transactions else 0,
        "location_diversity": unique_locations,
        "avg_transaction_amount": round(avg_transaction_amount, 2),
        "total_amount_30d": round(total_amount_30d, 2)
    }
    
    return {
        "customer_id": customer_id,
        "customer_profile": dict(zip([description[0] for description in cursor.description], customer_row)),
        "risk_indicators": risk_indicators,
        "location_patterns": location_patterns,
        "recent_activity_summary": {
            "transactions_last_30d": len(recent_transactions),
            "total_amount_last_30d": round(total_amount_30d, 2),
            "unique_locations": unique_locations,
            "most_frequent_location": location_patterns[0]['location'] if location_patterns else "Unknown"
        },
        "access_granted_to": police_badge_id,
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    print("Starting MP Bank API for Police Investigation...")
    uvicorn.run(app, host="0.0.0.0", port=8001)
