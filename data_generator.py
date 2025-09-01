"""
Synthetic Transaction Data Generator for Police Training
Generates realistic financial transaction data with fraud patterns
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import json

class TransactionDataGenerator:
    def __init__(self, num_transactions=50000, fraud_rate=0.02):
        self.num_transactions = num_transactions
        self.fraud_rate = fraud_rate
        self.merchant_categories = [
            'grocery', 'gas_station', 'restaurant', 'retail', 'online',
            'atm', 'pharmacy', 'hotel', 'airline', 'entertainment',
            'healthcare', 'education', 'utilities', 'insurance'
        ]
        self.locations = [
            'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata',
            'Hyderabad', 'Pune', 'Ahmedabad', 'Surat', 'Jaipur'
        ]
        
    def generate_customer_profiles(self, num_customers=10000):
        """Generate customer profiles with spending patterns"""
        customers = []
        for i in range(num_customers):
            customer = {
                'customer_id': f'CUST_{i:06d}',
                'account_age_days': random.randint(30, 3650),
                'avg_daily_spend': np.random.lognormal(6, 1.5),  # Log-normal distribution
                'income_bracket': random.choice(['low', 'medium', 'high']),
                'location': random.choice(self.locations),
                'risk_profile': 'normal'
            }
            
            # Create some high-risk customers
            if random.random() < 0.05:  # 5% high-risk customers
                customer['risk_profile'] = 'high_risk'
                customer['avg_daily_spend'] *= random.uniform(2, 5)
                
            customers.append(customer)
        return customers
    
    def generate_normal_transaction(self, customer, transaction_id, timestamp):
        """Generate a normal transaction based on customer profile"""
        base_amount = customer['avg_daily_spend'] * random.uniform(0.1, 2.0)
        
        # Add time-based patterns
        hour = timestamp.hour
        if 9 <= hour <= 17:  # Business hours
            base_amount *= random.uniform(0.8, 1.2)
        elif 22 <= hour or hour <= 6:  # Night time
            base_amount *= random.uniform(0.3, 0.8)
            
        return {
            'transaction_id': f'TXN_{transaction_id:08d}',
            'customer_id': customer['customer_id'],
            'timestamp': timestamp.isoformat(),
            'amount': round(base_amount, 2),
            'merchant_category': random.choice(self.merchant_categories),
            'location': customer['location'] if random.random() > 0.1 else random.choice(self.locations),
            'payment_channel': random.choice(['online', 'atm', 'pos', 'mobile']),
            'device_id': f'DEV_{random.randint(1000, 9999)}',
            'is_fraud': 0,
            'fraud_type': 'none'
        }
    
    def generate_fraudulent_transaction(self, customer, transaction_id, timestamp):
        """Generate fraudulent transaction with suspicious patterns"""
        fraud_types = ['card_fraud', 'money_laundering', 'account_takeover', 'structuring']
        fraud_type = random.choice(fraud_types)
        
        transaction = self.generate_normal_transaction(customer, transaction_id, timestamp)
        transaction['is_fraud'] = 1
        transaction['fraud_type'] = fraud_type
        
        if fraud_type == 'card_fraud':
            # Unusual location and high amount
            transaction['location'] = random.choice(self.locations)
            transaction['amount'] *= random.uniform(3, 10)
            transaction['payment_channel'] = 'online'
            
        elif fraud_type == 'money_laundering':
            # Round amounts, frequent transactions
            transaction['amount'] = round(random.uniform(9000, 49000), 0)
            transaction['merchant_category'] = random.choice(['retail', 'online'])
            
        elif fraud_type == 'account_takeover':
            # Different device, unusual time
            transaction['device_id'] = f'DEV_{random.randint(10000, 99999)}'
            transaction['amount'] *= random.uniform(2, 5)
            
        elif fraud_type == 'structuring':
            # Just below reporting threshold
            transaction['amount'] = random.uniform(9500, 9999)
            
        return transaction
    
    def generate_dataset(self):
        """Generate complete dataset with normal and fraudulent transactions"""
        print("Generating customer profiles...")
        customers = self.generate_customer_profiles()
        
        print(f"Generating {self.num_transactions} transactions...")
        transactions = []
        
        start_date = datetime.now() - timedelta(days=365)
        
        for i in range(self.num_transactions):
            # Random timestamp within last year
            random_days = random.randint(0, 365)
            random_hours = random.randint(0, 23)
            random_minutes = random.randint(0, 59)
            
            timestamp = start_date + timedelta(
                days=random_days, 
                hours=random_hours, 
                minutes=random_minutes
            )
            
            customer = random.choice(customers)
            
            # Determine if transaction should be fraudulent
            if random.random() < self.fraud_rate or customer['risk_profile'] == 'high_risk':
                transaction = self.generate_fraudulent_transaction(customer, i, timestamp)
            else:
                transaction = self.generate_normal_transaction(customer, i, timestamp)
                
            transactions.append(transaction)
            
            if (i + 1) % 10000 == 0:
                print(f"Generated {i + 1} transactions...")
        
        df = pd.DataFrame(transactions)
        
        # Add derived features
        df['hour'] = pd.to_datetime(df['timestamp']).dt.hour
        df['day_of_week'] = pd.to_datetime(df['timestamp']).dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['is_night'] = ((df['hour'] >= 22) | (df['hour'] <= 6)).astype(int)
        
        return df, customers

def main():
    """Generate and save synthetic transaction data"""
    print("=== Police Financial Crime Detection System ===")
    print("Generating synthetic transaction data for training...")
    
    generator = TransactionDataGenerator(num_transactions=50000, fraud_rate=0.02)
    transactions_df, customers = generator.generate_dataset()
    
    # Save data
    transactions_df.to_csv('data/transactions.csv', index=False)
    
    with open('data/customers.json', 'w') as f:
        json.dump(customers, f, indent=2)
    
    # Print statistics
    fraud_count = transactions_df['is_fraud'].sum()
    total_count = len(transactions_df)
    
    print(f"\n=== Dataset Statistics ===")
    print(f"Total transactions: {total_count:,}")
    print(f"Fraudulent transactions: {fraud_count:,} ({fraud_count/total_count*100:.2f}%)")
    print(f"Normal transactions: {total_count-fraud_count:,}")
    print(f"Total customers: {len(customers):,}")
    
    print(f"\n=== Fraud Types Distribution ===")
    fraud_types = transactions_df[transactions_df['is_fraud'] == 1]['fraud_type'].value_counts()
    for fraud_type, count in fraud_types.items():
        print(f"{fraud_type}: {count} cases")
    
    print(f"\nData saved to:")
    print(f"- data/transactions.csv")
    print(f"- data/customers.json")
    print(f"\nReady for model training!")

if __name__ == "__main__":
    import os
    os.makedirs('data', exist_ok=True)
    main()
