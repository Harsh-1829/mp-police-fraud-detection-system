"""
View Investigation Database Data - Python Script
Shows all stored investigation data from the backend database
"""

import sqlite3
import pandas as pd
import json
from datetime import datetime

def view_fraud_investigation_data():
    """View all data from the fraud investigation database"""
    
    try:
        conn = sqlite3.connect('fraud_investigation.db')
        
        print("=" * 80)
        print("MP POLICE FRAUD INVESTIGATION DATABASE VIEWER")
        print("=" * 80)
        
        # Check if database exists and has data
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        if not tables:
            print("❌ No tables found. Run some investigations first to populate the database.")
            return
        
        print(f"Found {len(tables)} tables in fraud investigation database")
        
        # 1. View Fraud Investigations
        print("\n" + "=" * 50)
        print("1. FRAUD INVESTIGATIONS")
        print("=" * 50)
        
        try:
            investigations_df = pd.read_sql_query("""
                SELECT investigation_id, transaction_id, customer_id, investigating_officer,
                       fraud_probability, risk_level, recommended_action, investigation_date
                FROM fraud_investigations 
                ORDER BY investigation_date DESC
            """, conn)
            
            if len(investigations_df) > 0:
                print(f"Total Investigations: {len(investigations_df)}")
                print(investigations_df.to_string(index=False))
            else:
                print("No investigations found. Run some investigations first.")
        except Exception as e:
            print(f"Table not found or empty: {e}")
        
        # 2. View Customer Risk Profiles
        print("\n" + "=" * 50)
        print("2. CUSTOMER RISK PROFILES")
        print("=" * 50)
        
        try:
            risk_profiles_df = pd.read_sql_query("""
                SELECT customer_id, risk_score, risk_category, transaction_count,
                       total_amount, avg_transaction_amount, last_updated
                FROM customer_risk_profiles 
                ORDER BY risk_score DESC
            """, conn)
            
            if len(risk_profiles_df) > 0:
                print(f"Total Customer Profiles: {len(risk_profiles_df)}")
                print(risk_profiles_df.to_string(index=False))
            else:
                print("No customer risk profiles found.")
        except Exception as e:
            print(f"Table not found or empty: {e}")
        
        # 3. View Investigation Timeline
        print("\n" + "=" * 50)
        print("3. INVESTIGATION TIMELINE (Last 10 Events)")
        print("=" * 50)
        
        try:
            timeline_df = pd.read_sql_query("""
                SELECT event_type, event_description, officer_badge, event_timestamp
                FROM investigation_timeline 
                ORDER BY event_timestamp DESC 
                LIMIT 10
            """, conn)
            
            if len(timeline_df) > 0:
                print(f"Recent Events: {len(timeline_df)}")
                print(timeline_df.to_string(index=False))
            else:
                print("No timeline events found.")
        except Exception as e:
            print(f"Table not found or empty: {e}")
        
        # 4. View Transaction Analysis Cache
        print("\n" + "=" * 50)
        print("4. TRANSACTION ANALYSIS CACHE")
        print("=" * 50)
        
        try:
            cache_df = pd.read_sql_query("""
                SELECT transaction_id, customer_id, amount, location, cached_at
                FROM transaction_analysis_cache 
                ORDER BY cached_at DESC 
                LIMIT 10
            """, conn)
            
            if len(cache_df) > 0:
                print(f"Cached Analyses: {len(cache_df)}")
                print(cache_df.to_string(index=False))
            else:
                print("No cached analyses found.")
        except Exception as e:
            print(f"Table not found or empty: {e}")
        
        conn.close()
        
    except Exception as e:
        print(f"Error accessing fraud investigation database: {e}")
        print("Make sure to run some investigations first to populate the database.")

def view_admin_database():
    """View admin database data"""
    
    try:
        conn = sqlite3.connect('mp_police_admin.db')
        
        print("\n" + "=" * 80)
        print("MP POLICE ADMIN DATABASE VIEWER")
        print("=" * 80)
        
        # View admin users
        print("\n1. ADMIN USERS")
        print("-" * 30)
        admin_df = pd.read_sql_query("SELECT user_id, username, full_name, rank, access_level, created_at FROM admin_users", conn)
        print(admin_df.to_string(index=False))
        
        # View system logs
        print("\n2. RECENT SYSTEM LOGS (Last 10)")
        print("-" * 40)
        logs_df = pd.read_sql_query("""
            SELECT user_id, activity_type, description, timestamp 
            FROM system_logs 
            ORDER BY timestamp DESC 
            LIMIT 10
        """, conn)
        print(logs_df.to_string(index=False))
        
        # View investigation cases
        print("\n3. INVESTIGATION CASES")
        print("-" * 30)
        cases_df = pd.read_sql_query("""
            SELECT case_id, transaction_id, customer_id, investigating_officer, 
                   risk_assessment, case_status, case_opened_date 
            FROM investigation_cases 
            ORDER BY case_opened_date DESC 
            LIMIT 10
        """, conn)
        print(cases_df.to_string(index=False))
        
        conn.close()
        
    except Exception as e:
        print(f"Error accessing admin database: {e}")

def view_bank_database():
    """View bank database sample data"""
    
    try:
        conn = sqlite3.connect('fake_bank.db')
        
        print("\n" + "=" * 80)
        print("BANK DATABASE SAMPLE DATA")
        print("=" * 80)
        
        # Sample transactions
        print("\n1. SAMPLE TRANSACTIONS (First 10)")
        print("-" * 40)
        transactions_df = pd.read_sql_query("""
            SELECT transaction_id, customer_id, amount, location, merchant_name, timestamp 
            FROM bank_transactions 
            ORDER BY timestamp DESC 
            LIMIT 10
        """, conn)
        print(transactions_df.to_string(index=False))
        
        # Sample customers
        print("\n2. SAMPLE CUSTOMERS (First 5)")
        print("-" * 35)
        customers_df = pd.read_sql_query("""
            SELECT customer_id, name, account_number, phone, email, risk_score 
            FROM customers 
            LIMIT 5
        """, conn)
        print(customers_df.to_string(index=False))
        
        conn.close()
        
    except Exception as e:
        print(f"Error accessing bank database: {e}")

def main():
    """Main function to view all database data"""
    print("MP POLICE FRAUD DETECTION SYSTEM - DATABASE VIEWER")
    print("=" * 80)
    print("This script shows all stored investigation data from your databases")
    print("=" * 80)
    
    # View fraud investigation database (main backend data)
    view_fraud_investigation_data()
    
    # View admin database
    view_admin_database()
    
    # View bank database sample
    view_bank_database()
    
    print("\n" + "=" * 80)
    print("DATABASE VIEWING COMPLETE")
    print("=" * 80)
    print("\nTO VIEW IN DB BROWSER:")
    print("1. Download DB Browser for SQLite: https://sqlitebrowser.org/dl/")
    print("2. Open fraud_investigation.db to see all investigation data")
    print("3. Browse the 'fraud_investigations' table for complete records")
    print("\nTO POPULATE DATABASE:")
    print("1. Run the police dashboard: python -m streamlit run mp_police_dashboard.py")
    print("2. Login and perform some investigations")
    print("3. Run this script again to see the stored data")

if __name__ == "__main__":
    main()
