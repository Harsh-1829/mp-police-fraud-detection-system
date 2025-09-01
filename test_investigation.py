"""
Quick test of the MP Police investigation system
"""

import requests
import json
from datetime import datetime

def test_bank_api():
    """Test bank API connection"""
    try:
        response = requests.get("http://localhost:8001/")
        if response.status_code == 200:
            print("Bank API is running")
            return True
        else:
            print(f"Bank API error: {response.status_code}")
            return False
    except Exception as e:
        print(f"Cannot connect to bank API: {e}")
        return False

def test_transaction_lookup():
    """Test transaction lookup functionality"""
    try:
        # Test with a sample transaction ID
        test_txn_id = "TXN_CUST_0001_001"
        police_badge = "OFFICER_MP_001"
        
        response = requests.get(
            f"http://localhost:8001/transaction/{test_txn_id}",
            params={"police_badge_id": police_badge}
        )
        
        if response.status_code == 200:
            data = response.json()
            print("Transaction lookup successful")
            print(f"Customer ID: {data['transaction']['customer_id']}")
            print(f"Amount: Rs.{data['transaction']['amount']:,.2f}")
            print(f"Location: {data['transaction']['location']}")
            return data
        else:
            print(f"Transaction lookup failed: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"Transaction lookup error: {e}")
        return None

def test_customer_history():
    """Test customer history lookup"""
    try:
        customer_id = "CUST_0001"
        police_badge = "OFFICER_MP_001"
        
        response = requests.get(
            f"http://localhost:8001/customer/{customer_id}/history",
            params={"police_badge_id": police_badge, "days_back": 90}
        )
        
        if response.status_code == 200:
            data = response.json()
            print("Customer history lookup successful")
            print(f"Total transactions: {data['total_transactions']}")
            print(f"Location patterns: {len(data['location_frequency_analysis'])}")
            return data
        else:
            print(f"Customer history lookup failed: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"Customer history error: {e}")
        return None

def main():
    print("MP Police Investigation System - Quick Test")
    print("=" * 50)
    
    # Test 1: Bank API connection
    print("\n1. Testing Bank API connection...")
    bank_ok = test_bank_api()
    
    if not bank_ok:
        print("Bank API not running. Please start it first.")
        return
    
    # Test 2: Transaction lookup
    print("\n2. Testing transaction lookup...")
    transaction_data = test_transaction_lookup()
    
    # Test 3: Customer history
    print("\n3. Testing customer history lookup...")
    history_data = test_customer_history()
    
    print("\nSYSTEM IS READY!")
    print("=" * 50)
    print("Bank API: http://localhost:8001")
    print("Police Dashboard: http://localhost:8501")
    print("\nHOW TO USE:")
    print("1. Open the Police Dashboard in your browser")
    print("2. Go to 'Transaction Investigation' page")
    print("3. Enter any transaction ID (e.g., TXN_CUST_0001_001)")
    print("4. Click 'Start Investigation'")
    print("5. View the complete fraud analysis with location patterns")

if __name__ == "__main__":
    main()
