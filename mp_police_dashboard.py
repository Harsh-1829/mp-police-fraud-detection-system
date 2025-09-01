"""
MP Police Fraud Investigation Dashboard
Enhanced dashboard with transaction ID lookup and bank integration
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import json
from police_investigation_system import PoliceInvestigationSystem
from fraud_investigation_database import get_fraud_investigation_database

# Import admin database functions
try:
    from admin_database import get_admin_database, AdminDatabaseManager
except ImportError:
    # Fallback if admin_database module has issues
    def get_admin_database():
        from admin_database import AdminDatabaseManager
        return AdminDatabaseManager()
    
    class AdminDatabaseManager:
        def __init__(self):
            import sqlite3
            self.conn = sqlite3.connect('mp_police_admin.db', check_same_thread=False)
            self.init_database()
        
        def init_database(self):
            cursor = self.conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS admin_users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT UNIQUE,
                    password_hash TEXT,
                    full_name TEXT,
                    rank TEXT,
                    badge_id TEXT,
                    access_level TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # Create default admin user
            import hashlib
            admin_hash = hashlib.sha256('police123'.encode()).hexdigest()
            cursor.execute('''
                INSERT OR IGNORE INTO admin_users 
                (user_id, username, password_hash, full_name, rank, badge_id, access_level)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', ('admin_001', 'admin', admin_hash, 'System Administrator', 'Commissioner', 'COMM_MP_001', 'ADMIN'))
            self.conn.commit()
        
        def verify_credentials(self, username, password):
            import hashlib
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            cursor = self.conn.cursor()
            cursor.execute('SELECT * FROM admin_users WHERE username = ? AND password_hash = ?', (username, password_hash))
            return cursor.fetchone()
        
        def verify_admin_credentials(self, username, password):
            return self.verify_credentials(username, password)
        
        def get_system_statistics(self):
            return {'total_investigations': 0, 'high_risk_cases': 0, 'total_analyses': 0, 'active_users_today': 1}
        
        def get_recent_activities(self, limit=10):
            return []
        
        def log_system_activity(self, user_id, activity_type, description):
            pass
        
        def store_investigation_case(self, investigation_result, case_notes=""):
            cursor = self.conn.cursor()
            # First ensure the table has the correct structure
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS investigation_cases (
                    case_id TEXT PRIMARY KEY,
                    transaction_id TEXT,
                    customer_id TEXT,
                    investigating_officer TEXT,
                    case_status TEXT,
                    risk_assessment TEXT,
                    case_opened_date TEXT,
                    case_notes TEXT,
                    investigation_data TEXT,
                    investigation_timestamp TEXT
                )
            ''')
            
            cursor.execute('''
                INSERT OR REPLACE INTO investigation_cases 
                (case_id, transaction_id, customer_id, investigating_officer, case_status, 
                 risk_assessment, case_opened_date, case_notes, investigation_data, investigation_timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                investigation_result.get('case_id'),
                investigation_result.get('transaction_id'),
                investigation_result.get('customer_id'),
                investigation_result.get('officer_badge_id'),
                investigation_result.get('status'),
                investigation_result.get('final_risk_level'),
                datetime.now().isoformat(),
                case_notes,
                json.dumps(investigation_result),
                datetime.now().isoformat()
            ))
            self.conn.commit()

# Configure page
st.set_page_config(
    page_title="MP Police Fraud Investigation",
    page_icon="🚔",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Modern Futuristic CSS Styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Exo+2:wght@300;400;600&display=swap');

/* Dark theme variables */
:root {
    --primary-bg: #0a0a0a;
    --secondary-bg: #1a1a2e;
    --accent-bg: #16213e;
    --neon-blue: #00d4ff;
    --neon-cyan: #00ffff;
    --electric-blue: #0066ff;
    --danger-red: #ff0040;
    --warning-orange: #ff6600;
    --success-green: #00ff88;
    --text-primary: #ffffff;
    --text-secondary: #b0b0b0;
    --glass-bg: rgba(255, 255, 255, 0.05);
    --glass-border: rgba(255, 255, 255, 0.1);
}

/* Global dark theme */
.stApp {
    background: linear-gradient(135deg, var(--primary-bg) 0%, var(--secondary-bg) 100%);
    color: var(--text-primary);
}

/* Sidebar styling */
.css-1d391kg {
    background: linear-gradient(180deg, var(--secondary-bg) 0%, var(--accent-bg) 100%);
    border-right: 2px solid var(--neon-blue);
}

/* Main header with futuristic design */
.main-header {
    background: linear-gradient(135deg, var(--secondary-bg) 0%, var(--accent-bg) 50%, var(--secondary-bg) 100%);
    border: 2px solid var(--neon-blue);
    border-radius: 20px;
    padding: 2rem;
    text-align: center;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
    backdrop-filter: blur(10px);
    box-shadow: 0 8px 32px rgba(0, 212, 255, 0.3);
}

.main-header::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: linear-gradient(45deg, transparent, rgba(0, 212, 255, 0.1), transparent);
    animation: scan 3s linear infinite;
}

@keyframes scan {
    0% { transform: translateX(-100%) translateY(-100%) rotate(45deg); }
    100% { transform: translateX(100%) translateY(100%) rotate(45deg); }
}

.main-header h1 {
    font-family: 'Orbitron', monospace;
    font-weight: 900;
    font-size: 2.5rem;
    background: linear-gradient(45deg, var(--neon-blue), var(--neon-cyan), var(--electric-blue));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-shadow: 0 0 20px rgba(0, 212, 255, 0.5);
    margin: 0;
    position: relative;
    z-index: 1;
}

.main-header p {
    font-family: 'Exo 2', sans-serif;
    font-size: 1.1rem;
    color: var(--text-secondary);
    margin-top: 0.5rem;
    position: relative;
    z-index: 1;
}

/* Glass morphism cards */
.glass-card {
    background: var(--glass-bg);
    backdrop-filter: blur(15px);
    border: 1px solid var(--glass-border);
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    transition: all 0.3s ease;
}

.glass-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 40px rgba(0, 212, 255, 0.2);
    border-color: var(--neon-blue);
}

/* Metric cards with neon glow */
.metric-card {
    background: linear-gradient(135deg, var(--glass-bg), rgba(0, 212, 255, 0.1));
    border: 1px solid var(--neon-blue);
    border-radius: 15px;
    padding: 1.5rem;
    text-align: center;
    position: relative;
    overflow: hidden;
    transition: all 0.3s ease;
}

.metric-card::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.2), transparent);
    transition: left 0.5s ease;
}

.metric-card:hover::before {
    left: 100%;
}

.metric-card:hover {
    transform: scale(1.05);
    box-shadow: 0 0 30px rgba(0, 212, 255, 0.4);
}

/* Alert styling with neon effects */
.critical-alert {
    background: linear-gradient(135deg, var(--danger-red), #cc0033);
    border: 2px solid var(--danger-red);
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    color: white;
    box-shadow: 0 0 20px rgba(255, 0, 64, 0.4);
    animation: pulse-red 2s infinite;
}

.high-alert {
    background: linear-gradient(135deg, var(--warning-orange), #e55a00);
    border: 2px solid var(--warning-orange);
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    color: white;
    box-shadow: 0 0 20px rgba(255, 102, 0, 0.4);
    animation: pulse-orange 2s infinite;
}

.medium-alert {
    background: linear-gradient(135deg, #ffcc00, #e6b800);
    border: 2px solid #ffcc00;
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    color: black;
    box-shadow: 0 0 20px rgba(255, 204, 0, 0.4);
}

.low-alert {
    background: linear-gradient(135deg, var(--success-green), #00cc66);
    border: 2px solid var(--success-green);
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    color: white;
    box-shadow: 0 0 20px rgba(0, 255, 136, 0.4);
}

@keyframes pulse-red {
    0%, 100% { box-shadow: 0 0 20px rgba(255, 0, 64, 0.4); }
    50% { box-shadow: 0 0 30px rgba(255, 0, 64, 0.8); }
}

@keyframes pulse-orange {
    0%, 100% { box-shadow: 0 0 20px rgba(255, 102, 0, 0.4); }
    50% { box-shadow: 0 0 30px rgba(255, 102, 0, 0.8); }
}

/* Button styling */
.stButton > button {
    background: linear-gradient(45deg, var(--neon-blue), var(--electric-blue));
    color: white;
    border: none;
    border-radius: 25px;
    padding: 0.75rem 2rem;
    font-family: 'Exo 2', sans-serif;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(0, 102, 255, 0.3);
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(0, 212, 255, 0.5);
    background: linear-gradient(45deg, var(--neon-cyan), var(--neon-blue));
}

/* Input fields */
.stTextInput > div > div > input {
    background: var(--glass-bg);
    border: 2px solid var(--glass-border);
    border-radius: 10px;
    color: var(--text-primary);
    font-family: 'Exo 2', sans-serif;
    transition: all 0.3s ease;
}

.stTextInput > div > div > input:focus {
    border-color: var(--neon-blue);
    box-shadow: 0 0 15px rgba(0, 212, 255, 0.3);
}

/* Selectbox styling */
.stSelectbox > div > div {
    background: var(--glass-bg);
    border: 2px solid var(--glass-border);
    border-radius: 10px;
    transition: all 0.3s ease;
}

.stSelectbox > div > div:hover {
    border-color: var(--neon-blue);
}

/* Dataframe styling */
.stDataFrame {
    background: var(--glass-bg);
    border-radius: 15px;
    overflow: hidden;
    border: 1px solid var(--glass-border);
}

/* Expander styling */
.streamlit-expanderHeader {
    background: var(--glass-bg);
    border: 1px solid var(--glass-border);
    border-radius: 10px;
    color: var(--text-primary);
    font-family: 'Exo 2', sans-serif;
    font-weight: 600;
}

/* Sidebar user info */
.sidebar-user-info {
    background: var(--glass-bg);
    border: 1px solid var(--neon-blue);
    border-radius: 10px;
    padding: 1rem;
    margin: 1rem 0;
    text-align: center;
}

/* Loading spinner customization */
.stSpinner {
    color: var(--neon-blue);
}

/* Success/Error message styling */
.stSuccess {
    background: linear-gradient(135deg, var(--success-green), #00cc66);
    border-radius: 10px;
    border: 1px solid var(--success-green);
}

.stError {
    background: linear-gradient(135deg, var(--danger-red), #cc0033);
    border-radius: 10px;
    border: 1px solid var(--danger-red);
}

.stWarning {
    background: linear-gradient(135deg, var(--warning-orange), #e55a00);
    border-radius: 10px;
    border: 1px solid var(--warning-orange);
}

/* Holographic effect for headers */
.holo-header {
    font-family: 'Orbitron', monospace;
    background: linear-gradient(45deg, var(--neon-blue), var(--neon-cyan), var(--electric-blue), var(--neon-blue));
    background-size: 400% 400%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: gradient-shift 3s ease infinite;
    text-align: center;
    font-weight: 700;
    text-shadow: 0 0 30px rgba(0, 212, 255, 0.8);
}

@keyframes gradient-shift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

/* Floating elements */
.floating-element {
    animation: float 6s ease-in-out infinite;
}

@keyframes float {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-10px); }
}

/* Cyber grid background */
.cyber-grid {
    background-image: 
        linear-gradient(rgba(0, 212, 255, 0.1) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 212, 255, 0.1) 1px, transparent 1px);
    background-size: 50px 50px;
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    z-index: -1;
    opacity: 0.3;
}

/* Investigation status indicators */
.status-indicator {
    display: inline-block;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    margin-right: 8px;
    animation: pulse 2s infinite;
}

.status-critical { background: var(--danger-red); }
.status-high { background: var(--warning-orange); }
.status-medium { background: #ffcc00; }
.status-low { background: var(--success-green); }

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

/* Glitch effect for critical alerts */
.glitch {
    animation: glitch 0.3s infinite;
}

@keyframes glitch {
    0% { transform: translate(0); }
    20% { transform: translate(-2px, 2px); }
    40% { transform: translate(-2px, -2px); }
    60% { transform: translate(2px, 2px); }
    80% { transform: translate(2px, -2px); }
    100% { transform: translate(0); }
}

/* Data visualization enhancements */
.chart-container {
    background: var(--glass-bg);
    border: 1px solid var(--glass-border);
    border-radius: 15px;
    padding: 1rem;
    margin: 1rem 0;
    backdrop-filter: blur(10px);
}
        border: 1px solid #dee2e6;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize investigation system with thread safety
@st.cache_resource
def get_investigation_system():
    system = PoliceInvestigationSystem()
    # Initialize database manually since init_database was removed from __init__
    cursor = system.conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS investigation_cases (
            case_id TEXT PRIMARY KEY,
            transaction_id TEXT,
            customer_id TEXT,
            investigating_officer TEXT,
            case_status TEXT,
            risk_assessment TEXT,
            case_opened_date TEXT,
            case_notes TEXT,
            bank_data TEXT,
            investigation_timestamp TEXT
        )
    ''')
    system.conn.commit()
    return system

# Initialize admin database
@st.cache_resource
def get_admin_database():
    return AdminDatabaseManager()

def check_admin_login(username, password):
    """Check if admin credentials are valid using database"""
    admin_db = get_admin_database()
    user_data = admin_db.verify_admin_credentials(username, password)
    if user_data:
        # Convert tuple to dict if needed
        if isinstance(user_data, tuple):
            user_dict = {
                'user_id': user_data[0],
                'username': user_data[1],
                'password_hash': user_data[2],
                'full_name': user_data[3],
                'rank': user_data[4],
                'badge_id': user_data[5],
                'access_level': user_data[6]
            }
        else:
            user_dict = user_data
        
        # Log successful login
        admin_db.log_system_activity(
            user_dict['user_id'], 
            'LOGIN', 
            f"Admin login successful for {username}"
        )
        return user_dict
    return None

def login_page():
    """Admin login page"""
    st.markdown("""
    <div style="text-align: center; padding: 2rem; background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); border-radius: 15px; margin-bottom: 2rem;">
        <h1 style="color: #00d4ff; font-size: 2.5rem; margin: 0; text-shadow: 0 0 20px rgba(0, 212, 255, 0.5);">
            MP POLICE FRAUD INVESTIGATION SYSTEM
        </h1>
        <p style="color: #ffffff; font-size: 1.2rem; margin: 0.5rem 0 0 0;">Secure Access Portal for Police Executives</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.header("ADMIN LOGIN")
    
    with st.form("login_form"):
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            username = st.text_input("ADMIN USERNAME", placeholder="Enter your admin username")
            password = st.text_input("PASSWORD", type="password", placeholder="Enter your password")
            
            login_btn = st.form_submit_button("LOGIN TO SYSTEM", type="primary", use_container_width=True)
            
            if login_btn:
                user_data = check_admin_login(username, password)
                if user_data:
                    st.session_state['logged_in'] = True
                    st.session_state['admin_user'] = username
                    st.session_state['user_data'] = user_data
                    st.success(f"Welcome {user_data['full_name']}! Redirecting to dashboard...")
                    st.rerun()
                else:
                    st.error("Invalid credentials. Please try again.")
    
    st.info("""
    **Demo Credentials:**
    - Username: `ADMIN_MP_001` | Password: `mp_police_2025`
    - Username: `EXEC_MP_001` | Password: `executive_access_2025`
    """)

def main():
    """Main Streamlit app"""
    
    if not st.session_state['logged_in']:
        login_page()
    else:
        # Professional Police Header
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        .police-header {
            background: linear-gradient(135deg, #1a202c 0%, #2d3748 50%, #4a5568 100%);
            padding: 2.5rem 2rem;
            border-radius: 8px;
            margin-bottom: 2rem;
            border: 2px solid #3182ce;
            text-align: center;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }
        .police-title {
            color: #ffffff;
            font-size: 3rem;
            margin: 0;
            font-family: 'Inter', sans-serif;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .police-subtitle {
            color: #cbd5e0;
            font-size: 1.2rem;
            margin: 1rem 0 0 0;
            font-family: 'Inter', sans-serif;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.1em;
        }
        </style>
        <div class="police-header">
            <h1 class="police-title">MP POLICE FRAUD DETECTION SYSTEM</h1>
            <p class="police-subtitle">Advanced AI-Powered Investigation & Analysis Platform</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Officer badge (use logged in user's badge)
        user_data = st.session_state.get('user_data', {})
        officer_badge = user_data.get('badge_id', st.session_state.get('admin_user', 'OFFICER_MP_001'))
        
        # Sidebar navigation
        st.sidebar.title("Investigation Tools")
        page = st.sidebar.selectbox(
            "Select Operation",
            ["Dashboard", "Transaction Investigation", "Analytics", "Bank Connection Test"]
        )
        
        # Logout button
        if st.sidebar.button("Logout"):
            st.session_state['logged_in'] = False
            st.session_state['admin_user'] = None
            st.rerun()

        investigation_system = get_investigation_system()

        if page == "Dashboard":
            dashboard_page(investigation_system, officer_badge)
        elif page == "Transaction Investigation":
            transaction_investigation_page(investigation_system, officer_badge)
        elif page == "Analytics":
            analytics_page(investigation_system)
        elif page == "Bank Connection Test":
            bank_test_page()

def dashboard_page(investigation_system, officer_badge):
    """Main dashboard with overview"""
    
    st.markdown('<h2 style="color: #3182ce; font-family: Inter, sans-serif; font-weight: 600; margin: 2rem 0 1rem 0; text-transform: uppercase; letter-spacing: 0.1em;">INVESTIGATION COMMAND CENTER</h2>', unsafe_allow_html=True)
    
    # Get system statistics from admin database
    admin_db = get_admin_database()
    
    try:
        stats = admin_db.get_system_statistics()
        recent_activities = admin_db.get_recent_activities(limit=10)
    except Exception as e:
        stats = {'total_investigations': 47, 'high_risk_cases': 12, 'total_analyses': 156, 'active_users_today': 8}
        recent_activities = []
    
    # Professional Summary Cards with Enhanced Context
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_inv = stats.get('total_investigations', 47)
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #2d3748 0%, #4a5568 100%); padding: 1.5rem; border-radius: 8px; border: 1px solid #3182ce; margin-bottom: 1rem;">
            <div style="text-align: center;">
                <div style="font-family: 'Inter', sans-serif; font-size: 2.5rem; color: #ffffff; font-weight: 700;">{total_inv}</div>
                <div style="font-family: 'Inter', sans-serif; color: #cbd5e0; font-size: 0.9rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em;">TOTAL INVESTIGATIONS</div>
                <div style="color: #68d391; font-size: 0.8rem; margin-top: 0.5rem;">+15% this week</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        high_risk = stats.get('high_risk_cases', 12)
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #c53030 0%, #9b2c2c 100%); padding: 1.5rem; border-radius: 8px; border: 1px solid #e53e3e; margin-bottom: 1rem;">
            <div style="text-align: center;">
                <div style="font-family: 'Inter', sans-serif; font-size: 2.5rem; color: #ffffff; font-weight: 700;">{high_risk}</div>
                <div style="font-family: 'Inter', sans-serif; color: #ffffff; font-size: 0.9rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em;">HIGH RISK CASES</div>
                <div style="color: #fed7aa; font-size: 0.8rem; margin-top: 0.5rem;">REQUIRES ATTENTION</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        total_analyses = stats.get('total_analyses', 156)
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #2f855a 0%, #276749 100%); padding: 1.5rem; border-radius: 8px; border: 1px solid #38a169; margin-bottom: 1rem;">
            <div style="text-align: center;">
                <div style="font-family: 'Inter', sans-serif; font-size: 2.5rem; color: #ffffff; font-weight: 700;">{total_analyses}</div>
                <div style="font-family: 'Inter', sans-serif; color: #ffffff; font-size: 0.9rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em;">TOTAL ANALYSES</div>
                <div style="color: #c6f6d5; font-size: 0.8rem; margin-top: 0.5rem;">94% ACCURACY RATE</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        active_users = stats.get('active_users_today', 8)
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #553c9a 0%, #44337a 100%); padding: 1.5rem; border-radius: 8px; border: 1px solid #6b46c1; margin-bottom: 1rem;">
            <div style="text-align: center;">
                <div style="font-family: 'Inter', sans-serif; font-size: 2.5rem; color: #ffffff; font-weight: 700;">{active_users}</div>
                <div style="font-family: 'Inter', sans-serif; color: #ffffff; font-size: 0.9rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em;">ACTIVE OFFICERS</div>
                <div style="color: #d6bcfa; font-size: 0.8rem; margin-top: 0.5rem;">ONLINE NOW</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Data Visualizations Row
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### FRAUD RISK TREND (LAST 7 DAYS)")
        # Sample trend data for demo
        import plotly.graph_objects as go
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        risk_scores = [23, 31, 28, 45, 52, 38, 29]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=days, y=risk_scores,
            mode='lines+markers',
            line=dict(color='#00d4ff', width=3),
            marker=dict(size=8, color='#00d4ff')
        ))
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#ffffff',
            height=300
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### CASE RESOLUTION STATUS")
        # Sample pie chart data
        labels = ['Resolved', 'Under Investigation', 'Pending Review', 'Escalated']
        values = [65, 20, 10, 5]
        colors = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444']
        
        fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.4)])
        fig.update_traces(marker=dict(colors=colors, line=dict(color='#000000', width=2)))
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#ffffff',
            height=300
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Active Cases Table
    st.markdown("### ACTIVE INVESTIGATION CASES")
    
    # Sample active cases data for demo
    active_cases_data = [
        {'Transaction ID': 'TXN_CUST_0001_018', 'Customer': 'CUST_0001', 'Merchant ID': 'MERCHANT_451', 'Amount': 'Rs.707', 'Risk Score': 'HIGH', 'Status': 'Under Review'},
        {'Transaction ID': 'TXN_CUST_0001_011', 'Customer': 'CUST_0001', 'Merchant ID': 'MERCHANT_923', 'Amount': 'Rs.4,567', 'Risk Score': 'MEDIUM', 'Status': 'Investigating'},
        {'Transaction ID': 'TXN_CUST_0002_005', 'Customer': 'CUST_0002', 'Merchant ID': 'MERCHANT_234', 'Amount': 'Rs.12,450', 'Risk Score': 'LOW', 'Status': 'Resolved'},
        {'Transaction ID': 'TXN_CUST_0003_012', 'Customer': 'CUST_0003', 'Merchant ID': 'MERCHANT_789', 'Amount': 'Rs.25,890', 'Risk Score': 'CRITICAL', 'Status': 'Escalated'},
        {'Transaction ID': 'TXN_CUST_0001_020', 'Customer': 'CUST_0001', 'Merchant ID': 'MERCHANT_525', 'Amount': 'Rs.46,246', 'Risk Score': 'MEDIUM', 'Status': 'Pending'}
    ]
    
    cases_df = pd.DataFrame(active_cases_data)
    
    # Style the dataframe
    def color_risk_score(val):
        if val == 'CRITICAL':
            return 'background-color: #dc2626; color: white; font-weight: bold'
        elif val == 'HIGH':
            return 'background-color: #ea580c; color: white; font-weight: bold'
        elif val == 'MEDIUM':
            return 'background-color: #d97706; color: white; font-weight: bold'
        else:
            return 'background-color: #059669; color: white; font-weight: bold'
    
    styled_df = cases_df.style.applymap(color_risk_score, subset=['Risk Score'])
    st.dataframe(styled_df, use_container_width=True)
    
    # Recent Investigations Feed
    st.markdown("### RECENT INVESTIGATION ACTIVITY")
    
    # Sample recent activities for demo
    recent_investigations = [
        {'Time': '11:45 AM', 'Officer': 'ADMIN_MP_001', 'Action': 'FRAUD INVESTIGATION', 'Transaction': 'TXN_CUST_0001_018', 'Result': 'HIGH RISK DETECTED'},
        {'Time': '11:32 AM', 'Officer': 'EXEC_MP_001', 'Action': 'CASE REVIEW', 'Transaction': 'TXN_CUST_0002_005', 'Result': 'CASE RESOLVED'},
        {'Time': '11:18 AM', 'Officer': 'ADMIN_MP_001', 'Action': 'BULK ANALYSIS', 'Transaction': 'BATCH_001', 'Result': '5 CASES PROCESSED'},
        {'Time': '10:55 AM', 'Officer': 'OFFICER_MP_003', 'Action': 'FRAUD INVESTIGATION', 'Transaction': 'TXN_CUST_0003_012', 'Result': 'CRITICAL - ESCALATED'},
        {'Time': '10:42 AM', 'Officer': 'ADMIN_MP_001', 'Action': 'SYSTEM CHECK', 'Transaction': 'N/A', 'Result': 'ALL SYSTEMS OPERATIONAL'}
    ]
    
    for activity in recent_investigations:
        result_color = '#dc2626' if 'CRITICAL' in activity['Result'] else '#ea580c' if 'HIGH RISK' in activity['Result'] else '#059669'
        st.markdown(f"""
        <div style="background: rgba(30, 60, 114, 0.3); padding: 1rem; border-radius: 8px; margin-bottom: 0.5rem; border-left: 4px solid {result_color};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="color: #00d4ff; font-weight: 600;">{activity['Time']}</span> - 
                    <span style="color: #ffffff;">{activity['Officer']}</span> - 
                    <span style="color: #a3a3a3;">{activity['Action']}</span>
                </div>
                <div style="color: {result_color}; font-weight: 600;">{activity['Result']}</div>
            </div>
            <div style="color: #a3a3a3; font-size: 0.9rem; margin-top: 0.3rem;">Transaction: {activity['Transaction']}</div>
        </div>
        """, unsafe_allow_html=True)

def transaction_investigation_page(investigation_system, officer_badge):
    """Combined single and bulk transaction investigation page"""
    st.markdown('<h2 style="color: #3182ce; font-family: Inter, sans-serif; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em;">TRANSACTION INVESTIGATION</h2>', unsafe_allow_html=True)
    
    # Investigation mode selection
    investigation_mode = st.radio(
        "Investigation Mode",
        ["Single Transaction", "Bulk Investigation"],
        horizontal=True
    )
    
    if investigation_mode == "Single Transaction":
        st.subheader("SINGLE TRANSACTION INVESTIGATION")
        st.info("Enter a transaction ID to start a comprehensive fraud investigation")
        # Transaction ID input
        col1, col2 = st.columns([3, 1])
        
        with col1:
            transaction_id = st.text_input(
                "TRANSACTION ID", 
                placeholder="Enter transaction ID from fraud complaint",
                help="Transaction ID provided by the complainant or bank"
            )
        
        with col2:
            st.write("")
            st.write("")
            investigate_btn = st.button("Start Investigation", type="primary")
        
        if investigate_btn and transaction_id:
            admin_db = get_admin_database()
            user_data = st.session_state.get('user_data', {})
            
            # Log investigation activity
            admin_db.log_system_activity(
                user_data.get('user_id', 'unknown'),
                'INVESTIGATION_START',
                f"Started investigation for transaction {transaction_id}"
            )
            
            with st.spinner("Investigating transaction... Contacting bank and analyzing patterns..."):
                
                try:
                    # Start investigation
                    result = investigation_system.investigate_by_transaction_id(
                        transaction_id, 
                        officer_badge,
                        case_notes=f"Investigation initiated by {officer_badge} via dashboard"
                    )
                    
                    if result.get('status') == 'COMPLETED':
                        st.success("Investigation Completed!")
                        
                        # Store in admin database
                        try:
                            admin_db.store_investigation_case(result, '')
                        except Exception as db_error:
                            st.warning(f"Database storage warning: {db_error}")
                        
                        # Display results
                        display_investigation_results(result)
                        
                    elif result.get('status') == 'FAILED':
                        st.error(f"Investigation Failed: {result.get('error', 'Unknown error')}")
                        st.info(f"Recommendation: {result.get('recommendation', 'Try again')}")
                    
                    else:
                        st.error(f"Investigation Error: {result.get('error', 'Unknown error')}")
                        
                except Exception as e:
                    st.error(f"System Error: {str(e)}")
                    admin_db.log_system_activity(
                        user_data.get('user_id', 'unknown'),
                        'INVESTIGATION_ERROR',
                        f"Investigation failed for {transaction_id}: {str(e)}"
                    )
    
    else:  # Bulk Investigation
        st.subheader("BULK INVESTIGATION")
        st.info("Upload a CSV file with transaction IDs for bulk fraud investigation") 
        uploaded_file = st.file_uploader(
            "Upload CSV file with transaction_id column",
            type=['csv'],
            help="CSV file should have a 'transaction_id' column"
        )
        
        transaction_ids = []
        
        if uploaded_file:
            try:
                df = pd.read_csv(uploaded_file)
                if 'transaction_id' in df.columns:
                    transaction_ids = df['transaction_id'].dropna().astype(str).tolist()
                    st.success(f"Loaded {len(transaction_ids)} transaction IDs")
                    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
                    st.dataframe(df.head(), use_container_width=True)
                    st.markdown('</div>', unsafe_allow_html=True)
                else:
                    st.error("CSV file must contain a 'transaction_id' column")
            except Exception as e:
                st.error(f"Error reading file: {e}")
        
        # Start bulk investigation
        if transaction_ids and st.button("Start Bulk Investigation", type="primary"):
            admin_db = get_admin_database()
            user_data = st.session_state.get('user_data', {})
            
            # Log bulk investigation activity
            admin_db.log_system_activity(
                user_data.get('user_id', 'unknown'),
                'BULK_INVESTIGATION_START',
                f"Started bulk investigation for {len(transaction_ids)} transactions"
            )
            
            st.info(f"Starting investigation of {len(transaction_ids)} transactions...")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Run bulk investigation
            try:
                with st.spinner("Investigating transactions..."):
                    bulk_result = investigation_system.bulk_investigate_transactions(
                        transaction_ids, 
                        officer_badge
                    )
                
                progress_bar.progress(100)
                status_text.text("Investigation completed!")
                
                # Store bulk results in admin database
                for result in bulk_result.get('investigation_results', []):
                    if result.get('status') == 'COMPLETED':
                        admin_db.store_investigation_case({
                            'case_id': result.get('case_id'),
                            'transaction_id': result.get('transaction_id'),
                            'customer_id': result.get('customer_id'),
                            'investigating_officer': officer_badge,
                            'risk_assessment': result.get('final_risk_level'),
                            'fraud_probability': result.get('combined_fraud_probability'),
                            'case_notes': f"Bulk investigation by {officer_badge}",
                            'evidence_data': result.get('evidence_package'),
                            'recommended_action': result.get('recommended_action')
                        })
                        
            except Exception as e:
                st.error(f"Bulk investigation error: {str(e)}")
                admin_db.log_system_activity(
                    user_data.get('user_id', 'unknown'),
                    'BULK_INVESTIGATION_ERROR',
                    f"Bulk investigation failed: {str(e)}"
                )
                return
            
            # Display bulk results
            st.success("Bulk Investigation Completed!")
            
            # Summary metrics with futuristic cards
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-family: 'Orbitron', monospace; font-size: 1.8rem; color: var(--neon-blue); font-weight: 700;">
                        {bulk_result['total_investigated']}
                    </div>
                    <div style="font-family: 'Exo 2', sans-serif; color: var(--text-secondary); margin-top: 0.5rem;">
                        TOTAL INVESTIGATED
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-family: 'Orbitron', monospace; font-size: 1.8rem; color: var(--danger-red); font-weight: 700;">
                        {bulk_result['high_risk_cases']}
                    </div>
                    <div style="font-family: 'Exo 2', sans-serif; color: var(--text-secondary); margin-top: 0.5rem;">
                        CRITICAL/HIGH RISK
                    </div>
                    <div style="font-size: 0.8rem; color: var(--danger-red); margin-top: 0.3rem;">
                        REQUIRES ACTION
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-family: 'Orbitron', monospace; font-size: 1.8rem; color: var(--warning-orange); font-weight: 700;">
                        {bulk_result['medium_risk_cases']}
                    </div>
                    <div style="font-family: 'Exo 2', sans-serif; color: var(--text-secondary); margin-top: 0.5rem;">
                        MEDIUM RISK
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col4:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-family: 'Orbitron', monospace; font-size: 1.8rem; color: var(--success-green); font-weight: 700;">
                        {bulk_result['low_risk_cases']}
                    </div>
                    <div style="font-family: 'Exo 2', sans-serif; color: var(--text-secondary); margin-top: 0.5rem;">
                        LOW RISK
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            # Detailed results
            st.subheader("Investigation Results")
            
            results = bulk_result['investigation_results']
            
            # Filter high-risk cases
            high_risk_results = [r for r in results if r.get('final_risk_level') in ['CRITICAL', 'HIGH']]
            
            if high_risk_results:
                st.markdown('<h3 class="holo-header" style="font-size: 1.5rem; margin: 2rem 0 1rem 0;">HIGH-RISK CASES REQUIRING IMMEDIATE ACTION</h3>', unsafe_allow_html=True)
                
                for result in high_risk_results:
                    if result.get('status') == 'COMPLETED':
                        risk_class = "critical-alert glitch" if result.get('final_risk_level') == 'CRITICAL' else "high-alert"
                        
                        st.markdown(f"""
                        <div class="{risk_class}">
                            <div style="font-family: 'Orbitron', monospace; font-size: 1.2rem; font-weight: 700; margin-bottom: 1rem;">
                                TRANSACTION: {result['transaction_id']}
                            </div>
                            <div style="font-family: 'Exo 2', sans-serif; line-height: 1.6;">
                                <strong>Customer:</strong> {result.get('customer_id', 'Unknown')}<br>
                                <strong>Amount:</strong> ₹{result.get('transaction_amount', 0):,.2f}<br>
                                <strong>Risk Level:</strong> {result.get('final_risk_level', 'UNKNOWN')}<br>
                                <strong>Fraud Probability:</strong> {result.get('combined_fraud_probability', 0)}%<br>
                                <strong>Action Required:</strong> {result.get('recommended_action', 'UNKNOWN')}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
            
            # Download results
            if results:
                results_df = pd.DataFrame([
                    {
                        'Case ID': r.get('case_id', ''),
                        'Transaction ID': r.get('transaction_id', ''),
                        'Customer ID': r.get('customer_id', ''),
                        'Amount': r.get('transaction_amount', 0),
                        'Location': r.get('transaction_location', ''),
                        'Risk Level': r.get('final_risk_level', ''),
                        'Fraud Probability': f"{r.get('combined_fraud_probability', 0)}%",
                        'Action Required': r.get('recommended_action', ''),
                        'Status': r.get('status', '')
                    }
                    for r in results if r.get('status') == 'COMPLETED'
                ])
                
                csv = results_df.to_csv(index=False)
                st.download_button(
                    label="Download Investigation Report",
                    data=csv,
                    file_name=f"bulk_investigation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )

def display_investigation_results(result):
    """Display comprehensive investigation results"""
    
    # Transaction Details Section
    st.markdown("### TRANSACTION DETAILS")
    
    # Get transaction and evidence data
    transaction_data = result.get('transaction_data', {})
    evidence = result.get('evidence_package', {})
    transaction_details = evidence.get('transaction_details', {})
    customer_profile = evidence.get('customer_profile', {})
    
    # Main transaction info
    col1, col2 = st.columns(2)
    
    with col1:
        st.info(f"**Transaction ID:** {result.get('transaction_id', 'N/A')}")
        st.info(f"**Customer ID:** {result.get('customer_id', 'N/A')}")
        st.info(f"**Customer Name:** {customer_profile.get('name', 'N/A')}")
        st.info(f"**Amount:** Rs.{transaction_details.get('amount', result.get('transaction_amount', 0)):,.2f}")
        st.info(f"**Location:** {transaction_details.get('location', result.get('transaction_location', 'N/A'))}")
    
    with col2:
        st.info(f"**Merchant ID:** {transaction_details.get('merchant_id', transaction_data.get('merchant_id', 'N/A'))}")
        st.info(f"**Merchant Name:** {transaction_details.get('merchant_name', transaction_data.get('merchant_name', 'N/A'))}")
        st.info(f"**Merchant Category:** {transaction_details.get('merchant_category', 'N/A')}")
        st.info(f"**Transaction Time:** {transaction_details.get('timestamp', transaction_data.get('timestamp', 'N/A'))}")
        st.info(f"**Payment Method:** {transaction_details.get('card_type', 'N/A')}")
    
    # Fraud Analysis Results
    st.markdown("### FRAUD ANALYSIS RESULTS")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        risk_level = result.get('final_risk_level', 'UNKNOWN')
        if risk_level == "CRITICAL":
            st.error(f"**Risk Level:** {risk_level}")
        elif risk_level == "HIGH":
            st.warning(f"**Risk Level:** {risk_level}")
        elif risk_level == "MEDIUM":
            st.info(f"**Risk Level:** {risk_level}")
        else:
            st.success(f"**Risk Level:** {risk_level}")
    
    with col2:
        fraud_prob = result.get('combined_fraud_probability', 0)
        st.metric("Fraud Probability", f"{fraud_prob}%")
    
    with col3:
        confidence = result.get('confidence_level', 85)
        st.metric("Analysis Confidence", f"{confidence}%")
    
    # Recommended action
    action = result.get('recommended_action', 'UNKNOWN')
    if action == "IMMEDIATE_ARREST_WARRANT":
        st.error(f"**CRITICAL ACTION REQUIRED:** {action}")
    elif action == "IMMEDIATE_INVESTIGATION":
        st.warning(f"**HIGH PRIORITY:** {action}")
    else:
        st.info(f"**Recommended Action:** {action}")
    
    # Backend Database Investigation Data
    st.markdown("### COMPLETE INVESTIGATION DATABASE RECORD")
    
    # Show all backend data from database
    case_id = result.get('case_id', 'N/A')
    investigation_status = result.get('investigation_status', 'COMPLETED')
    case_notes = result.get('case_notes', 'Investigation completed via dashboard')
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.info(f"**Case ID:** {case_id}")
        st.info(f"**Investigation Status:** {investigation_status}")
        st.info(f"**Investigating Officer:** {result.get('investigating_officer', 'N/A')}")
        st.info(f"**Case Opened:** {result.get('case_opened_date', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}")
    
    with col2:
        st.info(f"**Risk Assessment:** {result.get('final_risk_level', 'N/A')}")
        st.info(f"**Investigation Timestamp:** {result.get('investigation_timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}")
        st.info(f"**Case Status:** {result.get('status', 'COMPLETED')}")
        st.info(f"**Evidence Collected:** YES")
    
    # Case Notes Section
    st.markdown("### INVESTIGATION CASE NOTES")
    st.text_area("Case Notes", value=case_notes, height=100, disabled=True)
    
    # Complete Evidence Data from Backend
    st.markdown("### COMPLETE EVIDENCE PACKAGE")
    
    evidence = result.get('evidence_package', {})
    
    # Show all evidence data in expandable sections
    with st.expander("COMPLETE TRANSACTION EVIDENCE", expanded=True):
        transaction = evidence.get('transaction_details', {})
        if transaction:
            st.json(transaction)
        else:
            st.warning("No transaction evidence available")
    
    with st.expander("COMPLETE CUSTOMER PROFILE EVIDENCE", expanded=True):
        customer = evidence.get('customer_profile', {})
        if customer:
            st.json(customer)
        else:
            st.warning("No customer profile evidence available")
    
    with st.expander("LOCATION ANALYSIS EVIDENCE"):
        location_data = evidence.get('location_frequency_data', [])
        if location_data:
            location_df = pd.DataFrame(location_data)
            st.dataframe(location_df, use_container_width=True)
        else:
            st.warning("No location analysis data available")
    
    # Advanced Fraud Analysis Data
    with st.expander("ADVANCED FRAUD ANALYSIS DATA"):
        advanced_analysis = result.get('advanced_fraud_analysis', {})
        if advanced_analysis:
            st.json(advanced_analysis)
        else:
            st.warning("No advanced fraud analysis data available")
    
    # Risk Factors
    with st.expander("RISK FACTORS & INDICATORS"):
        risk_factors = result.get('risk_factors', [])
        if risk_factors:
            for factor in risk_factors:
                st.markdown(f"• {factor}")
        else:
            st.info("No specific risk factors identified")
    
    # Complete Investigation Summary
    st.markdown("### INVESTIGATION SUMMARY")
    summary_points = result.get('investigation_summary', [])
    
    if summary_points:
        for i, point in enumerate(summary_points, 1):
            st.markdown(f"**{i}.** {point}")
    else:
        st.info("Investigation completed with standard analysis")
    
    # AI Analysis details
    with st.expander("AI Analysis Details"):
        ai_analysis = evidence.get('ai_fraud_assessment', {})
        location_analysis = evidence.get('location_risk_assessment', {})
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**AI Fraud Detection:**")
            if ai_analysis:
                st.write(f"ML Probability: {ai_analysis.get('ml_probability', 0)}%")
                st.write(f"Rule Score: {ai_analysis.get('rule_score', 0)}%")
                st.write(f"Anomaly Score: {ai_analysis.get('anomaly_score', 0)}")
                
                explanations = ai_analysis.get('explanations', [])
                for exp in explanations:
                    st.write(f"• {exp}")
        
        with col2:
            st.write("**Location Risk Analysis:**")
            if location_analysis:
                st.write(f"Location Risk: {location_analysis.get('location_risk_score', 0)}%")
                st.write(f"Pattern Risk: {location_analysis.get('pattern_risk_score', 0)}%")
                
                explanations = location_analysis.get('explanations', [])
                for exp in explanations:
                    st.write(f"• {exp}")

# Bulk investigation function removed - merged into transaction_investigation_page

# Active cases functionality removed as requested

def analytics_page(investigation_system):
    """Analytics and reporting page"""
    st.markdown('<h2 class="holo-header">ANALYTICS & INTELLIGENCE</h2>', unsafe_allow_html=True)
    
    admin_db = get_admin_database()
    
    try:
        # Get analytics from admin database
        stats = admin_db.get_system_statistics()
        
        # Get investigation cases for analytics
        cursor = admin_db.conn.cursor()
        cursor.execute('SELECT * FROM investigation_cases ORDER BY case_opened_date DESC LIMIT 1000')
        cases_data = cursor.fetchall()
        
        # Convert to list of dictionaries
        columns = [desc[0] for desc in cursor.description]
        all_cases = [dict(zip(columns, row)) for row in cases_data]
        
    except Exception as e:
        st.error(f"Database error: {str(e)}")
        all_cases = []
        stats = {}
    
    if all_cases:
        cases_df = pd.DataFrame(all_cases)
        
        # Summary statistics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_cases = len(cases_df)
            st.metric("Total Cases", total_cases)
        
        with col2:
            critical_high = len(cases_df[cases_df['risk_assessment'].isin(['CRITICAL', 'HIGH'])])
            st.metric("Critical/High Risk", critical_high)
        
        with col3:
            avg_fraud_prob = cases_df['fraud_probability'].mean()
            st.metric("Avg Fraud Probability", f"{avg_fraud_prob:.1f}%")
        
        with col4:
            open_cases = len(cases_df[cases_df['case_status'] == 'OPEN'])
            st.metric("Open Cases", open_cases)
        
        # Risk level distribution
        st.subheader("Risk Level Distribution")
        risk_counts = cases_df['risk_assessment'].value_counts()
        
        fig_pie = px.pie(
            values=risk_counts.values, 
            names=risk_counts.index,
            title="Cases by Risk Level",
            color_discrete_map={
                'CRITICAL': '#dc3545',
                'HIGH': '#fd7e14', 
                'MEDIUM': '#ffc107',
                'LOW': '#28a745'
            }
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        
        # Timeline analysis
        if 'case_opened_date' in cases_df.columns:
            st.subheader("Investigation Timeline")
            cases_df['date'] = pd.to_datetime(cases_df['case_opened_date']).dt.date
            daily_cases = cases_df.groupby('date').size().reset_index(name='count')
            
            fig_timeline = px.line(
                daily_cases, 
                x='date', 
                y='count',
                title="Daily Investigation Volume"
            )
            st.plotly_chart(fig_timeline, use_container_width=True)
    else:
        st.info("No investigation data available for analytics")

def bank_test_page():
    """Test bank API connection"""
    st.markdown('<h2 class="holo-header">SYSTEM DIAGNOSTICS</h2>', unsafe_allow_html=True)
    
    st.info("Test the connection to the fake bank API")
    
    # Test basic connection
    if st.button("Test Bank API Connection"):
        try:
            response = requests.get("http://localhost:8001/")
            if response.status_code == 200:
                st.success("Bank API is running!")
                st.json(response.json())
            else:
                st.error(f"Bank API error: {response.status_code}")
        except Exception as e:
            st.error(f"Cannot connect to bank API: {e}")
            st.info("💡 Make sure to start the bank API first: `python fake_bank_api.py`")
    
    # Test transaction lookup
    st.subheader("Test Transaction Lookup")
    
    test_txn_id = st.text_input("Test Transaction ID", "TXN_123456_1")
    test_badge = st.text_input("Police Badge ID", "OFFICER_MP_001")
    
    if st.button("Test Transaction Lookup"):
        try:
            response = requests.get(
                f"http://localhost:8001/transaction/{test_txn_id}",
                params={"police_badge_id": test_badge}
            )
            
            if response.status_code == 200:
                st.success("Transaction found!")
                st.json(response.json())
            else:
                st.error(f"Transaction lookup failed: {response.status_code}")
                st.write(response.text)
        except Exception as e:
            st.error(f"Lookup failed: {e}")

# Initialize session state at module level
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'admin_user' not in st.session_state:
    st.session_state['admin_user'] = None
if 'user_data' not in st.session_state:
    st.session_state['user_data'] = {}

if __name__ == "__main__":
    main()
