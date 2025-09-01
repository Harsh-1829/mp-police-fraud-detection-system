"""
Database Manager for Police Fraud Detection System
Handles all database operations and provides search/retrieval functionality
"""

import sqlite3
import pandas as pd
from datetime import datetime
import json

class PoliceDatabase:
    def __init__(self, db_path='police_fraud_database.db'):
        self.db_path = db_path
        self.setup_complete_schema()
    
    def setup_complete_schema(self):
        """Create comprehensive database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Main transactions table (matches your data format exactly)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS police_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT UNIQUE,
                customer_id TEXT,
                merchant_id TEXT,
                amount REAL,
                transaction_time TEXT,
                is_fraudulent INTEGER,
                card_type TEXT,
                location TEXT,
                purchase_category TEXT,
                customer_fraud_type TEXT,
                upload_timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # AI analysis results (your requested output format)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_fraud_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                customer_id TEXT,
                amount REAL,
                location TEXT,
                purchase_category TEXT,
                original_fraud_label INTEGER,
                ai_fraud_probability REAL,
                ai_risk_level TEXT,
                recommended_action TEXT,
                explanation TEXT,
                confidence_score REAL,
                processing_time REAL,
                analysis_timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (transaction_id) REFERENCES police_transactions (transaction_id)
            )
        ''')
        
        # Investigation tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS police_investigations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                case_number TEXT UNIQUE,
                assigned_officer TEXT,
                investigation_status TEXT DEFAULT 'PENDING',
                priority_level TEXT,
                investigation_notes TEXT,
                evidence_collected TEXT,
                actual_fraud_confirmed INTEGER,
                case_opened_date TEXT,
                case_closed_date TEXT,
                investigation_outcome TEXT,
                FOREIGN KEY (transaction_id) REFERENCES police_transactions (transaction_id)
            )
        ''')
        
        # Search and analytics views
        cursor.execute('''
            CREATE VIEW IF NOT EXISTS complete_analysis AS
            SELECT 
                pt.transaction_id,
                pt.customer_id,
                pt.merchant_id,
                pt.amount,
                pt.transaction_time,
                pt.is_fraudulent as original_label,
                pt.card_type,
                pt.location,
                pt.purchase_category,
                pt.customer_fraud_type,
                afr.ai_fraud_probability,
                afr.ai_risk_level,
                afr.recommended_action,
                afr.explanation,
                afr.analysis_timestamp,
                pi.case_number,
                pi.assigned_officer,
                pi.investigation_status
            FROM police_transactions pt
            LEFT JOIN ai_fraud_results afr ON pt.transaction_id = afr.transaction_id
            LEFT JOIN police_investigations pi ON pt.transaction_id = pi.transaction_id
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Police database schema created successfully!")
    
    def store_transaction_batch(self, df):
        """Store batch of transactions in exact format"""
        conn = sqlite3.connect(self.db_path)
        
        # Ensure all required columns exist
        required_cols = ['transaction_id', 'customer_id', 'merchant_id', 'amount', 
                        'transaction_time', 'is_fraudulent', 'card_type', 'location', 
                        'purchase_category', 'customer_fraud_type']
        
        for col in required_cols:
            if col not in df.columns:
                df[col] = 'Unknown'
        
        # Store transactions
        df[required_cols].to_sql('police_transactions', conn, if_exists='append', index=False)
        
        conn.close()
        return len(df)
    
    def store_ai_results(self, results_df):
        """Store AI analysis results"""
        conn = sqlite3.connect(self.db_path)
        
        # Prepare results for database
        db_results = results_df.copy()
        db_results['analysis_timestamp'] = datetime.now().isoformat()
        
        # Store results
        db_results.to_sql('ai_fraud_results', conn, if_exists='append', index=False)
        
        conn.close()
        return len(db_results)
    
    def get_all_results(self, limit=1000, risk_level=None):
        """Get all analysis results in your requested format"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT 
                transaction_id,
                customer_id,
                merchant_id,
                amount,
                transaction_time,
                original_label as is_fraudulent,
                card_type,
                location,
                purchase_category,
                customer_fraud_type,
                ai_fraud_probability,
                ai_risk_level,
                recommended_action,
                explanation,
                analysis_timestamp
            FROM complete_analysis
        '''
        
        params = []
        if risk_level:
            query += ' WHERE ai_risk_level = ?'
            params.append(risk_level)
        
        query += ' ORDER BY ai_fraud_probability DESC LIMIT ?'
        params.append(limit)
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        return df
    
    def search_by_customer(self, customer_id):
        """Search all transactions for a specific customer"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT * FROM complete_analysis 
            WHERE customer_id = ?
            ORDER BY ai_fraud_probability DESC
        '''
        
        df = pd.read_sql_query(query, conn, params=[customer_id])
        conn.close()
        
        return df
    
    def search_by_location(self, location):
        """Search transactions by location"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT * FROM complete_analysis 
            WHERE location LIKE ?
            ORDER BY ai_fraud_probability DESC
        '''
        
        df = pd.read_sql_query(query, conn, params=[f'%{location}%'])
        conn.close()
        
        return df
    
    def search_by_amount_range(self, min_amount, max_amount):
        """Search transactions by amount range"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT * FROM complete_analysis 
            WHERE amount BETWEEN ? AND ?
            ORDER BY ai_fraud_probability DESC
        '''
        
        df = pd.read_sql_query(query, conn, params=[min_amount, max_amount])
        conn.close()
        
        return df
    
    def get_high_risk_cases(self):
        """Get all high-risk cases requiring investigation"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT * FROM complete_analysis 
            WHERE ai_risk_level = 'HIGH'
            ORDER BY ai_fraud_probability DESC
        '''
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        return df
    
    def get_statistics(self):
        """Get comprehensive statistics for police dashboard"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total transactions
        cursor.execute('SELECT COUNT(*) FROM police_transactions')
        stats['total_transactions'] = cursor.fetchone()[0]
        
        # AI Analysis counts
        cursor.execute('SELECT COUNT(*) FROM ai_fraud_results WHERE ai_risk_level = "HIGH"')
        stats['high_risk'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM ai_fraud_results WHERE ai_risk_level = "MEDIUM"')
        stats['medium_risk'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT AVG(ai_fraud_probability) FROM ai_fraud_results')
        stats['avg_fraud_probability'] = cursor.fetchone()[0] or 0
        
        # Investigation stats
        cursor.execute('SELECT COUNT(*) FROM police_investigations WHERE investigation_status = "PENDING"')
        stats['pending_investigations'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM police_investigations WHERE actual_fraud_confirmed = 1')
        stats['confirmed_fraud'] = cursor.fetchone()[0]
        
        # Accuracy metrics
        cursor.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN original_label = 1 AND ai_risk_level IN ('HIGH', 'MEDIUM') THEN 1 ELSE 0 END) as true_positives,
                SUM(CASE WHEN original_label = 0 AND ai_risk_level IN ('LOW', 'NORMAL') THEN 1 ELSE 0 END) as true_negatives
            FROM complete_analysis
        ''')
        
        accuracy_data = cursor.fetchone()
        if accuracy_data[0] > 0:
            stats['model_accuracy'] = (accuracy_data[1] + accuracy_data[2]) / accuracy_data[0]
        else:
            stats['model_accuracy'] = 0
        
        conn.close()
        return stats
    
    def create_investigation_case(self, transaction_id, officer_name, priority='HIGH'):
        """Create investigation case for suspicious transaction"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Generate case number
        case_number = f"FRAUD_{datetime.now().strftime('%Y%m%d')}_{transaction_id}"
        
        cursor.execute('''
            INSERT OR REPLACE INTO police_investigations 
            (transaction_id, case_number, assigned_officer, priority_level, case_opened_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (transaction_id, case_number, officer_name, priority, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
        return case_number
    
    def export_results_csv(self, filename=None):
        """Export all results to CSV file"""
        if not filename:
            filename = f"police_fraud_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        df = self.get_all_results(limit=10000)  # Get all results
        df.to_csv(filename, index=False)
        
        return filename, len(df)

def main():
    """Test the database manager"""
    print("🗄️ Testing Police Database Manager")
    
    db = PoliceDatabase()
    
    # Test with sample data
    sample_data = pd.DataFrame({
        'transaction_id': ['844112', '447448', '175601'],
        'customer_id': ['2044', '2046', '2047'],
        'merchant_id': ['1262', '2222', '2504'],
        'amount': [1262.77, 2222.928, 2504.819],
        'transaction_time': ['11/24/2023 22:22', '03/30/2024 16:18', '03/07/2024 18:27'],
        'is_fraudulent': [0, 0, 1],
        'card_type': ['Rupay', 'MasterCard', 'MasterCard'],
        'location': ['Bangalore', 'Surat', 'Hyderabad'],
        'purchase_category': ['Digital', 'POS', 'POS'],
        'customer_fraud_type': ['Identity theft', 'Malware', 'Malware']
    })
    
    # Store sample data
    stored = db.store_transaction_batch(sample_data)
    print(f"Stored {stored} transactions")
    
    # Get statistics
    stats = db.get_statistics()
    print(f"Database statistics: {stats}")
    
    # Test search
    results = db.search_by_location('Bangalore')
    print(f"Found {len(results)} transactions in Bangalore")

if __name__ == "__main__":
    main()
