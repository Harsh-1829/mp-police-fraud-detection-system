"""
Get valid transaction IDs from different customers for testing
"""

import sqlite3

def get_diverse_transaction_ids():
    """Get transaction IDs from multiple customers"""
    conn = sqlite3.connect('fake_bank.db')
    cursor = conn.cursor()
    
    # Get transaction IDs from different customers
    cursor.execute('''
        SELECT transaction_id, customer_id, amount, location 
        FROM bank_transactions 
        WHERE customer_id IN ('CUST_0001', 'CUST_0002', 'CUST_0003', 'CUST_0004', 'CUST_0005')
        ORDER BY customer_id, transaction_id 
        LIMIT 25
    ''')
    
    transactions = cursor.fetchall()
    conn.close()
    
    print("=== 25 VALID TRANSACTION IDs FROM DIFFERENT CUSTOMERS ===")
    print("Format: Transaction_ID | Customer | Amount | Location")
    print("=" * 70)
    
    for i, (txn_id, cust_id, amount, location) in enumerate(transactions, 1):
        print(f"{i:2d}. {txn_id} | {cust_id} | Rs.{amount:,.2f} | {location}")
    
    print("\n=== COPY THESE TRANSACTION IDs FOR TESTING ===")
    for txn_id, _, _, _ in transactions:
        print(txn_id)

if __name__ == "__main__":
    get_diverse_transaction_ids()
