import sqlite3

# Fix database schema
conn = sqlite3.connect('mp_police_admin.db')
cursor = conn.cursor()

# Drop and recreate table with correct schema
cursor.execute('DROP TABLE IF EXISTS investigation_cases')

cursor.execute('''
CREATE TABLE investigation_cases (
    case_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    customer_id TEXT,
    investigating_officer TEXT,
    case_status TEXT DEFAULT 'OPEN',
    priority_level TEXT DEFAULT 'MEDIUM',
    risk_assessment TEXT,
    fraud_probability REAL,
    case_opened_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    case_closed_date TIMESTAMP,
    case_notes TEXT,
    evidence_data TEXT,
    investigation_data TEXT,
    recommended_action TEXT,
    investigation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

conn.commit()
conn.close()
print('Database schema fixed successfully!')
