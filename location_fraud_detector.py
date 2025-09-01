"""
Location-Based Fraud Detection System for MP Police
Analyzes transaction location patterns to detect suspicious activity
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
# from geopy.distance import geodesic  # Optional dependency
import requests
import sqlite3
from datetime import datetime, timedelta
import json
import joblib

class LocationFraudDetector:
    def __init__(self, bank_api_url="http://localhost:8001"):
        self.bank_api_url = bank_api_url
        self.location_model = None
        self.location_scaler = StandardScaler()
        self.location_clusters = None
        self.is_trained = False
        
        # MP (Madhya Pradesh) specific locations
        self.mp_cities = {
            "Bhopal": (23.2599, 77.4126),
            "Indore": (22.7196, 75.8577),
            "Gwalior": (26.2183, 78.1828),
            "Jabalpur": (23.1815, 79.9864),
            "Ujjain": (23.1765, 75.7885),
            "Sagar": (23.8388, 78.7378),
            "Dewas": (22.9676, 76.0534),
            "Satna": (24.5667, 80.8167),
            "Ratlam": (23.3315, 75.0367),
            "Rewa": (24.5364, 81.2914)
        }
        
        # High-risk international locations
        self.high_risk_locations = [
            "Nigeria", "Russia", "China", "North Korea", "Iran",
            "Unknown", "Foreign", "International", "Offshore"
        ]
        
        self.setup_location_database()
    
    def setup_location_database(self):
        """Setup location tracking database"""
        self.conn = sqlite3.connect('location_fraud.db')
        cursor = self.conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customer_location_patterns (
                customer_id TEXT,
                location TEXT,
                latitude REAL,
                longitude REAL,
                transaction_count INTEGER,
                total_amount REAL,
                avg_amount REAL,
                first_seen TEXT,
                last_seen TEXT,
                frequency_score REAL,
                risk_score REAL,
                PRIMARY KEY (customer_id, location)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS location_risk_scores (
                location TEXT PRIMARY KEY,
                total_transactions INTEGER,
                fraud_count INTEGER,
                fraud_rate REAL,
                risk_level TEXT,
                last_updated TEXT
            )
        ''')
        
        self.conn.commit()
    
    def fetch_customer_history_from_bank(self, customer_id, police_badge_id="POLICE_001"):
        """Fetch customer transaction history from fake bank API"""
        try:
            response = requests.get(
                f"{self.bank_api_url}/customer/{customer_id}/history",
                params={"police_badge_id": police_badge_id, "days_back": 180}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Bank API Error: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"Error connecting to bank API: {e}")
            return None
    
    def calculate_location_distance(self, loc1, loc2):
        """Calculate distance between two locations"""
        try:
            # Try to get coordinates from MP cities first
            coord1 = self.mp_cities.get(loc1.split(',')[0].strip())
            coord2 = self.mp_cities.get(loc2.split(',')[0].strip())
            
            if coord1 and coord2:
                # Simple distance calculation without geopy
                lat1, lon1 = coord1
                lat2, lon2 = coord2
                
                # Haversine formula approximation
                dlat = abs(lat2 - lat1)
                dlon = abs(lon2 - lon1)
                distance = ((dlat ** 2) + (dlon ** 2)) ** 0.5 * 111  # Rough km conversion
                return distance
            else:
                # Rough estimation for unknown locations
                return 500 if loc1 != loc2 else 0
                
        except:
            return 1000  # Default high distance for unknown locations
    
    def analyze_location_pattern(self, customer_id, suspicious_transaction):
        """Analyze if transaction location is suspicious based on customer patterns"""
        
        # Fetch customer history from bank
        bank_data = self.fetch_customer_history_from_bank(customer_id)
        
        if not bank_data:
            return {
                "risk_level": "HIGH",
                "reason": "Unable to fetch customer history from bank",
                "confidence": 0.5
            }
        
        transaction_history = bank_data.get('transaction_history', [])
        location_patterns = bank_data.get('location_frequency_analysis', [])
        
        if not transaction_history:
            return {
                "risk_level": "HIGH", 
                "reason": "No transaction history available",
                "confidence": 0.7
            }
        
        suspicious_location = suspicious_transaction.get('location', '')
        suspicious_amount = suspicious_transaction.get('amount', 0)
        
        # Analyze location frequency
        location_analysis = self.analyze_location_frequency(
            suspicious_location, location_patterns, transaction_history
        )
        
        # Analyze transaction patterns
        pattern_analysis = self.analyze_transaction_patterns(
            suspicious_transaction, transaction_history
        )
        
        # Combine analyses
        combined_risk = self.combine_risk_scores(location_analysis, pattern_analysis)
        
        return combined_risk
    
    def analyze_location_frequency(self, suspicious_location, location_patterns, transaction_history):
        """Analyze location frequency patterns"""
        
        # Check if location is in customer's frequent locations
        frequent_locations = [loc['location'] for loc in location_patterns if loc['frequency_score'] > 0.1]
        
        is_frequent_location = any(
            suspicious_location.lower() in freq_loc.lower() 
            for freq_loc in frequent_locations
        )
        
        if is_frequent_location:
            # Find exact match
            matching_pattern = next(
                (loc for loc in location_patterns 
                 if suspicious_location.lower() in loc['location'].lower()), 
                None
            )
            
            if matching_pattern:
                frequency_score = matching_pattern['frequency_score']
                
                if frequency_score > 0.3:
                    return {"location_risk": 0.1, "reason": f"Frequent location ({frequency_score:.1%})"}
                elif frequency_score > 0.1:
                    return {"location_risk": 0.4, "reason": f"Occasional location ({frequency_score:.1%})"}
                else:
                    return {"location_risk": 0.7, "reason": f"Rare location ({frequency_score:.1%})"}
        
        # Check if it's a high-risk international location
        if any(risk_loc.lower() in suspicious_location.lower() for risk_loc in self.high_risk_locations):
            return {"location_risk": 0.9, "reason": "High-risk international location"}
        
        # Check distance from usual locations
        if location_patterns:
            primary_location = location_patterns[0]['location']
            distance = self.calculate_location_distance(suspicious_location, primary_location)
            
            if distance > 1000:
                return {"location_risk": 0.8, "reason": f"Very far from usual location ({distance:.0f} km)"}
            elif distance > 500:
                return {"location_risk": 0.6, "reason": f"Far from usual location ({distance:.0f} km)"}
            elif distance > 100:
                return {"location_risk": 0.3, "reason": f"Moderately far from usual location ({distance:.0f} km)"}
        
        return {"location_risk": 0.5, "reason": "New location, moderate risk"}
    
    def analyze_transaction_patterns(self, suspicious_transaction, transaction_history):
        """Analyze transaction patterns for anomalies"""
        
        if not transaction_history:
            return {"pattern_risk": 0.5, "reason": "No history available"}
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(transaction_history)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        suspicious_amount = suspicious_transaction.get('amount', 0)
        suspicious_time = datetime.fromisoformat(suspicious_transaction.get('timestamp', datetime.now().isoformat()))
        
        # Amount analysis
        amounts = df['amount'].values
        mean_amount = np.mean(amounts)
        std_amount = np.std(amounts)
        
        amount_zscore = abs(suspicious_amount - mean_amount) / (std_amount + 1e-6)
        
        # Time pattern analysis
        df['hour'] = df['timestamp'].dt.hour
        common_hours = df['hour'].mode().values
        suspicious_hour = suspicious_time.hour
        
        is_unusual_time = suspicious_hour not in common_hours
        
        # Velocity analysis
        recent_transactions = df[df['timestamp'] > (suspicious_time - timedelta(hours=24))]
        recent_count = len(recent_transactions)
        
        # Calculate pattern risk
        pattern_risk = 0.0
        reasons = []
        
        if amount_zscore > 3:
            pattern_risk += 0.4
            reasons.append(f"Amount {amount_zscore:.1f}x above normal")
        elif amount_zscore > 2:
            pattern_risk += 0.2
            reasons.append(f"Amount {amount_zscore:.1f}x above normal")
        
        if is_unusual_time:
            pattern_risk += 0.2
            reasons.append("Unusual transaction time")
        
        if recent_count > 10:
            pattern_risk += 0.3
            reasons.append(f"High velocity: {recent_count} transactions in 24h")
        elif recent_count > 5:
            pattern_risk += 0.1
            reasons.append(f"Moderate velocity: {recent_count} transactions in 24h")
        
        return {
            "pattern_risk": min(pattern_risk, 1.0),
            "reason": "; ".join(reasons) if reasons else "Normal transaction pattern"
        }
    
    def combine_risk_scores(self, location_analysis, pattern_analysis):
        """Combine location and pattern risk scores"""
        
        location_risk = location_analysis.get('location_risk', 0.5)
        pattern_risk = pattern_analysis.get('pattern_risk', 0.5)
        
        # Weighted combination (location is more important for this use case)
        combined_risk = (location_risk * 0.6) + (pattern_risk * 0.4)
        
        # Determine risk level
        if combined_risk >= 0.7:
            risk_level = "HIGH"
            action = "IMMEDIATE_INVESTIGATION"
        elif combined_risk >= 0.4:
            risk_level = "MEDIUM"
            action = "MANUAL_REVIEW"
        else:
            risk_level = "LOW"
            action = "MONITOR"
        
        # Combine explanations
        explanations = [
            location_analysis.get('reason', ''),
            pattern_analysis.get('reason', '')
        ]
        explanations = [exp for exp in explanations if exp]
        
        return {
            "risk_level": risk_level,
            "fraud_probability": combined_risk,
            "recommended_action": action,
            "explanations": explanations,
            "confidence": min(0.9, combined_risk + 0.1),
            "location_risk_score": location_risk,
            "pattern_risk_score": pattern_risk
        }
    
    def train_location_model(self, df):
        """Train location-based fraud detection model"""
        print("Training location-based fraud detection model...")
        
        # Create location features
        location_features = self.create_location_features(df)
        
        # Prepare training data
        feature_cols = [
            'location_frequency', 'distance_from_home', 'is_high_risk_location',
            'location_transaction_count', 'location_fraud_rate', 'amount_zscore',
            'is_unusual_time', 'velocity_score', 'is_international'
        ]
        
        available_cols = [col for col in feature_cols if col in location_features.columns]
        X = location_features[available_cols].fillna(0)
        y = location_features['is_fraudulent']
        
        # Train model
        X_scaled = self.location_scaler.fit_transform(X)
        
        self.location_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        
        self.location_model.fit(X_scaled, y)
        
        # Calculate accuracy
        accuracy = self.location_model.score(X_scaled, y)
        print(f"Location model accuracy: {accuracy:.3f}")
        
        self.is_trained = True
        return accuracy
    
    def create_location_features(self, df):
        """Create location-specific features"""
        features_df = df.copy()
        
        # Calculate location frequency for each customer
        location_freq = df.groupby(['customer_id', 'location']).size().reset_index(name='location_count')
        customer_totals = df.groupby('customer_id').size().reset_index(name='total_count')
        
        location_freq = location_freq.merge(customer_totals, on='customer_id')
        location_freq['location_frequency'] = location_freq['location_count'] / location_freq['total_count']
        
        # Merge back
        features_df = features_df.merge(
            location_freq[['customer_id', 'location', 'location_frequency']], 
            on=['customer_id', 'location'], 
            how='left'
        )
        
        # Distance from home location (most frequent location)
        customer_home = df.groupby('customer_id')['location'].agg(lambda x: x.mode().iloc[0]).reset_index()
        customer_home.columns = ['customer_id', 'home_location']
        
        features_df = features_df.merge(customer_home, on='customer_id', how='left')
        features_df['distance_from_home'] = features_df.apply(
            lambda row: self.calculate_location_distance(row['location'], row['home_location']),
            axis=1
        )
        
        # High-risk location indicator
        features_df['is_high_risk_location'] = features_df['location'].apply(
            lambda loc: any(risk_loc.lower() in loc.lower() for risk_loc in self.high_risk_locations)
        ).astype(int)
        
        # International transaction indicator
        features_df['is_international'] = features_df['location'].apply(
            lambda loc: not any(mp_city in loc for mp_city in self.mp_cities.keys())
        ).astype(int)
        
        # Location transaction statistics
        location_stats = df.groupby('location').agg({
            'transaction_id': 'count',
            'is_fraudulent': ['sum', 'mean']
        }).round(3)
        location_stats.columns = ['location_transaction_count', 'location_fraud_count', 'location_fraud_rate']
        
        features_df = features_df.merge(location_stats.reset_index(), on='location', how='left')
        
        # Amount deviation
        customer_avg = df.groupby('customer_id')['amount'].mean().reset_index()
        customer_avg.columns = ['customer_id', 'avg_amount']
        features_df = features_df.merge(customer_avg, on='customer_id', how='left')
        
        features_df['amount_zscore'] = abs(features_df['amount'] - features_df['avg_amount']) / (features_df['avg_amount'] + 1)
        
        # Time features
        features_df['transaction_time'] = pd.to_datetime(features_df['transaction_time'])
        features_df['hour'] = features_df['transaction_time'].dt.hour
        features_df['is_unusual_time'] = ((features_df['hour'] < 6) | (features_df['hour'] > 22)).astype(int)
        
        # Velocity score (simplified)
        features_df['velocity_score'] = features_df.groupby('customer_id').cumcount() / 10
        
        return features_df
    
    def predict_location_fraud(self, transaction_data):
        """Predict fraud based on location patterns"""
        
        if not self.is_trained:
            # Use rule-based approach if model not trained
            return self.rule_based_location_analysis(transaction_data)
        
        try:
            # Create features for single transaction
            df = pd.DataFrame([transaction_data])
            features_df = self.create_location_features(df)
            
            feature_cols = [
                'location_frequency', 'distance_from_home', 'is_high_risk_location',
                'location_transaction_count', 'location_fraud_rate', 'amount_zscore',
                'is_unusual_time', 'velocity_score', 'is_international'
            ]
            
            available_cols = [col for col in feature_cols if col in features_df.columns]
            X = features_df[available_cols].fillna(0)
            X_scaled = self.location_scaler.transform(X)
            
            fraud_prob = self.location_model.predict_proba(X_scaled)[0][1]
            
            return {
                "fraud_probability": fraud_prob,
                "risk_level": "HIGH" if fraud_prob > 0.7 else "MEDIUM" if fraud_prob > 0.4 else "LOW",
                "confidence": 0.8
            }
            
        except Exception as e:
            print(f"Location prediction error: {e}")
            return self.rule_based_location_analysis(transaction_data)
    
    def rule_based_location_analysis(self, transaction_data):
        """Rule-based location fraud analysis"""
        
        customer_id = transaction_data.get('customer_id')
        location = transaction_data.get('location', '')
        amount = transaction_data.get('amount', 0)
        
        # Fetch customer patterns from bank
        bank_data = self.fetch_customer_history_from_bank(customer_id)
        
        risk_score = 0.0
        reasons = []
        
        if bank_data:
            location_patterns = bank_data.get('location_frequency_analysis', [])
            
            # Check if location is in customer's patterns
            known_locations = [loc['location'] for loc in location_patterns]
            is_known = any(location.lower() in known_loc.lower() for known_loc in known_locations)
            
            if not is_known:
                risk_score += 0.6
                reasons.append("Transaction in unknown location")
            else:
                # Find frequency
                matching_loc = next(
                    (loc for loc in location_patterns if location.lower() in loc['location'].lower()),
                    None
                )
                if matching_loc and matching_loc['frequency_score'] < 0.1:
                    risk_score += 0.3
                    reasons.append(f"Rare location for customer ({matching_loc['frequency_score']:.1%})")
        else:
            risk_score += 0.5
            reasons.append("Unable to verify location patterns")
        
        # High-risk location check
        if any(risk_loc.lower() in location.lower() for risk_loc in self.high_risk_locations):
            risk_score += 0.4
            reasons.append("High-risk location detected")
        
        # Amount analysis
        if amount > 50000:
            risk_score += 0.2
            reasons.append("High transaction amount")
        
        # International transaction
        if not any(mp_city in location for mp_city in self.mp_cities.keys()):
            risk_score += 0.3
            reasons.append("International/out-of-state transaction")
        
        risk_score = min(risk_score, 1.0)
        
        if risk_score >= 0.7:
            risk_level = "HIGH"
        elif risk_score >= 0.4:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        return {
            "fraud_probability": risk_score,
            "risk_level": risk_level,
            "explanations": reasons if reasons else ["Normal location pattern"],
            "confidence": 0.7
        }
    
    def investigate_transaction_by_id(self, transaction_id, police_badge_id="POLICE_001"):
        """Main investigation function - lookup transaction and analyze fraud risk"""
        
        try:
            # Step 1: Get transaction details from bank
            response = requests.get(
                f"{self.bank_api_url}/transaction/{transaction_id}",
                params={"police_badge_id": police_badge_id}
            )
            
            if response.status_code != 200:
                return {
                    "error": f"Transaction {transaction_id} not found in bank records",
                    "status_code": response.status_code
                }
            
            bank_data = response.json()
            transaction = bank_data.get('transaction', {})
            customer_profile = bank_data.get('customer_profile', {})
            
            # Step 2: Analyze location patterns
            location_analysis = self.analyze_location_pattern(
                transaction['customer_id'], 
                transaction
            )
            
            # Step 3: Get location frequency analysis
            location_risk_response = requests.get(
                f"{self.bank_api_url}/location-analysis/{transaction['customer_id']}",
                params={
                    "suspicious_location": transaction['location'],
                    "police_badge_id": police_badge_id
                }
            )
            
            bank_location_analysis = {}
            if location_risk_response.status_code == 200:
                bank_location_analysis = location_risk_response.json()
            
            # Step 4: Combine all analyses
            final_result = {
                "transaction_details": transaction,
                "customer_profile": customer_profile,
                "location_fraud_analysis": location_analysis,
                "bank_location_analysis": bank_location_analysis,
                "investigation_summary": {
                    "transaction_id": transaction_id,
                    "customer_id": transaction['customer_id'],
                    "amount": transaction['amount'],
                    "location": transaction['location'],
                    "risk_level": location_analysis.get('risk_level', 'MEDIUM'),
                    "fraud_probability": location_analysis.get('fraud_probability', 0.5),
                    "recommended_action": location_analysis.get('recommended_action', 'MANUAL_REVIEW'),
                    "investigation_priority": "HIGH" if location_analysis.get('fraud_probability', 0) > 0.6 else "MEDIUM",
                    "investigation_timestamp": datetime.now().isoformat(),
                    "investigating_officer": police_badge_id
                }
            }
            
            return final_result
            
        except Exception as e:
            return {
                "error": f"Investigation failed: {str(e)}",
                "transaction_id": transaction_id
            }
    
    def save_model(self):
        """Save trained location model"""
        if self.location_model:
            joblib.dump(self.location_model, 'location_fraud_model.pkl')
            joblib.dump(self.location_scaler, 'location_scaler.pkl')
            print("Location fraud model saved successfully!")
    
    def load_model(self):
        """Load pre-trained location model"""
        try:
            self.location_model = joblib.load('location_fraud_model.pkl')
            self.location_scaler = joblib.load('location_scaler.pkl')
            self.is_trained = True
            print("Location fraud model loaded successfully!")
            return True
        except:
            print("No pre-trained location model found")
            return False

def main():
    """Test the location fraud detector"""
    print("🗺️ Testing Location-Based Fraud Detection System")
    
    detector = LocationFraudDetector()
    
    # Test transaction investigation
    test_transaction_id = "TXN_123456_1"
    
    print(f"\n🔍 Investigating transaction: {test_transaction_id}")
    result = detector.investigate_transaction_by_id(test_transaction_id)
    
    if 'error' not in result:
        summary = result['investigation_summary']
        print(f"✅ Investigation Complete!")
        print(f"Risk Level: {summary['risk_level']}")
        print(f"Fraud Probability: {summary['fraud_probability']:.2%}")
        print(f"Recommended Action: {summary['recommended_action']}")
    else:
        print(f"❌ Investigation failed: {result['error']}")

if __name__ == "__main__":
    main()
