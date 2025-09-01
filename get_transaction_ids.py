"""
Get valid transaction IDs from the bank database for testing
"""

import sqlite3

def get_transaction_ids():
    """Get transaction IDs from different customers"""
    conn = sqlite3.connect('fake_bank.db')
    cursor = conn.cursor()
    
    # Get transaction IDs from multiple customers
    cursor.execute('''
        SELECT transaction_id, customer_id, amount, location 
        FROM bank_transactions 
        ORDER BY customer_id, transaction_id 
        LIMIT 30
    ''')
    
    transactions = cursor.fetchall()
    conn.close()
    
    print("=== VALID TRANSACTION IDs FOR TESTING ===")
    print("Format: Transaction_ID | Customer | Amount | Location")
    print("=" * 60)
    
    for i, (txn_id, cust_id, amount, location) in enumerate(transactions, 1):
        print(f"{i:2d}. {txn_id} | {cust_id} | Rs.{amount:,.2f} | {location}")
    
    print("\n=== COPY THESE TRANSACTION IDs FOR TESTING ===")
    for i, (txn_id, _, _, _) in enumerate(transactions[:20], 1):
        print(f"{txn_id}")

if __name__ == "__main__":
    get_transaction_ids()
