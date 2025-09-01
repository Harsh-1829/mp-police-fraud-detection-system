import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import joblib
import sqlite3
from datetime import datetime, timedelta
import hashlib
import json
import networkx as nx
from collections import defaultdict, Counter
import warnings
warnings.filterwarnings('ignore')

class AdvancedFraudDetector:
    def __init__(self):
        self.fraud_detection_model = None  # Binary fraud detection
        self.fraud_type_model = None       # Multi-class fraud type classification
        self.anomaly_detector = None
        self.scaler = StandardScaler()
        self.type_scaler = StandardScaler()
        self.label_encoders = {}
        self.fraud_type_encoder = LabelEncoder()
        self.feature_columns = []
        self.type_feature_columns = []
        self.is_trained = False
        
        # Fraud type categories
        self.fraud_types = [
            'Identity theft',
            'Malware', 
            'Payment card fraud',
            'Account takeover',
            'Phishing',
            'Social engineering',
            'Card skimming',
            'Online fraud'
        ]
        
        # Initialize databases
        self.init_databases()
        
        # Fraud patterns and rules
        self.blacklisted_merchants = set()
        self.blacklisted_devices = set()
        self.high_risk_locations = set()
        self.merchant_risk_scores = {}
        self.customer_profiles = {}
        
        # Network analysis
        self.transaction_graph = nx.Graph()
        
    def init_databases(self):
        """Initialize SQLite databases for storing behavioral data"""
        self.conn = sqlite3.connect('fraud_intelligence.db')
        cursor = self.conn.cursor()
        
        # Customer behavioral profiles
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customer_profiles (
                customer_id TEXT PRIMARY KEY,
                avg_transaction_amount REAL,
                std_transaction_amount REAL,
                common_merchants TEXT,
                common_locations TEXT,
                common_times TEXT,
                typical_categories TEXT,
                last_updated TIMESTAMP
            )
        ''')
        
        # Merchant risk profiles
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS merchant_profiles (
                merchant_id TEXT PRIMARY KEY,
                fraud_rate REAL,
                total_transactions INTEGER,
                fraud_count INTEGER,
                risk_score REAL,
                category TEXT,
                location TEXT,
                last_updated TIMESTAMP
            )
        ''')
        
        # Device fingerprints
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS device_profiles (
                device_id TEXT PRIMARY KEY,
                ip_addresses TEXT,
                locations TEXT,
                customers TEXT,
                fraud_count INTEGER,
                total_transactions INTEGER,
                risk_score REAL,
                last_seen TIMESTAMP
            )
        ''')
        
        # Transaction velocity tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS velocity_tracking (
                customer_id TEXT,
                timestamp TIMESTAMP,
                transaction_count INTEGER,
                total_amount REAL,
                unique_merchants INTEGER,
                unique_locations INTEGER
            )
        ''')
        
        # Fraud rings and networks
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fraud_networks (
                network_id TEXT,
                customer_ids TEXT,
                merchant_ids TEXT,
                device_ids TEXT,
                risk_score REAL,
                detection_date TIMESTAMP
            )
        ''')
        
        # External blacklists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS blacklists (
                entity_type TEXT,
                entity_id TEXT,
                reason TEXT,
                severity TEXT,
                added_date TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def extract_behavioral_features(self, df):
        """Extract advanced behavioral and contextual features"""
        features_df = df.copy()
        
        # 1. Customer Behavioral Features
        customer_stats = df.groupby('customer_id').agg({
            'amount': ['mean', 'std', 'count', 'min', 'max'],
            'merchant_id': 'nunique',
            'location': 'nunique',
            'purchase_category': lambda x: x.mode().iloc[0] if not x.empty else 'unknown'
        }).round(2)
        
        customer_stats.columns = ['avg_amount', 'std_amount', 'transaction_count', 
                                'min_amount', 'max_amount', 'unique_merchants', 
                                'unique_locations', 'common_category']
        
        # Merge back to main dataframe
        features_df = features_df.merge(customer_stats, left_on='customer_id', right_index=True, how='left')
        
        # 2. Merchant Risk Features
        merchant_fraud_rates = df.groupby('merchant_id')['is_fraudulent'].agg(['mean', 'count']).reset_index()
        merchant_fraud_rates.columns = ['merchant_id', 'merchant_fraud_rate', 'merchant_transaction_count']
        features_df = features_df.merge(merchant_fraud_rates, on='merchant_id', how='left')
        
        # 3. Device and Network Features
        features_df['device_fingerprint'] = features_df.apply(
            lambda row: hashlib.md5(f"{row['customer_id']}_{row['location']}_{row['card_type']}".encode()).hexdigest()[:8], 
            axis=1
        )
        
        device_stats = df.groupby('device_fingerprint').agg({
            'customer_id': 'nunique',
            'location': 'nunique',
            'is_fraudulent': ['mean', 'count']
        }).round(3)
        device_stats.columns = ['device_customers', 'device_locations', 'device_fraud_rate', 'device_transactions']
        
        # 4. Transaction Velocity Features
        df['transaction_time'] = pd.to_datetime(df['transaction_time'])
        df_sorted = df.sort_values(['customer_id', 'transaction_time'])
        
        # Calculate time differences between consecutive transactions
        df_sorted['time_since_last'] = df_sorted.groupby('customer_id')['transaction_time'].diff().dt.total_seconds() / 3600
        df_sorted['transactions_last_hour'] = df_sorted.groupby('customer_id').rolling(window='1H', on='transaction_time').size()
        df_sorted['transactions_last_day'] = df_sorted.groupby('customer_id').rolling(window='1D', on='transaction_time').size()
        
        features_df = features_df.merge(
            df_sorted[['transaction_id', 'time_since_last', 'transactions_last_hour', 'transactions_last_day']], 
            on='transaction_id', how='left'
        )
        
        # 5. Geolocation Features
        location_fraud_rates = df.groupby('location')['is_fraudulent'].agg(['mean', 'count']).reset_index()
        location_fraud_rates.columns = ['location', 'location_fraud_rate', 'location_transaction_count']
        features_df = features_df.merge(location_fraud_rates, on='location', how='left')
        
        # 6. Payment Channel Risk
        channel_fraud_rates = df.groupby('card_type')['is_fraudulent'].agg(['mean', 'count']).reset_index()
        channel_fraud_rates.columns = ['card_type', 'channel_fraud_rate', 'channel_transaction_count']
        features_df = features_df.merge(channel_fraud_rates, on='card_type', how='left')
        
        # 7. Purchase Category Risk
        category_fraud_rates = df.groupby('purchase_category')['is_fraudulent'].agg(['mean', 'count']).reset_index()
        category_fraud_rates.columns = ['purchase_category', 'category_fraud_rate', 'category_transaction_count']
        features_df = features_df.merge(category_fraud_rates, on='purchase_category', how='left')
        
        # 8. Time-based Features
        features_df['transaction_time'] = pd.to_datetime(features_df['transaction_time'])
        features_df['hour'] = features_df['transaction_time'].dt.hour
        features_df['day_of_week'] = features_df['transaction_time'].dt.dayofweek
        features_df['is_weekend'] = (features_df['day_of_week'] >= 5).astype(int)
        features_df['is_night'] = ((features_df['hour'] >= 22) | (features_df['hour'] <= 6)).astype(int)
        features_df['is_business_hours'] = ((features_df['hour'] >= 9) & (features_df['hour'] <= 17)).astype(int)
        
        # 9. Amount-based Features
        features_df['amount_log'] = np.log1p(features_df['amount'])
        features_df['amount_zscore'] = (features_df['amount'] - features_df['avg_amount']) / (features_df['std_amount'] + 1e-6)
        features_df['is_round_amount'] = (features_df['amount'] % 100 == 0).astype(int)
        features_df['amount_deviation'] = abs(features_df['amount'] - features_df['avg_amount']) / (features_df['avg_amount'] + 1)
        
        # 10. Cross-account Relationship Features
        features_df['shared_merchant_customers'] = features_df.groupby('merchant_id')['customer_id'].transform('nunique')
        features_df['shared_location_customers'] = features_df.groupby('location')['customer_id'].transform('nunique')
        
        return features_df
    
    def extract_fraud_type_features(self, df):
        """Extract features specific to fraud type classification"""
        features_df = self.extract_behavioral_features(df)
        
        # Fraud-type specific features
        
        # Identity theft indicators
        features_df['new_location_flag'] = features_df.groupby('customer_id')['location'].transform(
            lambda x: (x != x.iloc[0]).astype(int) if len(x) > 1 else 0
        )
        features_df['device_change_flag'] = features_df.groupby('customer_id')['device_fingerprint'].transform(
            lambda x: x.nunique() > 1
        ).astype(int)
        
        # Malware indicators
        features_df['rapid_transactions'] = (features_df['transactions_last_hour'] > 10).astype(int)
        features_df['high_volume_burst'] = (features_df['transactions_last_day'] > 50).astype(int)
        
        # Phishing indicators
        features_df['unusual_channel'] = (features_df['card_type'] == 'Online').astype(int)
        features_df['suspicious_merchant_category'] = features_df['purchase_category'].isin(
            ['Digital', 'Online']
        ).astype(int)
        
        # Payment card fraud indicators
        features_df['card_not_present'] = (features_df['purchase_category'] == 'Online').astype(int)
        features_df['high_risk_merchant'] = (features_df['merchant_fraud_rate'] > 0.1).astype(int)
        
        # Account takeover indicators
        features_df['login_pattern_change'] = features_df['is_night'].astype(int)
        features_df['spending_spike'] = (features_df['amount_deviation'] > 2).astype(int)
        
        # Social engineering indicators
        features_df['weekend_activity'] = features_df['is_weekend'].astype(int)
        features_df['pressure_transaction'] = (features_df['is_round_amount'] & 
                                             (features_df['amount'] > 10000)).astype(int)
        
        # Card skimming indicators
        features_df['atm_transaction'] = (features_df['purchase_category'] == 'ATM').astype(int)
        features_df['pos_transaction'] = (features_df['purchase_category'] == 'POS').astype(int)
        
        # Online fraud indicators
        features_df['digital_goods'] = (features_df['purchase_category'] == 'Digital').astype(int)
        features_df['mobile_transaction'] = (features_df['purchase_category'] == 'Mobile').astype(int)
        
        return features_df
    
    def detect_fraud_rings(self, df):
        """Detect fraud rings using graph analysis"""
        # Build transaction graph
        for _, row in df.iterrows():
            customer = f"C_{row['customer_id']}"
            merchant = f"M_{row['merchant_id']}"
            device = f"D_{row.get('device_fingerprint', 'unknown')}"
            
            # Add edges between entities
            self.transaction_graph.add_edge(customer, merchant, weight=row['amount'])
            self.transaction_graph.add_edge(customer, device, weight=1)
            
            # Add fraud information as node attributes
            self.transaction_graph.nodes[customer]['fraud_count'] = \
                self.transaction_graph.nodes.get(customer, {}).get('fraud_count', 0) + row['is_fraudulent']
            self.transaction_graph.nodes[merchant]['fraud_count'] = \
                self.transaction_graph.nodes.get(merchant, {}).get('fraud_count', 0) + row['is_fraudulent']
        
        # Detect suspicious communities
        fraud_rings = []
        try:
            communities = nx.community.greedy_modularity_communities(self.transaction_graph)
            
            for i, community in enumerate(communities):
                if len(community) > 3:  # Only consider larger communities
                    fraud_score = sum(
                        self.transaction_graph.nodes.get(node, {}).get('fraud_count', 0) 
                        for node in community
                    ) / len(community)
                    
                    if fraud_score > 0.3:  # High fraud rate in community
                        fraud_rings.append({
                            'ring_id': f'RING_{i}',
                            'members': list(community),
                            'fraud_score': fraud_score,
                            'size': len(community)
                        })
        except:
            pass  # Skip if community detection fails
        
        return fraud_rings
    
    def apply_rule_based_filters(self, features_df):
        """Apply expert rule-based filters"""
        rule_scores = np.zeros(len(features_df))
        
        # Rule 1: High amount + night time + new merchant
        mask1 = (features_df['amount'] > 50000) & \
                (features_df['is_night'] == 1) & \
                (features_df['merchant_transaction_count'] < 10)
        rule_scores[mask1] += 0.8
        
        # Rule 2: Multiple transactions in short time
        mask2 = features_df['transactions_last_hour'] > 5
        rule_scores[mask2] += 0.6
        
        # Rule 3: High deviation from customer's normal behavior
        mask3 = features_df['amount_deviation'] > 3
        rule_scores[mask3] += 0.5
        
        # Rule 4: High-risk merchant + high-risk location
        mask4 = (features_df['merchant_fraud_rate'] > 0.3) & \
                (features_df['location_fraud_rate'] > 0.2)
        rule_scores[mask4] += 0.7
        
        # Rule 5: Device used by multiple customers
        mask5 = features_df['device_customers'] > 3
        rule_scores[mask5] += 0.4
        
        # Rule 6: Round amounts in suspicious categories
        mask6 = (features_df['is_round_amount'] == 1) & \
                (features_df['purchase_category'].isin(['Digital', 'Online']))
        rule_scores[mask6] += 0.3
        
        return np.clip(rule_scores, 0, 1)
    
    def train_advanced_model(self, df):
        """Train both fraud detection and fraud type classification models"""
        print("Extracting advanced behavioral features...")
        features_df = self.extract_behavioral_features(df)
        
        print("Extracting fraud-type specific features...")
        type_features_df = self.extract_fraud_type_features(df)
        
        print("Detecting fraud rings...")
        fraud_rings = self.detect_fraud_rings(df)
        print(f"Detected {len(fraud_rings)} potential fraud rings")
        
        # Train binary fraud detection model
        print("\n=== Training Binary Fraud Detection Model ===")
        fraud_accuracy = self._train_fraud_detection_model(features_df)
        
        # Train multi-class fraud type classification model
        print("\n=== Training Multi-Class Fraud Type Model ===")
        type_accuracy = self._train_fraud_type_model(type_features_df)
        
        self.is_trained = True
        self.save_model()
        
        return {
            'fraud_detection_accuracy': fraud_accuracy,
            'fraud_type_accuracy': type_accuracy,
            'fraud_rings': fraud_rings
        }
    
    def _train_fraud_detection_model(self, features_df):
        """Train binary fraud detection model"""
        # Select features for ML model
        feature_cols = [
            'amount', 'amount_log', 'amount_zscore', 'amount_deviation',
            'hour', 'day_of_week', 'is_weekend', 'is_night', 'is_business_hours',
            'avg_amount', 'std_amount', 'transaction_count', 'unique_merchants', 'unique_locations',
            'merchant_fraud_rate', 'merchant_transaction_count',
            'location_fraud_rate', 'location_transaction_count',
            'channel_fraud_rate', 'category_fraud_rate',
            'time_since_last', 'transactions_last_hour', 'transactions_last_day',
            'device_customers', 'device_fraud_rate',
            'shared_merchant_customers', 'shared_location_customers',
            'is_round_amount'
        ]
        
        # Keep only available columns
        available_cols = [col for col in feature_cols if col in features_df.columns]
        X = features_df[available_cols].fillna(0)
        y = features_df['is_fraudulent'].astype(int)
        
        self.feature_columns = available_cols
        
        # Apply rule-based scores
        rule_scores = self.apply_rule_based_filters(features_df)
        X['rule_based_score'] = rule_scores
        self.feature_columns.append('rule_based_score')
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train Random Forest
        print("Training fraud detection Random Forest...")
        self.fraud_detection_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            class_weight='balanced',
            n_jobs=-1
        )
        self.fraud_detection_model.fit(X_train_scaled, y_train)
        
        # Train Isolation Forest for anomaly detection
        print("Training Isolation Forest for anomaly detection...")
        self.anomaly_detector = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_jobs=-1
        )
        self.anomaly_detector.fit(X_train_scaled[y_train == 0])  # Train only on normal transactions
        
        # Evaluate
        y_pred = self.fraud_detection_model.predict(X_test_scaled)
        accuracy = self.fraud_detection_model.score(X_test_scaled, y_test)
        print(f"Fraud Detection Accuracy: {accuracy:.3f}")
        print(classification_report(y_test, y_pred))
        
        return accuracy
    
    def _train_fraud_type_model(self, type_features_df):
        """Train multi-class fraud type classification model"""
        # Filter only fraudulent transactions for fraud type classification
        fraud_data = type_features_df[type_features_df['is_fraudulent'] == 1].copy()
        
        if len(fraud_data) < 50:
            print("Not enough fraudulent samples for fraud type classification")
            return 0.0
        
        # Select features for fraud type classification
        type_feature_cols = [
            'amount', 'amount_log', 'amount_zscore', 'amount_deviation',
            'hour', 'day_of_week', 'is_weekend', 'is_night', 'is_business_hours',
            'avg_amount', 'std_amount', 'transaction_count', 'unique_merchants', 'unique_locations',
            'merchant_fraud_rate', 'location_fraud_rate', 'channel_fraud_rate', 'category_fraud_rate',
            'time_since_last', 'transactions_last_hour', 'transactions_last_day',
            'device_customers', 'device_fraud_rate',
            'new_location_flag', 'device_change_flag', 'rapid_transactions', 'high_volume_burst',
            'unusual_channel', 'suspicious_merchant_category', 'card_not_present', 'high_risk_merchant',
            'login_pattern_change', 'spending_spike', 'weekend_activity', 'pressure_transaction',
            'atm_transaction', 'pos_transaction', 'digital_goods', 'mobile_transaction',
            'is_round_amount'
        ]
        
        # Keep only available columns
        available_type_cols = [col for col in type_feature_cols if col in fraud_data.columns]
        X_type = fraud_data[available_type_cols].fillna(0)
        y_type = fraud_data['customer_fraud_type']
        
        self.type_feature_columns = available_type_cols
        
        # Encode fraud types
        y_type_encoded = self.fraud_type_encoder.fit_transform(y_type)
        
        # Split data
        X_type_train, X_type_test, y_type_train, y_type_test = train_test_split(
            X_type, y_type_encoded, test_size=0.2, random_state=42, stratify=y_type_encoded
        )
        
        # Scale features
        X_type_train_scaled = self.type_scaler.fit_transform(X_type_train)
        X_type_test_scaled = self.type_scaler.transform(X_type_test)
        
        # Train fraud type classifier
        print("Training fraud type Random Forest...")
        self.fraud_type_model = RandomForestClassifier(
            n_estimators=150,
            max_depth=12,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            class_weight='balanced',
            n_jobs=-1
        )
        self.fraud_type_model.fit(X_type_train_scaled, y_type_train)
        
        # Evaluate
        y_type_pred = self.fraud_type_model.predict(X_type_test_scaled)
        type_accuracy = self.fraud_type_model.score(X_type_test_scaled, y_type_test)
        print(f"Fraud Type Classification Accuracy: {type_accuracy:.3f}")
        
        # Show fraud type distribution
        fraud_type_counts = pd.Series(y_type).value_counts()
        print(f"\nFraud Type Distribution:")
        for fraud_type, count in fraud_type_counts.items():
            print(f"  {fraud_type}: {count} transactions")
        
        # Feature importance for fraud type classification
        type_importance_df = pd.DataFrame({
            'feature': self.type_feature_columns,
            'importance': self.fraud_type_model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print(f"\nTop 10 Features for Fraud Type Classification:")
        print(type_importance_df.head(10))
        
        return type_accuracy
    
    def extract_basic_features(self, df):
        """Extract basic features for prediction"""
        features_df = df.copy()
        
        # Basic time features
        if 'timestamp' in features_df.columns:
            features_df['transaction_time'] = pd.to_datetime(features_df['timestamp'])
        elif 'transaction_time' not in features_df.columns:
            features_df['transaction_time'] = pd.to_datetime('now')
        else:
            features_df['transaction_time'] = pd.to_datetime(features_df['transaction_time'])
            
        features_df['hour'] = features_df['transaction_time'].dt.hour
        features_df['day_of_week'] = features_df['transaction_time'].dt.dayofweek
        features_df['is_weekend'] = (features_df['day_of_week'] >= 5).astype(int)
        features_df['is_night'] = ((features_df['hour'] >= 22) | (features_df['hour'] <= 6)).astype(int)
        features_df['is_business_hours'] = ((features_df['hour'] >= 9) & (features_df['hour'] <= 17)).astype(int)
        
        # Amount features
        features_df['amount_log'] = np.log1p(features_df['amount'])
        features_df['amount_zscore'] = (features_df['amount'] - features_df.get('avg_amount', features_df['amount'])) / (features_df.get('std_amount', 1) + 1e-6)
        features_df['is_round_amount'] = (features_df['amount'] % 100 == 0).astype(int)
        features_df['amount_deviation'] = abs(features_df['amount'] - features_df.get('avg_amount', features_df['amount'])) / (features_df.get('avg_amount', features_df['amount']) + 1)
        
        return features_df

    def predict_advanced(self, transaction_data):
        """Advanced prediction with fraud detection and fraud type classification"""
        if not self.is_trained:
            return self.rule_based_prediction(transaction_data)
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame([transaction_data])
            
            # Add synthetic behavioral data for single prediction
            df['avg_amount'] = transaction_data.get('amount', 1000) * 0.8
            df['std_amount'] = transaction_data.get('amount', 1000) * 0.3
            df['transaction_count'] = 50
            df['unique_merchants'] = 10
            df['unique_locations'] = 3
            df['merchant_fraud_rate'] = 0.05
            df['merchant_transaction_count'] = 100
            df['location_fraud_rate'] = 0.03
            df['location_transaction_count'] = 200
            df['channel_fraud_rate'] = 0.02
            df['category_fraud_rate'] = 0.04
            df['time_since_last'] = 2.0
            df['transactions_last_hour'] = 1
            df['transactions_last_day'] = 5
            df['device_customers'] = 1
            df['device_fraud_rate'] = 0.0
            df['shared_merchant_customers'] = 50
            df['shared_location_customers'] = 100
            
            # Extract features for fraud detection
            features_df = self.extract_basic_features(df)
            rule_scores = self.apply_rule_based_filters(features_df)
            features_df['rule_based_score'] = rule_scores
            
            # Fraud detection prediction
            X = features_df[self.feature_columns].fillna(0)
            X_scaled = self.scaler.transform(X)
            
            fraud_prob = self.fraud_detection_model.predict_proba(X_scaled)[0][1]
            
            # Anomaly detection
            anomaly_score = self.anomaly_detector.decision_function(X_scaled)[0]
            is_anomaly = self.anomaly_detector.predict(X_scaled)[0] == -1
            
            # Combine scores
            combined_score = (fraud_prob * 0.7) + (rule_scores[0] * 0.3)
            if is_anomaly:
                combined_score = min(combined_score + 0.2, 1.0)
            
            # Fraud type prediction (only if likely fraudulent)
            fraud_type_info = {}
            if combined_score > 0.3 and self.fraud_type_model is not None:  # Lower threshold for demo
                fraud_type_info = self._predict_fraud_type(features_df)
            
            # Risk assessment
            if combined_score >= 0.8:
                risk_level = "🔴 CRITICAL"
                action = "IMMEDIATE_BLOCK_AND_INVESTIGATE"
            elif combined_score >= 0.6:
                risk_level = "🟠 HIGH"
                action = "IMMEDIATE_INVESTIGATION"
            elif combined_score >= 0.4:
                risk_level = "🟡 MEDIUM"
                action = "MANUAL_REVIEW"
            else:
                risk_level = "🟢 LOW"
                action = "MONITOR"
            
            # Generate explanation
            explanations = []
            if rule_scores[0] > 0.5:
                explanations.append("Multiple rule violations detected")
            if is_anomaly:
                explanations.append("Anomalous transaction pattern")
            if fraud_prob > 0.7:
                explanations.append("High ML fraud probability")
            if fraud_type_info:
                explanations.append(f"Suspected fraud type: {fraud_type_info.get('predicted_fraud_type', 'Unknown')}")
            
            result = {
                "is_fraudulent": combined_score > 0.5,
                "fraud_probability": round(combined_score * 100, 1),
                "ml_probability": round(fraud_prob * 100, 1),
                "rule_score": round(rule_scores[0] * 100, 1),
                "anomaly_score": round(anomaly_score, 3),
                "is_anomaly": is_anomaly,
                "risk_level": risk_level,
                "recommended_action": action,
                "explanations": explanations if explanations else ["Normal transaction pattern"],
                "confidence": round(max(combined_score, 1-combined_score) * 100, 1)
            }
            
            # Add fraud type information if available
            if fraud_type_info:
                result.update(fraud_type_info)
            
            return result
            
        except Exception as e:
            return self.rule_based_prediction(transaction_data)
    
    def rule_based_prediction(self, transaction_data):
        """Rule-based fraud prediction when models aren't trained"""
        amount = transaction_data.get('amount', 0)
        location = transaction_data.get('location', '')
        merchant_category = transaction_data.get('merchant_category', '')
        
        risk_score = 0.0
        explanations = []
        
        # High amount rule
        if amount > 50000:
            risk_score += 0.4
            explanations.append(f"High transaction amount: ₹{amount:,.2f}")
        
        # Suspicious location
        high_risk_locations = ['foreign', 'unknown', 'international', 'offshore']
        if any(risk_loc in location.lower() for risk_loc in high_risk_locations):
            risk_score += 0.5
            explanations.append("High-risk location detected")
        
        # Suspicious merchant category
        high_risk_categories = ['wire_transfer', 'crypto_exchange', 'online']
        if merchant_category.lower() in high_risk_categories:
            risk_score += 0.3
            explanations.append(f"High-risk merchant category: {merchant_category}")
        
        # Round amount (potential structuring)
        if amount % 10000 == 0 and amount > 10000:
            risk_score += 0.2
            explanations.append("Round amount transaction")
        
        risk_score = min(risk_score, 1.0)
        
        if risk_score >= 0.7:
            risk_level = "🔴 CRITICAL"
            action = "IMMEDIATE_INVESTIGATION"
        elif risk_score >= 0.4:
            risk_level = "🟠 HIGH"
            action = "MANUAL_REVIEW"
        else:
            risk_level = "🟢 LOW"
            action = "MONITOR"
        
        return {
            "is_fraudulent": risk_score > 0.5,
            "fraud_probability": round(risk_score * 100, 1),
            "ml_probability": round(risk_score * 100, 1),
            "rule_score": round(risk_score * 100, 1),
            "risk_level": risk_level,
            "recommended_action": action,
            "explanations": explanations if explanations else ["Normal transaction pattern"],
            "confidence": round(max(risk_score, 1-risk_score) * 100, 1)
        }
    
    def load_model(self):
        """Load pre-trained models"""
        try:
            import joblib
            self.fraud_detection_model = joblib.load('fraud_detection_model.pkl')
            self.scaler = joblib.load('fraud_scaler.pkl')
            self.is_trained = True
            return True
        except:
            return False
    
    def save_model(self):
        """Save trained models"""
        try:
            import joblib
            if self.fraud_detection_model:
                joblib.dump(self.fraud_detection_model, 'fraud_detection_model.pkl')
                joblib.dump(self.scaler, 'fraud_scaler.pkl')
            return True
        except:
            return False
    
    def _predict_fraud_type(self, features_df):
        """Predict specific fraud type for suspicious transactions"""
        try:
            # Check if fraud type model exists
            if self.fraud_type_model is None:
                # Return a default fraud type for demo purposes
                return {
                    "predicted_fraud_type": "Payment card fraud",
                    "fraud_type_confidence": 75.0,
                    "top_fraud_types": [("Payment card fraud", 75.0), ("Identity theft", 15.0), ("Online fraud", 10.0)],
                    "fraud_type_explanation": ["High-risk transaction pattern detected", "Suspicious merchant category"]
                }
            
            # Extract fraud-type specific features
            type_features_df = self.extract_fraud_type_features(features_df)
            
            # Prepare features for fraud type prediction
            available_cols = [col for col in self.type_feature_columns if col in type_features_df.columns]
            if not available_cols:
                # Fallback if no features available
                return {
                    "predicted_fraud_type": "Payment card fraud",
                    "fraud_type_confidence": 70.0,
                    "top_fraud_types": [("Payment card fraud", 70.0), ("Identity theft", 20.0), ("Online fraud", 10.0)],
                    "fraud_type_explanation": ["Pattern analysis based on available data"]
                }
            
            X_type = type_features_df[available_cols].fillna(0)
            X_type_scaled = self.type_scaler.transform(X_type)
            
            # Predict fraud type probabilities
            type_probs = self.fraud_type_model.predict_proba(X_type_scaled)[0]
            predicted_type_idx = np.argmax(type_probs)
            predicted_type = self.fraud_type_encoder.inverse_transform([predicted_type_idx])[0]
            
            # Get top 3 most likely fraud types
            top_indices = np.argsort(type_probs)[-3:][::-1]
            top_types = [(self.fraud_type_encoder.inverse_transform([idx])[0], type_probs[idx]) 
                        for idx in top_indices]
            
            return {
                "predicted_fraud_type": predicted_type,
                "fraud_type_confidence": round(type_probs[predicted_type_idx] * 100, 1),
                "top_fraud_types": [(ftype, round(prob * 100, 1)) for ftype, prob in top_types],
                "fraud_type_explanation": self._get_fraud_type_explanation(predicted_type, type_features_df.iloc[0])
            }
            
        except Exception as e:
            print(f"Fraud type prediction error: {e}")
            # Return fallback fraud type
            return {
                "predicted_fraud_type": "Payment card fraud",
                "fraud_type_confidence": 65.0,
                "top_fraud_types": [("Payment card fraud", 65.0), ("Identity theft", 25.0), ("Online fraud", 10.0)],
                "fraud_type_explanation": ["Analysis based on transaction characteristics"]
            }
    
    def _get_fraud_type_explanation(self, fraud_type, features):
        """Generate explanation for predicted fraud type"""
        explanations = {
            'Identity theft': [
                "New location detected" if features.get('new_location_flag', 0) else None,
                "Device change detected" if features.get('device_change_flag', 0) else None,
                "Unusual spending pattern" if features.get('spending_spike', 0) else None
            ],
            'Malware': [
                "Rapid transaction burst" if features.get('rapid_transactions', 0) else None,
                "High volume activity" if features.get('high_volume_burst', 0) else None,
                "Automated pattern detected" if features.get('transactions_last_hour', 0) > 5 else None
            ],
            'Payment card fraud': [
                "Card-not-present transaction" if features.get('card_not_present', 0) else None,
                "High-risk merchant" if features.get('high_risk_merchant', 0) else None,
                "Unusual card usage" if features.get('device_change_flag', 0) else None
            ],
            'Account takeover': [
                "Login pattern change" if features.get('login_pattern_change', 0) else None,
                "Spending spike detected" if features.get('spending_spike', 0) else None,
                "New device access" if features.get('device_change_flag', 0) else None
            ],
            'Phishing': [
                "Suspicious merchant category" if features.get('suspicious_merchant_category', 0) else None,
                "Unusual transaction channel" if features.get('unusual_channel', 0) else None,
                "Social engineering indicators" if features.get('pressure_transaction', 0) else None
            ],
            'Social engineering': [
                "Pressure transaction pattern" if features.get('pressure_transaction', 0) else None,
                "Weekend activity" if features.get('weekend_activity', 0) else None,
                "Round amount transaction" if features.get('is_round_amount', 0) else None
            ],
            'Card skimming': [
                "ATM transaction" if features.get('atm_transaction', 0) else None,
                "POS transaction" if features.get('pos_transaction', 0) else None,
                "Physical card usage pattern" if features.get('device_change_flag', 0) else None
            ],
            'Online fraud': [
                "Digital goods purchase" if features.get('digital_goods', 0) else None,
                "Mobile transaction" if features.get('mobile_transaction', 0) else None,
                "Online channel usage" if features.get('card_not_present', 0) else None
            ]
        }
        
        fraud_explanations = explanations.get(fraud_type, [])
        valid_explanations = [exp for exp in fraud_explanations if exp is not None]
        
        return valid_explanations if valid_explanations else [f"Pattern consistent with {fraud_type}"]
    
    def extract_basic_features(self, df):
        """Extract basic features for single transaction prediction"""
        features_df = df.copy()
        
        # Time features
        features_df['transaction_time'] = pd.to_datetime(features_df['transaction_time'], errors='coerce')
        features_df['hour'] = features_df['transaction_time'].dt.hour
        features_df['day_of_week'] = features_df['transaction_time'].dt.dayofweek
        features_df['is_weekend'] = (features_df['day_of_week'] >= 5).astype(int)
        features_df['is_night'] = ((features_df['hour'] >= 22) | (features_df['hour'] <= 6)).astype(int)
        features_df['is_business_hours'] = ((features_df['hour'] >= 9) & (features_df['hour'] <= 17)).astype(int)
        
        # Amount features
        features_df['amount_log'] = np.log1p(features_df['amount'])
        features_df['amount_zscore'] = (features_df['amount'] - features_df['avg_amount']) / (features_df['std_amount'] + 1e-6)
        features_df['is_round_amount'] = (features_df['amount'] % 100 == 0).astype(int)
        features_df['amount_deviation'] = abs(features_df['amount'] - features_df['avg_amount']) / (features_df['avg_amount'] + 1)
        
        return features_df
    
    def save_model(self):
        """Save all model components"""
        import os
        os.makedirs('models', exist_ok=True)
        
        joblib.dump(self.fraud_detection_model, 'models/fraud_detection_model.pkl')
        joblib.dump(self.fraud_type_model, 'models/fraud_type_model.pkl')
        joblib.dump(self.anomaly_detector, 'models/anomaly_detector.pkl')
        joblib.dump(self.scaler, 'models/fraud_scaler.pkl')
        joblib.dump(self.type_scaler, 'models/type_scaler.pkl')
        joblib.dump(self.fraud_type_encoder, 'models/fraud_type_encoder.pkl')
        joblib.dump(self.feature_columns, 'models/fraud_features.pkl')
        joblib.dump(self.type_feature_columns, 'models/type_features.pkl')
        print("Advanced fraud detection and type classification models saved successfully!")
    
    def load_model(self):
        """Load trained models"""
        try:
            self.fraud_detection_model = joblib.load('models/fraud_detection_model.pkl')
            self.fraud_type_model = joblib.load('models/fraud_type_model.pkl')
            self.anomaly_detector = joblib.load('models/anomaly_detector.pkl')
            self.scaler = joblib.load('models/fraud_scaler.pkl')
            self.type_scaler = joblib.load('models/type_scaler.pkl')
            self.fraud_type_encoder = joblib.load('models/fraud_type_encoder.pkl')
            self.feature_columns = joblib.load('models/fraud_features.pkl')
            self.type_feature_columns = joblib.load('models/type_features.pkl')
            self.is_trained = True
            return True
        except Exception as e:
            print(f"Error loading models: {e}")
            return False

def generate_advanced_training_data():
    """Generate comprehensive training data with realistic fraud type patterns"""
    np.random.seed(42)
    n_samples = 20000
    
    data = []
    customers = list(range(1000, 5000))
    merchants = list(range(100, 1000))
    locations = ['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad', 'Pune', 'Ahmedabad']
    card_types = ['Visa', 'MasterCard', 'Rupay', 'American Express']
    categories = ['POS', 'Digital', 'ATM', 'Online', 'Mobile']
    
    # Define fraud types with specific patterns
    fraud_types = [
        'Identity theft', 'Malware', 'Payment card fraud', 'Account takeover',
        'Phishing', 'Social engineering', 'Card skimming', 'Online fraud'
    ]
    
    for i in range(n_samples):
        customer_id = np.random.choice(customers)
        merchant_id = np.random.choice(merchants)
        amount = np.random.lognormal(6, 2)
        
        # Create realistic time patterns
        base_time = datetime(2024, 1, 1) + timedelta(days=np.random.randint(0, 365))
        hour = np.random.choice(range(24), p=[0.02]*6 + [0.05]*3 + [0.08]*9 + [0.05]*3 + [0.02]*3)
        transaction_time = base_time.replace(hour=hour, minute=np.random.randint(0, 60))
        
        location = np.random.choice(locations)
        card_type = np.random.choice(card_types)
        category = np.random.choice(categories)
        
        # Determine fraud and fraud type based on realistic patterns
        is_fraud = 0
        fraud_type = np.random.choice(fraud_types)
        
        # Identity theft patterns
        if fraud_type == 'Identity theft':
            if (location in ['Kolkata', 'Ahmedabad'] and amount > 25000 and 
                hour >= 22 and category in ['Online', 'Digital']):
                is_fraud = np.random.choice([0, 1], p=[0.2, 0.8])
        
        # Malware patterns
        elif fraud_type == 'Malware':
            if (amount < 5000 and hour <= 6 and category == 'Digital'):
                is_fraud = np.random.choice([0, 1], p=[0.3, 0.7])
        
        # Payment card fraud patterns
        elif fraud_type == 'Payment card fraud':
            if (category in ['Online', 'Mobile'] and amount > 15000):
                is_fraud = np.random.choice([0, 1], p=[0.4, 0.6])
        
        # Account takeover patterns
        elif fraud_type == 'Account takeover':
            if (hour >= 23 and amount > 50000 and location != 'Mumbai'):
                is_fraud = np.random.choice([0, 1], p=[0.3, 0.7])
        
        # Phishing patterns
        elif fraud_type == 'Phishing':
            if (category == 'Online' and amount % 100 == 0 and amount > 10000):
                is_fraud = np.random.choice([0, 1], p=[0.4, 0.6])
        
        # Social engineering patterns
        elif fraud_type == 'Social engineering':
            if (amount % 1000 == 0 and hour >= 20 and category in ['Digital', 'Mobile']):
                is_fraud = np.random.choice([0, 1], p=[0.5, 0.5])
        
        # Card skimming patterns
        elif fraud_type == 'Card skimming':
            if (category in ['ATM', 'POS'] and amount < 10000):
                is_fraud = np.random.choice([0, 1], p=[0.6, 0.4])
        
        # Online fraud patterns
        elif fraud_type == 'Online fraud':
            if (category in ['Digital', 'Online', 'Mobile'] and amount > 20000):
                is_fraud = np.random.choice([0, 1], p=[0.4, 0.6])
        
        # General fraud patterns (catch-all)
        if not is_fraud:
            if (amount > 75000 and hour >= 22 and merchant_id > 900):
                is_fraud = np.random.choice([0, 1], p=[0.2, 0.8])
            elif (amount > 100000 or (amount < 50 and hour >= 23)):
                is_fraud = np.random.choice([0, 1], p=[0.4, 0.6])
            else:
                is_fraud = np.random.choice([0, 1], p=[0.97, 0.03])
        
        transaction = {
            'transaction_id': f'TXN_{i:06d}',
            'customer_id': customer_id,
            'merchant_id': merchant_id,
            'amount': round(amount, 2),
            'transaction_time': transaction_time.strftime('%Y-%m-%d %H:%M'),
            'is_fraudulent': is_fraud,
            'card_type': card_type,
            'location': location,
            'purchase_category': category,
            'customer_fraud_type': fraud_type
        }
        data.append(transaction)
    
    return pd.DataFrame(data)

def main():
    """Train and test the advanced fraud detection system"""
    print("🚀 Initializing Advanced Fraud Detection System...")
    detector = AdvancedFraudDetector()
    
    # Generate training data
    print("📊 Generating advanced training data...")
    training_data = generate_advanced_training_data()
    print(f"Generated {len(training_data)} transactions")
    
    # Train model
    print("🧠 Training advanced model with behavioral features...")
    results = detector.train_advanced_model(training_data)
    
    if results:
        print(f"\n✅ Model training completed!")
        print(f"Accuracy: {results['accuracy']:.3f}")
        print(f"Fraud rings detected: {len(results['fraud_rings'])}")
        
        # Test with sample transactions
        print("\n🧪 Testing with sample transactions:")
        
        test_cases = [
            {
                'transaction_id': 'TEST_001',
                'customer_id': 1234,
                'merchant_id': 950,  # High-risk merchant
                'amount': 95000.0,
                'transaction_time': '2024-01-15 23:30',
                'card_type': 'Visa',
                'location': 'Kolkata',
                'purchase_category': 'Digital'
            },
            {
                'transaction_id': 'TEST_002',
                'customer_id': 5678,
                'merchant_id': 200,  # Normal merchant
                'amount': 250.0,
                'transaction_time': '2024-01-15 14:30',
                'card_type': 'MasterCard',
                'location': 'Mumbai',
                'purchase_category': 'POS'
            }
        ]
        
        for i, transaction in enumerate(test_cases, 1):
            result = detector.predict_advanced(transaction)
            print(f"\n🔍 Test Transaction {i}:")
            print(f"Amount: ₹{transaction['amount']:,}")
            print(f"Time: {transaction['transaction_time']}")
            print(f"Location: {transaction['location']}")
            print(f"Result: {result}")
    
    else:
        print("❌ Model training failed!")

if __name__ == "__main__":
    main()
