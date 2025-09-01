"""
Test Fraud Detection Model with SHAP Explanations
Tests the trained ML model on specific transaction IDs from the bank database
"""

import pandas as pd
import numpy as np
import joblib
import shap
import sqlite3
import requests
from train_fraud_detection_model import PoliceMLFraudDetector

class FraudModelTester:
    def __init__(self):
        self.detector = PoliceMLFraudDetector()
        self.bank_api_url = "http://localhost:8001"
        
    def load_trained_model(self):
        """Load the trained fraud detection model"""
        success = self.detector.load_models()
        if success:
            # Setup SHAP explainer
            print("Setting up SHAP explainer...")
            if self.detector.random_forest_model:
                self.detector.shap_explainer = shap.TreeExplainer(self.detector.random_forest_model)
                print("SHAP explainer ready!")
            return True
        return False
    
    def get_transaction_from_bank(self, transaction_id):
        """Fetch transaction data from bank API"""
        try:
            response = requests.get(
                f"{self.bank_api_url}/transaction/{transaction_id}",
                params={"police_badge_id": "TEST_OFFICER_001"}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Transaction {transaction_id} not found in bank records")
                return None
        except Exception as e:
            print(f"Error fetching transaction: {e}")
            return None
    
    def convert_bank_data_to_features(self, bank_data):
        """Convert bank transaction data to ML model features"""
        transaction = bank_data['transaction']
        
        # Extract features matching the model
        features = {
            'amount': float(transaction['amount']),
            'hour': pd.to_datetime(transaction['timestamp']).hour,
            'day_of_week': pd.to_datetime(transaction['timestamp']).weekday(),
            'location': transaction['location'].split(',')[0].strip(),  # City only
            'merchant_category': transaction.get('merchant_category', 'Unknown'),
            'payment_channel': transaction.get('card_type', 'Card'),
            'device_type': 'POS',  # Default for bank transactions
            'transaction_velocity': 1,  # Default
            'days_since_last_transaction': 1,  # Default
            'is_weekend': 1 if pd.to_datetime(transaction['timestamp']).weekday() >= 5 else 0,
            'is_night': 1 if pd.to_datetime(transaction['timestamp']).hour >= 22 or pd.to_datetime(transaction['timestamp']).hour <= 6 else 0,
            'high_amount': 1 if float(transaction['amount']) > 50000 else 0
        }
        
        return features
    
    def prepare_features_for_prediction(self, features_dict):
        """Prepare features in the correct format for model prediction"""
        # Create feature vector in correct order
        feature_order = ['amount', 'hour', 'day_of_week', 'transaction_velocity', 
                        'days_since_last_transaction', 'is_weekend', 'is_night', 'high_amount',
                        'location', 'merchant_category', 'payment_channel', 'device_type']
        
        feature_vector = []
        
        for feature_name in feature_order:
            if feature_name in ['location', 'merchant_category', 'payment_channel', 'device_type']:
                # Handle categorical features
                if feature_name in self.detector.label_encoders:
                    try:
                        encoded_value = self.detector.label_encoders[feature_name].transform([features_dict[feature_name]])[0]
                        feature_vector.append(encoded_value)
                    except ValueError:
                        # Handle unseen categories
                        feature_vector.append(0)  # Default to first category
                else:
                    feature_vector.append(0)
            elif feature_name in ['amount', 'transaction_velocity', 'days_since_last_transaction']:
                # Handle numerical features that need scaling
                feature_vector.append(features_dict[feature_name])
            else:
                # Handle other numerical features
                feature_vector.append(features_dict[feature_name])
        
        # Apply scaling to numerical features
        numerical_indices = [0, 3, 4]  # amount, transaction_velocity, days_since_last_transaction
        scaled_features = feature_vector.copy()
        
        numerical_values = [feature_vector[i] for i in numerical_indices]
        scaled_numerical = self.detector.scaler.transform([numerical_values])[0]
        
        for i, idx in enumerate(numerical_indices):
            scaled_features[idx] = scaled_numerical[i]
        
        return scaled_features
    
    def test_transaction(self, transaction_id):
        """Test fraud detection on a specific transaction ID"""
        print(f"\n{'='*60}")
        print(f"TESTING TRANSACTION: {transaction_id}")
        print(f"{'='*60}")
        
        # Get transaction data from bank
        bank_data = self.get_transaction_from_bank(transaction_id)
        if not bank_data:
            return None
        
        # Display transaction details
        transaction = bank_data['transaction']
        print(f"\nTRANSACTION DETAILS:")
        print(f"Customer ID: {transaction['customer_id']}")
        print(f"Amount: Rs.{float(transaction['amount']):,.2f}")
        print(f"Location: {transaction['location']}")
        print(f"Merchant: {transaction['merchant_name']}")
        print(f"Time: {transaction['timestamp']}")
        
        # Convert to model features
        features_dict = self.convert_bank_data_to_features(bank_data)
        feature_vector = self.prepare_features_for_prediction(features_dict)
        
        # Make prediction with SHAP explanations
        prediction_result = self.detector.predict_transaction(feature_vector)
        
        if prediction_result:
            print(f"\nFRAUD DETECTION RESULTS:")
            print(f"Fraud Probability: {prediction_result['fraud_probability']:.1f}%")
            print(f"Risk Level: {prediction_result['risk_level']}")
            print(f"Fraud Prediction: {'FRAUD DETECTED' if prediction_result['fraud_prediction'] else 'LEGITIMATE'}")
            
            print(f"\nSHAP FEATURE CONTRIBUTIONS:")
            print(f"(Positive values increase fraud probability, negative values decrease it)")
            print("-" * 50)
            
            # Sort contributions by absolute value
            contributions = prediction_result['feature_contributions']
            sorted_contributions = sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True)
            
            for feature, contribution in sorted_contributions:
                direction = "INCREASES" if contribution > 0 else "DECREASES"
                print(f"{feature:25} {contribution:+.4f} {direction} fraud risk")
            
            # Provide interpretation
            print(f"\nINTERPRETATION:")
            top_positive = [item for item in sorted_contributions if item[1] > 0][:3]
            top_negative = [item for item in sorted_contributions if item[1] < 0][:3]
            
            if top_positive:
                print(f"Top fraud indicators:")
                for feature, contrib in top_positive:
                    print(f"  • {feature}: +{contrib:.4f}")
            
            if top_negative:
                print(f"Top legitimacy indicators:")
                for feature, contrib in top_negative:
                    print(f"  • {feature}: {contrib:.4f}")
            
            return prediction_result
        
        return None
    
    def run_batch_test(self, transaction_ids):
        """Test multiple transaction IDs"""
        print(f"\nBATCH TESTING {len(transaction_ids)} TRANSACTIONS")
        print("=" * 60)
        
        results = []
        for txn_id in transaction_ids:
            result = self.test_transaction(txn_id)
            if result:
                results.append({
                    'transaction_id': txn_id,
                    'fraud_probability': result['fraud_probability'],
                    'risk_level': result['risk_level'],
                    'prediction': result['fraud_prediction']
                })
        
        # Summary
        if results:
            print(f"\n{'='*60}")
            print(f"BATCH TEST SUMMARY")
            print(f"{'='*60}")
            
            df_results = pd.DataFrame(results)
            print(f"\nRisk Level Distribution:")
            print(df_results['risk_level'].value_counts())
            
            print(f"\nTop 5 Highest Risk Transactions:")
            top_risk = df_results.nlargest(5, 'fraud_probability')
            for _, row in top_risk.iterrows():
                print(f"{row['transaction_id']}: {row['fraud_probability']:.1f}% ({row['risk_level']})")
        
        return results

def main():
    """Main testing function"""
    print("MP POLICE FRAUD DETECTION MODEL TESTING")
    print("=" * 50)
    
    # Initialize tester
    tester = FraudModelTester()
    
    # Load trained model
    if not tester.load_trained_model():
        print("Please run train_fraud_detection_model.py first to train the models!")
        return
    
    # Test specific transaction IDs
    test_transaction_ids = [
        'TXN_CUST_0001_000',  # High amount - Rs.41,414
        'TXN_CUST_0001_009',  # Very high amount - Rs.46,219
        'TXN_CUST_0001_011',  # Low amount - Rs.4,567
        'TXN_CUST_0001_018',  # Very low amount - Rs.707
        'TXN_CUST_0001_020',  # Very high amount - Rs.46,246
    ]
    
    print(f"\nTesting {len(test_transaction_ids)} transactions with SHAP explanations...")
    
    # Run batch test
    results = tester.run_batch_test(test_transaction_ids)
    
    print(f"\n{'='*60}")
    print("TESTING COMPLETED!")
    print("Each transaction shows detailed SHAP explanations")
    print("showing exactly how each feature contributed to the fraud prediction.")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
