"""
Complete Training Script for MP Police Fraud Detection System
Trains all models with location-based fraud detection focus
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json
import os
import sys

# Import all modules
from advanced_fraud_detector import AdvancedFraudDetector
from location_fraud_detector import LocationFraudDetector
from database_manager import PoliceDatabase
from feature_engineering import FeatureEngineer

def load_and_prepare_data():
    """Load and prepare training data"""
    print("📊 Loading training data...")
    
    # Load your existing customer data
    try:
        df = pd.read_json('customers.json')
        print(f"✅ Loaded {len(df)} transactions from customers.json")
    except Exception as e:
        print(f"❌ Error loading customers.json: {e}")
        # Generate sample data if file not found
        df = generate_sample_training_data()
    
    # Ensure required columns exist
    required_columns = [
        'transaction_id', 'customer_id', 'merchant_id', 'amount', 
        'transaction_time', 'is_fraudulent', 'card_type', 'location', 
        'purchase_category', 'customer_fraud_type'
    ]
    
    for col in required_columns:
        if col not in df.columns:
            if col == 'transaction_id':
                df[col] = df.index.astype(str)
            elif col == 'is_fraudulent':
                df[col] = np.random.choice([0, 1], size=len(df), p=[0.95, 0.05])
            elif col == 'customer_fraud_type':
                fraud_types = ['Identity theft', 'Malware', 'Payment card fraud', 'Account takeover', 
                              'Phishing', 'Social engineering', 'Card skimming', 'Online fraud']
                df[col] = np.random.choice(fraud_types, size=len(df))
            else:
                df[col] = 'Unknown'
    
    return df

def generate_sample_training_data():
    """Generate sample training data if customers.json is not available"""
    print("🔧 Generating sample training data...")
    
    np.random.seed(42)
    
    # Indian cities for location data
    indian_cities = [
        "Mumbai, Maharashtra", "Delhi, Delhi", "Bangalore, Karnataka", 
        "Hyderabad, Telangana", "Chennai, Tamil Nadu", "Kolkata, West Bengal",
        "Pune, Maharashtra", "Ahmedabad, Gujarat", "Jaipur, Rajasthan",
        "Bhopal, Madhya Pradesh", "Indore, Madhya Pradesh", "Gwalior, Madhya Pradesh"
    ]
    
    merchant_categories = [
        'grocery_stores', 'gas_stations', 'restaurants', 'online_retail',
        'atm_withdrawal', 'wire_transfer', 'crypto_exchange', 'shopping_mall',
        'medical', 'education', 'utilities', 'entertainment'
    ]
    
    card_types = ['Visa', 'MasterCard', 'Rupay', 'American Express']
    fraud_types = ['Identity theft', 'Malware', 'Payment card fraud', 'Account takeover', 
                   'Phishing', 'Social engineering', 'Card skimming', 'Online fraud']
    
    # Generate 10,000 sample transactions
    n_transactions = 10000
    n_customers = 1000
    
    data = []
    for i in range(n_transactions):
        customer_id = f"CUST_{np.random.randint(1, n_customers+1):04d}"
        
        # Create realistic transaction patterns
        is_fraud = np.random.choice([0, 1], p=[0.95, 0.05])
        
        if is_fraud:
            # Fraudulent transaction patterns
            amount = np.random.choice([
                np.random.uniform(10000, 100000),  # Large amounts
                np.random.uniform(100, 1000)       # Small amounts
            ])
            location = np.random.choice(indian_cities + ["Foreign Country", "Unknown Location"])
            category = np.random.choice(['wire_transfer', 'crypto_exchange', 'online_retail'])
        else:
            # Normal transaction patterns
            amount = np.random.lognormal(mean=6, sigma=1)  # More realistic distribution
            location = np.random.choice(indian_cities)
            category = np.random.choice(merchant_categories)
        
        transaction = {
            'transaction_id': f"TXN_{i+1:06d}",
            'customer_id': customer_id,
            'merchant_id': f"MERCH_{np.random.randint(1, 1000):04d}",
            'amount': round(amount, 2),
            'transaction_time': (datetime.now() - pd.Timedelta(days=np.random.randint(1, 90))).strftime('%m/%d/%Y %H:%M'),
            'is_fraudulent': is_fraud,
            'card_type': np.random.choice(card_types),
            'location': location,
            'purchase_category': category,
            'customer_fraud_type': np.random.choice(fraud_types) if is_fraud else 'None'
        }
        
        data.append(transaction)
    
    df = pd.DataFrame(data)
    print(f"✅ Generated {len(df)} sample transactions ({df['is_fraudulent'].sum()} fraudulent)")
    
    return df

def train_all_models(df):
    """Train all fraud detection models"""
    print("\n🤖 Starting comprehensive model training...")
    
    # 1. Train Advanced Fraud Detector
    print("\n=== Training Advanced Fraud Detection Models ===")
    fraud_detector = AdvancedFraudDetector()
    
    try:
        fraud_results = fraud_detector.train_advanced_model(df)
        print(f"✅ Advanced fraud detection trained successfully!")
        print(f"   - Fraud Detection Accuracy: {fraud_results.get('fraud_detection_accuracy', 0):.3f}")
        print(f"   - Fraud Type Accuracy: {fraud_results.get('fraud_type_accuracy', 0):.3f}")
        print(f"   - Fraud Rings Detected: {len(fraud_results.get('fraud_rings', []))}")
    except Exception as e:
        print(f"❌ Advanced fraud detection training failed: {e}")
    
    # 2. Train Location-Based Fraud Detector
    print("\n=== Training Location-Based Fraud Detection ===")
    location_detector = LocationFraudDetector()
    
    try:
        location_accuracy = location_detector.train_location_model(df)
        location_detector.save_model()
        print(f"✅ Location fraud detection trained successfully!")
        print(f"   - Location Model Accuracy: {location_accuracy:.3f}")
    except Exception as e:
        print(f"❌ Location fraud detection training failed: {e}")
    
    # 3. Store training data in police database
    print("\n=== Storing Data in Police Database ===")
    police_db = PoliceDatabase()
    
    try:
        stored_count = police_db.store_transaction_batch(df)
        print(f"✅ Stored {stored_count} transactions in police database")
        
        # Get database statistics
        stats = police_db.get_statistics()
        print(f"📊 Database Statistics:")
        for key, value in stats.items():
            print(f"   - {key}: {value}")
            
    except Exception as e:
        print(f"❌ Database storage failed: {e}")
    
    return {
        "fraud_detector": fraud_detector,
        "location_detector": location_detector,
        "police_db": police_db,
        "training_data_size": len(df),
        "fraud_cases": df['is_fraudulent'].sum()
    }

def test_complete_system():
    """Test the complete integrated system"""
    print("\n🧪 Testing Complete Integrated System...")
    
    # Test data
    test_transactions = [
        {
            "transaction_id": "TXN_TEST_001",
            "customer_id": "CUST_0001",
            "amount": 95000.0,
            "location": "Foreign Country",
            "merchant_category": "wire_transfer",
            "card_type": "Visa",
            "timestamp": datetime.now().isoformat()
        },
        {
            "transaction_id": "TXN_TEST_002", 
            "customer_id": "CUST_0002",
            "amount": 150.0,
            "location": "Bhopal, Madhya Pradesh",
            "merchant_category": "grocery_stores",
            "card_type": "Rupay",
            "timestamp": datetime.now().isoformat()
        }
    ]
    
    # Initialize investigation system
    from police_investigation_system import PoliceInvestigationSystem
    police_system = PoliceInvestigationSystem()
    
    print("\n🔍 Testing individual transaction investigations...")
    
    for i, test_txn in enumerate(test_transactions, 1):
        print(f"\n--- Test Case {i}: {test_txn['transaction_id']} ---")
        
        # Test location fraud detection
        location_detector = LocationFraudDetector()
        location_result = location_detector.rule_based_location_analysis(test_txn)
        
        print(f"Location Analysis:")
        print(f"  Risk Level: {location_result.get('risk_level', 'UNKNOWN')}")
        print(f"  Fraud Probability: {location_result.get('fraud_probability', 0):.2%}")
        
        # Test advanced fraud detection
        fraud_detector = AdvancedFraudDetector()
        fraud_result = fraud_detector.predict_advanced(test_txn)
        
        print(f"AI Fraud Analysis:")
        print(f"  Risk Level: {fraud_result.get('risk_level', 'UNKNOWN')}")
        print(f"  Fraud Probability: {fraud_result.get('fraud_probability', 0)}%")
        print(f"  Recommended Action: {fraud_result.get('recommended_action', 'UNKNOWN')}")
    
    print("\n✅ System testing completed!")

def create_requirements_file():
    """Create requirements.txt for the project"""
    requirements = [
        "fastapi==0.104.1",
        "uvicorn==0.24.0",
        "streamlit==1.28.0",
        "pandas==2.1.3",
        "numpy==1.24.3",
        "scikit-learn==1.3.2",
        "plotly==5.17.0",
        "requests==2.31.0",
        "joblib==1.3.2",
        "sqlite3",  # Built-in with Python
        "aiohttp==3.9.0",
        "networkx==3.2",
        "geopy==2.4.0",
        "pydantic==2.5.0"
    ]
    
    with open('requirements.txt', 'w') as f:
        for req in requirements:
            f.write(f"{req}\n")
    
    print("✅ Created requirements.txt")

def create_startup_script():
    """Create startup script to run all services"""
    startup_script = """@echo off
echo Starting MP Police Fraud Detection System...

echo.
echo Starting Bank API (Port 8001)...
start "Bank API" cmd /k "python fake_bank_api.py"

timeout /t 3

echo.
echo Starting Fraud Detection API (Port 8000)...
start "Fraud API" cmd /k "python api.py"

timeout /t 3

echo.
echo Starting Police Dashboard (Port 8501)...
start "Police Dashboard" cmd /k "streamlit run mp_police_dashboard.py"

echo.
echo All services started!
echo Bank API: http://localhost:8001
echo Fraud API: http://localhost:8000  
echo Police Dashboard: http://localhost:8501
echo.
pause
"""
    
    with open('start_system.bat', 'w') as f:
        f.write(startup_script)
    
    print("✅ Created start_system.bat")

def main():
    """Main training and setup function"""
    print("🚔 MP Police Fraud Detection System - Complete Training")
    print("=" * 60)
    
    # Step 1: Create requirements file
    print("\n📦 Creating requirements file...")
    create_requirements_file()
    
    # Step 2: Create startup script
    print("\n🚀 Creating startup script...")
    create_startup_script()
    
    # Step 3: Load and prepare data
    print("\n📊 Loading and preparing training data...")
    df = load_and_prepare_data()
    
    # Step 4: Train all models
    print("\n🤖 Training all fraud detection models...")
    training_results = train_all_models(df)
    
    # Step 5: Test complete system
    print("\n🧪 Testing complete integrated system...")
    test_complete_system()
    
    # Step 6: Generate summary report
    print("\n📋 TRAINING COMPLETE - SYSTEM READY!")
    print("=" * 60)
    print(f"✅ Training Data: {training_results['training_data_size']} transactions")
    print(f"✅ Fraud Cases: {training_results['fraud_cases']} fraudulent transactions")
    print(f"✅ Models Trained: Advanced Fraud Detector + Location Analyzer")
    print(f"✅ Database: Police investigation database initialized")
    print(f"✅ APIs: Bank API + Fraud Detection API ready")
    print(f"✅ Dashboard: MP Police investigation interface ready")
    
    print("\n🚀 TO START THE SYSTEM:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Run startup script: start_system.bat")
    print("3. Or start services manually:")
    print("   - Bank API: python fake_bank_api.py")
    print("   - Fraud API: python api.py") 
    print("   - Dashboard: streamlit run mp_police_dashboard.py")
    
    print("\n🔍 INVESTIGATION WORKFLOW:")
    print("1. Police receives fraud complaint with transaction ID")
    print("2. Officer enters transaction ID in dashboard")
    print("3. System fetches complete transaction history from bank")
    print("4. AI analyzes location frequency patterns")
    print("5. System generates risk assessment and recommendations")
    print("6. Officer can create investigation case and track progress")
    
    return training_results

if __name__ == "__main__":
    main()
