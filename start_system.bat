@echo off
echo Starting MP Police Fraud Detection System...

echo.
echo Starting Bank API (Port 8001)...
start "Bank API" cmd /k "python fake_bank_api.py"

timeout /t 5

echo.
echo Starting Police Dashboard (Port 8501)...
start "Police Dashboard" cmd /k "streamlit run mp_police_dashboard.py"

echo.
echo All services started!
echo Bank API: http://localhost:8001
echo Police Dashboard: http://localhost:8501
echo.
echo Press any key to exit...
pause
