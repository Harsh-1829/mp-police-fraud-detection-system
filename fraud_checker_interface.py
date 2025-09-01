import streamlit as st
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib
import os
from datetime import datetime

class FraudChecker:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.is_trained = False
        
    def train_model(self):
        """Train Random Forest model"""
        np.random.seed(42)
        n_samples = 5000
        
        data = []
        for i in range(n_samples):
            amount = np.random.lognormal(6, 2)
            hour = np.random.randint(0, 24)
            day_of_week = np.random.randint(0, 7)
            
            # Fraud patterns
            is_fraud = 0
            if amount > 50000:
                is_fraud = np.random.choice([0, 1], p=[0.3, 0.7])
            elif hour >= 22 or hour <= 6:
                is_fraud = np.random.choice([0, 1], p=[0.7, 0.3])
            else:
                is_fraud = np.random.choice([0, 1], p=[0.95, 0.05])
            
            data.append({
                'amount': amount,
                'hour': hour,
                'day_of_week': day_of_week,
                'is_weekend': 1 if day_of_week >= 5 else 0,
                'is_night': 1 if hour >= 22 or hour <= 6 else 0,
                'is_high_amount': 1 if amount > 25000 else 0,
                'is_fraudulent': is_fraud
            })
        
        df = pd.DataFrame(data)
        X = df[['amount', 'hour', 'day_of_week', 'is_weekend', 'is_night', 'is_high_amount']]
        y = df['is_fraudulent']
        
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        self.model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced')
        self.model.fit(X_scaled, y)
        
        os.makedirs('models', exist_ok=True)
        joblib.dump(self.model, 'models/fraud_model.pkl')
        joblib.dump(self.scaler, 'models/fraud_scaler.pkl')
        
        self.is_trained = True
        return True
        
    def load_model(self):
        """Load trained model"""
        try:
            self.model = joblib.load('models/fraud_model.pkl')
            self.scaler = joblib.load('models/fraud_scaler.pkl')
            self.is_trained = True
            return True
        except:
            return False
    
    def predict(self, amount, transaction_time=None):
        """Predict fraud probability"""
        if not self.is_trained:
            if not self.load_model():
                self.train_model()
        
        # Parse time
        if transaction_time:
            try:
                dt = pd.to_datetime(transaction_time)
                hour = dt.hour
                day_of_week = dt.weekday()
            except:
                hour = 12
                day_of_week = 1
        else:
            now = datetime.now()
            hour = now.hour
            day_of_week = now.weekday()
        
        # Create features
        features = np.array([[
            float(amount),
            hour,
            day_of_week,
            1 if day_of_week >= 5 else 0,
            1 if hour >= 22 or hour <= 6 else 0,
            1 if amount > 25000 else 0
        ]])
        
        features_scaled = self.scaler.transform(features)
        fraud_prob = self.model.predict_proba(features_scaled)[0][1]
        
        if fraud_prob >= 0.8:
            risk = "🔴 HIGH RISK"
            action = "IMMEDIATE INVESTIGATION"
        elif fraud_prob >= 0.5:
            risk = "🟡 MEDIUM RISK"
            action = "MANUAL REVIEW"
        else:
            risk = "🟢 LOW RISK"
            action = "NORMAL TRANSACTION"
        
        return {
            'fraud_probability': fraud_prob * 100,
            'risk_level': risk,
            'action': action,
            'is_fraudulent': fraud_prob > 0.5
        }

# Streamlit Interface
def main():
    st.set_page_config(page_title="🔍 Fraud Detection System", layout="wide")
    
    st.title("🔍 Police Fraud Detection System")
    st.markdown("**Enter transaction details to check for fraud**")
    
    # Initialize fraud checker
    if 'fraud_checker' not in st.session_state:
        st.session_state.fraud_checker = FraudChecker()
    
    # Input form
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📝 Transaction Details")
        
        amount = st.number_input(
            "Transaction Amount (₹)",
            min_value=0.01,
            value=1000.0,
            step=100.0,
            help="Enter the transaction amount in Rupees"
        )
        
        transaction_time = st.text_input(
            "Transaction Time (Optional)",
            placeholder="2024-01-15 14:30 or leave empty for current time",
            help="Format: YYYY-MM-DD HH:MM"
        )
        
        location = st.text_input(
            "Location (Optional)",
            placeholder="Mumbai, Delhi, etc.",
            help="Transaction location"
        )
        
        card_type = st.selectbox(
            "Card Type (Optional)",
            ["", "Visa", "MasterCard", "Rupay", "American Express"]
        )
    
    with col2:
        st.subheader("🎯 Fraud Analysis")
        
        if st.button("🔍 Check for Fraud", type="primary"):
            with st.spinner("Analyzing transaction..."):
                result = st.session_state.fraud_checker.predict(amount, transaction_time)
                
                # Display results
                st.markdown("### 📊 Analysis Results")
                
                # Risk level with color
                if "HIGH" in result['risk_level']:
                    st.error(f"**Risk Level:** {result['risk_level']}")
                elif "MEDIUM" in result['risk_level']:
                    st.warning(f"**Risk Level:** {result['risk_level']}")
                else:
                    st.success(f"**Risk Level:** {result['risk_level']}")
                
                # Fraud probability
                st.metric(
                    "Fraud Probability",
                    f"{result['fraud_probability']:.1f}%",
                    delta=None
                )
                
                # Recommended action
                st.info(f"**Recommended Action:** {result['action']}")
                
                # Additional details
                st.markdown("### 📋 Transaction Summary")
                st.write(f"**Amount:** ₹{amount:,.2f}")
                if transaction_time:
                    st.write(f"**Time:** {transaction_time}")
                if location:
                    st.write(f"**Location:** {location}")
                if card_type:
                    st.write(f"**Card Type:** {card_type}")
                
                # Fraud indicator
                if result['is_fraudulent']:
                    st.error("⚠️ **SUSPICIOUS TRANSACTION DETECTED**")
                else:
                    st.success("✅ **TRANSACTION APPEARS NORMAL**")
    
    # Quick test examples
    st.markdown("---")
    st.subheader("🧪 Quick Test Examples")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("High Amount Night"):
            result = st.session_state.fraud_checker.predict(95000, "2024-01-15 23:30")
            st.write(f"Risk: {result['risk_level']}")
            st.write(f"Probability: {result['fraud_probability']:.1f}%")
    
    with col2:
        if st.button("Normal Day Transaction"):
            result = st.session_state.fraud_checker.predict(250, "2024-01-15 14:30")
            st.write(f"Risk: {result['risk_level']}")
            st.write(f"Probability: {result['fraud_probability']:.1f}%")
    
    with col3:
        if st.button("Medium Amount Night"):
            result = st.session_state.fraud_checker.predict(35000, "2024-01-15 02:00")
            st.write(f"Risk: {result['risk_level']}")
            st.write(f"Probability: {result['fraud_probability']:.1f}%")
    
    with col4:
        if st.button("Small Morning"):
            result = st.session_state.fraud_checker.predict(1500, "2024-01-15 10:00")
            st.write(f"Risk: {result['risk_level']}")
            st.write(f"Probability: {result['fraud_probability']:.1f}%")
    
    # Instructions
    st.markdown("---")
    st.markdown("""
    ### 📖 How to Use:
    1. **Enter transaction amount** in Rupees
    2. **Add transaction time** (optional) - format: YYYY-MM-DD HH:MM
    3. **Click "Check for Fraud"** to analyze
    4. **Review the risk level** and recommended action
    
    ### 🎯 Risk Levels:
    - 🔴 **HIGH RISK (80%+):** Immediate investigation required
    - 🟡 **MEDIUM RISK (50-80%):** Manual review recommended  
    - 🟢 **LOW RISK (<50%):** Transaction appears normal
    """)

if __name__ == "__main__":
    main()
