"""
Police Investigation Dashboard for Suspicious Transaction Detection
Streamlit web interface for law enforcement officers
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import json
from datetime import datetime, timedelta
import sqlite3
import numpy as np

# Configure page
st.set_page_config(
    page_title="Police Financial Crime Detection",
    page_icon="🚔",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for police theme
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .alert-high {
        background-color: #ff4444;
        color: white;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .alert-medium {
        background-color: #ffaa00;
        color: white;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .alert-low {
        background-color: #00aa44;
        color: white;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)

# API Configuration
API_BASE_URL = "http://localhost:8000"

def call_api(endpoint, data=None):
    """Make API calls to backend"""
    try:
        if data:
            response = requests.post(f"{API_BASE_URL}{endpoint}", json=data)
        else:
            response = requests.get(f"{API_BASE_URL}{endpoint}")
        return response.json()
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def load_database_data():
    """Load data from SQLite database"""
    try:
        conn = sqlite3.connect('police_alerts.db')
        
        # Get recent alerts
        alerts_df = pd.read_sql_query("""
            SELECT * FROM alerts 
            ORDER BY created_at DESC 
            LIMIT 100
        """, conn)
        
        # Get transaction logs
        transactions_df = pd.read_sql_query("""
            SELECT * FROM transactions_log 
            ORDER BY processed_at DESC 
            LIMIT 1000
        """, conn)
        
        conn.close()
        return alerts_df, transactions_df
    except Exception as e:
        st.error(f"Database Error: {str(e)}")
        return pd.DataFrame(), pd.DataFrame()

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🚔 POLICE FINANCIAL CRIME DETECTION SYSTEM</h1>
        <p>Real-time AI-powered suspicious transaction monitoring for law enforcement</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar
    st.sidebar.title("🔍 Investigation Tools")
    
    # Navigation
    page = st.sidebar.selectbox(
        "Select Operation",
        ["🏠 Dashboard", "🔍 Transaction Analysis", "⚠️ Alert Management", "📊 Reports", "📤 Upload Data", "🧪 Test Detection"]
    )

    if page == "🏠 Dashboard":
        dashboard_page()
    elif page == "🔍 Transaction Analysis":
        analysis_page()
    elif page == "⚠️ Alert Management":
        alerts_page()
    elif page == "📊 Reports":
        reports_page()
    elif page == "📤 Upload Data":
        upload_data_page()
    elif page == "🧪 Test Detection":
        test_detection_page()

def dashboard_page():
    """Main dashboard with overview"""
    st.header("📊 Real-time Crime Detection Dashboard")
    
    # Get system status
    status = call_api("/status")
    if status:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("High Risk Alerts", status.get('high_risk_alerts', 0), delta="🚨")
        with col2:
            st.metric("Medium Risk Alerts", status.get('medium_risk_alerts', 0), delta="⚠️")
        with col3:
            st.metric("Pending Investigations", status.get('pending_investigations', 0))
        with col4:
            st.metric("Daily Transactions", status.get('daily_transactions_processed', 0))

    # Load recent data
    alerts_df, transactions_df = load_database_data()
    
    if not alerts_df.empty:
        st.subheader("🚨 Recent High-Priority Alerts")
        
        # Filter high-risk alerts
        high_risk = alerts_df[alerts_df['risk_level'] == 'HIGH'].head(5)
        
        for _, alert in high_risk.iterrows():
            with st.expander(f"🚨 Alert #{alert['id']} - Transaction {alert['transaction_id']}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Risk Score:** {alert['fraud_probability']:.2%}")
                    st.write(f"**Amount:** ${alert.get('amount', 'N/A')}")
                    st.write(f"**Status:** {alert['status']}")
                with col2:
                    st.write(f"**Created:** {alert['created_at']}")
                    st.write(f"**Officer:** {alert.get('assigned_officer', 'Unassigned')}")
                    
                if st.button(f"Investigate Alert #{alert['id']}", key=f"inv_{alert['id']}"):
                    st.success("Investigation started! Officer notified.")

def analysis_page():
    """Transaction analysis page"""
    st.header("🔍 Transaction Analysis")
    
    st.subheader("Analyze Single Transaction")
    
    with st.form("transaction_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            transaction_id = st.text_input("Transaction ID", "TXN_" + str(np.random.randint(100000, 999999)))
            customer_id = st.text_input("Customer ID", "CUST_" + str(np.random.randint(1000, 9999)))
            amount = st.number_input("Amount ($)", min_value=0.01, value=1500.00)
            location = st.text_input("Location", "New York, NY")
        
        with col2:
            merchant_category = st.selectbox("Merchant Category", 
                ["grocery_stores", "gas_stations", "restaurants", "online_retail", 
                 "atm_withdrawal", "wire_transfer", "crypto_exchange"])
            payment_channel = st.selectbox("Payment Channel", 
                ["online", "in_store", "mobile_app", "atm", "phone"])
            device_id = st.text_input("Device ID", "DEV_" + str(np.random.randint(10000, 99999)))
        
        submitted = st.form_submit_button("🔍 Analyze Transaction")
        
        if submitted:
            # Prepare transaction data
            transaction_data = {
                "transaction_id": transaction_id,
                "customer_id": customer_id,
                "amount": amount,
                "merchant_category": merchant_category,
                "location": location,
                "payment_channel": payment_channel,
                "device_id": device_id,
                "timestamp": datetime.now().isoformat()
            }
            
            # Call API
            result = call_api("/analyze", transaction_data)
            
            if result:
                st.success("✅ Analysis Complete!")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    risk_color = "🔴" if result['risk_level'] == 'HIGH' else "🟡" if result['risk_level'] == 'MEDIUM' else "🟢"
                    st.metric("Risk Level", f"{risk_color} {result['risk_level']}")
                
                with col2:
                    st.metric("Fraud Probability", f"{result['fraud_probability']:.2%}")
                
                with col3:
                    st.metric("Recommended Action", result['recommended_action'])
                
                # Explanation
                st.subheader("🧠 AI Explanation")
                for explanation in result.get('explanation', []):
                    st.write(f"• {explanation}")

def alerts_page():
    """Alert management page"""
    st.header("⚠️ Alert Management System")
    
    alerts_df, _ = load_database_data()
    
    if not alerts_df.empty:
        # Filter options
        col1, col2, col3 = st.columns(3)
        with col1:
            risk_filter = st.selectbox("Filter by Risk", ["ALL", "HIGH", "MEDIUM", "LOW"])
        with col2:
            status_filter = st.selectbox("Filter by Status", ["ALL", "PENDING", "INVESTIGATING", "RESOLVED", "FALSE_POSITIVE"])
        with col3:
            officer_filter = st.selectbox("Filter by Officer", ["ALL"] + list(alerts_df['assigned_officer'].dropna().unique()))
        
        # Apply filters
        filtered_df = alerts_df.copy()
        if risk_filter != "ALL":
            filtered_df = filtered_df[filtered_df['risk_level'] == risk_filter]
        if status_filter != "ALL":
            filtered_df = filtered_df[filtered_df['status'] == status_filter]
        if officer_filter != "ALL":
            filtered_df = filtered_df[filtered_df['assigned_officer'] == officer_filter]
        
        # Display alerts
        st.subheader(f"📋 Alerts ({len(filtered_df)} found)")
        
        for _, alert in filtered_df.head(20).iterrows():
            risk_class = f"alert-{alert['risk_level'].lower()}"
            
            with st.container():
                st.markdown(f"""
                <div class="{risk_class}">
                    <strong>Alert #{alert['id']}</strong> | 
                    Transaction: {alert['transaction_id']} | 
                    Risk: {alert['fraud_probability']:.2%} | 
                    Status: {alert['status']} | 
                    Officer: {alert.get('assigned_officer', 'Unassigned')}
                </div>
                """, unsafe_allow_html=True)
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    if st.button("Assign to Me", key=f"assign_{alert['id']}"):
                        st.success("Alert assigned!")
                with col2:
                    if st.button("Mark Investigating", key=f"investigate_{alert['id']}"):
                        st.info("Status updated to investigating")
                with col3:
                    if st.button("Resolve", key=f"resolve_{alert['id']}"):
                        st.success("Alert resolved!")
                with col4:
                    if st.button("False Positive", key=f"false_{alert['id']}"):
                        st.warning("Marked as false positive")
    else:
        st.info("No alerts found in the database.")

def reports_page():
    """Reports and analytics page"""
    st.header("📊 Crime Analytics & Reports")
    
    alerts_df, transactions_df = load_database_data()
    
    if not alerts_df.empty:
        # Summary statistics
        st.subheader("📈 Summary Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Alerts", len(alerts_df))
        with col2:
            high_risk_count = len(alerts_df[alerts_df['risk_level'] == 'HIGH'])
            st.metric("High Risk Cases", high_risk_count)
        with col3:
            resolved_count = len(alerts_df[alerts_df['status'] == 'RESOLVED'])
            st.metric("Resolved Cases", resolved_count)
        with col4:
            if len(alerts_df) > 0:
                resolution_rate = resolved_count / len(alerts_df) * 100
                st.metric("Resolution Rate", f"{resolution_rate:.1f}%")
        
        # Risk level distribution
        st.subheader("🎯 Risk Level Distribution")
        risk_counts = alerts_df['risk_level'].value_counts()
        fig_pie = px.pie(values=risk_counts.values, names=risk_counts.index, 
                        title="Alert Distribution by Risk Level")
        st.plotly_chart(fig_pie, use_container_width=True)
        
        # Timeline analysis
        if 'created_at' in alerts_df.columns:
            st.subheader("📅 Alert Timeline")
            alerts_df['date'] = pd.to_datetime(alerts_df['created_at']).dt.date
            daily_alerts = alerts_df.groupby('date').size().reset_index(name='count')
            
            fig_timeline = px.line(daily_alerts, x='date', y='count', 
                                 title="Daily Alert Volume")
            st.plotly_chart(fig_timeline, use_container_width=True)

def test_detection_page():
    """Test the fraud detection system"""
    st.header("🧪 Test Fraud Detection System")
    
    st.info("Use this page to test the AI fraud detection with sample transactions")
    
    # Predefined test cases
    test_cases = {
        "Normal Transaction": {
            "amount": 45.67,
            "merchant_category": "grocery_stores",
            "location": "New York, NY",
            "payment_channel": "in_store"
        },
        "Suspicious Large Amount": {
            "amount": 9500.00,
            "merchant_category": "wire_transfer",
            "location": "Unknown",
            "payment_channel": "online"
        },
        "Unusual Location": {
            "amount": 1200.00,
            "merchant_category": "atm_withdrawal",
            "location": "Foreign Country",
            "payment_channel": "atm"
        },
        "Crypto Exchange": {
            "amount": 5000.00,
            "merchant_category": "crypto_exchange",
            "location": "Online",
            "payment_channel": "online"
        }
    }
    
    selected_test = st.selectbox("Select Test Case", list(test_cases.keys()))
    
    if st.button("🚀 Run Test"):
        test_data = test_cases[selected_test].copy()
        test_data.update({
            "transaction_id": f"TEST_{np.random.randint(100000, 999999)}",
            "customer_id": f"CUST_TEST_{np.random.randint(1000, 9999)}",
            "device_id": f"DEV_TEST_{np.random.randint(10000, 99999)}",
            "timestamp": datetime.now().isoformat()
        })
        
        result = call_api("/analyze", test_data)
        
        if result:
            st.success("✅ Test Complete!")
            
            col1, col2 = st.columns(2)
            with col1:
                st.json(test_data)
            with col2:
                st.json(result)
            
            # Visual result
            risk_color = "🔴" if result['risk_level'] == 'HIGH' else "🟡" if result['risk_level'] == 'MEDIUM' else "🟢"
            st.markdown(f"""
            ### Result: {risk_color} {result['risk_level']} Risk
            **Fraud Probability:** {result['fraud_probability']:.2%}  
            **Recommended Action:** {result['recommended_action']}
            """)

def upload_data_page():
    """Data upload page for bulk transaction analysis"""
    st.header("📤 Upload Transaction Data")
    
    st.info("Upload CSV files containing transaction data for bulk fraud detection analysis")
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=['csv'],
        help="Upload a CSV file with transaction data. Required columns: transaction_id, customer_id, amount, merchant_category, location, payment_channel, device_id"
    )
    
    if uploaded_file is not None:
        try:
            # Read the uploaded file
            df = pd.read_csv(uploaded_file)
            
            st.success(f"✅ File uploaded successfully! Found {len(df)} transactions")
            
            # Display file preview
            st.subheader("📋 Data Preview")
            st.dataframe(df.head(10))
            
            # Check required columns
            required_cols = ['transaction_id', 'customer_id', 'amount', 'merchant_category', 'location', 'payment_channel', 'device_id']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                st.error(f"❌ Missing required columns: {', '.join(missing_cols)}")
                st.info("Required columns: transaction_id, customer_id, amount, merchant_category, location, payment_channel, device_id")
            else:
                st.success("✅ All required columns found!")
                
                # Analysis options
                col1, col2 = st.columns(2)
                
                with col1:
                    batch_size = st.number_input("Batch Size", min_value=1, max_value=100, value=10)
                
                with col2:
                    risk_threshold = st.selectbox("Alert Threshold", ["HIGH only", "MEDIUM and HIGH", "ALL levels"])
                
                if st.button("🚀 Analyze Transactions", type="primary"):
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    results = []
                    high_risk_count = 0
                    medium_risk_count = 0
                    
                    # Process in batches
                    for i in range(0, len(df), batch_size):
                        batch = df.iloc[i:i+batch_size]
                        
                        for _, row in batch.iterrows():
                            # Prepare transaction data
                            transaction_data = {
                                "transaction_id": str(row['transaction_id']),
                                "customer_id": str(row['customer_id']),
                                "amount": float(row['amount']),
                                "merchant_category": str(row['merchant_category']),
                                "location": str(row['location']),
                                "payment_channel": str(row['payment_channel']),
                                "device_id": str(row['device_id']),
                                "timestamp": datetime.now().isoformat()
                            }
                            
                            # Call API
                            result = call_api("/analyze", transaction_data)
                            
                            if result:
                                results.append({
                                    'Transaction ID': result['transaction_id'],
                                    'Risk Level': result['risk_level'],
                                    'Fraud Probability': f"{result['fraud_probability']:.2%}",
                                    'Recommended Action': result['recommended_action']
                                })
                                
                                if result['risk_level'] == 'HIGH':
                                    high_risk_count += 1
                                elif result['risk_level'] == 'MEDIUM':
                                    medium_risk_count += 1
                        
                        # Update progress
                        progress = min((i + batch_size) / len(df), 1.0)
                        progress_bar.progress(progress)
                        status_text.text(f"Processed {min(i + batch_size, len(df))} of {len(df)} transactions...")
                    
                    # Display results
                    st.success(f"✅ Analysis Complete! Processed {len(df)} transactions")
                    
                    # Summary metrics
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Processed", len(df))
                    with col2:
                        st.metric("High Risk", high_risk_count, delta="🚨")
                    with col3:
                        st.metric("Medium Risk", medium_risk_count, delta="⚠️")
                    with col4:
                        low_risk_count = len(df) - high_risk_count - medium_risk_count
                        st.metric("Low Risk", low_risk_count, delta="✅")
                    
                    # Results table
                    if results:
                        st.subheader("📊 Analysis Results")
                        results_df = pd.DataFrame(results)
                        
                        # Filter based on threshold
                        if risk_threshold == "HIGH only":
                            results_df = results_df[results_df['Risk Level'] == 'HIGH']
                        elif risk_threshold == "MEDIUM and HIGH":
                            results_df = results_df[results_df['Risk Level'].isin(['HIGH', 'MEDIUM'])]
                        
                        st.dataframe(results_df, use_container_width=True)
                        
                        # Download results
                        csv = results_df.to_csv(index=False)
                        st.download_button(
                            label="📥 Download Results CSV",
                            data=csv,
                            file_name=f"fraud_analysis_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv"
                        )
        
        except Exception as e:
            st.error(f"❌ Error processing file: {str(e)}")
    
    # Sample data template
    st.subheader("📝 Sample Data Format")
    sample_data = {
        'transaction_id': ['TXN_001', 'TXN_002', 'TXN_003'],
        'customer_id': ['CUST_001', 'CUST_002', 'CUST_003'],
        'amount': [1500.00, 9500.00, 45.67],
        'merchant_category': ['grocery_stores', 'wire_transfer', 'gas_stations'],
        'location': ['New York, NY', 'Unknown', 'California'],
        'payment_channel': ['in_store', 'online', 'mobile_app'],
        'device_id': ['DEV_001', 'DEV_002', 'DEV_003']
    }
    
    sample_df = pd.DataFrame(sample_data)
    st.dataframe(sample_df)
    
    # Download sample template
    sample_csv = sample_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Sample Template",
        data=sample_csv,
        file_name="transaction_template.csv",
        mime="text/csv"
    )

if __name__ == "__main__":
    main()
