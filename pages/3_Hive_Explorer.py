"""pages/3_Hive_Explorer.py — Query uploaded data as if it were in Hive. No connection needed."""
import streamlit as st
import pandas as pd
import plotly.express as px
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

st.set_page_config(page_title="Hive Explorer", page_icon="🐝", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.hero{background:linear-gradient(135deg,#1A2E0A,#2E5C1A,#4A8C2A);border-radius:12px;padding:1.5rem 2rem;color:white;margin-bottom:1.2rem;}
.hero h2{font-size:1.4rem;font-weight:700;margin:0;}
.hero p{font-size:0.88rem;color:#B8DCA8;margin:0.3rem 0 0;}
.section-header{font-size:0.9rem;font-weight:700;color:#2E5C1A;border-bottom:2px solid #2E5C1A;padding-bottom:0.3rem;margin:1rem 0 0.6rem;text-transform:uppercase;letter-spacing:0.05em;}
.code-block{background:#0D1B2A;color:#A8FF78;font-family:'JetBrains Mono',monospace;font-size:0.74rem;padding:1rem;border-radius:8px;overflow-x:auto;white-space:pre-wrap;max-height:300px;}
.stButton>button{background:#2E5C1A;color:white;border:none;border-radius:6px;font-weight:600;padding:0.4rem 1.2rem;}
.stButton>button:hover{background:#4A8C2A;}
.null-ok{color:#065F46;font-weight:700;}
.null-warn{color:#92400E;font-weight:700;}
.null-bad{color:#991B1B;font-weight:700;}
</style>""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h2>🐝 Stage 3 — Hive Explorer</h2>
  <p>Query · Preview · Profile your uploaded data — runs entirely in-memory, no Hive server needed</p>
</div>
""", unsafe_allow_html=True)

upload_result = st.session_state.get("qlik_upload_result")
if not upload_result:
    st.warning("⚠️ No data loaded yet.")
    st.info("👉 Go to **Stage 1 — Qlik Upload** and upload your file first.")
    st.stop()

raw_data = upload_result.get("raw_data", {})
fields = upload_result.get("fields", [])

if not raw_data:
    st.warning("No tabular data found in your uploaded file.")
    st.info("If you uploaded a .qvf or .qvd, export the data as Excel/CSV from Qlik first, then upload that.")
    st.stop()

table_names = list(raw_data.keys())
st.success(f"✅ {len(table_names)} table(s) loaded in memory: **{', '.join(table_names)}**")

tab1, tab2, tab3, tab4 = st.tabs(["📋 Table Browser", "🔍 In-Memory Query", "📊 Data Preview", "🔬 Data Profiler"])

with tab1:
    st.markdown('<div class="section-header">Tables in Memory</div>', unsafe_allow_html=True)
    summary = []
    for tname, df in raw_data.items():
        summary.append({
            "Table": tname,
            "Rows": f"{len(df):,}",
            "Columns": len(df.columns),
            "Numeric Cols": len(df.select_dtypes(include="number").columns),
            "Text Cols": len(df.select_dtypes(include="object").columns),
            "Null Cells": int(df.isnull().sum().sum()),
        })
    st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)

with tab2:
    st.markdown('<div class="section-header">In-Memory Query (pandas SQL)</div>', unsafe_allow_html=True)
    st.caption("Write queries using pandas query syntax or select columns to filter")

    sel_table = st.selectbox("Table", table_names, key="q_table")
    df_work = raw_data[sel_table].copy()

    col_a, col_b = st.columns([3, 1])
    with col_a:
        filter_expr = st.text_input("Filter expression (pandas .query syntax)", 
                                     placeholder='e.g.  COMPLETION_PCT > 50  or  STATUS == "Active"')
    with col_b:
        sel_cols = st.multiselect("Columns to show", df_work.columns.tolist(), default=df_work.columns.tolist()[:8])

    sort_col = st.selectbox("Sort by", ["(none)"] + df_work.columns.tolist())
    sort_asc = st.checkbox("Ascending", value=True)
    row_limit = st.slider("Row limit", 10, 5000, 500)

    if st.button("▶ Run"):
        try:
            result_df = df_work.copy()
            if filter_expr.strip():
                result_df = result_df.query(filter_expr)
            if sel_cols:
                result_df = result_df[[c for c in sel_cols if c in result_df.columns]]
            if sort_col != "(none)":
                result_df = result_df.sort_values(sort_col, ascending=sort_asc)
            result_df = result_df.head(row_limit)

            st.success(f"✅ {len(result_df):,} rows returned")
            st.dataframe(result_df, use_container_width=True, hide_index=True)
            st.download_button("⬇ Export Result CSV",
                data=result_df.to_csv(index=False), file_name="query_result.csv", mime="text/csv")

            # Equivalent HiveQL shown
            hql = f"SELECT {', '.join(sel_cols) if sel_cols else '*'}\nFROM {sel_table}"
            if filter_expr.strip():
                hql += f"\nWHERE {filter_expr}"
            if sort_col != "(none)":
                hql += f"\nORDER BY {sort_col} {'ASC' if sort_asc else 'DESC'}"
            hql += f"\nLIMIT {row_limit};"
            st.markdown('<div class="section-header">Equivalent HiveQL</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="code-block">{hql}</div>', unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Query error: {e}")

with tab3:
    st.markdown('<div class="section-header">Table Preview</div>', unsafe_allow_html=True)
    sel_t = st.selectbox("Table", table_names, key="prev_table")
    df_p = raw_data[sel_t]
    n_rows = st.slider("Rows to show", 5, 200, 50)
    st.markdown(f"**{sel_t}** — {len(df_p):,} rows × {len(df_p.columns)} columns")
    st.dataframe(df_p.head(n_rows), use_container_width=True, hide_index=True)

    num_cols = df_p.select_dtypes(include="number").columns.tolist()
    cat_cols = df_p.select_dtypes(include="object").columns.tolist()

    if num_cols or cat_cols:
        st.markdown('<div class="section-header">Quick Chart</div>', unsafe_allow_html=True)
        chart_type = st.radio("Chart type", ["Histogram", "Bar (count by category)", "Scatter"], horizontal=True)
        if chart_type == "Histogram" and num_cols:
            col = st.selectbox("Column", num_cols)
            fig = px.histogram(df_p, x=col, title=f"{sel_t}.{col} Distribution", color_discrete_sequence=["#2E5C1A"])
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)
        elif chart_type == "Bar (count by category)" and cat_cols:
            col = st.selectbox("Column", cat_cols)
            vc = df_p[col].value_counts().reset_index()
            vc.columns = [col, "count"]
            fig = px.bar(vc, x=col, y="count", title=f"{sel_t}.{col} Counts", color_discrete_sequence=["#2E5C1A"])
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)
        elif chart_type == "Scatter" and len(num_cols) >= 2:
            c1, c2 = st.columns(2)
            x_col = c1.selectbox("X axis", num_cols, index=0)
            y_col = c2.selectbox("Y axis", num_cols, index=min(1, len(num_cols)-1))
            color_col = st.selectbox("Color by", ["(none)"] + cat_cols)
            fig = px.scatter(df_p, x=x_col, y=y_col,
                             color=color_col if color_col != "(none)" else None,
                             title=f"{x_col} vs {y_col}")
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.markdown('<div class="section-header">Data Quality Profiler</div>', unsafe_allow_html=True)
    prof_t = st.selectbox("Table to profile", table_names, key="prof_t")
    
    if st.button("🔬 Run Full Profile"):
        df_prof = raw_data[prof_t]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{len(df_prof):,}")
        c2.metric("Columns", len(df_prof.columns))
        null_total = int(df_prof.isnull().sum().sum())
        null_pct = round(null_total / (len(df_prof) * len(df_prof.columns)) * 100, 1)
        c3.metric("Null Cells", f"{null_total:,}")
        c4.metric("Null %", f"{null_pct}%")

        # Null analysis per column
        st.markdown('<div class="section-header">Null Analysis per Column</div>', unsafe_allow_html=True)
        null_data = []
        for col in df_prof.columns:
            nulls = int(df_prof[col].isnull().sum())
            pct = round(nulls / len(df_prof) * 100, 1)
            unique = df_prof[col].nunique()
            null_data.append({
                "Column": col,
                "Dtype": str(df_prof[col].dtype),
                "Null Count": nulls,
                "Null %": f"{pct}%",
                "Unique Values": unique,
                "Health": "🟢 Good" if pct == 0 else ("🟡 Warn" if pct < 10 else "🔴 Bad"),
            })
        df_null = pd.DataFrame(null_data)
        st.dataframe(df_null, use_container_width=True, hide_index=True)

        # Null bar chart
        fig = px.bar(df_null, x="Column", y="Null Count", color="Null Count",
                     color_continuous_scale="RdYlGn_r", title="Null Count per Column")
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig, use_container_width=True)

        # Numeric stats
        num_df = df_prof.select_dtypes(include="number")
        if not num_df.empty:
            st.markdown('<div class="section-header">Numeric Statistics</div>', unsafe_allow_html=True)
            st.dataframe(num_df.describe().round(2), use_container_width=True)

        # Categorical value counts
        cat_df = df_prof.select_dtypes(include="object")
        if not cat_df.empty:
            st.markdown('<div class="section-header">Top Values per Categorical Column</div>', unsafe_allow_html=True)
            for col in cat_df.columns[:5]:
                with st.expander(f"📊 {col}"):
                    vc = df_prof[col].value_counts().head(10).reset_index()
                    vc.columns = [col, "Count"]
                    st.dataframe(vc, use_container_width=True, hide_index=True)

        # Export full profile
        import io
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            df_null.to_excel(w, sheet_name="Null Analysis", index=False)
            if not num_df.empty:
                num_df.describe().round(2).to_excel(w, sheet_name="Numeric Stats")
            df_prof.head(500).to_excel(w, sheet_name="Data Sample", index=False)
        buf.seek(0)
        st.download_button("⬇ Export Full Profile (Excel)",
            data=buf, file_name=f"{prof_t}_profile.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.markdown("---")
    st.success("✅ **Stage 3 complete.** Go to **Stage 4 → Power BI Visuals** to build dashboards from your data.")
