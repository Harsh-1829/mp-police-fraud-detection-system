"""
Backend Fraud Investigation Database - Not visible on website
Stores all investigation data, fraud patterns, and analytics
"""

import sqlite3
import json
import datetime
from typing import Dict, List, Optional
import uuid

class FraudInvestigationDatabase:
    def __init__(self, db_path: str = "fraud_investigation.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init_database()
    
    def init_database(self):
        """Initialize all database tables"""
        cursor = self.conn.cursor()
        
        # Fraud investigations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fraud_investigations (
                investigation_id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL,
                customer_id TEXT,
                investigating_officer TEXT,
                investigation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fraud_probability REAL,
                risk_level TEXT,
                ml_score REAL,
                rule_based_score REAL,
                location_risk_score REAL,
                behavioral_score REAL,
                investigation_status TEXT DEFAULT 'OPEN',
                recommended_action TEXT,
                case_notes TEXT,
                evidence_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Fraud patterns table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fraud_patterns (
                pattern_id TEXT PRIMARY KEY,
                pattern_type TEXT,
                pattern_description TEXT,
                confidence_score REAL,
                frequency_count INTEGER DEFAULT 1,
                first_detected TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_detected TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                associated_customers TEXT,
                risk_indicators TEXT,
                pattern_data TEXT
            )
        ''')
        
        # Transaction analysis cache
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transaction_analysis_cache (
                transaction_id TEXT PRIMARY KEY,
                customer_id TEXT,
                amount REAL,
                location TEXT,
                merchant_category TEXT,
                analysis_result TEXT,
                fraud_indicators TEXT,
                behavioral_features TEXT,
                location_features TEXT,
                cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Investigation alerts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_alerts (
                alert_id TEXT PRIMARY KEY,
                investigation_id TEXT,
                alert_type TEXT,
                severity TEXT,
                alert_message TEXT,
                alert_data TEXT,
                acknowledged BOOLEAN DEFAULT FALSE,
                acknowledged_by TEXT,
                acknowledged_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (investigation_id) REFERENCES fraud_investigations (investigation_id)
            )
        ''')
        
        # Fraud ring detection
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fraud_rings (
                ring_id TEXT PRIMARY KEY,
                ring_name TEXT,
                ring_type TEXT,
                member_count INTEGER,
                total_amount REAL,
                detection_confidence REAL,
                member_customers TEXT,
                common_patterns TEXT,
                geographic_spread TEXT,
                time_span_days INTEGER,
                status TEXT DEFAULT 'ACTIVE',
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_activity TIMESTAMP
            )
        ''')
        
        # Investigation timeline
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_timeline (
                timeline_id TEXT PRIMARY KEY,
                investigation_id TEXT,
                event_type TEXT,
                event_description TEXT,
                event_data TEXT,
                officer_badge TEXT,
                event_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (investigation_id) REFERENCES fraud_investigations (investigation_id)
            )
        ''')
        
        # Customer risk profiles
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customer_risk_profiles (
                customer_id TEXT PRIMARY KEY,
                risk_score REAL,
                risk_category TEXT,
                transaction_count INTEGER,
                total_amount REAL,
                avg_transaction_amount REAL,
                location_diversity INTEGER,
                suspicious_patterns TEXT,
                behavioral_indicators TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def store_investigation(self, investigation_data: Dict) -> str:
        """Store complete investigation data"""
        investigation_id = str(uuid.uuid4())
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO fraud_investigations (
                investigation_id, transaction_id, customer_id, investigating_officer,
                fraud_probability, risk_level, ml_score, rule_based_score,
                location_risk_score, behavioral_score, recommended_action,
                case_notes, evidence_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            investigation_id,
            investigation_data.get('transaction_id'),
            investigation_data.get('customer_id'),
            investigation_data.get('investigating_officer'),
            investigation_data.get('fraud_probability'),
            investigation_data.get('risk_level'),
            investigation_data.get('ml_score'),
            investigation_data.get('rule_based_score'),
            investigation_data.get('location_risk_score'),
            investigation_data.get('behavioral_score'),
            investigation_data.get('recommended_action'),
            investigation_data.get('case_notes'),
            json.dumps(investigation_data.get('evidence_data', {}))
        ))
        
        self.conn.commit()
        return investigation_id
    
    def store_fraud_pattern(self, pattern_data: Dict) -> str:
        """Store detected fraud pattern"""
        pattern_id = str(uuid.uuid4())
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO fraud_patterns (
                pattern_id, pattern_type, pattern_description, confidence_score,
                associated_customers, risk_indicators, pattern_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            pattern_id,
            pattern_data.get('pattern_type'),
            pattern_data.get('description'),
            pattern_data.get('confidence_score'),
            json.dumps(pattern_data.get('customers', [])),
            json.dumps(pattern_data.get('risk_indicators', [])),
            json.dumps(pattern_data)
        ))
        
        self.conn.commit()
        return pattern_id
    
    def cache_transaction_analysis(self, transaction_id: str, analysis_data: Dict):
        """Cache transaction analysis for faster retrieval"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO transaction_analysis_cache (
                transaction_id, customer_id, amount, location, merchant_category,
                analysis_result, fraud_indicators, behavioral_features, location_features
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            transaction_id,
            analysis_data.get('customer_id'),
            analysis_data.get('amount'),
            analysis_data.get('location'),
            analysis_data.get('merchant_category'),
            json.dumps(analysis_data.get('analysis_result', {})),
            json.dumps(analysis_data.get('fraud_indicators', [])),
            json.dumps(analysis_data.get('behavioral_features', {})),
            json.dumps(analysis_data.get('location_features', {}))
        ))
        
        self.conn.commit()
    
    def create_investigation_alert(self, investigation_id: str, alert_data: Dict) -> str:
        """Create investigation alert"""
        alert_id = str(uuid.uuid4())
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO investigation_alerts (
                alert_id, investigation_id, alert_type, severity,
                alert_message, alert_data
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            alert_id,
            investigation_id,
            alert_data.get('alert_type'),
            alert_data.get('severity'),
            alert_data.get('message'),
            json.dumps(alert_data)
        ))
        
        self.conn.commit()
        return alert_id
    
    def update_customer_risk_profile(self, customer_id: str, risk_data: Dict):
        """Update customer risk profile"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO customer_risk_profiles (
                customer_id, risk_score, risk_category, transaction_count,
                total_amount, avg_transaction_amount, location_diversity,
                suspicious_patterns, behavioral_indicators
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            customer_id,
            risk_data.get('risk_score'),
            risk_data.get('risk_category'),
            risk_data.get('transaction_count'),
            risk_data.get('total_amount'),
            risk_data.get('avg_transaction_amount'),
            risk_data.get('location_diversity'),
            json.dumps(risk_data.get('suspicious_patterns', [])),
            json.dumps(risk_data.get('behavioral_indicators', {}))
        ))
        
        self.conn.commit()
    
    def get_investigation_analytics(self) -> Dict:
        """Get comprehensive investigation analytics"""
        cursor = self.conn.cursor()
        
        # Basic stats
        cursor.execute('SELECT COUNT(*) FROM fraud_investigations')
        total_investigations = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM fraud_investigations WHERE risk_level IN ("CRITICAL", "HIGH")')
        high_risk_cases = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM fraud_patterns')
        detected_patterns = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM investigation_alerts WHERE acknowledged = FALSE')
        pending_alerts = cursor.fetchone()[0]
        
        # Risk distribution
        cursor.execute('SELECT risk_level, COUNT(*) FROM fraud_investigations GROUP BY risk_level')
        risk_distribution = dict(cursor.fetchall())
        
        # Recent trends
        cursor.execute('''
            SELECT DATE(investigation_date) as date, COUNT(*) as count
            FROM fraud_investigations 
            WHERE investigation_date >= datetime('now', '-30 days')
            GROUP BY DATE(investigation_date)
            ORDER BY date
        ''')
        daily_trends = cursor.fetchall()
        
        return {
            'total_investigations': total_investigations,
            'high_risk_cases': high_risk_cases,
            'detected_patterns': detected_patterns,
            'pending_alerts': pending_alerts,
            'risk_distribution': risk_distribution,
            'daily_trends': [{'date': row[0], 'count': row[1]} for row in daily_trends]
        }
    
    def get_fraud_patterns(self, limit: int = 50) -> List[Dict]:
        """Get detected fraud patterns"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM fraud_patterns 
            ORDER BY confidence_score DESC, last_detected DESC 
            LIMIT ?
        ''', (limit,))
        
        patterns = []
        for row in cursor.fetchall():
            pattern = dict(row)
            pattern['associated_customers'] = json.loads(pattern['associated_customers'] or '[]')
            pattern['risk_indicators'] = json.loads(pattern['risk_indicators'] or '[]')
            pattern['pattern_data'] = json.loads(pattern['pattern_data'] or '{}')
            patterns.append(pattern)
        
        return patterns
    
    def get_high_risk_customers(self, limit: int = 100) -> List[Dict]:
        """Get high-risk customers"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM customer_risk_profiles 
            WHERE risk_score > 0.7
            ORDER BY risk_score DESC 
            LIMIT ?
        ''', (limit,))
        
        customers = []
        for row in cursor.fetchall():
            customer = dict(row)
            customer['suspicious_patterns'] = json.loads(customer['suspicious_patterns'] or '[]')
            customer['behavioral_indicators'] = json.loads(customer['behavioral_indicators'] or '{}')
            customers.append(customer)
        
        return customers
    
    def add_investigation_timeline_event(self, investigation_id: str, event_data: Dict):
        """Add event to investigation timeline"""
        timeline_id = str(uuid.uuid4())
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO investigation_timeline (
                timeline_id, investigation_id, event_type, event_description,
                event_data, officer_badge
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            timeline_id,
            investigation_id,
            event_data.get('event_type'),
            event_data.get('description'),
            json.dumps(event_data),
            event_data.get('officer_badge')
        ))
        
        self.conn.commit()
    
    def close(self):
        """Close database connection"""
        self.conn.close()

# Global instance
_fraud_db_instance = None

def get_fraud_investigation_database():
    """Get global fraud investigation database instance"""
    global _fraud_db_instance
    if _fraud_db_instance is None:
        _fraud_db_instance = FraudInvestigationDatabase()
    return _fraud_db_instance
