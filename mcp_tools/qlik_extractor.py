"""
mcp_tools/qlik_extractor.py
MCP Tool 1 — Qlik Extractor
Reads Qlik app metadata, extracts sheet/object definitions, data connections, and field mappings.
"""
import requests
import json
from typing import Optional
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class QlikExtractor:
    def __init__(self, config: dict):
        self.host = config["host"]
        self.api_key = config["api_key"]
        self.app_id = config["app_id"]
        self.port = config.get("port", 4747)
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })
        self.session.verify = False  # Override for corp SSL if needed

    def _base_url(self):
        return f"{self.host}/api/v1"

    def test_connection(self) -> dict:
        """Test connectivity to Qlik server."""
        try:
            url = f"{self._base_url()}/apps/{self.app_id}"
            resp = self.session.get(url, timeout=10)
            if resp.status_code == 200:
                return {"status": "connected", "app": resp.json().get("attributes", {}).get("name", "Unknown")}
            return {"status": "error", "code": resp.status_code, "detail": resp.text[:200]}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def get_app_metadata(self) -> dict:
        """Get full app attributes from Qlik."""
        try:
            url = f"{self._base_url()}/apps/{self.app_id}"
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            attrs = data.get("attributes", {})
            return {
                "app_name": attrs.get("name"),
                "description": attrs.get("description"),
                "owner": attrs.get("owner", {}).get("name"),
                "created": attrs.get("createdDate"),
                "modified": attrs.get("modifiedDate"),
                "published": attrs.get("published"),
                "stream": attrs.get("stream", {}).get("name") if attrs.get("stream") else None,
            }
        except Exception as e:
            return {"error": str(e)}

    def get_sheets(self) -> list:
        """List all sheets in the Qlik app."""
        try:
            url = f"{self._base_url()}/apps/{self.app_id}/sheets"
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            items = resp.json().get("data", [])
            sheets = []
            for item in items:
                meta = item.get("qMeta", {})
                sheets.append({
                    "id": item.get("qInfo", {}).get("qId"),
                    "name": meta.get("title"),
                    "description": meta.get("description"),
                    "published": meta.get("published"),
                    "approved": meta.get("approved"),
                })
            return sheets
        except Exception as e:
            return [{"error": str(e)}]

    def get_data_connections(self) -> list:
        """Extract all data connections configured in the app."""
        try:
            url = f"{self._base_url()}/data-connections"
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            items = resp.json().get("data", [])
            connections = []
            for item in items:
                connections.append({
                    "id": item.get("id"),
                    "name": item.get("qName"),
                    "type": item.get("qType"),
                    "connection_string": item.get("qConnectStatement", ""),
                    "username": item.get("qUsername"),
                    "created": item.get("createdDate"),
                })
            return connections
        except Exception as e:
            return [{"error": str(e)}]

    def get_fields(self) -> list:
        """Get field names and types from the app data model."""
        try:
            # Qlik Engine JSON API call for field list
            url = f"{self._base_url()}/apps/{self.app_id}/datamodel-metadata"
            resp = self.session.get(url, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            tables = data.get("tables", [])
            fields = []
            for table in tables:
                for field in table.get("fields", []):
                    fields.append({
                        "table": table.get("name"),
                        "field": field.get("name"),
                        "cardinal": field.get("cardinal"),
                        "type": field.get("type"),
                        "tags": field.get("tags", []),
                    })
            return fields
        except Exception as e:
            return [{"error": str(e)}]

    def get_variables(self) -> list:
        """Get all Qlik script variables."""
        try:
            url = f"{self._base_url()}/apps/{self.app_id}/variables"
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            items = resp.json().get("data", [])
            return [
                {
                    "name": v.get("qName"),
                    "definition": v.get("qDefinition"),
                    "description": v.get("qDescription"),
                }
                for v in items
            ]
        except Exception as e:
            return [{"error": str(e)}]

    def export_load_script(self) -> str:
        """Export the Qlik load script for a given app."""
        try:
            url = f"{self._base_url()}/apps/{self.app_id}/script"
            resp = self.session.get(url, timeout=20)
            resp.raise_for_status()
            return resp.json().get("script", "")
        except Exception as e:
            return f"Error: {e}"

    def full_extract(self) -> dict:
        """Run full extraction — metadata, sheets, connections, fields, variables, script."""
        return {
            "metadata": self.get_app_metadata(),
            "sheets": self.get_sheets(),
            "data_connections": self.get_data_connections(),
            "fields": self.get_fields(),
            "variables": self.get_variables(),
            "load_script": self.export_load_script(),
        }

    # ── MOCK MODE for demo/testing without a real Qlik server ──────────────
    @staticmethod
    def mock_full_extract() -> dict:
        return {
            "metadata": {
                "app_name": "QMIS_AWM_Dashboard",
                "description": "Asset & Wealth Management Quality Dashboard",
                "owner": "sagar.kumar@pwc.com",
                "created": "2024-01-15T10:00:00Z",
                "modified": "2025-06-01T14:30:00Z",
                "published": True,
                "stream": "AWM_Reports",
            },
            "sheets": [
                {"id": "sh001", "name": "PCOS Overview", "description": "Project Completion Overview", "published": True, "approved": True},
                {"id": "sh002", "name": "PTS Progress", "description": "Performance Test Suite Progress", "published": True, "approved": True},
                {"id": "sh003", "name": "WITS Analysis", "description": "Work Item Tracking Summary", "published": True, "approved": False},
                {"id": "sh004", "name": "Audit Calendar", "description": "Audit scheduling and status", "published": True, "approved": True},
                {"id": "sh005", "name": "NCR Punch List", "description": "Non-Conformance Reports", "published": False, "approved": False},
            ],
            "data_connections": [
                {"id": "dc001", "name": "Hive_AWM_Prod", "type": "HiveODBC", "connection_string": "DSN=HiveProd;Database=awm_prod", "username": "svc_qlik", "created": "2024-01-10"},
                {"id": "dc002", "name": "Informatica_Feed", "type": "FileConnection", "connection_string": "/data/informatica/exports", "username": "svc_infa", "created": "2024-01-10"},
            ],
            "fields": [
                {"table": "T_PCOS", "field": "PROJECT_ID", "cardinal": 450, "type": "dimension", "tags": ["$key"]},
                {"table": "T_PCOS", "field": "PROJECT_NAME", "cardinal": 450, "type": "dimension", "tags": []},
                {"table": "T_PCOS", "field": "COMPLETION_PCT", "cardinal": 100, "type": "measure", "tags": ["$numeric"]},
                {"table": "T_PCOS", "field": "STATUS", "cardinal": 5, "type": "dimension", "tags": []},
                {"table": "t_pts", "field": "TEST_ID", "cardinal": 3200, "type": "dimension", "tags": ["$key"]},
                {"table": "t_pts", "field": "PASS_RATE", "cardinal": 101, "type": "measure", "tags": ["$numeric"]},
                {"table": "PUNCHLISTPOINTS", "field": "PUNCH_ID", "cardinal": 1200, "type": "dimension", "tags": ["$key"]},
                {"table": "PUNCHLISTPOINTS", "field": "CATEGORY", "cardinal": 8, "type": "dimension", "tags": []},
            ],
            "variables": [
                {"name": "vReportingPeriod", "definition": "=Date(Today()-30,'YYYY-MM-DD')", "description": "Default 30-day window"},
                {"name": "vProjectFilter", "definition": "='ALL'", "description": "Global project filter"},
            ],
            "load_script": "// AUTO EXTRACTED QLIK LOAD SCRIPT\nLOAD * FROM [lib://Hive_AWM_Prod/T_PCOS];\nLOAD * FROM [lib://Hive_AWM_Prod/t_pts];\nLOAD * FROM [lib://Hive_AWM_Prod/PUNCHLISTPOINTS];",
        }
