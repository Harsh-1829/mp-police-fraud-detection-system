"""
Advanced Fraud Detection Model Training with Decision Trees and SHAP Explanations
Trains ML models specifically for MP Police fraud investigation system
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score
import shap
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import sqlite3
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class PoliceMLFraudDetector:
    def __init__(self):
        self.decision_tree_model = None
        self.random_forest_model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_names = []
        self.shap_explainer = None
        
    def generate_training_data(self, n_samples=5000):
        """Generate synthetic fraud detection training data"""
        print("Generating training data for fraud detection...")
        
        np.random.seed(42)
        
        # Generate customer IDs
        customer_ids = [f"CUST_{i:04d}" for i in range(1, 501)]
        
        data = []
        for i in range(n_samples):
            # Basic transaction features
            customer_id = np.random.choice(customer_ids)
            amount = np.random.lognormal(8, 1.5)  # Log-normal distribution for amounts
            
            # Location features
            locations = ['Delhi', 'Mumbai', 'Chennai', 'Kolkata', 'Bangalore', 'Hyderabad', 'Pune', 'Kanpur']
            location = np.random.choice(locations)
            
            # Time features
            hour = np.random.randint(0, 24)
            day_of_week = np.random.randint(0, 7)
            
            # Merchant features
            merchant_categories = ['Grocery', 'Gas Station', 'Restaurant', 'Online', 'ATM', 'Retail', 'Hotel', 'Medical']
            merchant_category = np.random.choice(merchant_categories)
            
            # Payment features
            payment_channels = ['Card', 'Online', 'Mobile', 'ATM']
            payment_channel = np.random.choice(payment_channels)
            
            # Device features
            device_types = ['Mobile', 'Desktop', 'ATM', 'POS']
            device_type = np.random.choice(device_types)
            
            # Behavioral features
            transaction_velocity = np.random.poisson(2)  # Transactions per hour
            days_since_last_transaction = np.random.exponential(2)
            
            # Risk indicators
            is_weekend = 1 if day_of_week >= 5 else 0
            is_night = 1 if hour >= 22 or hour <= 6 else 0
            high_amount = 1 if amount > 50000 else 0
            
            # Generate fraud label based on risk factors
            fraud_probability = 0.05  # Base fraud rate
            
            # Increase fraud probability based on risk factors
            if amount > 100000:
                fraud_probability += 0.3
            if is_night:
                fraud_probability += 0.15
            if transaction_velocity > 5:
                fraud_probability += 0.25
            if merchant_category in ['Online', 'ATM']:
                fraud_probability += 0.1
            if days_since_last_transaction > 30:
                fraud_probability += 0.2
                
            is_fraud = 1 if np.random.random() < fraud_probability else 0
            
            data.append({
                'transaction_id': f'TXN_{customer_id}_{i:03d}',
                'customer_id': customer_id,
                'amount': amount,
                'location': location,
                'hour': hour,
                'day_of_week': day_of_week,
                'merchant_category': merchant_category,
                'payment_channel': payment_channel,
                'device_type': device_type,
                'transaction_velocity': transaction_velocity,
                'days_since_last_transaction': days_since_last_transaction,
                'is_weekend': is_weekend,
                'is_night': is_night,
                'high_amount': high_amount,
                'is_fraud': is_fraud
            })
        
        df = pd.DataFrame(data)
        print(f"Generated {len(df)} training samples")
        print(f"Fraud rate: {df['is_fraud'].mean()*100:.1f}%")
        
        return df
    
    def prepare_features(self, df):
        """Prepare features for ML training"""
        print("Preparing features for training...")
        
        # Separate features and target
        feature_columns = ['amount', 'hour', 'day_of_week', 'transaction_velocity', 
                          'days_since_last_transaction', 'is_weekend', 'is_night', 'high_amount',
                          'location', 'merchant_category', 'payment_channel', 'device_type']
        
        X = df[feature_columns].copy()
        y = df['is_fraud']
        
        # Encode categorical variables
        categorical_columns = ['location', 'merchant_category', 'payment_channel', 'device_type']
        
        for col in categorical_columns:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                X[col] = self.label_encoders[col].fit_transform(X[col])
            else:
                X[col] = self.label_encoders[col].transform(X[col])
        
        # Scale numerical features
        numerical_columns = ['amount', 'transaction_velocity', 'days_since_last_transaction']
        X[numerical_columns] = self.scaler.fit_transform(X[numerical_columns])
        
        self.feature_names = feature_columns
        
        return X, y
    
    def train_decision_tree(self, X, y):
        """Train Decision Tree model"""
        print("\nTraining Decision Tree model...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        
        # Train Decision Tree
        self.decision_tree_model = DecisionTreeClassifier(
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            random_state=42,
            class_weight='balanced'
        )
        
        self.decision_tree_model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.decision_tree_model.predict(X_test)
        y_pred_proba = self.decision_tree_model.predict_proba(X_test)[:, 1]
        
        accuracy = accuracy_score(y_test, y_pred)
        auc_score = roc_auc_score(y_test, y_pred_proba)
        
        print(f"Decision Tree Results:")
        print(f"Accuracy: {accuracy*100:.1f}%")
        print(f"AUC Score: {auc_score*100:.1f}%")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred))
        
        return X_test, y_test
    
    def train_random_forest(self, X, y):
        """Train Random Forest model"""
        print("\nTraining Random Forest model...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        
        # Train Random Forest
        self.random_forest_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            random_state=42,
            class_weight='balanced'
        )
        
        self.random_forest_model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.random_forest_model.predict(X_test)
        y_pred_proba = self.random_forest_model.predict_proba(X_test)[:, 1]
        
        accuracy = accuracy_score(y_test, y_pred)
        auc_score = roc_auc_score(y_test, y_pred_proba)
        
        print(f"Random Forest Results:")
        print(f"Accuracy: {accuracy*100:.1f}%")
        print(f"AUC Score: {auc_score*100:.1f}%")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred))
        
        return X_test, y_test
    
    def setup_shap_explainer(self, X_sample):
        """Setup SHAP explainer for model interpretability"""
        print("\nSetting up SHAP explainer...")
        
        # Use Random Forest model for SHAP (better for explanations)
        if self.random_forest_model is not None:
            self.shap_explainer = shap.TreeExplainer(self.random_forest_model)
            print("SHAP explainer ready for Random Forest model")
        else:
            print("Warning: No Random Forest model found for SHAP")
    
    def explain_prediction(self, transaction_data):
        """Explain a single transaction prediction using SHAP"""
        if self.shap_explainer is None:
            print("SHAP explainer not initialized")
            return None
        
        # Convert to numpy array if it's a list
        import numpy as np
        if isinstance(transaction_data, list):
            transaction_data = np.array(transaction_data)
        
        # Ensure it's 2D array
        if len(transaction_data.shape) == 1:
            transaction_data = transaction_data.reshape(1, -1)
        
        # Get SHAP values
        shap_values = self.shap_explainer.shap_values(transaction_data)
        
        # If binary classification, take positive class
        if isinstance(shap_values, list) and len(shap_values) == 2:
            shap_values = shap_values[1]
        
        return shap_values
    
    def predict_transaction(self, transaction_features):
        """Predict fraud for a single transaction with explanations"""
        if self.random_forest_model is None:
            print("Model not trained yet!")
            return None
        
        # Convert to numpy array
        import numpy as np
        if isinstance(transaction_features, list):
            transaction_features = np.array(transaction_features).reshape(1, -1)
        
        # Make prediction
        fraud_probability = self.random_forest_model.predict_proba(transaction_features)[0][1]
        fraud_prediction = self.random_forest_model.predict(transaction_features)[0]
        
        # Get SHAP explanation
        shap_values = self.explain_prediction(transaction_features)
        
        # Create explanation
        explanation = {
            'fraud_probability': fraud_probability * 100,
            'fraud_prediction': bool(fraud_prediction),
            'risk_level': self.get_risk_level(fraud_probability),
            'feature_contributions': {}
        }
        
        if shap_values is not None:
            # Handle different SHAP output formats
            try:
                if isinstance(shap_values, np.ndarray):
                    if len(shap_values.shape) == 2:
                        shap_vals = shap_values[0]  # Take first row
                    else:
                        shap_vals = shap_values
                    
                    for i, feature_name in enumerate(self.feature_names):
                        if i < len(shap_vals):
                            # Convert numpy scalar to Python float
                            val = shap_vals[i]
                            if hasattr(val, 'item'):
                                val = val.item()
                            explanation['feature_contributions'][feature_name] = float(val)
            except Exception as e:
                print(f"Warning: Could not extract SHAP values: {e}")
                # Provide dummy explanations
                for feature_name in self.feature_names:
                    explanation['feature_contributions'][feature_name] = 0.0
        
        return explanation
    
    def get_risk_level(self, probability):
        """Convert probability to risk level"""
        if probability >= 0.8:
            return "CRITICAL"
        elif probability >= 0.6:
            return "HIGH"
        elif probability >= 0.4:
            return "MEDIUM"
        else:
            return "LOW"
    
    def save_models(self):
        """Save trained models"""
        print("\nSaving trained models...")
        
        # Save models
        if self.decision_tree_model:
            joblib.dump(self.decision_tree_model, 'decision_tree_fraud_model.pkl')
            print("Decision Tree model saved")
        
        if self.random_forest_model:
            joblib.dump(self.random_forest_model, 'random_forest_fraud_model.pkl')
            print("Random Forest model saved")
        
        # Save preprocessing components
        joblib.dump(self.scaler, 'fraud_scaler.pkl')
        joblib.dump(self.label_encoders, 'fraud_label_encoders.pkl')
        joblib.dump(self.feature_names, 'fraud_feature_names.pkl')
        
        print("All models and preprocessing components saved!")
    
    def load_models(self):
        """Load trained models"""
        try:
            self.decision_tree_model = joblib.load('decision_tree_fraud_model.pkl')
            self.random_forest_model = joblib.load('random_forest_fraud_model.pkl')
            self.scaler = joblib.load('fraud_scaler.pkl')
            self.label_encoders = joblib.load('fraud_label_encoders.pkl')
            self.feature_names = joblib.load('fraud_feature_names.pkl')
            
            print("Models loaded successfully!")
            return True
        except FileNotFoundError:
            print("Model files not found. Please train models first.")
            return False

def main():
    """Main training function"""
    print("MP POLICE FRAUD DETECTION MODEL TRAINING")
    print("=" * 50)
    
    # Initialize detector
    detector = PoliceMLFraudDetector()
    
    # Generate training data
    df = detector.generate_training_data(n_samples=10000)
    
    # Prepare features
    X, y = detector.prepare_features(df)
    
    # Train models
    X_test_dt, y_test_dt = detector.train_decision_tree(X, y)
    X_test_rf, y_test_rf = detector.train_random_forest(X, y)
    
    # Setup SHAP explainer
    detector.setup_shap_explainer(X_test_rf[:100])  # Use sample for SHAP
    
    # Save models
    detector.save_models()
    
    print("\n" + "=" * 50)
    print("TRAINING COMPLETED SUCCESSFULLY!")
    print("Models saved and ready for fraud detection")
    print("=" * 50)
    
    return detector

if __name__ == "__main__":
    main()
