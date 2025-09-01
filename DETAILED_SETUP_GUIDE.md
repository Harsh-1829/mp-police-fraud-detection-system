# MP Police Fraud Detection System - Complete Setup Guide

## 📋 Prerequisites

### 1. Python Installation
- **Python 3.8+** required
- Check version: `python --version`

### 2. Required Dependencies
Install all dependencies:
```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install streamlit fastapi uvicorn pandas numpy scikit-learn plotly requests sqlite3 hashlib uuid datetime json
```

## 🚀 Step-by-Step System Startup

### Method 1: Automated Start (Easiest)
```bash
cd c:\Users\harsh\OneDrive\Desktop\Hackathon2025
python run_system.py
```

### Method 2: Manual Start
1. **Open Command Prompt/PowerShell**
2. **Navigate to project directory:**
   ```bash
   cd c:\Users\harsh\OneDrive\Desktop\Hackathon2025
   ```

3. **Start Bank API (Terminal 1):**
   ```bash
   python fake_bank_api.py
   ```
   - Should show: "Starting MP Bank API for Police Investigation..."
   - Runs on: http://localhost:8001

4. **Start Police Dashboard (Terminal 2):**
   ```bash
   python -m streamlit run mp_police_dashboard.py
   ```
   - Should show: "You can now view your Streamlit app in your browser"
   - Runs on: http://localhost:8501

## 🔐 System Access

### Login Credentials
- **URL:** http://localhost:8501
- **Username:** `admin`
- **Password:** `police123`

### Alternative Admin Users
```
Username: commissioner | Password: mp_police_2024
Username: deputy_commissioner | Password: mp_deputy_2024
Username: inspector | Password: mp_inspector_2024
```

## 🎯 How to Use the System

### 1. Single Transaction Investigation
1. Login to dashboard
2. Go to **"Transaction Investigation"**
3. Select **"Single Transaction"**
4. Enter transaction ID (e.g., `TXN_CUST_0001_001`)
5. Click **"Start Investigation"**
6. View comprehensive fraud analysis

### 2. Bulk Investigation
1. Go to **"Transaction Investigation"**
2. Select **"Bulk Investigation"**
3. Upload CSV file with `transaction_id` column
4. Click **"Start Bulk Investigation"**
5. Download investigation report

### 3. System Analytics
1. Go to **"Analytics"** page
2. View investigation statistics
3. Monitor risk level distribution
4. Track investigation timeline

## 📊 Sample Transaction IDs for Testing
```
TXN_CUST_0001_001 - Rs.14,533.19 - Delhi
TXN_CUST_0001_015 - Rs.36,845.90 - Kanpur
TXN_CUST_0001_020 - Rs.46,246.22 - Kanpur
TXN_CUST_0001_005 - Rs.40,577.48 - Delhi
TXN_CUST_0001_010 - Rs.46,243.57 - Kanpur
TXN_CUST_0001_003 - Rs.34,790.75 - Kanpur
TXN_CUST_0001_016 - Rs.41,712.49 - Chennai
TXN_CUST_0001_021 - Rs.46,310.21 - Delhi
TXN_CUST_0001_009 - Rs.46,219.17 - Chennai
TXN_CUST_0001_024 - Rs.259.25 - Kanpur
```

## 🛠️ Troubleshooting

### Common Issues

#### 1. Port Already in Use
```
Error: [Errno 10048] error while attempting to bind on address
```
**Solution:** Kill existing processes:
```bash
# Find and kill processes using ports
netstat -ano | findstr :8001
netstat -ano | findstr :8501
taskkill /PID <process_id> /F
```

#### 2. Module Not Found
```
ModuleNotFoundError: No module named 'streamlit'
```
**Solution:** Install dependencies:
```bash
pip install streamlit
```

#### 3. Database Errors
```
sqlite3.OperationalError: database is locked
```
**Solution:** Close all dashboard instances and restart

#### 4. Unicode Encoding Errors
All Unicode issues have been fixed in the latest version.

## 🔧 System Architecture

### Components
1. **Bank API** (`fake_bank_api.py`) - Port 8001
2. **Police Dashboard** (`mp_police_dashboard.py`) - Port 8501
3. **Investigation System** (`police_investigation_system.py`)
4. **Admin Database** (`admin_database.py`)
5. **Backend Fraud Database** (`fraud_investigation_database.py`)

### Databases Created
- `fake_bank.db` - Bank transaction data
- `mp_police_admin.db` - Admin users and system logs
- `fraud_investigation.db` - Investigation data (backend only)
- `police_investigations.db` - Case management
- `location_fraud.db` - Location analysis data

## 📈 Features
- ✅ Single transaction investigation
- ✅ Bulk CSV investigation
- ✅ Real-time fraud detection
- ✅ Location-based risk analysis
- ✅ Customer behavioral profiling
- ✅ Admin login system
- ✅ Modern futuristic UI/UX
- ✅ Backend data storage
- ✅ Investigation analytics
- ✅ Case management
