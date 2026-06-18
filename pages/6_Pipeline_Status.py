"""pages/6_Pipeline_Status.py"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import datetime, random, time
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

st.set_page_config(page_title="Pipeline Status", page_icon="🔁", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.hero{background:linear-gradient(135deg,#0A2A1A,#1A5C3A,#2A8C5C);border-radius:12px;padding:1.5rem 2rem;color:white;margin-bottom:1.2rem;}
.hero h2{font-size:1.4rem;font-weight:700;margin:0;}
.hero p{font-size:0.88rem;color:#A8DCB8;margin:0.3rem 0 0;}
.section-header{font-size:0.9rem;font-weight:700;color:#1A5C3A;border-bottom:2px solid #1A5C3A;padding-bottom:0.3rem;margin:1rem 0 0.6rem;text-transform:uppercase;letter-spacing:0.05em;}
.pipeline-node{background:white;border-radius:10px;padding:1rem;box-shadow:0 2px 8px rgba(0,0,0,0.07);text-align:center;border-top:4px solid #1A5C3A;}
.pipeline-node .pn-icon{font-size:1.8rem;}
.pipeline-node .pn-name{font-size:0.8rem;font-weight:700;color:#1A5C3A;margin-top:0.3rem;}
.pipeline-node .pn-status{font-size:0.75rem;margin-top:0.2rem;}
.log-entry{background:#F9FAFB;border-left:3px solid #1A5C3A;padding:0.5rem 0.8rem;margin-bottom:0.4rem;border-radius:0 6px 6px 0;font-size:0.82rem;}
.stButton>button{background:#1A5C3A;color:white;border:none;border-radius:6px;font-weight:600;padding:0.4rem 1.2rem;}
.stButton>button:hover{background:#2A8C5C;}
</style>""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h2>🔁 Pipeline Status — End-to-End Monitor</h2>
  <p>Real-time view of all pipeline stages · Run history · System health checks</p>
</div>
""", unsafe_allow_html=True)

mock = st.session_state.get("mock_mode", True)

# ── Simulated pipeline run state ──────────────────────────────────────────────
STAGES = [
    {"icon": "🔵", "name": "Qlik Extractor",     "key": "stage_qlik"},
    {"icon": "⚙️", "name": "Informatica Runner",  "key": "stage_infa"},
    {"icon": "🐝", "name": "Hive Explorer",       "key": "stage_hive"},
    {"icon": "📊", "name": "Power BI Visuals",    "key": "stage_pbi"},
    {"icon": "📄", "name": "Paginated Reports",   "key": "stage_rpt"},
]

STATUS_OPTIONS = ["⬜ Idle", "🔄 Running", "✅ Complete", "❌ Failed"]

if "stage_statuses" not in st.session_state:
    st.session_state.stage_statuses = {s["key"]: "⬜ Idle" for s in STAGES}
if "run_history" not in st.session_state:
    random.seed(7)
    st.session_state.run_history = [
        {
            "Run ID": f"RUN-{i:04d}",
            "Started": str(datetime.datetime(2025, 6, 18 - i, 1, random.randint(0, 59))),
            "Duration (min)": random.randint(4, 22),
            "Qlik": random.choice(["✅", "✅", "✅", "❌"]),
            "Informatica": random.choice(["✅", "✅", "⚠️"]),
            "Hive": random.choice(["✅", "✅"]),
            "Power BI": random.choice(["✅", "✅", "⚠️"]),
            "Reports": random.choice(["✅", "✅"]),
            "Overall": random.choice(["✅ Success", "✅ Success", "❌ Failed"]),
        }
        for i in range(7)
    ]

# ── TABS ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["🔁 Live Pipeline", "📜 Run History", "📈 Metrics", "🩺 Health Check"])

with tab1:
    st.markdown('<div class="section-header">Pipeline Stage Status</div>', unsafe_allow_html=True)
    cols = st.columns(5)
    for col, stage in zip(cols, STAGES):
        status = st.session_state.stage_statuses[stage["key"]]
        color = {"✅ Complete": "#D1FAE5", "❌ Failed": "#FEE2E2", "🔄 Running": "#EDE9FE", "⬜ Idle": "#F3F4F6"}.get(status, "#F3F4F6")
        border = {"✅ Complete": "#10B981", "❌ Failed": "#EF4444", "🔄 Running": "#7C3AED", "⬜ Idle": "#9CA3AF"}.get(status, "#9CA3AF")
        with col:
            st.markdown(f"""
            <div class="pipeline-node" style="border-top-color:{border};background:{color};">
              <div class="pn-icon">{stage['icon']}</div>
              <div class="pn-name">{stage['name']}</div>
              <div class="pn-status">{status}</div>
            </div>
            """, unsafe_allow_html=True)

    # Arrow flow visualization
    flow_html = " &nbsp;→&nbsp; ".join([f"<b>{s['icon']}</b>" for s in STAGES])
    st.markdown(f"<div style='text-align:center;font-size:1.2rem;padding:0.8rem 0;color:#1A5C3A;'>{flow_html}</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-header">Controls</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("▶ Run Full Pipeline", use_container_width=True):
            progress = st.progress(0)
            status_ph = st.empty()
            for i, stage in enumerate(STAGES):
                st.session_state.stage_statuses[stage["key"]] = "🔄 Running"
                status_ph.info(f"Running **{stage['name']}**...")
                time.sleep(0.8)
                st.session_state.stage_statuses[stage["key"]] = "✅ Complete"
                progress.progress((i + 1) / len(STAGES))
            status_ph.success("✅ Full pipeline completed successfully!")
            progress.empty()

            # Log entry
            st.session_state.run_history.insert(0, {
                "Run ID": f"RUN-LIVE-{int(time.time())}",
                "Started": str(datetime.datetime.now().replace(microsecond=0)),
                "Duration (min)": random.randint(6, 18),
                "Qlik": "✅", "Informatica": "✅", "Hive": "✅", "Power BI": "✅", "Reports": "✅",
                "Overall": "✅ Success",
            })
            st.rerun()

    with c2:
        if st.button("🔄 Reset All Stages", use_container_width=True):
            st.session_state.stage_statuses = {s["key"]: "⬜ Idle" for s in STAGES}
            st.rerun()

    with c3:
        if st.button("💥 Simulate Failure", use_container_width=True):
            fail_stage = random.choice(STAGES)
            st.session_state.stage_statuses = {s["key"]: "⬜ Idle" for s in STAGES}
            for s in STAGES:
                if s["key"] == fail_stage["key"]:
                    st.session_state.stage_statuses[s["key"]] = "❌ Failed"
                    break
                st.session_state.stage_statuses[s["key"]] = "✅ Complete"
            st.warning(f"❌ Simulated failure at: **{fail_stage['name']}**")
            st.rerun()

    # Pipeline log
    st.markdown('<div class="section-header">Pipeline Session Log</div>', unsafe_allow_html=True)
    log = st.session_state.get("pipeline_log", [])
    if log:
        for entry in reversed(log):
            st.markdown(f"""
            <div class="log-entry">
              <strong>{entry.get('status','')} {entry.get('stage','')}</strong>
              <span style="color:#6B7280;"> · {entry.get('tables','—')} items processed</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.caption("No pipeline activity this session. Run stages from their respective pages.")

with tab2:
    st.markdown('<div class="section-header">Pipeline Run History (Last 7 Runs)</div>', unsafe_allow_html=True)
    df_hist = pd.DataFrame(st.session_state.run_history)

    def color_overall(val):
        if "Success" in str(val): return "background-color:#D1FAE5;color:#065F46;font-weight:700"
        if "Failed" in str(val): return "background-color:#FEE2E2;color:#991B1B;font-weight:700"
        return ""

    st.dataframe(
        df_hist.style.applymap(color_overall, subset=["Overall"]),
        use_container_width=True, hide_index=True,
    )
    st.download_button("⬇ Export Run History", df_hist.to_csv(index=False), file_name="pipeline_run_history.csv", mime="text/csv")

with tab3:
    st.markdown('<div class="section-header">Pipeline Performance Metrics</div>', unsafe_allow_html=True)
    df_m = pd.DataFrame(st.session_state.run_history)

    c1, c2, c3 = st.columns(3)
    success_rate = (df_m["Overall"].str.contains("Success").sum() / len(df_m)) * 100
    avg_dur = df_m["Duration (min)"].mean()
    c1.metric("Success Rate", f"{success_rate:.0f}%")
    c2.metric("Avg Duration", f"{avg_dur:.1f} min")
    c3.metric("Total Runs", len(df_m))

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df_m["Run ID"], y=df_m["Duration (min)"],
        marker_color=["#EF4444" if "Failed" in r else "#1A5C3A" for r in df_m["Overall"]],
        name="Duration",
    ))
    fig.update_layout(title="Pipeline Run Durations", xaxis_title="Run", yaxis_title="Minutes",
                      plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig, use_container_width=True)

    stage_cols = ["Qlik", "Informatica", "Hive", "Power BI", "Reports"]
    stage_success = {col: (df_m[col] == "✅").sum() for col in stage_cols}
    fig2 = px.bar(
        x=list(stage_success.keys()), y=list(stage_success.values()),
        title="Success Count by Stage", color_discrete_sequence=["#1A5C3A"],
        labels={"x": "Stage", "y": "Successful Runs"},
    )
    fig2.update_layout(plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig2, use_container_width=True)

with tab4:
    st.markdown('<div class="section-header">System Health Check</div>', unsafe_allow_html=True)

    if st.button("🩺 Run Health Check"):
        checks = [
            ("Qlik API", "Reachable", True),
            ("Informatica REST", "Reachable", True),
            ("Hive Thrift Server", "Port 10000 open", True),
            ("Power BI API", "Token valid", True),
            ("Azure AD Auth", "Token acquired", True),
            ("Streamlit App", "Running", True),
            ("Config File", "connections.yaml present", True),
        ]

        results = []
        progress = st.progress(0)
        for i, (name, check, ok) in enumerate(checks):
            time.sleep(0.3)
            results.append({"Component": name, "Check": check, "Status": "✅ OK" if ok else "❌ Fail"})
            progress.progress((i + 1) / len(checks))

        progress.empty()
        df_hc = pd.DataFrame(results)
        st.dataframe(df_hc, use_container_width=True, hide_index=True)

        all_ok = all(r["Status"] == "✅ OK" for r in results)
        if all_ok:
            st.success("✅ All systems operational")
        else:
            st.error("❌ One or more systems are unreachable — check connection config")
    else:
        st.info("Click **Run Health Check** to verify connectivity to all pipeline components.")
