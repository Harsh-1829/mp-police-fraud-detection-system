# MP Police Fraud Detection System - Setup Guide

## Prerequisites
- Python 3.8+ installed on your system
- Command Prompt or PowerShell access
- Internet connection for installing dependencies

## Step-by-Step Setup Instructions

### 1. Install Python Dependencies
Open Command Prompt in the project directory and run:
```cmd
pip install -r requirements.txt
```

### 2. Initialize the Database and Train Models (Optional)
To train ML models and populate the database:
```cmd
python advanced_training.py
```
**Note**: This step is optional. The system works with rule-based fraud detection even without trained models.

### 3. Start the System

#### Option A: Quick Start (Recommended)
Double-click the `start_system.bat` file or run:
```cmd
start_system.bat
```

#### Option B: Manual Start
Open **3 separate Command Prompt windows** and run these commands:

**Window 1 - Bank API:**
```cmd
python fake_bank_api.py
```
Wait for: "Uvicorn running on http://0.0.0.0:8001"

**Window 2 - Police Dashboard:**
```cmd
python -m streamlit run mp_police_dashboard.py --server.headless true
```
Wait for: "You can now view your Streamlit app in your browser"

**Window 3 - Fraud Detection API (Optional):**
```cmd
python api.py
```

### 4. Access the System

1. **Police Dashboard**: Open your browser and go to `http://localhost:8501`
2. **Bank API**: Available at `http://localhost:8001`

## How to Use the Police Dashboard

### Transaction Investigation
1. Go to **"Transaction Investigation"** page
2. Enter a transaction ID (e.g., `TXN_CUST_0001_001`)
3. Click **"Start Investigation"**
4. View the complete fraud analysis

### Sample Transaction IDs to Test
- `TXN_CUST_0001_001`
- `TXN_CUST_0001_015`
- `TXN_CUST_0002_025`
- `TXN_CUST_0003_010`

### Dashboard Features
- **Dashboard**: Overview of fraud statistics
- **Transaction Investigation**: Look up specific transactions
- **Bulk Investigation**: Analyze multiple transactions
- **Alert Management**: View and manage fraud alerts
- **Reports**: Generate investigation reports
- **Data Upload**: Upload transaction data for analysis

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Police        │    │   Bank API      │    │  Fraud Detection│
│   Dashboard     │◄──►│  (Port 8001)    │◄──►│  API (Port 8000)│
│  (Port 8501)    │    │                 │    │   (Optional)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 ▼
                        ┌─────────────────┐
                        │   SQLite        │
                        │   Databases     │
                        └─────────────────┘
```

## Troubleshooting

### Common Issues

1. **Port Already in Use**
   - Kill existing processes: `taskkill /f /im python.exe`
   - Or use different ports in the code

2. **Module Not Found Errors**
   - Reinstall dependencies: `pip install -r requirements.txt`

3. **Database Errors**
   - Delete `fake_bank.db` and restart the bank API

4. **Unicode Errors (Windows)**
   - All emoji characters have been removed for Windows compatibility

### Stopping the System
- Press `Ctrl+C` in each Command Prompt window
- Or close the Command Prompt windows

## System Capabilities

### Fraud Detection Features
- **Location-based Analysis**: Detects unusual transaction locations
- **Behavioral Patterns**: Analyzes customer spending habits
- **Risk Scoring**: Provides fraud probability scores
- **Rule-based Fallback**: Works even without trained ML models

### Investigation Tools
- **Transaction Lookup**: Get complete transaction details
- **Customer History**: View 90-day transaction patterns
- **Location Analysis**: Geographic fraud risk assessment
- **Bulk Processing**: Investigate multiple transactions at once

## Security Features
- Police badge ID required for bank API access
- Secure transaction data handling
- Audit trail for all investigations

---

**System Status**: Ready for production use
**Last Updated**: September 2025
**Contact**: MP Police Cyber Crime Division
