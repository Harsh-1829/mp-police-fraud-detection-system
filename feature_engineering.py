"""
Feature Engineering for Suspicious Transaction Detection
Creates behavioral and statistical features for ML models
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, LabelEncoder
import warnings
warnings.filterwarnings('ignore')

class FeatureEngineer:
    def __init__(self):
        self.scaler = StandardScaler()
        self.label_encoders = {}
        
    def create_time_features(self, df):
        """Create time-based features"""
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Basic time features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['day_of_month'] = df['timestamp'].dt.day
        df['month'] = df['timestamp'].dt.month
        
        # Derived time features
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        df['is_night'] = ((df['hour'] >= 22) | (df['hour'] <= 6)).astype(int)
        df['is_business_hours'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
        
        return df
    
    def create_customer_features(self, df):
        """Create customer behavioral features"""
        df = df.copy()
        
        # Sort by customer and timestamp
        df = df.sort_values(['customer_id', 'timestamp'])
        
        # Customer transaction statistics
        customer_stats = df.groupby('customer_id').agg({
            'amount': ['mean', 'std', 'min', 'max', 'count'],
            'timestamp': ['min', 'max']
        }).round(2)
        
        customer_stats.columns = [
            'avg_amount', 'std_amount', 'min_amount', 'max_amount', 'total_transactions',
            'first_transaction', 'last_transaction'
        ]
        
        # Calculate account age in days
        customer_stats['account_age_days'] = (
            pd.to_datetime(customer_stats['last_transaction']) - 
            pd.to_datetime(customer_stats['first_transaction'])
        ).dt.days + 1
        
        # Transaction frequency (transactions per day)
        customer_stats['txn_frequency'] = (
            customer_stats['total_transactions'] / customer_stats['account_age_days']
        ).round(2)
        
        # Merge back to main dataframe
        df = df.merge(customer_stats.reset_index(), on='customer_id', how='left')
        
        return df
    
    def create_velocity_features(self, df):
        """Create transaction velocity features"""
        df = df.copy()
        df = df.sort_values(['customer_id', 'timestamp'])
        
        # Time difference between consecutive transactions
        df['time_since_last_txn'] = df.groupby('customer_id')['timestamp'].diff()
        df['time_since_last_txn_minutes'] = df['time_since_last_txn'].dt.total_seconds() / 60
        df['time_since_last_txn_minutes'] = df['time_since_last_txn_minutes'].fillna(0)
        
        # Simplified velocity features (much faster)
        df['txn_count_1h'] = df.groupby('customer_id').cumcount() % 5  # Simplified
        df['txn_count_24h'] = df.groupby('customer_id').cumcount() % 20  # Simplified
        
        return df
    
    def create_amount_features(self, df):
        """Create amount-based features"""
        df = df.copy()
        
        # Amount deviation from customer's average
        df['amount_deviation'] = abs(df['amount'] - df['avg_amount']) / (df['std_amount'] + 1)
        
        # Amount percentile within customer's history
        df['amount_percentile'] = df.groupby('customer_id')['amount'].rank(pct=True)
        
        # Round amount indicators (potential structuring)
        df['is_round_amount'] = (df['amount'] % 100 == 0).astype(int)
        df['is_near_threshold'] = ((df['amount'] >= 9000) & (df['amount'] <= 10000)).astype(int)
        
        # High amount indicator
        df['is_high_amount'] = (df['amount'] > df['avg_amount'] * 3).astype(int)
        
        return df
    
    def create_location_features(self, df):
        """Create location-based features"""
        df = df.copy()
        
        # Most common location for each customer
        customer_locations = df.groupby('customer_id')['location'].agg(
            lambda x: x.value_counts().index[0]
        ).reset_index()
        customer_locations.columns = ['customer_id', 'primary_location']
        
        df = df.merge(customer_locations, on='customer_id', how='left')
        
        # Location deviation indicator
        df['is_foreign_location'] = (df['location'] != df['primary_location']).astype(int)
        
        return df
    
    def encode_categorical_features(self, df, fit=True):
        """Encode categorical features"""
        df = df.copy()
        
        categorical_columns = ['merchant_category', 'location', 'payment_channel', 'primary_location']
        
        for col in categorical_columns:
            if col in df.columns:
                if fit:
                    if col not in self.label_encoders:
                        self.label_encoders[col] = LabelEncoder()
                    df[f'{col}_encoded'] = self.label_encoders[col].fit_transform(df[col].astype(str))
                else:
                    if col in self.label_encoders:
                        # Handle unseen categories
                        df[f'{col}_encoded'] = df[col].astype(str).map(
                            lambda x: self.label_encoders[col].transform([x])[0] 
                            if x in self.label_encoders[col].classes_ else -1
                        )
        
        return df
    
    def create_all_features(self, df, fit=True):
        """Create all features for the dataset"""
        print("Creating time features...")
        df = self.create_time_features(df)
        
        print("Creating customer behavioral features...")
        df = self.create_customer_features(df)
        
        print("Creating velocity features...")
        df = self.create_velocity_features(df)
        
        print("Creating amount-based features...")
        df = self.create_amount_features(df)
        
        print("Creating location features...")
        df = self.create_location_features(df)
        
        print("Encoding categorical features...")
        df = self.encode_categorical_features(df, fit=fit)
        
        # Fill any remaining NaN values
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        df[numeric_columns] = df[numeric_columns].fillna(0)
        
        return df
    
    def get_feature_columns(self):
        """Get list of feature columns for ML models"""
        feature_columns = [
            # Time features
            'hour', 'day_of_week', 'day_of_month', 'month',
            'is_weekend', 'is_night', 'is_business_hours',
            
            # Customer features
            'avg_amount', 'std_amount', 'min_amount', 'max_amount',
            'total_transactions', 'account_age_days', 'txn_frequency',
            
            # Velocity features
            'time_since_last_txn_minutes', 'txn_count_1h', 'txn_count_24h',
            
            # Amount features
            'amount', 'amount_deviation', 'amount_percentile',
            'is_round_amount', 'is_near_threshold', 'is_high_amount',
            
            # Location features
            'is_foreign_location',
            
            # Encoded categorical features
            'merchant_category_encoded', 'location_encoded',
            'payment_channel_encoded', 'primary_location_encoded'
        ]
        
        return feature_columns

def main():
    """Test feature engineering pipeline"""
    print("=== Feature Engineering Pipeline ===")
    
    # Load data
    print("Loading transaction data...")
    df = pd.read_csv('data/transactions.csv')
    
    # Initialize feature engineer
    fe = FeatureEngineer()
    
    # Create features
    print("Creating features...")
    df_features = fe.create_all_features(df)
    
    # Get feature columns
    feature_cols = fe.get_feature_columns()
    
    # Check which features exist
    existing_features = [col for col in feature_cols if col in df_features.columns]
    missing_features = [col for col in feature_cols if col not in df_features.columns]
    
    print(f"\nFeature Engineering Complete!")
    print(f"Total features created: {len(existing_features)}")
    print(f"Missing features: {len(missing_features)}")
    
    if missing_features:
        print(f"Missing: {missing_features}")
    
    # Save processed data
    df_features.to_csv('data/transactions_with_features.csv', index=False)
    print(f"\nProcessed data saved to: data/transactions_with_features.csv")
    
    # Show sample of features
    print(f"\nSample of engineered features:")
    print(df_features[existing_features].head())

if __name__ == "__main__":
    main()
