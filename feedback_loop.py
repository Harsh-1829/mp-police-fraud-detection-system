"""
Feedback Loop System for Continuous Learning
Incorporates police feedback to improve fraud detection models
"""

import pandas as pd
import numpy as np
import sqlite3
import joblib
from datetime import datetime, timedelta
import json
from sklearn.metrics import classification_report, confusion_matrix

class PoliceFeedbackSystem:
    def __init__(self, db_path='police_alerts.db'):
        self.db_path = db_path
        self.feedback_data = []
        
    def collect_investigation_feedback(self, alert_id, is_actual_fraud, confidence_score, 
                                     investigation_notes, officer_id):
        """Collect feedback from police investigations"""
        feedback = {
            'alert_id': alert_id,
            'is_actual_fraud': is_actual_fraud,
            'confidence_score': confidence_score,
            'investigation_notes': investigation_notes,
            'officer_id': officer_id,
            'feedback_timestamp': datetime.now().isoformat(),
            'model_prediction': self.get_original_prediction(alert_id)
        }
        
        self.store_feedback(feedback)
        return feedback
    
    def get_original_prediction(self, alert_id):
        """Get the original model prediction for comparison"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT fraud_probability, risk_level 
            FROM alerts WHERE id = ?
        ''', (alert_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {'fraud_probability': result[0], 'risk_level': result[1]}
        return None
    
    def store_feedback(self, feedback):
        """Store feedback in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create feedback table if not exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER,
                is_actual_fraud INTEGER,
                confidence_score REAL,
                investigation_notes TEXT,
                officer_id TEXT,
                feedback_timestamp TEXT,
                model_prediction TEXT,
                processed INTEGER DEFAULT 0
            )
        ''')
        
        cursor.execute('''
            INSERT INTO investigation_feedback 
            (alert_id, is_actual_fraud, confidence_score, investigation_notes, 
             officer_id, feedback_timestamp, model_prediction)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            feedback['alert_id'], feedback['is_actual_fraud'],
            feedback['confidence_score'], feedback['investigation_notes'],
            feedback['officer_id'], feedback['feedback_timestamp'],
            json.dumps(feedback['model_prediction'])
        ))
        
        conn.commit()
        conn.close()
    
    def analyze_model_performance(self):
        """Analyze model performance based on police feedback"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT f.is_actual_fraud, f.model_prediction, f.confidence_score,
                   a.fraud_probability, a.risk_level
            FROM investigation_feedback f
            JOIN alerts a ON f.alert_id = a.id
            WHERE f.processed = 0
        '''
        
        feedback_df = pd.read_sql_query(query, conn)
        conn.close()
        
        if feedback_df.empty:
            return None
        
        # Parse model predictions
        feedback_df['predicted_fraud_prob'] = feedback_df['fraud_probability']
        feedback_df['predicted_binary'] = (feedback_df['predicted_fraud_prob'] > 0.7).astype(int)
        
        # Calculate performance metrics
        y_true = feedback_df['is_actual_fraud']
        y_pred = feedback_df['predicted_binary']
        
        performance = {
            'accuracy': (y_true == y_pred).mean(),
            'precision': ((y_pred == 1) & (y_true == 1)).sum() / (y_pred == 1).sum() if (y_pred == 1).sum() > 0 else 0,
            'recall': ((y_pred == 1) & (y_true == 1)).sum() / (y_true == 1).sum() if (y_true == 1).sum() > 0 else 0,
            'false_positive_rate': ((y_pred == 1) & (y_true == 0)).sum() / (y_true == 0).sum() if (y_true == 0).sum() > 0 else 0,
            'total_cases': len(feedback_df)
        }
        
        return performance, feedback_df
    
    def identify_model_weaknesses(self):
        """Identify patterns in model failures"""
        performance_data = self.analyze_model_performance()
        
        if not performance_data:
            return []
        
        performance, feedback_df = performance_data
        
        weaknesses = []
        
        # High false positive rate
        if performance['false_positive_rate'] > 0.3:
            weaknesses.append({
                'type': 'high_false_positives',
                'description': 'Model flagging too many legitimate transactions',
                'recommendation': 'Increase fraud probability threshold or retrain with more normal transaction data'
            })
        
        # Low recall (missing fraud)
        if performance['recall'] < 0.8:
            weaknesses.append({
                'type': 'low_recall',
                'description': 'Model missing actual fraud cases',
                'recommendation': 'Lower fraud probability threshold or add more fraud pattern features'
            })
        
        # Analyze specific failure patterns
        false_negatives = feedback_df[(feedback_df['is_actual_fraud'] == 1) & 
                                     (feedback_df['predicted_binary'] == 0)]
        
        if len(false_negatives) > 0:
            avg_missed_amount = false_negatives['fraud_probability'].mean()
            weaknesses.append({
                'type': 'missed_fraud_patterns',
                'description': f'Missing fraud cases with average probability {avg_missed_amount:.2f}',
                'recommendation': 'Analyze missed cases for new fraud patterns'
            })
        
        return weaknesses
    
    def generate_retraining_data(self):
        """Generate data for model retraining based on feedback"""
        conn = sqlite3.connect(self.db_path)
        
        # Get feedback data with transaction details
        query = '''
            SELECT f.is_actual_fraud, a.transaction_id, a.customer_id, a.amount,
                   t.merchant_category, t.location, t.payment_channel, t.device_id,
                   t.timestamp, f.confidence_score
            FROM investigation_feedback f
            JOIN alerts a ON f.alert_id = a.id
            JOIN transactions_log t ON a.transaction_id = t.transaction_id
            WHERE f.processed = 0
        '''
        
        retraining_df = pd.read_sql_query(query, conn)
        
        # Mark feedback as processed
        cursor = conn.cursor()
        cursor.execute('UPDATE investigation_feedback SET processed = 1 WHERE processed = 0')
        conn.commit()
        conn.close()
        
        return retraining_df
    
    def suggest_threshold_adjustments(self):
        """Suggest optimal threshold adjustments based on police feedback"""
        performance_data = self.analyze_model_performance()
        
        if not performance_data:
            return None
        
        performance, feedback_df = performance_data
        
        suggestions = {
            'current_performance': performance,
            'recommendations': []
        }
        
        # Threshold optimization
        if performance['false_positive_rate'] > 0.25:
            suggestions['recommendations'].append({
                'action': 'increase_threshold',
                'from': 0.7,
                'to': 0.8,
                'reason': 'Reduce false positives for police efficiency'
            })
        
        if performance['recall'] < 0.85:
            suggestions['recommendations'].append({
                'action': 'decrease_threshold',
                'from': 0.7,
                'to': 0.6,
                'reason': 'Catch more fraud cases (police priority)'
            })
        
        # Risk level adjustments
        high_risk_accuracy = feedback_df[feedback_df['risk_level'] == 'HIGH']['is_actual_fraud'].mean()
        if high_risk_accuracy < 0.8:
            suggestions['recommendations'].append({
                'action': 'adjust_high_risk_threshold',
                'from': 0.9,
                'to': 0.95,
                'reason': 'Improve HIGH risk alert accuracy'
            })
        
        return suggestions
    
    def create_police_feedback_report(self):
        """Create comprehensive feedback report for police management"""
        performance_data = self.analyze_model_performance()
        weaknesses = self.identify_model_weaknesses()
        suggestions = self.suggest_threshold_adjustments()
        
        report = f"""
=== POLICE FRAUD DETECTION SYSTEM - FEEDBACK ANALYSIS ===
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

INVESTIGATION FEEDBACK SUMMARY:
"""
        
        if performance_data:
            performance, feedback_df = performance_data
            
            report += f"""
Total Cases Reviewed: {performance['total_cases']}
Model Accuracy: {performance['accuracy']*100:.1f}%
Fraud Detection Rate: {performance['recall']*100:.1f}%
False Alert Rate: {performance['false_positive_rate']*100:.1f}%
Investigation Efficiency: {performance['precision']*100:.1f}%

OFFICER WORKLOAD IMPACT:
- Legitimate alerts requiring investigation: {performance['precision']*100:.0f}%
- Fraud cases successfully caught: {performance['recall']*100:.0f}%
- Time saved by accurate flagging: {(1-performance['false_positive_rate'])*100:.0f}%
"""
        
        if weaknesses:
            report += f"\nIDENTIFIED WEAKNESSES:\n"
            for i, weakness in enumerate(weaknesses, 1):
                report += f"{i}. {weakness['description']}\n"
                report += f"   Recommendation: {weakness['recommendation']}\n\n"
        
        if suggestions and suggestions['recommendations']:
            report += f"RECOMMENDED ADJUSTMENTS:\n"
            for i, rec in enumerate(suggestions['recommendations'], 1):
                report += f"{i}. {rec['action'].replace('_', ' ').title()}\n"
                report += f"   Reason: {rec['reason']}\n\n"
        
        report += f"""
CONTINUOUS IMPROVEMENT STATUS:
✅ Feedback collection system active
✅ Performance monitoring in place
✅ Automatic threshold optimization ready
✅ Retraining data preparation available

NEXT STEPS:
1. Review and approve recommended threshold adjustments
2. Schedule model retraining with new feedback data
3. Continue collecting investigation outcomes
4. Monitor improved performance metrics

=== END OF FEEDBACK REPORT ===
"""
        
        return report

def main():
    """Test feedback system"""
    print("🔄 Testing Police Feedback System")
    
    feedback_system = PoliceFeedbackSystem()
    
    # Simulate some feedback
    test_feedback = [
        (1, True, 0.9, "Confirmed money laundering case", "Officer_Smith"),
        (2, False, 0.7, "Legitimate large purchase", "Officer_Jones"),
        (3, True, 0.8, "Card fraud confirmed", "Officer_Brown")
    ]
    
    for alert_id, is_fraud, confidence, notes, officer in test_feedback:
        feedback_system.collect_investigation_feedback(
            alert_id, is_fraud, confidence, notes, officer
        )
    
    # Generate analysis
    performance = feedback_system.analyze_model_performance()
    if performance:
        print("Performance analysis completed")
    
    weaknesses = feedback_system.identify_model_weaknesses()
    print(f"Identified {len(weaknesses)} areas for improvement")
    
    # Generate report
    report = feedback_system.create_police_feedback_report()
    print("\nFeedback Report:")
    print(report)

if __name__ == "__main__":
    main()
