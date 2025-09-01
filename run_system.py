"""
Simple Python script to run the MP Police Fraud Detection System
"""

import subprocess
import time
import sys
import os

def run_system():
    print("Starting MP Police Fraud Detection System...")
    print("=" * 60)
    
    # Check if streamlit is installed
    try:
        import streamlit
        print("Streamlit found")
    except ImportError:
        print("Streamlit not found. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "streamlit"])
    
    # Start Bank API
    print("\nStarting Bank API on port 8001...")
    try:
        bank_process = subprocess.Popen(
            [sys.executable, "fake_bank_api.py"],
            cwd=os.getcwd(),
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        print("Bank API started in new window")
    except Exception as e:
        print(f"Failed to start Bank API: {e}")
        return
    
    # Wait a moment for bank API to start
    time.sleep(3)
    
    # Start Police Dashboard
    print("\nStarting Police Dashboard on port 8501...")
    try:
        dashboard_process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "mp_police_dashboard.py"],
            cwd=os.getcwd(),
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        print("Police Dashboard started in new window")
    except Exception as e:
        print(f"Failed to start Police Dashboard: {e}")
        return
    
    print("\n" + "=" * 60)
    print("SYSTEM READY!")
    print("=" * 60)
    print("Bank API: http://localhost:8001")
    print("Police Dashboard: http://localhost:8501")
    print("\nLOGIN CREDENTIALS:")
    print("Username: admin")
    print("Password: police123")
    print("\nSAMPLE TRANSACTION IDs FOR TESTING:")
    print("TXN_CUST_0001_001")
    print("TXN_CUST_0001_015")
    print("TXN_CUST_0001_020")
    print("\nThe dashboard will open automatically in your browser")
    print("Press Ctrl+C to stop all services")
    
    try:
        # Keep script running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down system...")
        try:
            bank_process.terminate()
            dashboard_process.terminate()
        except:
            pass
        print("✅ System stopped")

if __name__ == "__main__":
    run_system()
