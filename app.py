"""app.py — Qlik → Power BI Intelligence Suite · Upload-First, Zero-Credentials"""
import streamlit as st

st.set_page_config(
    page_title="Qlik → Power BI Suite",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0D1B2A 0%,#1A3A5C 100%);border-right:1px solid #2A5080;}
[data-testid="stSidebar"] *{color:#E8EDF2 !important;}
.main .block-container{background:#F4F7FB;padding:1.5rem 2rem;}
.hero{background:linear-gradient(135deg,#0D1B2A 0%,#1A3A5C 50%,#2A6496 100%);border-radius:14px;padding:2.2rem 2.6rem;color:white;margin-bottom:1.5rem;}
.hero h1{font-size:1.9rem;font-weight:700;margin:0;letter-spacing:-0.02em;}
.hero p{font-size:0.95rem;color:#A8C4DC;margin:0.5rem 0 0;}
.hero .tag{display:inline-block;background:rgba(255,255,255,0.12);border-radius:20px;padding:3px 12px;font-size:0.72rem;font-weight:600;margin-right:6px;margin-top:0.8rem;letter-spacing:0.04em;}
.step-card{background:white;border-radius:10px;padding:1.2rem 1.4rem;margin-bottom:0.8rem;display:flex;align-items:flex-start;gap:1rem;box-shadow:0 2px 8px rgba(0,0,0,0.06);}
.step-card .step-num{background:#1A3A5C;color:white;border-radius:50%;width:32px;height:32px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.9rem;flex-shrink:0;}
.step-card .step-body .step-title{font-weight:700;color:#1A3A5C;font-size:0.92rem;}
.step-card .step-body .step-desc{font-size:0.82rem;color:#6B7280;margin-top:0.2rem;}
.step-card .step-body .step-note{font-size:0.75rem;color:#10B981;margin-top:0.3rem;font-weight:600;}
.upload-cta{background:linear-gradient(135deg,#1A3A5C,#2A6496);border-radius:12px;padding:1.5rem 2rem;color:white;text-align:center;margin:1rem 0;}
.upload-cta h3{font-size:1.2rem;font-weight:700;margin:0;}
.upload-cta p{font-size:0.85rem;color:#A8C4DC;margin:0.4rem 0 0;}
.no-cred-badge{background:#D1FAE5;border:1px solid #10B981;border-radius:8px;padding:0.7rem 1rem;color:#065F46;font-weight:600;font-size:0.85rem;margin:0.6rem 0;}
.section-header{font-size:0.9rem;font-weight:700;color:#1A3A5C;border-bottom:2px solid #1A3A5C;padding-bottom:0.3rem;margin:1.2rem 0 0.7rem;text-transform:uppercase;letter-spacing:0.05em;}
.stButton>button{background:#1A3A5C;color:white;border:none;border-radius:6px;font-weight:600;padding:0.4rem 1.2rem;}
.stButton>button:hover{background:#2A6496;}
</style>""", unsafe_allow_html=True)

# ── Session defaults ──────────────────────────────────────────────────────────
if "pipeline_log" not in st.session_state:
    st.session_state.pipeline_log = []

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚡ AWM Pipeline Suite")
    st.markdown("---")

    upload_result = st.session_state.get("qlik_upload_result")
    if upload_result:
        st.markdown("**📂 Data Loaded:**")
        for f in upload_result.get("files", []):
            st.markdown(f"✅ `{f}`")
        st.markdown(f"**{len(upload_result.get('tables',[]))}** tables · **{len(upload_result.get('fields',[]))}** fields")
        if st.button("🗑 Clear Upload & Restart"):
            for key in ["qlik_upload_result", "report_data", "report_config", "informatica_mappings"]:
                st.session_state.pop(key, None)
            st.rerun()
    else:
        st.warning("No data loaded — go to Stage 1 to upload")

    st.markdown("---")
    st.markdown("""
    **Pipeline Stages**
    - 🏠 Home
    - 🔵 Stage 1 · Qlik Upload
    - ⚙️ Stage 2 · Informatica Scripts
    - 🐝 Stage 3 · Hive Explorer
    - 📊 Stage 4 · Power BI Visuals
    - 📄 Stage 5 · Paginated Reports
    - 🔁 Pipeline Status
    """)
    st.markdown("---")
    st.caption("PwC AWM · v2.0 · Zero-credential pipeline")

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>⚡ Qlik → Power BI Intelligence Suite</h1>
  <p>Upload your Qlik data export — the pipeline handles everything from ETL script generation to interactive dashboards and paginated reports</p>
  <div>
    <span class="tag">🚫 No API Keys</span>
    <span class="tag">🚫 No Server Connections</span>
    <span class="tag">✅ Just Upload & Go</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Zero-credentials callout ──────────────────────────────────────────────────
st.markdown("""
<div class="no-cred-badge">
  ✅ This tool requires <strong>zero credentials</strong>. 
  Upload your Qlik export file (QVF, QVD, Excel, CSV, JSON) and the entire pipeline runs on that data — 
  no Qlik API key, no Informatica server, no Hive connection, no Power BI credentials needed.
</div>
""", unsafe_allow_html=True)

# ── Quick upload shortcut ─────────────────────────────────────────────────────
st.markdown("""
<div class="upload-cta">
  <h3>📂 Start Here — Upload Your Qlik File</h3>
  <p>Go to Stage 1 → Qlik Upload in the left sidebar to begin</p>
</div>
""", unsafe_allow_html=True)

# ── How it works ──────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">How It Works — 5 Stages</div>', unsafe_allow_html=True)

steps = [
    ("🔵", "1", "Upload Qlik Export",
     "Upload any Qlik export: .qvf app bundle, .qvd data file, Excel, CSV, or JSON. The parser extracts all tables, fields, and load scripts automatically.",
     "✅ No Qlik server needed — works with any exported file"),
    ("⚙️", "2", "Auto-Generate Informatica Mappings",
     "Informatica mapping XML files are generated for every table in your data — ready to import into your Informatica PowerCenter or Cloud environment.",
     "✅ No Informatica connection — generates .xml files you can import"),
    ("🐝", "3", "Explore & Query in Hive Explorer",
     "Query your uploaded data in-memory using pandas syntax. Preview tables, run filters, export results, and see data quality profiles.",
     "✅ No Hive server — runs entirely in-memory"),
    ("📊", "4", "Build Power BI Dashboards",
     "Auto-generated interactive dashboards: bar charts, scatter plots, trend lines, KPIs, filters — built directly from your data.",
     "✅ No Power BI workspace — full interactive charts in Streamlit"),
    ("📄", "5", "Generate Paginated Reports",
     "Create parameterized paginated reports with page headers, footers, filters — export as styled Excel. Also generates .rdl templates for Power BI Report Builder.",
     "✅ No Power BI Premium — Excel export works for everyone"),
]

for icon, num, title, desc, note in steps:
    st.markdown(f"""
    <div class="step-card">
      <div class="step-num">{num}</div>
      <div class="step-body">
        <div class="step-title">{icon} {title}</div>
        <div class="step-desc">{desc}</div>
        <div class="step-note">{note}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

# ── What files can I upload? ──────────────────────────────────────────────────
st.markdown('<div class="section-header">What Files Can I Upload?</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)
formats = [
    (".qvf", "Qlik App Bundle", "Export from Qlik Management Console → Apps → Export"),
    (".qvd", "Qlik Data File", "STORE TableName INTO [file.qvd] (qvd); in load script"),
    (".xlsx / .xls", "Excel Export", "Right-click any Qlik table → Export data → Excel"),
    (".csv", "CSV Export", "Right-click any Qlik table → Export data → CSV"),
    (".json", "REST API Export", "Qlik REST API response saved as .json"),
    (".txt", "Load Script", "Copy-paste your Qlik load script into a .txt file"),
]
for i, (ext, name, how) in enumerate(formats):
    with col1 if i % 2 == 0 else col2:
        st.markdown(f"""
        <div style="background:white;border-radius:8px;padding:0.7rem 1rem;margin-bottom:0.5rem;border-left:3px solid #1A3A5C;box-shadow:0 1px 4px rgba(0,0,0,0.05);">
          <div style="font-weight:700;color:#1A3A5C;font-size:0.85rem;">{ext} — {name}</div>
          <div style="font-size:0.75rem;color:#6B7280;margin-top:0.15rem;"><em>{how}</em></div>
        </div>
        """, unsafe_allow_html=True)

# ── Pipeline log ──────────────────────────────────────────────────────────────
log = st.session_state.get("pipeline_log", [])
if log:
    st.markdown('<div class="section-header">Session Pipeline Log</div>', unsafe_allow_html=True)
    for entry in reversed(log):
        st.markdown(f"""
        <div style="background:#F0FDF4;border-left:3px solid #10B981;padding:0.5rem 0.8rem;border-radius:0 6px 6px 0;margin-bottom:0.3rem;font-size:0.82rem;">
          <strong>{entry.get('status','')} {entry.get('stage','')}</strong>
          <span style="color:#6B7280;"> · {entry.get('tables','—')} items processed</span>
        </div>""", unsafe_allow_html=True)
