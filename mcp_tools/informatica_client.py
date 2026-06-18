"""
mcp_tools/informatica_client.py
MCP Tool 2 — Informatica Orchestrator
Auto-generate mapping scripts per table, trigger and monitor ETL jobs via Informatica REST API.
"""
import requests
import time
from typing import Optional
import json


class InformaticaClient:
    def __init__(self, config: dict):
        self.base_url = config["base_url"]
        self.username = config["username"]
        self.password = config["password"]
        self.domain = config["domain"]
        self.repository = config["repository"]
        self.session_id = None
        self.session = requests.Session()
        self.session.verify = False

    def login(self) -> dict:
        """Authenticate and get a session ID."""
        try:
            url = f"{self.base_url}/session"
            payload = {
                "@type": "login",
                "username": self.username,
                "password": self.password,
                "domainName": self.domain,
                "repositoryName": self.repository,
            }
            resp = self.session.post(url, json=payload, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            self.session_id = data.get("icSessionId")
            self.session.headers.update({"icSessionId": self.session_id})
            return {"status": "authenticated", "session_id": self.session_id}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def list_workflows(self, folder: Optional[str] = None) -> list:
        """List available workflows, optionally filtered by folder."""
        try:
            url = f"{self.base_url}/workflow"
            params = {}
            if folder:
                params["folderName"] = folder
            resp = self.session.get(url, params=params, timeout=15)
            resp.raise_for_status()
            workflows = resp.json()
            return [
                {
                    "name": wf.get("workflowName"),
                    "folder": wf.get("folderName"),
                    "status": wf.get("status"),
                    "last_run": wf.get("startTime"),
                }
                for wf in workflows
            ]
        except Exception as e:
            return [{"error": str(e)}]

    def trigger_workflow(self, workflow_name: str, folder: str, params: Optional[dict] = None) -> dict:
        """Trigger an Informatica workflow by name."""
        try:
            url = f"{self.base_url}/workflow/start"
            payload = {
                "@type": "workflowRequest",
                "workflowName": workflow_name,
                "folderName": folder,
            }
            if params:
                payload["parameterFilePath"] = params.get("param_file", "")
            resp = self.session.post(url, json=payload, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            return {
                "status": "triggered",
                "run_id": data.get("workflowRunId"),
                "workflow": workflow_name,
                "folder": folder,
            }
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def get_workflow_status(self, run_id: str) -> dict:
        """Poll status of a running workflow."""
        try:
            url = f"{self.base_url}/workflow/{run_id}/status"
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            return {
                "run_id": run_id,
                "status": data.get("workflowStatus"),
                "start_time": data.get("startTime"),
                "end_time": data.get("endTime"),
                "error_message": data.get("errorMessage"),
            }
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def get_session_log(self, run_id: str) -> str:
        """Fetch session log for a completed workflow run."""
        try:
            url = f"{self.base_url}/workflow/{run_id}/sessionlog"
            resp = self.session.get(url, timeout=20)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            return f"Error fetching log: {e}"

    def generate_mapping_script(self, table_name: str, source_schema: list, target_schema: list) -> str:
        """
        Auto-generate an Informatica mapping XML skeleton for a given table.
        source_schema / target_schema: list of {name, type, length} dicts
        """
        source_cols = "\n".join([
            f'    <TRANSFORMFIELD DATATYPE="{col["type"]}" NAME="{col["name"]}" PORTTYPE="INPUT" PRECISION="{col.get("length", 255)}"/>'
            for col in source_schema
        ])
        target_cols = "\n".join([
            f'    <TRANSFORMFIELD DATATYPE="{col["type"]}" NAME="{col["name"]}" PORTTYPE="OUTPUT" PRECISION="{col.get("length", 255)}"/>'
            for col in target_schema
        ])
        connectors = "\n".join([
            f'  <CONNECTOR FROMFIELD="{col["name"]}" FROMINSTANCE="SQ_{table_name}" FROMINSTANCETYPE="Source Qualifier" TOFIELD="{col["name"]}" TOINSTANCE="TGT_{table_name}" TOINSTANCETYPE="Target Definition"/>'
            for col in source_schema if any(t["name"] == col["name"] for t in target_schema)
        ])
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE POWERMART SYSTEM "powrmart.dtd">
<POWERMART CREATION_DATE="{time.strftime('%m/%d/%Y %H:%M:%S')}" REPOSITORY_VERSION="186.96">
<REPOSITORY NAME="{self.repository}" VERSION="186" CODEPAGE="UTF-8" DATABASETYPE="Oracle">
<FOLDER DESCRIPTION="Auto-generated by QlikPBI MCP Suite" NAME="AWM_MAPPINGS" OWNER="admin" SHARED="SHARED">

<MAPPING DESCRIPTION="Auto-generated mapping for {table_name}" ISVALID="YES" NAME="m_{table_name}_load">

  <TRANSFORMATION NAME="SQ_{table_name}" TYPE="Source Qualifier">
{source_cols}
  </TRANSFORMATION>

  <TRANSFORMATION NAME="TGT_{table_name}" TYPE="Target Definition">
{target_cols}
  </TRANSFORMATION>

{connectors}

</MAPPING>
</FOLDER>
</REPOSITORY>
</POWERMART>"""
        return xml

    def run_full_pipeline(self, table_names: list, folder: str = "AWM_ETL") -> list:
        """Trigger all workflows for given table names and return run IDs."""
        results = []
        for table in table_names:
            wf_name = f"wf_{table}_load"
            result = self.trigger_workflow(wf_name, folder)
            result["table"] = table
            results.append(result)
        return results

    # ── MOCK MODE ────────────────────────────────────────────────────────────
    @staticmethod
    def mock_list_workflows() -> list:
        return [
            {"name": "wf_T_PCOS_load", "folder": "AWM_ETL", "status": "SUCCEEDED", "last_run": "2025-06-17 02:00:00"},
            {"name": "wf_t_pts_load", "folder": "AWM_ETL", "status": "SUCCEEDED", "last_run": "2025-06-17 02:15:00"},
            {"name": "wf_PUNCHLISTPOINTS_load", "folder": "AWM_ETL", "status": "RUNNING", "last_run": "2025-06-18 01:00:00"},
            {"name": "wf_project_audit_t2_load", "folder": "AWM_ETL", "status": "FAILED", "last_run": "2025-06-16 23:00:00"},
            {"name": "wf_CITEL_OK_load", "folder": "AWM_ETL", "status": "SUCCEEDED", "last_run": "2025-06-17 02:30:00"},
        ]

    @staticmethod
    def mock_trigger_result(table: str) -> dict:
        import random
        return {
            "status": "triggered",
            "run_id": f"RUN_{table}_{int(time.time())}",
            "workflow": f"wf_{table}_load",
            "folder": "AWM_ETL",
            "table": table,
        }

    @staticmethod
    def mock_generate_script(table_name: str) -> str:
        schemas = {
            "T_PCOS": [
                {"name": "PROJECT_ID", "type": "string", "length": 50},
                {"name": "PROJECT_NAME", "type": "string", "length": 200},
                {"name": "COMPLETION_PCT", "type": "decimal", "length": 5},
                {"name": "STATUS", "type": "string", "length": 20},
                {"name": "LOAD_DT", "type": "date/time", "length": 29},
            ],
            "t_pts": [
                {"name": "TEST_ID", "type": "string", "length": 50},
                {"name": "TEST_NAME", "type": "string", "length": 200},
                {"name": "PASS_RATE", "type": "decimal", "length": 5},
                {"name": "EXECUTED_DT", "type": "date/time", "length": 29},
            ],
        }
        schema = schemas.get(table_name, [
            {"name": "ID", "type": "string", "length": 50},
            {"name": "NAME", "type": "string", "length": 200},
            {"name": "LOAD_DT", "type": "date/time", "length": 29},
        ])
        client = InformaticaClient.__new__(InformaticaClient)
        client.repository = "AWM_REPO"
        return client.generate_mapping_script(table_name, schema, schema)
