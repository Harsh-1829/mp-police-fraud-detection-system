"""
Comprehensive Admin Database Manager for MP Police Fraud Detection System
Stores all system data including investigations, transactions, users, and analytics
"""

import sqlite3
import json
from datetime import datetime
import hashlib
import uuid

class AdminDatabaseManager:
    def __init__(self, db_path='mp_police_admin.db'):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.init_admin_database()
    
    def init_admin_database(self):
        """Initialize comprehensive admin database schema"""
        cursor = self.conn.cursor()
        
        # Admin users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS admin_users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                badge_id TEXT,
                rank TEXT,
                department TEXT,
                email TEXT,
                phone TEXT,
                access_level TEXT DEFAULT 'OFFICER',
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Investigation cases table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_cases (
                case_id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL,
                customer_id TEXT,
                investigating_officer TEXT,
                case_status TEXT DEFAULT 'OPEN',
                priority_level TEXT DEFAULT 'MEDIUM',
                risk_assessment TEXT,
                fraud_probability REAL,
                case_opened_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                case_closed_date TIMESTAMP,
                case_notes TEXT,
                evidence_data TEXT,
                investigation_data TEXT,
                recommended_action TEXT,
                investigation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Transaction analysis results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transaction_analysis (
                analysis_id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL,
                customer_id TEXT,
                analysis_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fraud_score REAL,
                risk_level TEXT,
                location_risk_score REAL,
                behavioral_risk_score REAL,
                ml_prediction_score REAL,
                rule_based_score REAL,
                analysis_details TEXT,
                investigating_officer TEXT
            )
        ''')
        
        # System activity logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                log_id TEXT PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id TEXT,
                action_type TEXT,
                action_details TEXT,
                ip_address TEXT,
                session_id TEXT,
                success BOOLEAN DEFAULT 1
            )
        ''')
        
        # Bank API interactions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bank_api_logs (
                log_id TEXT PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                endpoint TEXT,
                transaction_id TEXT,
                customer_id TEXT,
                police_badge_id TEXT,
                response_status INTEGER,
                response_time_ms INTEGER,
                request_data TEXT,
                response_data TEXT
            )
        ''')
        
        # Fraud alerts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fraud_alerts (
                alert_id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL,
                customer_id TEXT,
                alert_type TEXT,
                severity_level TEXT,
                fraud_indicators TEXT,
                alert_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                acknowledged_by TEXT,
                acknowledged_timestamp TIMESTAMP,
                status TEXT DEFAULT 'ACTIVE',
                investigation_case_id TEXT
            )
        ''')
        
        # Customer risk profiles
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customer_risk_profiles (
                customer_id TEXT PRIMARY KEY,
                risk_score REAL DEFAULT 0.0,
                risk_category TEXT DEFAULT 'LOW',
                total_transactions INTEGER DEFAULT 0,
                total_amount REAL DEFAULT 0.0,
                suspicious_transactions INTEGER DEFAULT 0,
                last_transaction_date TIMESTAMP,
                location_patterns TEXT,
                behavioral_patterns TEXT,
                profile_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Investigation reports
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_reports (
                report_id TEXT PRIMARY KEY,
                case_id TEXT,
                report_type TEXT,
                generated_by TEXT,
                generated_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                report_data TEXT,
                file_path TEXT,
                status TEXT DEFAULT 'GENERATED'
            )
        ''')
        
        self.conn.commit()
        self.create_default_admin_users()
    
    def create_default_admin_users(self):
        """Create default admin users"""
        cursor = self.conn.cursor()
        
        # Check if admin users exist
        cursor.execute('SELECT COUNT(*) FROM admin_users')
        if cursor.fetchone()[0] > 0:
            return
        
        default_users = [
            {
                'user_id': str(uuid.uuid4()),
                'username': 'ADMIN_MP_001',
                'password': 'mp_police_2025',
                'full_name': 'Police Commissioner',
                'badge_id': 'ADMIN_MP_001',
                'rank': 'Commissioner',
                'department': 'MP Police Cyber Crime',
                'email': 'admin@mppolice.gov.in',
                'access_level': 'ADMIN'
            },
            {
                'user_id': str(uuid.uuid4()),
                'username': 'EXEC_MP_001',
                'password': 'executive_access_2025',
                'full_name': 'Deputy Commissioner',
                'badge_id': 'EXEC_MP_001',
                'rank': 'Deputy Commissioner',
                'department': 'MP Police Fraud Division',
                'email': 'exec@mppolice.gov.in',
                'access_level': 'EXECUTIVE'
            },
            {
                'user_id': str(uuid.uuid4()),
                'username': 'OFFICER_MP_001',
                'password': 'officer_2025',
                'full_name': 'Inspector Sharma',
                'badge_id': 'OFFICER_MP_001',
                'rank': 'Inspector',
                'department': 'MP Police Cyber Crime',
                'email': 'officer@mppolice.gov.in',
                'access_level': 'OFFICER'
            }
        ]
        
        for user in default_users:
            password_hash = hashlib.sha256(user['password'].encode()).hexdigest()
            
            cursor.execute('''
                INSERT INTO admin_users 
                (user_id, username, password_hash, full_name, badge_id, rank, department, email, access_level)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user['user_id'], user['username'], password_hash, user['full_name'],
                user['badge_id'], user['rank'], user['department'], user['email'], user['access_level']
            ))
        
        self.conn.commit()
        print(f"Created {len(default_users)} default admin users")
    
    def verify_admin_credentials(self, username, password):
        """Verify admin login credentials"""
        cursor = self.conn.cursor()
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        cursor.execute('''
            SELECT user_id, full_name, badge_id, rank, access_level, is_active
            FROM admin_users 
            WHERE username = ? AND password_hash = ? AND is_active = 1
        ''', (username, password_hash))
        
        result = cursor.fetchone()
        if result:
            # Update last login
            cursor.execute('''
                UPDATE admin_users 
                SET last_login = CURRENT_TIMESTAMP 
                WHERE username = ?
            ''', (username,))
            self.conn.commit()
            
            return {
                'user_id': result[0],
                'full_name': result[1],
                'badge_id': result[2],
                'rank': result[3],
                'access_level': result[4],
                'is_active': result[5]
            }
        return None
    
    def log_system_activity(self, user_id, action_type, action_details, ip_address=None, session_id=None):
        """Log system activity"""
        cursor = self.conn.cursor()
        log_id = str(uuid.uuid4())
        
        cursor.execute('''
            INSERT INTO system_logs 
            (log_id, user_id, action_type, action_details, ip_address, session_id)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (log_id, user_id, action_type, action_details, ip_address, session_id))
        
        self.conn.commit()
        return log_id
    
    def store_investigation_case(self, investigation_result, case_notes=''):
        """Store investigation case data"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO investigation_cases 
            (case_id, transaction_id, customer_id, investigating_officer, case_status, 
             priority_level, risk_assessment, fraud_probability, case_notes, 
             evidence_data, investigation_data, recommended_action)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            investigation_result.get('case_id'),
            investigation_result.get('transaction_id'),
            investigation_result.get('customer_id'),
            investigation_result.get('investigating_officer'),
            investigation_result.get('status', 'COMPLETED'),
            investigation_result.get('priority_level', 'MEDIUM'),
            investigation_result.get('final_risk_level'),
            investigation_result.get('combined_fraud_probability'),
            case_notes,
            json.dumps(investigation_result.get('evidence_package', {})),
            json.dumps(investigation_result),
            investigation_result.get('recommended_action')
        ))
        
        self.conn.commit()
    
    def store_transaction_analysis(self, analysis_data):
        """Store transaction analysis results"""
        cursor = self.conn.cursor()
        analysis_id = str(uuid.uuid4())
        
        cursor.execute('''
            INSERT INTO transaction_analysis 
            (analysis_id, transaction_id, customer_id, fraud_score, risk_level,
             location_risk_score, behavioral_risk_score, ml_prediction_score,
             rule_based_score, analysis_details, investigating_officer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            analysis_id,
            analysis_data.get('transaction_id'),
            analysis_data.get('customer_id'),
            analysis_data.get('fraud_score'),
            analysis_data.get('risk_level'),
            analysis_data.get('location_risk_score'),
            analysis_data.get('behavioral_risk_score'),
            analysis_data.get('ml_prediction_score'),
            analysis_data.get('rule_based_score'),
            json.dumps(analysis_data.get('analysis_details', {})),
            analysis_data.get('investigating_officer')
        ))
        
        self.conn.commit()
        return analysis_id
    
    def get_system_statistics(self):
        """Get comprehensive system statistics"""
        cursor = self.conn.cursor()
        
        stats = {}
        
        # Investigation statistics
        cursor.execute('SELECT COUNT(*) FROM investigation_cases')
        stats['total_investigations'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM investigation_cases WHERE case_status = "OPEN"')
        stats['open_cases'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM investigation_cases WHERE risk_assessment IN ("CRITICAL", "HIGH")')
        stats['high_risk_cases'] = cursor.fetchone()[0]
        
        # Transaction analysis statistics
        cursor.execute('SELECT COUNT(*) FROM transaction_analysis')
        stats['total_analyses'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT AVG(fraud_score) FROM transaction_analysis')
        avg_fraud_score = cursor.fetchone()[0]
        stats['avg_fraud_score'] = round(avg_fraud_score or 0, 2)
        
        # System activity statistics
        cursor.execute('SELECT COUNT(*) FROM system_logs WHERE DATE(timestamp) = DATE("now")')
        stats['today_activities'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT user_id) FROM system_logs WHERE DATE(timestamp) = DATE("now")')
        stats['active_users_today'] = cursor.fetchone()[0]
        
        return stats
    
    def get_recent_activities(self, limit=50):
        """Get recent system activities"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT sl.timestamp, au.full_name, au.badge_id, sl.action_type, sl.action_details
            FROM system_logs sl
            LEFT JOIN admin_users au ON sl.user_id = au.user_id
            ORDER BY sl.timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        activities = []
        for row in cursor.fetchall():
            activities.append({
                'timestamp': row[0],
                'officer_name': row[1] or 'Unknown',
                'badge_id': row[2] or 'Unknown',
                'action_type': row[3],
                'action_details': row[4]
            })
        
        return activities
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()

if __name__ == "__main__":
    # Initialize admin database
    admin_db = AdminDatabaseManager()
    print("Admin database initialized successfully")
    print("Default admin users created")
    
    # Test statistics
    stats = admin_db.get_system_statistics()
    print(f"System statistics: {stats}")
