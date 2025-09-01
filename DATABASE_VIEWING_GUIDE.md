# Database Viewing Guide - MP Police Fraud Detection System

## 📊 Databases in Your System

Your system creates **5 SQLite databases** that store different types of data:

### 1. **fraud_investigation.db** (Backend - Main Investigation Data)
- **Location:** `c:\Users\harsh\OneDrive\Desktop\Hackathon2025\fraud_investigation.db`
- **Purpose:** Stores all investigation data (not visible on website)
- **Tables:**
  - `fraud_investigations` - Complete investigation records
  - `fraud_patterns` - Detected fraud patterns
  - `transaction_analysis_cache` - Cached analysis results
  - `investigation_alerts` - System alerts
  - `fraud_rings` - Fraud ring detection data
  - `investigation_timeline` - Investigation events
  - `customer_risk_profiles` - Customer risk assessments

### 2. **mp_police_admin.db** (Admin System)
- **Location:** `c:\Users\harsh\OneDrive\Desktop\Hackathon2025\mp_police_admin.db`
- **Purpose:** Admin users and system logs
- **Tables:**
  - `admin_users` - Police officer accounts
  - `investigation_cases` - Case management
  - `system_logs` - System activity logs

### 3. **fake_bank.db** (Bank Data)
- **Location:** `c:\Users\harsh\OneDrive\Desktop\Hackathon2025\fake_bank.db`
- **Purpose:** Simulated bank transaction data
- **Tables:**
  - `bank_transactions` - All bank transactions
  - `customers` - Customer profiles

### 4. **police_investigations.db** (Case Tracking)
- **Location:** `c:\Users\harsh\OneDrive\Desktop\Hackathon2025\police_investigations.db`
- **Purpose:** Police case tracking
- **Tables:**
  - `investigation_cases` - Investigation cases
  - `transaction_investigations` - Transaction analysis

### 5. **location_fraud.db** (Location Analysis)
- **Location:** `c:\Users\harsh\OneDrive\Desktop\Hackathon2025\location_fraud.db`
- **Purpose:** Location-based fraud detection
- **Tables:**
  - `customer_locations` - Customer location patterns

## 🔍 How to View Database Contents

### Option 1: DB Browser for SQLite (Recommended)

#### Download & Install
1. **Download:** https://sqlitebrowser.org/dl/
2. **Install:** Run the installer
3. **Open:** Launch "DB Browser for SQLite"

#### View Investigation Data
1. **Open Database:**
   - Click "Open Database"
   - Navigate to: `c:\Users\harsh\OneDrive\Desktop\Hackathon2025\fraud_investigation.db`
   - Click "Open"

2. **Browse Tables:**
   - Click "Browse Data" tab
   - Select table from dropdown (e.g., `fraud_investigations`)
   - View all investigation records

3. **Key Tables to Check:**
   - **`fraud_investigations`** - All investigation results
   - **`customer_risk_profiles`** - Customer risk assessments
   - **`investigation_timeline`** - Investigation events
   - **`fraud_patterns`** - Detected patterns

### Option 2: Python Script to View Data

Create this script to view investigation data:

```python
import sqlite3
import pandas as pd
import json

def view_investigation_data():
    # Connect to fraud investigation database
    conn = sqlite3.connect('fraud_investigation.db')
    
    # View all investigations
    print("=== FRAUD INVESTIGATIONS ===")
    investigations = pd.read_sql_query("SELECT * FROM fraud_investigations ORDER BY investigation_date DESC", conn)
    print(investigations.to_string())
    
    # View customer risk profiles
    print("\n=== CUSTOMER RISK PROFILES ===")
    risk_profiles = pd.read_sql_query("SELECT * FROM customer_risk_profiles ORDER BY risk_score DESC", conn)
    print(risk_profiles.to_string())
    
    # View investigation timeline
    print("\n=== INVESTIGATION TIMELINE ===")
    timeline = pd.read_sql_query("SELECT * FROM investigation_timeline ORDER BY event_timestamp DESC LIMIT 20", conn)
    print(timeline.to_string())
    
    conn.close()

if __name__ == "__main__":
    view_investigation_data()
```

### Option 3: SQL Queries

#### Connect via Command Line
```bash
sqlite3 fraud_investigation.db
```

#### Useful SQL Queries
```sql
-- View all investigations
SELECT investigation_id, transaction_id, customer_id, risk_level, fraud_probability, investigation_date 
FROM fraud_investigations 
ORDER BY investigation_date DESC;

-- View high-risk cases
SELECT * FROM fraud_investigations 
WHERE risk_level IN ('CRITICAL', 'HIGH') 
ORDER BY fraud_probability DESC;

-- View customer risk profiles
SELECT customer_id, risk_score, risk_category, transaction_count, total_amount 
FROM customer_risk_profiles 
ORDER BY risk_score DESC;

-- View investigation timeline
SELECT event_type, event_description, officer_badge, event_timestamp 
FROM investigation_timeline 
ORDER BY event_timestamp DESC 
LIMIT 20;

-- Count investigations by risk level
SELECT risk_level, COUNT(*) as count 
FROM fraud_investigations 
GROUP BY risk_level;
```

## 📈 What Data Gets Stored

### When You Run an Investigation:
1. **Main Investigation Record** - Stored in `fraud_investigations` table
2. **Customer Risk Profile** - Updated in `customer_risk_profiles` table
3. **Transaction Analysis Cache** - Stored in `transaction_analysis_cache` table
4. **Investigation Timeline** - Events logged in `investigation_timeline` table
5. **Admin Logs** - Activity logged in `mp_police_admin.db`

### Investigation Data Fields:
- Transaction ID, Customer ID, Officer Badge
- Fraud probability, Risk level, ML scores
- Location risk, Behavioral scores
- Recommended actions, Case notes
- Complete evidence package (JSON)
- Investigation timestamps

## 🎯 Viewing Investigation Results

### After Running Investigations:
1. **Open DB Browser for SQLite**
2. **Load:** `fraud_investigation.db`
3. **Browse Data** → `fraud_investigations` table
4. **View columns:**
   - `investigation_id` - Unique investigation ID
   - `transaction_id` - Transaction being investigated
   - `customer_id` - Customer involved
   - `fraud_probability` - AI fraud score
   - `risk_level` - CRITICAL/HIGH/MEDIUM/LOW
   - `evidence_data` - Complete evidence (JSON format)
   - `investigation_date` - When investigation was performed

### JSON Evidence Data Contains:
- Transaction details (amount, location, merchant)
- Customer profile (name, account info, risk score)
- Location frequency analysis
- AI fraud assessment results
- Historical transaction patterns

## 🔧 Database Management

### Backup Databases
```bash
copy fraud_investigation.db fraud_investigation_backup.db
copy mp_police_admin.db mp_police_admin_backup.db
```

### Reset Databases (if needed)
```bash
del fraud_investigation.db
del mp_police_admin.db
python admin_database.py
```

## 📱 Real-Time Monitoring

The databases update in real-time as you:
- Run investigations through the dashboard
- Perform bulk investigations
- Login/logout of the system
- Generate analytics reports

All investigation data is automatically stored in the backend database without being visible on the website interface.
