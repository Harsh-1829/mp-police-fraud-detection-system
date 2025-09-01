"""
Initialize Police Alerts Database
Creates necessary tables for the fraud detection system
"""

import sqlite3
import os

def init_database():
    """Initialize the police alerts database with required tables"""
    
    # Create database in the project root
    db_path = 'police_alerts.db'
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create alerts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT NOT NULL,
            fraud_probability REAL NOT NULL,
            risk_level TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            assigned_officer TEXT,
            explanation TEXT,
            amount REAL,
            customer_id TEXT,
            merchant_category TEXT,
            location TEXT,
            payment_channel TEXT,
            device_id TEXT
        )
    ''')
    
    # Create transactions log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT NOT NULL,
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
    
    # Insert sample data for demonstration
    sample_alerts = [
        ('TXN_123456', 0.85, 'HIGH', 'PENDING', 'Officer Smith', '["Large amount transaction", "High-risk merchant"]', 9500.00, 'CUST_001', 'wire_transfer', 'Unknown Location', 'online', 'DEV_001'),
        ('TXN_123457', 0.65, 'MEDIUM', 'INVESTIGATING', 'Officer Johnson', '["Unusual location", "Late night transaction"]', 3200.00, 'CUST_002', 'atm_withdrawal', 'Foreign Country', 'atm', 'DEV_002'),
        ('TXN_123458', 0.92, 'HIGH', 'PENDING', None, '["Crypto exchange", "Large amount", "New device"]', 15000.00, 'CUST_003', 'crypto_exchange', 'Online', 'online', 'DEV_003'),
    ]
    
    cursor.executemany('''
        INSERT INTO alerts (transaction_id, fraud_probability, risk_level, status, assigned_officer, explanation, amount, customer_id, merchant_category, location, payment_channel, device_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', sample_alerts)
    
    # Insert sample transaction logs
    sample_transactions = [
        ('TXN_123456', 'CUST_001', 9500.00, 'wire_transfer', 'Unknown Location', 'online', 'DEV_001', 0.85, 'HIGH'),
        ('TXN_123457', 'CUST_002', 3200.00, 'atm_withdrawal', 'Foreign Country', 'atm', 'DEV_002', 0.65, 'MEDIUM'),
        ('TXN_123458', 'CUST_003', 15000.00, 'crypto_exchange', 'Online', 'online', 'DEV_003', 0.92, 'HIGH'),
        ('TXN_123459', 'CUST_004', 45.67, 'grocery_stores', 'New York, NY', 'in_store', 'DEV_004', 0.15, 'LOW'),
        ('TXN_123460', 'CUST_005', 1200.00, 'gas_stations', 'California', 'mobile_app', 'DEV_005', 0.25, 'LOW'),
    ]
    
    cursor.executemany('''
        INSERT INTO transactions_log (transaction_id, customer_id, amount, merchant_category, location, payment_channel, device_id, fraud_probability, risk_level)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', sample_transactions)
    
    conn.commit()
    conn.close()
    
    print("Database initialized successfully!")
    print(f"Database created at: {os.path.abspath(db_path)}")
    print("Sample data inserted for demonstration")

if __name__ == "__main__":
    init_database()
