import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add src directory to path
sys.path.append('src')

try:
    from advanced_fraud_detector import AdvancedFraudDetector, generate_advanced_training_data
except ImportError:
    st.error("Could not import advanced fraud detector. Please ensure the module is available.")
    st.stop()

class AdvancedFraudInterface:
    def __init__(self):
        if 'detector' not in st.session_state:
            st.session_state.detector = AdvancedFraudDetector()
            
    def main(self):
        st.set_page_config(
            page_title="🔍 Advanced Police Fraud Detection System",
            page_icon="🚔",
            layout="wide"
        )
        
        st.title("🚔 Advanced Police Fraud Detection System")
        st.markdown("**Real-world behavioral analysis with ML + Rules + Graph Analytics**")
        
        # Sidebar for navigation
        st.sidebar.title("🛠️ System Controls")
        
        # Model status
        if st.session_state.detector.is_trained:
            st.sidebar.success("✅ Advanced Model Ready")
        else:
            st.sidebar.warning("⚠️ Model Not Trained")
            if st.sidebar.button("🧠 Train Advanced Model"):
                self.train_model()
        
        # Main tabs
        tab1, tab2, tab3, tab4 = st.tabs([
            "🔍 Single Transaction Analysis", 
            "📊 Bulk Analysis", 
            "🕸️ Fraud Ring Detection",
            "📈 System Intelligence"
        ])
        
        with tab1:
            self.single_transaction_tab()
            
        with tab2:
            self.bulk_analysis_tab()
            
        with tab3:
            self.fraud_ring_tab()
            
        with tab4:
            self.intelligence_tab()
    
    def train_model(self):
        """Train the advanced model"""
        with st.spinner("🧠 Training advanced fraud detection model..."):
            try:
                # Generate training data
                training_data = generate_advanced_training_data()
                
                # Train model
                results = st.session_state.detector.train_advanced_model(training_data)
                
                if results:
                    st.success(f"✅ Model trained successfully! Accuracy: {results['accuracy']:.3f}")
                    st.info(f"🕸️ Detected {len(results['fraud_rings'])} potential fraud rings")
                    
                    # Show feature importance
                    if results['feature_importance']:
                        st.subheader("🎯 Most Important Features")
                        importance_df = pd.DataFrame(results['feature_importance'][:10])
                        fig = px.bar(importance_df, x='importance', y='feature', 
                                   orientation='h', title="Top 10 Feature Importance")
                        st.plotly_chart(fig, use_container_width=True)
                else:
                    st.error("❌ Model training failed")
            except Exception as e:
                st.error(f"Training error: {str(e)}")
    
    def single_transaction_tab(self):
        """Single transaction analysis interface"""
        st.header("🔍 Advanced Transaction Analysis")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.subheader("📝 Transaction Details")
            
            # Basic transaction info
            transaction_id = st.text_input("Transaction ID", value="TXN_001")
            customer_id = st.number_input("Customer ID", value=1234, min_value=1)
            merchant_id = st.number_input("Merchant ID", value=567, min_value=1)
            amount = st.number_input("Amount (₹)", value=25000.0, min_value=0.01, step=100.0)
            
            # Time and location
            transaction_time = st.text_input(
                "Transaction Time", 
                value=datetime.now().strftime("%Y-%m-%d %H:%M"),
                help="Format: YYYY-MM-DD HH:MM"
            )
            
            location = st.selectbox(
                "Location",
                ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Pune", "Ahmedabad"]
            )
            
            card_type = st.selectbox("Card Type", ["Visa", "MasterCard", "Rupay", "American Express"])
            purchase_category = st.selectbox("Purchase Category", ["POS", "Digital", "ATM", "Online", "Mobile"])
            
            # Advanced options
            with st.expander("🔧 Advanced Options"):
                ip_address = st.text_input("IP Address (Optional)", placeholder="192.168.1.1")
                device_id = st.text_input("Device ID (Optional)", placeholder="DEV_12345")
                merchant_category = st.selectbox("Merchant Category", 
                    ["Retail", "Restaurant", "Gas Station", "Online Store", "ATM", "Other"])
        
        with col2:
            st.subheader("🎯 Fraud Analysis")
            
            if st.button("🔍 Analyze Transaction", type="primary"):
                if not st.session_state.detector.is_trained:
                    st.error("❌ Please train the model first using the sidebar")
                    return
                
                # Prepare transaction data
                transaction_data = {
                    'transaction_id': transaction_id,
                    'customer_id': customer_id,
                    'merchant_id': merchant_id,
                    'amount': amount,
                    'transaction_time': transaction_time,
                    'card_type': card_type,
                    'location': location,
                    'purchase_category': purchase_category
                }
                
                with st.spinner("🔍 Running advanced analysis..."):
                    result = st.session_state.detector.predict_advanced(transaction_data)
                    
                    if 'error' in result:
                        st.error(f"Analysis failed: {result['error']}")
                        return
                    
                    # Display results
                    self.display_analysis_results(result, transaction_data)
    
    def display_analysis_results(self, result, transaction_data):
        """Display comprehensive analysis results"""
        
        # Risk level with color coding
        risk_level = result['risk_level']
        if "CRITICAL" in risk_level:
            st.error(f"**Risk Level:** {risk_level}")
        elif "HIGH" in risk_level:
            st.warning(f"**Risk Level:** {risk_level}")
        elif "MEDIUM" in risk_level:
            st.info(f"**Risk Level:** {risk_level}")
        else:
            st.success(f"**Risk Level:** {risk_level}")
        
        # Metrics in columns
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Overall Fraud Score", f"{result['fraud_probability']}%")
        
        with col2:
            st.metric("ML Probability", f"{result['ml_probability']}%")
        
        with col3:
            st.metric("Rule Score", f"{result['rule_score']}%")
        
        with col4:
            st.metric("Confidence", f"{result['confidence']}%")
        
        # Fraud Type Analysis (if available)
        if 'predicted_fraud_type' in result:
            st.subheader("🎯 Fraud Type Analysis")
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Predicted Fraud Type", result['predicted_fraud_type'])
                st.metric("Type Confidence", f"{result['fraud_type_confidence']}%")
            
            with col2:
                st.write("**Top 3 Most Likely Types:**")
                for fraud_type, prob in result.get('top_fraud_types', []):
                    st.write(f"• {fraud_type}: {prob}%")
            
            # Fraud type specific explanations
            if 'fraud_type_explanation' in result:
                st.write("**Why this fraud type:**")
                for explanation in result['fraud_type_explanation']:
                    st.write(f"• {explanation}")
        
        # Recommended action
        st.info(f"**🎯 Recommended Action:** {result['recommended_action']}")
        
        # Anomaly detection
        if result.get('is_anomaly', False):
            st.warning(f"⚠️ **Anomaly Detected** - Score: {result.get('anomaly_score', 0)}")
        
        # Explanations
        st.subheader("📋 Analysis Explanation")
        for explanation in result.get('explanations', []):
            st.write(f"• {explanation}")
        
        # Visual analysis
        self.create_risk_visualization(result, transaction_data)
        
        # Investigation recommendations with fraud-type specific advice
        st.subheader("🔍 Investigation Recommendations")
        if result['fraud_probability'] > 80:
            st.error("🚨 **IMMEDIATE ACTION REQUIRED**")
            st.write("• Block transaction immediately")
            st.write("• Contact customer for verification")
            st.write("• Investigate merchant and device patterns")
            st.write("• Check for related suspicious activities")
            
            # Fraud-type specific recommendations
            if 'predicted_fraud_type' in result:
                fraud_type = result['predicted_fraud_type']
                st.write(f"**Specific to {fraud_type}:**")
                
                if fraud_type == 'Identity theft':
                    st.write("• Verify customer identity with multiple factors")
                    st.write("• Check for unauthorized address changes")
                    st.write("• Monitor for account access from new devices")
                elif fraud_type == 'Malware':
                    st.write("• Scan customer's device for malware")
                    st.write("• Check for automated transaction patterns")
                    st.write("• Advise customer on cybersecurity")
                elif fraud_type == 'Payment card fraud':
                    st.write("• Block the card immediately")
                    st.write("• Check merchant legitimacy")
                    st.write("• Issue replacement card")
                elif fraud_type == 'Account takeover':
                    st.write("• Force password reset")
                    st.write("• Check login history and locations")
                    st.write("• Enable additional security measures")
                elif fraud_type == 'Phishing':
                    st.write("• Educate customer about phishing")
                    st.write("• Check for similar fraudulent emails")
                    st.write("• Monitor for credential compromise")
                
        elif result['fraud_probability'] > 50:
            st.warning("⚠️ **MANUAL REVIEW NEEDED**")
            st.write("• Hold transaction for review")
            st.write("• Verify customer identity")
            st.write("• Check transaction history")
        else:
            st.success("✅ **NORMAL PROCESSING**")
            st.write("• Continue with normal processing")
            st.write("• Monitor for patterns")
    
    def create_risk_visualization(self, result, transaction_data):
        """Create risk visualization charts"""
        
        # Risk breakdown pie chart
        fig_pie = go.Figure(data=[go.Pie(
            labels=['ML Score', 'Rule Score', 'Remaining'],
            values=[
                result['ml_probability'], 
                result['rule_score'], 
                max(0, 100 - result['ml_probability'] - result['rule_score'])
            ],
            hole=0.4,
            marker_colors=['#ff6b6b', '#4ecdc4', '#95e1d3']
        )])
        fig_pie.update_layout(title="Risk Score Breakdown", height=300)
        
        # Risk gauge
        fig_gauge = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = result['fraud_probability'],
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Overall Risk Score"},
            delta = {'reference': 50},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 40], 'color': "lightgreen"},
                    {'range': [40, 70], 'color': "yellow"},
                    {'range': [70, 100], 'color': "red"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 80
                }
            }
        ))
        fig_gauge.update_layout(height=300)
        
        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(fig_pie, use_container_width=True)
        with col2:
            st.plotly_chart(fig_gauge, use_container_width=True)
    
    def bulk_analysis_tab(self):
        """Bulk transaction analysis"""
        st.header("📊 Bulk Transaction Analysis")
        
        uploaded_file = st.file_uploader(
            "Upload Transaction Data",
            type=['csv', 'xlsx'],
            help="Upload CSV or Excel file with transaction data"
        )
        
        if uploaded_file:
            try:
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                st.success(f"✅ Loaded {len(df)} transactions")
                st.dataframe(df.head())
                
                if st.button("🔍 Analyze All Transactions"):
                    if not st.session_state.detector.is_trained:
                        st.error("❌ Please train the model first")
                        return
                    
                    with st.spinner("Analyzing all transactions..."):
                        results = []
                        progress_bar = st.progress(0)
                        
                        for idx, row in df.iterrows():
                            transaction_data = row.to_dict()
                            result = st.session_state.detector.predict_advanced(transaction_data)
                            
                            if 'error' not in result:
                                result_row = {
                                    'transaction_id': row.get('transaction_id', f'TXN_{idx}'),
                                    'customer_id': row.get('customer_id', ''),
                                    'amount': row.get('amount', 0),
                                    'fraud_probability': result['fraud_probability'],
                                    'risk_level': result['risk_level'],
                                    'recommended_action': result['recommended_action']
                                }
                                
                                # Add fraud type information if available
                                if 'predicted_fraud_type' in result:
                                    result_row['predicted_fraud_type'] = result['predicted_fraud_type']
                                    result_row['fraud_type_confidence'] = result['fraud_type_confidence']
                                
                                results.append(result_row)
                            
                            progress_bar.progress((idx + 1) / len(df))
                        
                        if results:
                            results_df = pd.DataFrame(results)
                            
                            # Summary statistics
                            st.subheader("📈 Analysis Summary")
                            col1, col2, col3, col4 = st.columns(4)
                            
                            high_risk = len(results_df[results_df['fraud_probability'] > 70])
                            medium_risk = len(results_df[(results_df['fraud_probability'] > 40) & 
                                                       (results_df['fraud_probability'] <= 70)])
                            low_risk = len(results_df[results_df['fraud_probability'] <= 40])
                            
                            with col1:
                                st.metric("Total Analyzed", len(results_df))
                            with col2:
                                st.metric("High Risk", high_risk)
                            with col3:
                                st.metric("Medium Risk", medium_risk)
                            with col4:
                                st.metric("Low Risk", low_risk)
                            
                            # Fraud type distribution
                            if 'predicted_fraud_type' in results_df.columns:
                                st.subheader("🎯 Fraud Type Distribution")
                                fraud_type_counts = results_df[results_df['fraud_probability'] > 50]['predicted_fraud_type'].value_counts()
                                
                                if not fraud_type_counts.empty:
                                    fig_pie = px.pie(
                                        values=fraud_type_counts.values,
                                        names=fraud_type_counts.index,
                                        title="Distribution of Predicted Fraud Types (High Risk Only)"
                                    )
                                    st.plotly_chart(fig_pie, use_container_width=True)
                                else:
                                    st.info("No high-risk fraudulent transactions detected for type analysis.")
                            
                            # Risk distribution chart
                            fig = px.histogram(results_df, x='fraud_probability', 
                                             title="Risk Score Distribution",
                                             nbins=20, color_discrete_sequence=['#ff6b6b'])
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # High-risk transactions table with fraud type filtering
                            st.subheader("🚨 High-Risk Transactions")
                            
                            # Add fraud type filter
                            if 'predicted_fraud_type' in results_df.columns:
                                fraud_types = ['All'] + list(results_df['predicted_fraud_type'].dropna().unique())
                                selected_type = st.selectbox("Filter by Fraud Type:", fraud_types)
                                
                                if selected_type != 'All':
                                    filtered_df = results_df[results_df['predicted_fraud_type'] == selected_type]
                                else:
                                    filtered_df = results_df
                            else:
                                filtered_df = results_df
                            
                            high_risk_df = filtered_df[filtered_df['fraud_probability'] > 70].sort_values(
                                'fraud_probability', ascending=False)
                            st.dataframe(high_risk_df)
                            
                            # Download results
                            csv = results_df.to_csv(index=False)
                            st.download_button(
                                "📥 Download Analysis Results",
                                csv,
                                "fraud_analysis_results.csv",
                                "text/csv"
                            )
                        
            except Exception as e:
                st.error(f"Error processing file: {str(e)}")
    
    def fraud_ring_tab(self):
        """Fraud ring detection interface"""
        st.header("🕸️ Fraud Ring Detection")
        st.markdown("**Network analysis to detect organized fraud patterns**")
        
        if st.button("🔍 Detect Fraud Rings"):
            if not st.session_state.detector.is_trained:
                st.error("❌ Please train the model first")
                return
            
            with st.spinner("Analyzing transaction networks..."):
                # Generate sample data for demonstration
                sample_data = generate_advanced_training_data()
                fraud_rings = st.session_state.detector.detect_fraud_rings(sample_data)
                
                if fraud_rings:
                    st.success(f"🕸️ Detected {len(fraud_rings)} potential fraud rings")
                    
                    for i, ring in enumerate(fraud_rings):
                        with st.expander(f"🔴 Fraud Ring {i+1} - Risk Score: {ring['fraud_score']:.2f}"):
                            st.write(f"**Size:** {ring['size']} entities")
                            st.write(f"**Members:** {', '.join(ring['members'][:10])}")
                            if len(ring['members']) > 10:
                                st.write(f"... and {len(ring['members']) - 10} more")
                            
                            # Recommended actions
                            st.subheader("🎯 Recommended Actions")
                            st.write("• Investigate all members simultaneously")
                            st.write("• Block suspicious transactions")
                            st.write("• Monitor for new connections")
                            st.write("• Coordinate with other financial institutions")
                else:
                    st.info("✅ No significant fraud rings detected")
    
    def intelligence_tab(self):
        """System intelligence and statistics"""
        st.header("📈 System Intelligence Dashboard")
        
        # Model information
        if st.session_state.detector.is_trained:
            st.success("🧠 **Advanced Model Status:** Active")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("🎯 Model Capabilities")
                st.write("✅ Behavioral Analysis")
                st.write("✅ Merchant Risk Profiling")
                st.write("✅ Device Fingerprinting")
                st.write("✅ Transaction Velocity Analysis")
                st.write("✅ Fraud Ring Detection")
                st.write("✅ Geolocation Analysis")
                st.write("✅ Rule-based Filtering")
                st.write("✅ Anomaly Detection")
            
            with col2:
                st.subheader("📊 Feature Categories")
                feature_categories = {
                    "Behavioral Features": 8,
                    "Merchant Features": 4,
                    "Device Features": 3,
                    "Velocity Features": 3,
                    "Location Features": 2,
                    "Time Features": 5,
                    "Amount Features": 4,
                    "Rule Features": 1
                }
                
                fig = px.bar(
                    x=list(feature_categories.keys()),
                    y=list(feature_categories.values()),
                    title="Features by Category"
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("⚠️ **Model Status:** Not Trained")
            st.info("Use the sidebar to train the advanced model")
        
        # System statistics
        st.subheader("📈 System Statistics")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Features", "30+")
        with col2:
            st.metric("Detection Methods", "3")
        with col3:
            st.metric("Analysis Types", "4")

def main():
    interface = AdvancedFraudInterface()
    interface.main()

if __name__ == "__main__":
    main()
