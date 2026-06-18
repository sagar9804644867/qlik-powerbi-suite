"""pages/4_PowerBI_Visuals.py — Build Power BI-style dashboards from uploaded data. No PBI connection needed."""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

st.set_page_config(page_title="Power BI Visuals", page_icon="📊", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.hero{background:linear-gradient(135deg,#0A1A3A,#1A3A8C,#2A5CC8);border-radius:12px;padding:1.5rem 2rem;color:white;margin-bottom:1.2rem;}
.hero h2{font-size:1.4rem;font-weight:700;margin:0;}
.hero p{font-size:0.88rem;color:#A8C4F8;margin:0.3rem 0 0;}
.section-header{font-size:0.9rem;font-weight:700;color:#1A3A8C;border-bottom:2px solid #1A3A8C;padding-bottom:0.3rem;margin:1rem 0 0.6rem;text-transform:uppercase;letter-spacing:0.05em;}
.kpi-card{background:white;border-radius:10px;padding:1rem 1.2rem;box-shadow:0 2px 8px rgba(0,0,0,0.08);text-align:center;border-top:4px solid #1A3A8C;}
.kpi-val{font-size:2rem;font-weight:700;color:#1A3A8C;}
.kpi-lbl{font-size:0.72rem;color:#6B7280;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;margin-top:0.2rem;}
.stButton>button{background:#1A3A8C;color:white;border:none;border-radius:6px;font-weight:600;padding:0.4rem 1.2rem;}
.stButton>button:hover{background:#2A5CC8;}
</style>""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h2>📊 Stage 4 — Power BI Visual Builder</h2>
  <p>Build interactive dashboards from your uploaded Qlik data · Auto-generates charts, KPIs, and drill-down visuals</p>
</div>
""", unsafe_allow_html=True)

upload_result = st.session_state.get("qlik_upload_result")
if not upload_result:
    st.warning("⚠️ No data loaded yet.")
    st.info("👉 Go to **Stage 1 — Qlik Upload** and upload your Qlik export file first.")
    st.stop()

raw_data = upload_result.get("raw_data", {})
if not raw_data:
    st.warning("No tabular data found. Upload an Excel or CSV export from Qlik in Stage 1.")
    st.stop()

table_names = list(raw_data.keys())

# ── Tabs: one auto-dashboard per table + a custom builder ────────────────────
tab_labels = [f"📊 {t}" for t in table_names[:5]] + ["🔧 Custom Builder", "📐 PBI Schema Export"]
tabs = st.tabs(tab_labels)

# ── Auto-dashboard for each uploaded table ────────────────────────────────────
for i, tname in enumerate(table_names[:5]):
    with tabs[i]:
        df = raw_data[tname].copy()
        num_cols = df.select_dtypes(include="number").columns.tolist()
        cat_cols = df.select_dtypes(include="object").columns.tolist()
        date_cols = [c for c in df.columns if any(k in c.lower() for k in ["date", "dt", "time", "day", "month", "year"])]

        st.markdown(f'<div class="section-header">{tname} — Auto Dashboard</div>', unsafe_allow_html=True)
        st.caption(f"{len(df):,} rows · {len(df.columns)} columns · {len(num_cols)} numeric · {len(cat_cols)} categorical")

        # ── KPI row ──────────────────────────────────────────────────────────
        kpi_cols = st.columns(min(4, max(1, len(num_cols))))
        for j, nc in enumerate(num_cols[:4]):
            with kpi_cols[j]:
                val = df[nc].sum() if df[nc].sum() > df[nc].mean() * 2 else df[nc].mean()
                label = "Total" if df[nc].sum() > df[nc].mean() * 10 else "Avg"
                fmt = f"{val:,.0f}" if val > 100 else f"{val:,.2f}"
                st.markdown(f"""
                <div class="kpi-card">
                  <div class="kpi-val">{fmt}</div>
                  <div class="kpi-lbl">{label} {nc}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("")

        # ── Auto charts ──────────────────────────────────────────────────────
        if cat_cols and num_cols:
            c1, c2 = st.columns(2)
            with c1:
                # Bar: top category by first numeric
                cat = cat_cols[0]
                num = num_cols[0]
                grp = df.groupby(cat)[num].mean().reset_index().sort_values(num, ascending=False).head(10)
                fig = px.bar(grp, x=cat, y=num, title=f"Avg {num} by {cat}",
                             color=num, color_continuous_scale="Blues")
                fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            with c2:
                # Pie: distribution of first categorical
                vc = df[cat].value_counts().reset_index()
                vc.columns = [cat, "count"]
                fig2 = px.pie(vc.head(8), names=cat, values="count", title=f"{cat} Distribution")
                fig2.update_layout(paper_bgcolor="white")
                st.plotly_chart(fig2, use_container_width=True)

        if len(num_cols) >= 2:
            c3, c4 = st.columns(2)
            with c3:
                fig3 = px.histogram(df, x=num_cols[0], title=f"{num_cols[0]} Distribution",
                                    color_discrete_sequence=["#1A3A8C"])
                fig3.update_layout(plot_bgcolor="white", paper_bgcolor="white")
                st.plotly_chart(fig3, use_container_width=True)
            with c4:
                if len(num_cols) >= 2:
                    fig4 = px.scatter(df, x=num_cols[0], y=num_cols[1],
                                      color=cat_cols[0] if cat_cols else None,
                                      title=f"{num_cols[0]} vs {num_cols[1]}")
                    fig4.update_layout(plot_bgcolor="white", paper_bgcolor="white")
                    st.plotly_chart(fig4, use_container_width=True)

        # Date trend if available
        if date_cols and num_cols:
            try:
                df_dt = df.copy()
                df_dt[date_cols[0]] = pd.to_datetime(df_dt[date_cols[0]], errors="coerce")
                df_dt = df_dt.dropna(subset=[date_cols[0]])
                if not df_dt.empty:
                    df_dt["_period"] = df_dt[date_cols[0]].dt.to_period("M").astype(str)
                    trend = df_dt.groupby("_period")[num_cols[0]].mean().reset_index()
                    fig5 = px.line(trend, x="_period", y=num_cols[0],
                                   title=f"{num_cols[0]} Trend by Month", markers=True,
                                   color_discrete_sequence=["#1A3A8C"])
                    fig5.update_layout(plot_bgcolor="white", paper_bgcolor="white")
                    st.plotly_chart(fig5, use_container_width=True)
            except Exception:
                pass

        # Filters + filtered table
        st.markdown('<div class="section-header">Filtered Data Table</div>', unsafe_allow_html=True)
        filter_cols = st.columns(min(3, len(cat_cols)))
        active_filters = {}
        for j, cc in enumerate(cat_cols[:3]):
            with filter_cols[j]:
                opts = ["All"] + sorted(df[cc].dropna().unique().tolist())
                sel = st.selectbox(cc, opts, key=f"filt_{tname}_{cc}")
                if sel != "All":
                    active_filters[cc] = sel

        df_filtered = df.copy()
        for col, val in active_filters.items():
            df_filtered = df_filtered[df_filtered[col] == val]

        st.caption(f"{len(df_filtered):,} rows after filters")
        st.dataframe(df_filtered.head(500), use_container_width=True, hide_index=True)

        import io
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            df_filtered.to_excel(w, index=False, sheet_name=tname[:31])
        buf.seek(0)
        st.download_button(f"⬇ Export {tname} Dashboard Data",
            data=buf, file_name=f"{tname}_dashboard.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"dl_{tname}")

# ── Custom Builder tab ────────────────────────────────────────────────────────
with tabs[len(table_names[:5])]:
    st.markdown('<div class="section-header">Custom Chart Builder</div>', unsafe_allow_html=True)
    st.caption("Build any chart from any uploaded table")

    cb_table = st.selectbox("Table", table_names)
    df_cb = raw_data[cb_table].copy()

    col1, col2, col3 = st.columns(3)
    chart_type = col1.selectbox("Chart Type", ["Bar", "Line", "Scatter", "Pie", "Histogram", "Box", "Heatmap"])
    x_col = col2.selectbox("X axis", df_cb.columns.tolist())
    y_col = col3.selectbox("Y axis / Value", df_cb.columns.tolist())

    col4, col5 = st.columns(2)
    color_col = col4.selectbox("Color by", ["(none)"] + df_cb.columns.tolist())
    agg_func = col5.selectbox("Aggregation", ["None (raw)", "Sum", "Mean", "Count", "Max", "Min"])

    if agg_func != "None (raw)":
        agg_map = {"Sum": "sum", "Mean": "mean", "Count": "count", "Max": "max", "Min": "min"}
        grp_cols = [x_col] + ([color_col] if color_col != "(none)" else [])
        try:
            df_cb = df_cb.groupby(grp_cols)[y_col].agg(agg_map[agg_func]).reset_index()
        except Exception:
            pass

    color_arg = color_col if color_col != "(none)" else None

    if st.button("📊 Build Chart"):
        try:
            if chart_type == "Bar":
                fig = px.bar(df_cb, x=x_col, y=y_col, color=color_arg, title=f"{y_col} by {x_col}")
            elif chart_type == "Line":
                fig = px.line(df_cb, x=x_col, y=y_col, color=color_arg, title=f"{y_col} over {x_col}", markers=True)
            elif chart_type == "Scatter":
                fig = px.scatter(df_cb, x=x_col, y=y_col, color=color_arg, title=f"{x_col} vs {y_col}")
            elif chart_type == "Pie":
                fig = px.pie(df_cb, names=x_col, values=y_col, title=f"{y_col} by {x_col}")
            elif chart_type == "Histogram":
                fig = px.histogram(df_cb, x=x_col, color=color_arg, title=f"{x_col} Distribution")
            elif chart_type == "Box":
                fig = px.box(df_cb, x=color_arg, y=y_col, title=f"{y_col} Box Plot")
            elif chart_type == "Heatmap":
                pivot = df_cb.pivot_table(index=x_col, columns=color_arg or y_col, values=y_col, aggfunc="mean") if color_arg else None
                if pivot is not None:
                    fig = px.imshow(pivot, title="Heatmap", color_continuous_scale="Blues")
                else:
                    st.warning("Heatmap needs a Color column")
                    st.stop()
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Chart error: {e}")

# ── PBI Schema Export tab ─────────────────────────────────────────────────────
with tabs[-1]:
    st.markdown('<div class="section-header">Power BI Dataset Schema Export</div>', unsafe_allow_html=True)
    st.caption("Use this JSON to push your data to a real Power BI workspace via REST API")
    pbi_schema = upload_result.get("pbi_schema", [])
    if pbi_schema:
        st.json(pbi_schema)
        import json
        st.download_button("⬇ Download PBI Schema JSON",
            data=json.dumps(pbi_schema, indent=2),
            file_name="powerbi_schema.json", mime="application/json")
        st.markdown('<div class="section-header">Power BI REST API Push — Code Snippet</div>', unsafe_allow_html=True)
        code = '''import requests, msal

# 1. Get token
app = msal.ConfidentialClientApplication(CLIENT_ID, CLIENT_SECRET, authority=f"https://login.microsoftonline.com/{TENANT_ID}")
token = app.acquire_token_for_client(["https://analysis.windows.net/powerbi/api/.default"])["access_token"]

headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# 2. Create dataset
schema = ''' + str(pbi_schema)[:200] + '''... (from pbi_schema.json)

resp = requests.post(
    f"https://api.powerbi.com/v1.0/myorg/groups/{WORKSPACE_ID}/datasets",
    headers=headers, json={"name": "AWM_Dataset", "defaultMode": "Push", "tables": schema}
)
dataset_id = resp.json()["id"]

# 3. Push rows
rows = df.to_dict(orient="records")  # your dataframe
requests.post(
    f"https://api.powerbi.com/v1.0/myorg/groups/{WORKSPACE_ID}/datasets/{dataset_id}/tables/YOUR_TABLE/rows",
    headers=headers, json={"rows": rows}
)'''
        st.code(code, language="python")
    else:
        st.info("No schema generated — upload a file with field data in Stage 1.")

st.markdown("---")
st.success("✅ **Stage 4 complete.** Go to **Stage 5 → Paginated Reports** to generate printable reports.")
