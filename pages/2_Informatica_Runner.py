"""pages/2_Informatica_Runner.py — Generate ETL scripts from uploaded Qlik data. No connection needed."""
import streamlit as st
import pandas as pd
import time, sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from mcp_tools.informatica_client import InformaticaClient

st.set_page_config(page_title="Informatica Runner", page_icon="⚙️", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.hero{background:linear-gradient(135deg,#1A0A2E,#3B1F6E,#5B3EA6);border-radius:12px;padding:1.5rem 2rem;color:white;margin-bottom:1.2rem;}
.hero h2{font-size:1.4rem;font-weight:700;margin:0;}
.hero p{font-size:0.88rem;color:#C8B4DC;margin:0.3rem 0 0;}
.section-header{font-size:0.9rem;font-weight:700;color:#3B1F6E;border-bottom:2px solid #3B1F6E;padding-bottom:0.3rem;margin:1rem 0 0.6rem;text-transform:uppercase;letter-spacing:0.05em;}
.table-card{background:white;border-radius:8px;padding:0.8rem 1rem;border-left:4px solid #5B3EA6;box-shadow:0 2px 6px rgba(0,0,0,0.06);margin-bottom:0.5rem;}
.code-block{background:#0D1B2A;color:#A8FF78;font-family:'JetBrains Mono',monospace;font-size:0.74rem;padding:1rem;border-radius:8px;overflow-x:auto;white-space:pre-wrap;max-height:400px;}
.stButton>button{background:#3B1F6E;color:white;border:none;border-radius:6px;font-weight:600;padding:0.4rem 1.2rem;}
.stButton>button:hover{background:#5B3EA6;}
.status-row{background:#F9FAFB;border-radius:6px;padding:0.5rem 0.8rem;margin-bottom:0.3rem;font-size:0.82rem;display:flex;align-items:center;gap:0.5rem;}
</style>""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h2>⚙️ Stage 2 — Informatica Script Generator</h2>
  <p>Auto-generate Informatica mapping XML for every table found in your uploaded Qlik file · No server connection needed</p>
</div>
""", unsafe_allow_html=True)

# ── Check upstream data ───────────────────────────────────────────────────────
upload_result = st.session_state.get("qlik_upload_result")

if not upload_result:
    st.warning("⚠️ No Qlik data loaded yet.")
    st.info("👉 Go to **Stage 1 — Qlik Upload** and upload your Qlik export file first.")
    st.stop()

tables = upload_result.get("tables", [])
fields = upload_result.get("fields", [])
raw_data = upload_result.get("raw_data", {})

st.success(f"✅ Using data from: **{', '.join(upload_result.get('files', ['uploaded file']))}** — {len(tables)} tables, {len(fields)} fields")

# ── Build field map per table ─────────────────────────────────────────────────
from collections import defaultdict
table_field_map = defaultdict(list)
for f in fields:
    table_field_map[f["table"]].append(f)

# Also include raw_data tables that may not have named fields
all_table_names = list(set(
    [t["name"] for t in tables] + list(raw_data.keys())
))

tab1, tab2, tab3 = st.tabs(["🗂️ Table Overview", "⚙️ Generate Mappings", "📋 Workflow Simulation"])

with tab1:
    st.markdown('<div class="section-header">Tables from Your Qlik Data</div>', unsafe_allow_html=True)
    if all_table_names:
        cols = st.columns(3)
        for i, tname in enumerate(all_table_names):
            field_count = len(table_field_map.get(tname, []))
            row_count = len(raw_data[tname]) if tname in raw_data else "—"
            with cols[i % 3]:
                st.markdown(f"""
                <div class="table-card">
                  <div style="font-weight:700;color:#3B1F6E;">{tname}</div>
                  <div style="font-size:0.75rem;color:#6B7280;margin-top:0.2rem;">
                    {field_count} fields &nbsp;·&nbsp; {row_count} rows
                  </div>
                </div>""", unsafe_allow_html=True)
    else:
        st.info("No tables detected. Check your uploaded file in Stage 1.")

with tab2:
    st.markdown('<div class="section-header">Auto-Generate Informatica Mapping XML</div>', unsafe_allow_html=True)
    
    selected = st.multiselect(
        "Select tables to generate mappings for",
        all_table_names,
        default=all_table_names[:min(3, len(all_table_names))]
    )

    target_db = st.selectbox("Target system", ["Hive (ORC)", "Hive (Parquet)", "SQL Server", "Oracle", "PostgreSQL"])
    folder_name = st.text_input("Informatica Folder Name", value="AWM_ETL")
    include_audit_cols = st.checkbox("Add audit columns (ETL_LOAD_DT, ETL_SRC, ETL_BATCH_ID)", value=True)

    if st.button("⚙️ Generate All Mapping XMLs", use_container_width=False):
        if not selected:
            st.warning("Select at least one table.")
        else:
            generated = {}
            progress = st.progress(0)
            status_ph = st.empty()

            for i, tname in enumerate(selected):
                status_ph.info(f"Generating mapping for **{tname}**...")

                # Build schema from fields or dataframe columns
                flds = table_field_map.get(tname, [])
                if not flds and tname in raw_data:
                    df_cols = raw_data[tname].columns.tolist()
                    flds = [{"field": c, "type": "dimension"} for c in df_cols]

                schema = [{"name": f.get("field", f.get("name", "COL")),
                           "type": "string" if f.get("type") == "dimension" else "decimal",
                           "length": 255 if f.get("type") == "dimension" else 18}
                          for f in flds]

                if include_audit_cols:
                    schema.append({"name": "ETL_LOAD_DT", "type": "date/time", "length": 29})
                    schema.append({"name": "ETL_SRC", "type": "string", "length": 100})
                    schema.append({"name": "ETL_BATCH_ID", "type": "string", "length": 50})

                client = InformaticaClient.__new__(InformaticaClient)
                client.repository = "AWM_REPO"
                xml = client.generate_mapping_script(tname, schema, schema)
                generated[tname] = xml
                progress.progress((i + 1) / len(selected))
                time.sleep(0.2)

            progress.empty()
            status_ph.success(f"✅ Generated {len(generated)} mapping(s)")
            st.session_state.informatica_mappings = generated
            st.session_state.pipeline_log = st.session_state.get("pipeline_log", [])
            st.session_state.pipeline_log.append({
                "stage": "Informatica Generator", "status": "✅ Complete", "tables": len(generated)
            })

            # Show results
            for tname, xml in generated.items():
                with st.expander(f"📄 m_{tname}_load.xml"):
                    st.markdown(f'<div class="code-block">{xml[:600]}...</div>', unsafe_allow_html=True)
                    st.download_button(
                        f"⬇ Download m_{tname}_load.xml",
                        data=xml, file_name=f"m_{tname}_load.xml",
                        mime="application/xml", key=f"xml_{tname}"
                    )

            # Bulk download as zip
            import zipfile, io
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w") as zf:
                for tname, xml in generated.items():
                    zf.writestr(f"mappings/m_{tname}_load.xml", xml)
            zip_buf.seek(0)
            st.download_button(
                "⬇ Download All Mappings (ZIP)",
                data=zip_buf, file_name="informatica_mappings.zip",
                mime="application/zip"
            )

with tab3:
    st.markdown('<div class="section-header">Workflow Run Simulation</div>', unsafe_allow_html=True)
    st.caption("Simulates what would happen when these ETL jobs run — no real Informatica server needed")

    if st.button("▶ Simulate ETL Run"):
        import random
        random.seed(42)
        results = []
        progress = st.progress(0)
        for i, tname in enumerate(all_table_names):
            time.sleep(0.3)
            rows = len(raw_data.get(tname, []))
            dur = round(random.uniform(0.5, 4.2), 1)
            results.append({
                "Workflow": f"wf_{tname}_load",
                "Status": "✅ SUCCEEDED",
                "Rows Processed": rows if rows else random.randint(500, 50000),
                "Duration (s)": dur,
                "Target": f"Hive.{tname}",
            })
            progress.progress((i + 1) / max(len(all_table_names), 1))

        progress.empty()
        df_r = pd.DataFrame(results)
        st.dataframe(df_r, use_container_width=True, hide_index=True)
        total_rows = df_r["Rows Processed"].sum()
        st.success(f"✅ Simulation complete — {len(results)} workflows · {total_rows:,} total rows would be loaded")

    st.markdown("---")
    st.success("✅ **Stage 2 complete.** Go to **Stage 3 → Hive Explorer** to query your data.")
