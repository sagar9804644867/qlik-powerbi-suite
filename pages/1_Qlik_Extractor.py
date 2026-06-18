"""pages/1_Qlik_Extractor.py — Upload-first Qlik file parser"""
import streamlit as st
import pandas as pd
import json
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from mcp_tools.qlik_file_parser import QlikFileParser

st.set_page_config(page_title="Qlik Upload", page_icon="🔵", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.hero{background:linear-gradient(135deg,#0D1B2A,#1A3A5C,#2A6496);border-radius:12px;padding:1.5rem 2rem;color:white;margin-bottom:1.2rem;}
.hero h2{font-size:1.4rem;font-weight:700;margin:0;}
.hero p{font-size:0.88rem;color:#A8C4DC;margin:0.3rem 0 0;}
.upload-zone{background:white;border:2px dashed #1A3A5C;border-radius:12px;padding:2rem;text-align:center;margin:1rem 0;}
.fmt-card{background:#F0F7FF;border-radius:8px;padding:0.7rem 1rem;margin-bottom:0.4rem;border-left:3px solid #1A3A5C;}
.fmt-card .ext{font-weight:700;color:#1A3A5C;font-size:0.85rem;}
.fmt-card .desc{font-size:0.78rem;color:#6B7280;margin-top:0.15rem;}
.section-header{font-size:0.9rem;font-weight:700;color:#1A3A5C;border-bottom:2px solid #1A3A5C;padding-bottom:0.3rem;margin:1rem 0 0.6rem;text-transform:uppercase;letter-spacing:0.05em;}
.stat-box{background:white;border-radius:8px;padding:0.8rem 1rem;text-align:center;box-shadow:0 2px 6px rgba(0,0,0,0.07);border-top:3px solid #1A3A5C;}
.stat-val{font-size:1.6rem;font-weight:700;color:#1A3A5C;}
.stat-lbl{font-size:0.72rem;color:#6B7280;text-transform:uppercase;letter-spacing:0.05em;}
.code-block{background:#0D1B2A;color:#A8FF78;font-family:'JetBrains Mono',monospace;font-size:0.74rem;padding:1rem;border-radius:8px;overflow-x:auto;white-space:pre-wrap;max-height:300px;}
.stButton>button{background:#1A3A5C;color:white;border:none;border-radius:6px;font-weight:600;padding:0.45rem 1.3rem;}
.stButton>button:hover{background:#2A6496;}
.success-banner{background:#D1FAE5;border:1px solid #10B981;border-radius:8px;padding:0.8rem 1.2rem;color:#065F46;font-weight:600;margin:0.5rem 0;}
</style>""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h2>🔵 Stage 1 — Upload Qlik Data</h2>
  <p>No API keys · No server connection · Just upload your Qlik export file and the pipeline starts automatically</p>
</div>
""", unsafe_allow_html=True)

# ── Supported formats sidebar info ───────────────────────────────────────────
with st.sidebar:
    st.markdown("### Supported File Types")
    for fmt in QlikFileParser.get_supported_formats():
        st.markdown(f"""
        <div class="fmt-card">
          <div class="ext">{fmt['ext']}</div>
          <div class="desc">{fmt['desc']}</div>
        </div>""", unsafe_allow_html=True)
    st.markdown("---")
    st.caption("Upload any of these files to begin. No credentials required.")

# ── Upload zone ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="upload-zone">
  <div style="font-size:2.5rem;">📂</div>
  <div style="font-weight:700;color:#1A3A5C;font-size:1.1rem;margin:0.5rem 0;">Drop your Qlik export file here</div>
  <div style="color:#6B7280;font-size:0.85rem;">Supports: .qvf &nbsp;·&nbsp; .qvd &nbsp;·&nbsp; .xlsx &nbsp;·&nbsp; .csv &nbsp;·&nbsp; .json &nbsp;·&nbsp; .txt</div>
</div>
""", unsafe_allow_html=True)

uploaded = st.file_uploader(
    "Choose your Qlik export file",
    type=["qvf", "qvd", "xlsx", "xls", "csv", "json", "txt"],
    label_visibility="collapsed",
)

# ── Multiple files support ────────────────────────────────────────────────────
uploaded_multi = st.file_uploader(
    "Or upload multiple files (e.g. several CSVs or QVDs)",
    type=["qvf", "qvd", "xlsx", "xls", "csv", "json", "txt"],
    accept_multiple_files=True,
    label_visibility="visible",
)

files_to_process = []
if uploaded:
    files_to_process.append(uploaded)
if uploaded_multi:
    files_to_process.extend(uploaded_multi)

# ── Process uploaded files ────────────────────────────────────────────────────
if files_to_process:
    all_results = {}
    combined_tables = []
    combined_fields = []
    combined_raw_data = {}
    combined_scripts = []

    progress = st.progress(0)
    for i, f in enumerate(files_to_process):
        f.seek(0)
        result = QlikFileParser.parse(f)
        all_results[f.name] = result
        combined_tables.extend(result.get("tables", []))
        combined_fields.extend(result.get("fields", []))
        combined_raw_data.update(result.get("raw_data", {}))
        if result.get("load_script"):
            combined_scripts.append(f"// === {f.name} ===\n" + result["load_script"])
        progress.progress((i + 1) / len(files_to_process))
    progress.empty()

    # Save to session for downstream pages
    st.session_state.qlik_upload_result = {
        "files": list(all_results.keys()),
        "tables": combined_tables,
        "fields": combined_fields,
        "raw_data": combined_raw_data,
        "load_script": "\n\n".join(combined_scripts),
        "metadata": {k: v["metadata"] for k, v in all_results.items()},
        "pbi_schema": QlikFileParser.generate_powerbi_schema({"fields": combined_fields}),
        "hive_ddl": QlikFileParser.generate_hive_ddl({"fields": combined_fields}),
        "source": "upload",
    }
    st.session_state.pipeline_log = st.session_state.get("pipeline_log", [])
    st.session_state.pipeline_log.append({
        "stage": "Qlik Upload",
        "status": "✅ Complete",
        "tables": len(combined_tables),
    })

    st.markdown(f"""
    <div class="success-banner">
      ✅ {len(files_to_process)} file(s) parsed successfully — 
      {len(combined_tables)} tables · {len(combined_fields)} fields · {len(combined_raw_data)} data tables ready
    </div>
    """, unsafe_allow_html=True)

    # ── Stats ─────────────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    for col, val, lbl in zip(
        [c1, c2, c3, c4],
        [len(files_to_process), len(combined_tables), len(combined_fields), len(combined_raw_data)],
        ["Files Uploaded", "Tables Found", "Fields Found", "Data Tables"],
    ):
        col.markdown(f"""
        <div class="stat-box">
          <div class="stat-val">{val}</div>
          <div class="stat-lbl">{lbl}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("")

    # ── Tabs ──────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📋 Tables", "🗂️ Fields", "📊 Data Preview", "📜 Load Script", "⚙️ Hive DDL", "📐 Power BI Schema"
    ])

    with tab1:
        st.markdown('<div class="section-header">Tables Extracted</div>', unsafe_allow_html=True)
        if combined_tables:
            df_t = pd.DataFrame(combined_tables)
            st.dataframe(df_t, use_container_width=True, hide_index=True)
        else:
            st.info("No named tables found — check Fields or Data Preview tabs.")

    with tab2:
        st.markdown('<div class="section-header">Field Catalog</div>', unsafe_allow_html=True)
        if combined_fields:
            df_f = pd.DataFrame(combined_fields)
            # Filter
            all_tables = ["All"] + sorted(df_f["table"].unique().tolist()) if "table" in df_f.columns else ["All"]
            sel = st.selectbox("Filter by table", all_tables)
            if sel != "All":
                df_f = df_f[df_f["table"] == sel]
            st.dataframe(df_f, use_container_width=True, hide_index=True)
            st.download_button("⬇ Export Field Catalog (CSV)",
                data=df_f.to_csv(index=False), file_name="qlik_fields.csv", mime="text/csv")
        else:
            st.info("No fields detected.")

    with tab3:
        st.markdown('<div class="section-header">Data Preview</div>', unsafe_allow_html=True)
        if combined_raw_data:
            sel_table = st.selectbox("Select table to preview", list(combined_raw_data.keys()))
            df_preview = combined_raw_data[sel_table]
            st.markdown(f"**{sel_table}** — {len(df_preview):,} rows × {len(df_preview.columns)} columns")
            st.dataframe(df_preview.head(200), use_container_width=True, hide_index=True)

            # Quick stats
            num_cols = df_preview.select_dtypes(include="number").columns.tolist()
            if num_cols:
                st.markdown('<div class="section-header">Quick Stats</div>', unsafe_allow_html=True)
                st.dataframe(df_preview[num_cols].describe().round(2), use_container_width=True)

            col_a, col_b = st.columns(2)
            with col_a:
                st.download_button(
                    f"⬇ Export {sel_table} as CSV",
                    data=df_preview.to_csv(index=False),
                    file_name=f"{sel_table}.csv", mime="text/csv",
                )
            with col_b:
                import io
                buf = io.BytesIO()
                with pd.ExcelWriter(buf, engine="openpyxl") as w:
                    df_preview.to_excel(w, index=False, sheet_name=sel_table[:31])
                buf.seek(0)
                st.download_button(
                    f"⬇ Export {sel_table} as Excel",
                    data=buf, file_name=f"{sel_table}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
        else:
            st.info("No tabular data found. If you uploaded a .qvf or .qvd, use CSV/Excel export from Qlik first.")
            st.markdown("""
            **How to export data from Qlik:**
            1. Open your Qlik app → right-click any table/chart → **Export data**
            2. Choose **CSV** or **Excel** format
            3. Upload that file here
            """)

    with tab4:
        st.markdown('<div class="section-header">Qlik Load Script</div>', unsafe_allow_html=True)
        script = "\n\n".join(combined_scripts) if combined_scripts else "No load script found in uploaded file(s)."
        st.markdown(f'<div class="code-block">{script}</div>', unsafe_allow_html=True)
        if combined_scripts:
            st.download_button("⬇ Download Load Script", data=script,
                file_name="qlik_load_script.qvs", mime="text/plain")

    with tab5:
        st.markdown('<div class="section-header">Auto-Generated Hive DDL</div>', unsafe_allow_html=True)
        st.caption("Ready to run in Hive — CREATE TABLE statements generated from your Qlik field catalog")
        ddl = st.session_state.qlik_upload_result.get("hive_ddl", "")
        if ddl:
            st.markdown(f'<div class="code-block">{ddl}</div>', unsafe_allow_html=True)
            st.download_button("⬇ Download Hive DDL (.hql)", data=ddl,
                file_name="create_tables.hql", mime="text/plain")
        else:
            st.info("No fields detected to generate DDL from.")

    with tab6:
        st.markdown('<div class="section-header">Power BI Dataset Schema</div>', unsafe_allow_html=True)
        st.caption("Auto-generated from your Qlik fields — paste into Power BI REST API or use in Stage 4")
        pbi_schema = st.session_state.qlik_upload_result.get("pbi_schema", [])
        if pbi_schema:
            st.json(pbi_schema)
            st.download_button("⬇ Download PBI Schema (JSON)",
                data=json.dumps(pbi_schema, indent=2),
                file_name="pbi_schema.json", mime="application/json")
        else:
            st.info("No schema generated.")

    # ── File-by-file details ──────────────────────────────────────────────────
    if len(all_results) > 1:
        st.markdown('<div class="section-header">Per-File Details</div>', unsafe_allow_html=True)
        for fname, res in all_results.items():
            with st.expander(f"📄 {fname}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**Type:** `{res['file_type']}`")
                    st.markdown(f"**Tables:** {len(res.get('tables',[]))}")
                    st.markdown(f"**Fields:** {len(res.get('fields',[]))}")
                with col2:
                    meta = res.get("metadata", {})
                    for k, v in meta.items():
                        if v and k not in ("raw_json",):
                            st.markdown(f"**{k}:** {v}")
                if res.get("errors"):
                    for err in res["errors"]:
                        st.warning(f"⚠️ {err}")

    st.markdown("---")
    st.success("✅ **Stage 1 complete.** Go to **Stage 2 → Informatica Runner** to generate ETL scripts from this data.")

else:
    # ── Empty state — show what to upload ─────────────────────────────────────
    st.markdown('<div class="section-header">What can you upload?</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    for i, fmt in enumerate(QlikFileParser.get_supported_formats()):
        with cols[i % 2]:
            st.markdown(f"""
            <div class="fmt-card">
              <div class="ext">{fmt['ext']} — {fmt['name']}</div>
              <div class="desc">{fmt['desc']}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("")
    st.markdown('<div class="section-header">How to export from Qlik</div>', unsafe_allow_html=True)
    st.markdown("""
    **Option 1 — Export a table as CSV/Excel:**
    > Qlik app → right-click table or chart → **Export data** → CSV or Excel

    **Option 2 — Export entire app as QVF:**
    > Qlik Management Console → Apps → select app → **Export** → downloads .qvf file

    **Option 3 — Export a QVD:**
    > In Qlik script: `STORE TableName INTO [filename.qvd] (qvd);` → download the .qvd file

    **Option 4 — Use REST API JSON export:**
    > Qlik REST API → `/apps/{appId}` → save response as .json → upload here
    """)

    st.info("💡 **Tip:** The easiest starting point is exporting your Qlik tables as Excel files — one sheet per table.")
