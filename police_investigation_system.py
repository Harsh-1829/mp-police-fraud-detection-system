"""
MP Police Investigation System - Main Integration Module
Integrates bank API, fraud detection, and location analysis for police investigations
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import sqlite3
from location_fraud_detector import LocationFraudDetector
from advanced_fraud_detector import AdvancedFraudDetector
from fraud_investigation_database import get_fraud_investigation_database
import asyncio
import aiohttp

class PoliceInvestigationSystem:
    def __init__(self):
        self.bank_api_url = "http://localhost:8001"
        self.fraud_api_url = "http://localhost:8000"
        self.location_detector = LocationFraudDetector()
        self.advanced_detector = AdvancedFraudDetector()
        
        # Initialize database with thread safety
        self.conn = sqlite3.connect('police_investigations.db', check_same_thread=False)
        
        # Initialize backend fraud investigation database
        self.fraud_db = get_fraud_investigation_database()
        
        # Load existing models if available
        try:
            self.advanced_detector.load_model()
            self.location_detector.load_model()
        except:
            print("No pre-trained models found. Will use rule-based analysis.")
        
        self.setup_investigation_database()
    
    def setup_investigation_database(self):
        """Setup police investigation tracking database"""
        # Use existing connection with thread safety
        cursor = self.conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_cases (
                case_id TEXT PRIMARY KEY,
                transaction_id TEXT,
                customer_id TEXT,
                reporting_officer TEXT,
                case_status TEXT DEFAULT 'OPEN',
                priority_level TEXT,
                fraud_probability REAL,
                risk_assessment TEXT,
                investigation_notes TEXT,
                evidence_collected TEXT,
                case_opened_date TEXT,
                case_closed_date TEXT,
                final_verdict TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transaction_investigations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                customer_id TEXT,
                investigation_type TEXT,
                analysis_result TEXT,
                risk_score REAL,
                location_analysis TEXT,
                bank_data TEXT,
                investigation_timestamp TEXT
            )
        ''')
        
        self.conn.commit()
    
    def investigate_by_transaction_id(self, transaction_id, officer_badge_id, case_notes=""):
        """Main investigation function - starts with transaction ID"""
        
        print(f"Starting investigation for transaction: {transaction_id}")
        print(f"Officer: {officer_badge_id}")
        
        investigation_result = {
            "case_id": f"CASE_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{transaction_id}",
            "transaction_id": transaction_id,
            "officer_badge_id": officer_badge_id,
            "investigation_start_time": datetime.now().isoformat(),
            "status": "IN_PROGRESS"
        }
        
        try:
            # Step 1: Fetch transaction from bank
            print("Contacting bank for transaction details...")
            bank_response = requests.get(
                f"{self.bank_api_url}/transaction/{transaction_id}",
                params={"police_badge_id": officer_badge_id}
            )
            
            if bank_response.status_code != 200:
                investigation_result.update({
                    "status": "FAILED",
                    "error": f"Transaction not found in bank records: {bank_response.status_code}",
                    "recommendation": "Verify transaction ID and try again"
                })
                return investigation_result
            
            bank_data = bank_response.json()
            transaction = bank_data['transaction']
            customer_profile = bank_data['customer_profile']
            
            investigation_result.update({
                "customer_id": transaction['customer_id'],
                "transaction_amount": transaction['amount'],
                "transaction_location": transaction['location'],
                "customer_name": customer_profile.get('name', 'Unknown')
            })
            
            print(f"Transaction found: ${transaction['amount']:,.2f} at {transaction['location']}")
            
            # Step 2: Get complete customer transaction history
            print("Analyzing customer transaction history...")
            history_response = requests.get(
                f"{self.bank_api_url}/customer/{transaction['customer_id']}/history",
                params={"police_badge_id": officer_badge_id, "days_back": 180}
            )
            
            customer_history = {}
            if history_response.status_code == 200:
                customer_history = history_response.json()
                print(f"Found {len(customer_history.get('transaction_history', []))} historical transactions")
            
            # Step 3: Location-based fraud analysis
            print("Performing location-based fraud analysis...")
            location_analysis = self.location_detector.analyze_location_pattern(
                transaction['customer_id'], 
                transaction
            )
            
            # Step 4: Advanced fraud detection
            print("Running advanced AI fraud detection...")
            fraud_analysis = self.advanced_detector.predict_advanced(transaction)
            
            # Step 5: Combine all analyses
            combined_analysis = self.combine_investigation_results(
                transaction, customer_profile, customer_history, 
                location_analysis, fraud_analysis
            )
            
            investigation_result.update(combined_analysis)
            investigation_result["status"] = "COMPLETED"
            
            # Step 6: Store investigation in database
            self.store_investigation_case(investigation_result, case_notes)
            
            # Step 7: Store in backend fraud investigation database
            self.store_in_fraud_database(investigation_result, transaction, customer_profile)
            
            print(f"Investigation completed. Risk Level: {investigation_result.get('final_risk_level', 'UNKNOWN')}")
            
            return investigation_result
            
        except Exception as e:
            investigation_result.update({
                "status": "ERROR",
                "error": str(e),
                "recommendation": "Contact system administrator"
            })
            return investigation_result
    
    def combine_investigation_results(self, transaction, customer_profile, customer_history, location_analysis, fraud_analysis):
        """Combine all investigation results into final assessment"""
        
        # Extract risk scores
        location_risk = location_analysis.get('fraud_probability', 0.5)
        fraud_risk = fraud_analysis.get('fraud_probability', 50) / 100  # Convert percentage to decimal
        
        # Weight the scores (location is critical for this use case)
        combined_risk = (location_risk * 0.6) + (fraud_risk * 0.4)
        
        # Determine final risk level
        if combined_risk >= 0.8:
            final_risk = "CRITICAL"
            action = "IMMEDIATE_ARREST_WARRANT"
            priority = "P1"
        elif combined_risk >= 0.6:
            final_risk = "HIGH"
            action = "IMMEDIATE_INVESTIGATION"
            priority = "P2"
        elif combined_risk >= 0.4:
            final_risk = "MEDIUM"
            action = "DETAILED_REVIEW"
            priority = "P3"
        else:
            final_risk = "LOW"
            action = "ROUTINE_MONITORING"
            priority = "P4"
        
        # Collect all evidence
        evidence = {
            "transaction_details": transaction,
            "customer_profile": customer_profile,
            "location_frequency_data": customer_history.get('location_frequency_analysis', []),
            "historical_transaction_count": len(customer_history.get('transaction_history', [])),
            "location_risk_assessment": location_analysis,
            "ai_fraud_assessment": fraud_analysis
        }
        
        # Generate investigation summary
        summary_points = []
        
        # Location-based findings
        if location_risk > 0.6:
            summary_points.append(f"🚨 HIGH LOCATION RISK: {location_analysis.get('reason', 'Suspicious location pattern')}")
        
        # AI-based findings
        if fraud_risk > 0.6:
            summary_points.extend(fraud_analysis.get('explanations', []))
        
        # Customer profile findings
        if customer_profile.get('risk_score', 0) > 0.7:
            summary_points.append(f"⚠️ High-risk customer profile (Risk Score: {customer_profile.get('risk_score', 0):.2f})")
        
        # Transaction amount findings
        if transaction['amount'] > 100000:
            summary_points.append(f"💰 Large transaction amount: ₹{transaction['amount']:,.2f}")
        
        return {
            "final_risk_level": final_risk,
            "combined_fraud_probability": round(combined_risk * 100, 1),
            "recommended_action": action,
            "investigation_priority": priority,
            "evidence_package": evidence,
            "investigation_summary": summary_points,
            "location_risk_score": round(location_risk * 100, 1),
            "ai_fraud_score": round(fraud_risk * 100, 1),
            "confidence_level": round(max(combined_risk, 1-combined_risk) * 100, 1)
        }
    
    def store_investigation_case(self, investigation_result, case_notes):
        """Store investigation case in police database"""
        cursor = self.conn.cursor()
        
        case_data = (
            investigation_result['case_id'],
            investigation_result['transaction_id'],
            investigation_result.get('customer_id', ''),
            investigation_result['officer_badge_id'],
            investigation_result['status'],
            investigation_result.get('investigation_priority', 'P3'),
            investigation_result.get('combined_fraud_probability', 0),
            investigation_result.get('final_risk_level', 'UNKNOWN'),
            case_notes,
            json.dumps(investigation_result.get('evidence_package', {})),
            investigation_result['investigation_start_time'],
            None,  # case_closed_date
            None   # final_verdict
        )
        
        cursor.execute('''
            INSERT OR REPLACE INTO investigation_cases 
            (case_id, transaction_id, customer_id, reporting_officer, case_status, 
             priority_level, fraud_probability, risk_assessment, investigation_notes,
             evidence_collected, case_opened_date, case_closed_date, final_verdict)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', case_data)
        
        self.conn.commit()
    
    def get_investigation_cases(self, officer_badge_id=None, status=None, limit=50):
        """Get investigation cases for police dashboard"""
        cursor = self.conn.cursor()
        
        query = "SELECT * FROM investigation_cases"
        params = []
        conditions = []
        
        if officer_badge_id:
            conditions.append("reporting_officer = ?")
            params.append(officer_badge_id)
        
        if status:
            conditions.append("case_status = ?")
            params.append(status)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY case_opened_date DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        return [dict(zip(columns, row)) for row in rows]
    
    def bulk_investigate_transactions(self, transaction_ids, officer_badge_id):
        """Investigate multiple transactions in bulk"""
        results = []
        
        print(f"Starting bulk investigation of {len(transaction_ids)} transactions...")
        
        for i, txn_id in enumerate(transaction_ids, 1):
            print(f"Processing {i}/{len(transaction_ids)}: {txn_id}")
            
            result = self.investigate_by_transaction_id(txn_id, officer_badge_id)
            results.append(result)
            
            # Brief pause to avoid overwhelming the bank API
            import time
            time.sleep(0.1)
        
        # Generate bulk summary
        high_risk_cases = [r for r in results if r.get('final_risk_level') in ['HIGH', 'CRITICAL']]
        medium_risk_cases = [r for r in results if r.get('final_risk_level') == 'MEDIUM']
        
        bulk_summary = {
            "total_investigated": len(transaction_ids),
            "high_risk_cases": len(high_risk_cases),
            "medium_risk_cases": len(medium_risk_cases),
            "low_risk_cases": len(results) - len(high_risk_cases) - len(medium_risk_cases),
            "investigation_results": results,
            "bulk_investigation_id": f"BULK_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "investigating_officer": officer_badge_id,
            "investigation_timestamp": datetime.now().isoformat()
        }
        
        return bulk_summary
    
    def store_in_fraud_database(self, investigation_result, transaction, customer_profile):
        """Store investigation data in backend fraud database"""
        try:
            # Store main investigation
            fraud_investigation_data = {
                'transaction_id': investigation_result['transaction_id'],
                'customer_id': investigation_result.get('customer_id'),
                'investigating_officer': investigation_result['officer_badge_id'],
                'fraud_probability': investigation_result.get('combined_fraud_probability', 0),
                'risk_level': investigation_result.get('final_risk_level'),
                'ml_score': investigation_result.get('ai_fraud_score', 0),
                'rule_based_score': 0,  # Can be enhanced later
                'location_risk_score': investigation_result.get('location_risk_score', 0),
                'behavioral_score': 0,  # Can be enhanced later
                'recommended_action': investigation_result.get('recommended_action'),
                'case_notes': f"Investigation by {investigation_result['officer_badge_id']}",
                'evidence_data': investigation_result.get('evidence_package', {})
            }
            
            investigation_id = self.fraud_db.store_investigation(fraud_investigation_data)
            
            # Cache transaction analysis
            analysis_cache_data = {
                'customer_id': investigation_result.get('customer_id'),
                'amount': transaction.get('amount'),
                'location': transaction.get('location'),
                'merchant_category': transaction.get('merchant_category'),
                'analysis_result': investigation_result,
                'fraud_indicators': investigation_result.get('investigation_summary', []),
                'behavioral_features': {},
                'location_features': investigation_result.get('evidence_package', {}).get('location_risk_assessment', {})
            }
            
            self.fraud_db.cache_transaction_analysis(investigation_result['transaction_id'], analysis_cache_data)
            
            # Update customer risk profile
            risk_profile_data = {
                'risk_score': investigation_result.get('combined_fraud_probability', 0) / 100,
                'risk_category': investigation_result.get('final_risk_level'),
                'transaction_count': 1,  # Will be updated with actual count
                'total_amount': transaction.get('amount', 0),
                'avg_transaction_amount': transaction.get('amount', 0),
                'location_diversity': 1,
                'suspicious_patterns': investigation_result.get('investigation_summary', []),
                'behavioral_indicators': {}
            }
            
            self.fraud_db.update_customer_risk_profile(investigation_result.get('customer_id'), risk_profile_data)
            
            # Add timeline event
            timeline_event = {
                'event_type': 'INVESTIGATION_COMPLETED',
                'description': f"Investigation completed with {investigation_result.get('final_risk_level')} risk level",
                'officer_badge': investigation_result['officer_badge_id']
            }
            
            self.fraud_db.add_investigation_timeline_event(investigation_id, timeline_event)
            
        except Exception as e:
            print(f"Warning: Could not store in fraud database: {e}")

def main():
    """Test the complete police investigation system"""
    print("MP Police Investigation System - Testing")
    
    # Initialize system
    police_system = PoliceInvestigationSystem()
    
    # Test single transaction investigation
    test_transaction_id = "TXN_123456_1"
    officer_id = "OFFICER_MP_001"
    
    print(f"\nTesting single transaction investigation...")
    result = police_system.investigate_by_transaction_id(test_transaction_id, officer_id)
    
    print(f"\nInvestigation Result:")
    if 'error' not in result:
        print(f"Case ID: {result['case_id']}")
        print(f"Risk Level: {result.get('final_risk_level', 'UNKNOWN')}")
        print(f"Fraud Probability: {result.get('combined_fraud_probability', 0)}%")
        print(f"Recommended Action: {result.get('recommended_action', 'UNKNOWN')}")
        
        # Show summary points
        for point in result.get('investigation_summary', []):
            print(f"  • {point}")
    else:
        print(f"Investigation failed: {result['error']}")
    
    # Test bulk investigation
    print(f"\nTesting bulk investigation...")
    test_transaction_ids = ["TXN_123456_1", "TXN_789012_2", "TXN_345678_3"]
    
    bulk_result = police_system.bulk_investigate_transactions(test_transaction_ids, officer_id)
    
    print(f"\nBulk Investigation Summary:")
    print(f"Total Cases: {bulk_result['total_investigated']}")
    print(f"High Risk: {bulk_result['high_risk_cases']}")
    print(f"Medium Risk: {bulk_result['medium_risk_cases']}")
    print(f"Low Risk: {bulk_result['low_risk_cases']}")

if __name__ == "__main__":
    main()
