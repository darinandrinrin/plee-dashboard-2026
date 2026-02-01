import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# --- 1. CONFIGURATION ---
st.set_page_config(
    page_title="PM Monday Report", 
    layout="wide", 
    page_icon="📊"
)

st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stDataFrame { border: 1px solid #e6e9ef; }
    h1, h2, h3 { color: #0e1117; font-family: 'Helvetica', sans-serif; }
</style>
""", unsafe_allow_html=True)

# --- 2. DATA LOADING ---
SHEET_ID = "1iEZJ3J_aAQiO79RA3fr_yOyw5Q7HbX93CYepKP8EvsA"
TAB_PROJECTS = "Projects_Master"
TAB_LOGS = "Weekly_Logs"

@st.cache_data
def load_data():
    base_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet="
    
    try:
        # A. Load Projects
        df_proj = pd.read_csv(base_url + TAB_PROJECTS)
        df_proj.columns = df_proj.columns.str.strip()

        # Smart Map
        col_map = {}
        for col in df_proj.columns:
            clean = col.replace(" ", "").lower()
            if "projectname" in clean: col_map[col] = "Project Name"
            elif "customer" in clean: col_map[col] = "Customer Project"
            elif "totalmanday" in clean: col_map[col] = "Total Manday"
            elif "billingtype" in clean: col_map[col] = "Billing Type"
            elif "phase" in clean: col_map[col] = "Phase"
        
        df_proj = df_proj.rename(columns=col_map)

        # Check Essential Columns
        if 'Project Name' not in df_proj.columns:
            st.error("❌ Error: ไม่พบคอลัมน์ Project Name")
            st.stop()
            
        # Default Values
        if 'Customer Project' not in df_proj.columns: df_proj['Customer Project'] = 'General'
        if 'Total Manday' not in df_proj.columns: df_proj['Total Manday'] = 0
        if 'Billing Type' not in df_proj.columns: df_proj['Billing Type'] = 'Chargeable'
        if 'Status' not in df_proj.columns: df_proj['Status'] = 'On Track'

        # B. Load Logs
        df_logs = pd.read_csv(base_url + TAB_LOGS)
        df_logs.columns = df_logs.columns.str.strip()
        
        # Smart Map Logs
        log_map = {}
        for col in df_logs.columns:
            clean = col.replace(" ", "").lower()
            if "projectname" in clean: log_map[col] = "Project Name"
            elif "wrapup" in clean: log_map[col] = "Wrap Up (Last Week)"
            elif "plan" in clean: log_map[col] = "Plan (This Week)"
            elif "issues" in clean: log_map[col] = "Issues / Risks"
            elif "action" in clean: log_map[col] = "Action Items"
        
        df_logs = df_logs.rename(columns=log_map)

        # C. Date Conversion
        date_cols = ['Timeline: Dev', 'Timeline: QA', 'Timeline: UAT', 'Timeline: Go-Live']
        for col in date_cols:
            if col in df_proj.columns:
                df_proj[col] = pd.to_datetime(df_proj[col], errors='coerce')
        
        if 'Date' in df_logs.columns:
            df_logs['Date'] = pd.to_datetime(df_logs['Date'], errors='coerce')
            
        return df_proj, df_logs

    except Exception as e:
        st.error(f"System Error: {e}")
        return pd.DataFrame(), pd.DataFrame()

# Load Data
df_projects, df_logs = load_data()
if df_projects.empty: st.stop()

# --- 3. SIDEBAR (NAVIGATION) ---
st.sidebar.header("📂 Project Navigator")

df_projects['Display_Name'] = df_projects.apply(
    lambda x: f"{x['Customer Project']} : {x['Project Name']}", axis=1
)

project_options = ["Overview"] + sorted(df_projects['Display_Name'].dropna().unique().tolist())
selection = st.sidebar.selectbox("Select Project:", project_options)

if selection != "Overview":
    selected_project_name = selection.split(" : ", 1)[1] 
else:
    selected_project_name = "Overview"

st.sidebar.markdown("---")
st.sidebar.caption("P'Lee Team Weekly Report Web v1 (With Charts)")
st.sidebar.caption("Powered by Poppy, Gemini, Streamlit & Plotly")

# --- 4. DASHBOARD DISPLAY ---

if selection == "Overview":
    # === OVERVIEW PAGE ===
    st.title("🚀 PMO Dashboard: Weekly Overview")
    st.markdown(f"**Report Date:** {datetime.today().strftime('%d %B %Y')}")
    st.markdown("---")

    # 1. Metrics
    c1, c2, c3, c4 = st.columns(4)
    total = len(df_projects)
    active = len(df_projects[df_projects['Status'] != 'Completed'])
    chargeable = df_projects[df_projects['Billing Type'] == 'Chargeable']['Total Manday'].sum()
    waive = df_projects[df_projects['Billing Type'] != 'Chargeable']['Total Manday'].sum()

    c1.metric("Total Projects", total)
    c2.metric("Active Projects", active)
    c3.metric("Chargeable MD", f"{chargeable:,.0f}")
    c4.metric("Waive MD", f"{waive:,.0f}")
    
    st.markdown("---")

    # 2. Charts (กู้คืนมาแล้วค่ะ! 🎉)
    st.subheader("📊 Portfolio Analysis")
    chart_c1, chart_c2 = st.columns(2)
    
    with chart_c1:
        # Pie Chart: Billing Type
        fig_pie = px.pie(
            df_projects, 
            names='Billing Type', 
            values='Total Manday', 
            title='Effort Distribution',
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with chart_c2:
        # Bar Chart: Status
        status_counts = df_projects['Status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        fig_bar = px.bar(
            status_counts, 
            x='Status', 
            y='Count', 
            title='Project Health Status',
            color='Status',
            text='Count',
            color_discrete_map={'🟢 On Track': '#00CC96', '🟡 At Risk': '#FFA15A', '🔴 Delayed': '#EF553B'}
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # 3. Table
    st.subheader("📋 Project Timeline Tracking")
    
    show_cols = ['Customer Project', 'Project Name', 'PM Owner', 'Status', 'Timeline: UAT', 'Timeline: Go-Live']
    valid_cols = [c for c in show_cols if c in df_projects.columns]
    
    st.dataframe(
        df_projects[valid_cols].sort_values(by=['Customer Project', 'Timeline: Go-Live']),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Timeline: Go-Live": st.column_config.DateColumn("Go-Live", format="D MMM YYYY"),
            "Timeline: UAT": st.column_config.DateColumn("UAT", format="D MMM YYYY")
        }
    )

else:
    # === PROJECT DETAIL PAGE ===
    try:
        proj_data = df_projects[df_projects['Project Name'] == selected_project_name].iloc[0]
        proj_logs = df_logs[df_logs['Project Name'] == selected_project_name].sort_values(by='Date', ascending=False)
    except IndexError:
        st.error("Project data not found.")
        st.stop()

    # Header
    st.title(f"📌 {proj_data['Project Name']}")
    st.subheader(f"🏢 Customer: {proj_data.get('Customer Project', '-')}")
    
    # Status
    status = str(proj_data.get('Status', '-'))
    phase = str(proj_data.get('Phase', '-'))
    color = "green" if "On Track" in status else "orange" if "At Risk" in status else "red"
    
    st.markdown(f"#### :{color}[**Status: {status}**] | **Phase:** {phase}")
    
    # Timeline
    st.markdown("##### 🗓️ Project Milestones")
    
    d_dev = proj_data.get('Timeline: Dev', '-')
    d_qa = proj_data.get('Timeline: QA', '-')
    d_uat = proj_data.get('Timeline: UAT', '-')
    d_live = proj_data.get('Timeline: Go-Live', '-')

    t1, t2, t3, t4 = st.columns(4)
    with t1: st.info(f"**Dev End**\n\n{d_dev}")
    with t2: st.info(f"**QA End**\n\n{d_qa}")
    with t3: st.warning(f"**UAT End**\n\n{d_uat}")
    with t4: st.success(f"**Go-Live**\n\n{d_live}")
    
    st.markdown("---")

    # Latest Log
    st.subheader("📝 Latest Update")
    if not proj_logs.empty:
        latest = proj_logs.iloc[0]
        
        txt_wrap = latest.get('Wrap Up (Last Week)', '-')
        txt_risk = latest.get('Issues / Risks', '-')
        txt_plan = latest.get('Plan (This Week)', '-')
        txt_act = latest.get('Action Items', '-')
        
        c1, c2 = st.columns(2)
        with c1:
            st.success(f"**✅ Wrap Up:**\n\n{txt_wrap}")
            st.error(f"**⚠️ Issues / Risks:**\n\n{txt_risk}")
        with c2:
            st.info(f"**📅 Plan:**\n\n{txt_plan}")
            st.warning(f"**⚡ Action Items:**\n\n{txt_act}")
            
        st.caption(f"Update Date: {latest['Date'].strftime('%d %B %Y')}")
    else:
        st.warning("No logs found.")

    # History
    with st.expander("📜 View History Logs"):
        h_cols = ['Date', 'Wrap Up (Last Week)', 'Issues / Risks']
        valid_h = [c for c in h_cols if c in proj_logs.columns]
        st.dataframe(proj_logs[valid_h], use_container_width=True, hide_index=True)