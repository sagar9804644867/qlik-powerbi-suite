# ⚡ Qlik → Power BI Intelligence Suite
**MCP-powered end-to-end pipeline: Qlik → Informatica → Hive → Power BI → Streamlit**

---

## Architecture

```
Qlik (Source)
    ↓  [MCP Tool 1] qlik_extractor.py
Informatica (ETL)
    ↓  [MCP Tool 2] informatica_client.py
Hive (Data Lake)
    ↓  [MCP Tool 3] hive_client.py
Power BI Datasets + Reports
    ↓  [MCP Tool 4] powerbi_client.py
    ↓  [MCP Tool 5] report_builder.py
Streamlit App (All Stakeholders)
```

---

## Pages

| Page | Description |
|------|-------------|
| 🏠 Home | Pipeline overview + quick start |
| 🔵 Qlik Extractor | Extract metadata, sheets, fields, load script |
| ⚙️ Informatica Runner | Trigger ETL workflows, generate mapping XML |
| 🐝 Hive Explorer | Query tables, preview data, data quality profiling |
| 📊 Power BI Visuals | Push datasets, view dashboards (PCOS, PTS, Punch List, Audit) |
| 📄 Paginated Reports | Generate RDL templates, preview + export paginated reports |
| 🔁 Pipeline Status | End-to-end monitoring, run history, health checks |

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure connections
Edit `config/connections.yaml` and set environment variables:
```bash
export QLIK_API_KEY="your-key"
export INFORMATICA_USER="your-user"
export INFORMATICA_PASS="your-pass"
export HIVE_USER="your-user"
export HIVE_PASS="your-pass"
export PBI_TENANT_ID="your-tenant"
export PBI_CLIENT_ID="your-client-id"
export PBI_CLIENT_SECRET="your-secret"
export PBI_WORKSPACE_ID="your-workspace"
```

Or create a `.env` file in the project root.

### 3. Run locally
```bash
streamlit run app.py
```

### 4. Deploy to Streamlit Community Cloud
- Push repo to GitHub (`sagar9804644867`)
- Connect at https://share.streamlit.io
- Set secrets in the Streamlit dashboard (same env vars above)
- Set main file: `app.py`

---

## Demo Mode
Toggle **Demo Mode** in the sidebar to run with mock data — no real connections needed. Perfect for stakeholder demos and testing.

---

## AWM Tables Covered
`T_PCOS` · `CITEL_OK` · `PROJECT_RECAP` · `T_TEST_PROGRESS` · `t_pts` · `project_audit_t2` · `t_fms_ok` · `PUNCHLISTPOINTS` · `temp2`

---

## Tech Stack
| Layer | Tech |
|-------|------|
| UI | Streamlit |
| MCP Tools | Python (FastMCP-compatible) |
| Hive | pyhive + thrift |
| Power BI | REST API + MSAL |
| Charts | Plotly |
| Auth | Azure AD (MSAL client credentials) |
| Config | YAML + env vars |

---

*PwC AWM · Internal Use Only · v1.0.0*
