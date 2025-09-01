# MP Police Fraud Detection System - Quick Start

## 🚀 How to Run the System

### Option 1: Simple Python Script (Recommended)
```bash
python run_system.py
```

### Option 2: Manual Start
1. **Start Bank API:**
   ```bash
   python fake_bank_api.py
   ```

2. **Start Police Dashboard:**
   ```bash
   python -m streamlit run mp_police_dashboard.py
   ```

## 🔐 Login Credentials
- **Username:** `admin`
- **Password:** `police123`

## 🎯 Access URLs
- **Bank API:** http://localhost:8001
- **Police Dashboard:** http://localhost:8501

## 📋 Sample Transaction IDs for Testing
```
TXN_CUST_0001_001
TXN_CUST_0001_015
TXN_CUST_0001_020
TXN_CUST_0001_005
TXN_CUST_0001_010
```

## 🔍 How to Use
1. Open the Police Dashboard in your browser
2. Login with the credentials above
3. Go to "Transaction Investigation" page
4. Enter any transaction ID from the list above
5. Click "Start Investigation"
6. View the complete fraud analysis

## ✨ New Features
- **Modern Futuristic UI:** Dark theme with neon blue/cyan accents
- **Glass Morphism Design:** Transparent layered elements
- **Dynamic Animations:** Floating elements and scanning effects
- **Backend Database:** All investigation data stored securely (not visible on website)
- **Enhanced Security:** Admin login system for police executives

## 🛠️ Troubleshooting
- If ports are already in use, close existing processes and restart
- Make sure all Python dependencies are installed: `pip install -r requirements.txt`
- The system creates SQLite databases automatically on first run
