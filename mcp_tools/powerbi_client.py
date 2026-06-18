"""
mcp_tools/powerbi_client.py
MCP Tool 4 — Power BI Visual Generator
Push datasets, configure semantic models, publish interactive reports via Power BI REST API.
"""
import requests
import json
import time
from typing import Optional, List


class PowerBIClient:
    def __init__(self, config: dict):
        self.tenant_id = config["tenant_id"]
        self.client_id = config["client_id"]
        self.client_secret = config["client_secret"]
        self.workspace_id = config["workspace_id"]
        self.api_base = config.get("api_base", "https://api.powerbi.com/v1.0/myorg")
        self.token = None
        self.session = requests.Session()

    def get_access_token(self) -> str:
        """Get Azure AD access token using client credentials flow."""
        try:
            import msal
            app = msal.ConfidentialClientApplication(
                client_id=self.client_id,
                client_credential=self.client_secret,
                authority=f"https://login.microsoftonline.com/{self.tenant_id}",
            )
            result = app.acquire_token_for_client(scopes=["https://analysis.windows.net/powerbi/api/.default"])
            if "access_token" in result:
                self.token = result["access_token"]
                self.session.headers.update({"Authorization": f"Bearer {self.token}"})
                return self.token
            raise Exception(result.get("error_description", "Token acquisition failed"))
        except Exception as e:
            raise RuntimeError(f"Auth failed: {e}")

    def _headers(self):
        if not self.token:
            self.get_access_token()
        return {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}

    def list_datasets(self) -> list:
        """List all datasets in the workspace."""
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/datasets"
            resp = self.session.get(url, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            return resp.json().get("value", [])
        except Exception as e:
            return [{"error": str(e)}]

    def create_push_dataset(self, dataset_name: str, tables: list) -> dict:
        """
        Create a push dataset in Power BI.
        tables: list of {name, columns: [{name, dataType}]}
        """
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/datasets"
            payload = {
                "name": dataset_name,
                "defaultMode": "Push",
                "tables": tables,
            }
            resp = self.session.post(url, headers=self._headers(), json=payload, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            return {"status": "created", "dataset_id": data.get("id"), "name": dataset_name}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def push_rows(self, dataset_id: str, table_name: str, rows: list) -> dict:
        """Push rows of data into a push dataset table. Max 10k rows per call."""
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/datasets/{dataset_id}/tables/{table_name}/rows"
            # Batch into 10k chunks
            batch_size = 9999
            total_pushed = 0
            for i in range(0, len(rows), batch_size):
                batch = rows[i:i+batch_size]
                resp = self.session.post(url, headers=self._headers(), json={"rows": batch}, timeout=30)
                resp.raise_for_status()
                total_pushed += len(batch)
            return {"status": "success", "rows_pushed": total_pushed, "table": table_name}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def clear_table(self, dataset_id: str, table_name: str) -> dict:
        """Clear all rows from a push dataset table before re-push."""
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/datasets/{dataset_id}/tables/{table_name}/rows"
            resp = self.session.delete(url, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            return {"status": "cleared", "table": table_name}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def list_reports(self) -> list:
        """List all reports in the workspace."""
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/reports"
            resp = self.session.get(url, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            return resp.json().get("value", [])
        except Exception as e:
            return [{"error": str(e)}]

    def refresh_dataset(self, dataset_id: str) -> dict:
        """Trigger a refresh on an import-mode dataset."""
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/datasets/{dataset_id}/refreshes"
            resp = self.session.post(url, headers=self._headers(), json={}, timeout=20)
            if resp.status_code == 202:
                return {"status": "refresh_triggered", "dataset_id": dataset_id}
            return {"status": "error", "code": resp.status_code, "detail": resp.text}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def get_refresh_history(self, dataset_id: str) -> list:
        """Get refresh history for a dataset."""
        try:
            url = f"{self.api_base}/groups/{self.workspace_id}/datasets/{dataset_id}/refreshes"
            resp = self.session.get(url, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            return resp.json().get("value", [])
        except Exception as e:
            return [{"error": str(e)}]

    def export_report_to_file(self, report_id: str, format: str = "PDF") -> bytes:
        """
        Export a Power BI report to PDF or PPTX.
        format: 'PDF' | 'PPTX' | 'PNG'
        """
        try:
            # Step 1: Trigger export
            url = f"{self.api_base}/groups/{self.workspace_id}/reports/{report_id}/ExportTo"
            resp = self.session.post(url, headers=self._headers(), json={"format": format}, timeout=20)
            resp.raise_for_status()
            export_id = resp.json().get("id")

            # Step 2: Poll until done
            status_url = f"{self.api_base}/groups/{self.workspace_id}/reports/{report_id}/exports/{export_id}"
            for _ in range(30):  # max 5 min
                time.sleep(10)
                status_resp = self.session.get(status_url, headers=self._headers(), timeout=15)
                status_data = status_resp.json()
                if status_data.get("status") == "Succeeded":
                    file_url = status_data.get("resourceLocation")
                    file_resp = self.session.get(file_url, headers=self._headers(), timeout=30)
                    return file_resp.content
                elif status_data.get("status") == "Failed":
                    raise Exception("Export failed")

            raise TimeoutError("Export timed out")
        except Exception as e:
            raise RuntimeError(f"Export error: {e}")

    def build_dataset_schema_from_hive(self, hive_schema: list) -> list:
        """Convert Hive DESCRIBE output to Power BI table columns definition."""
        type_map = {
            "string": "String", "varchar": "String",
            "int": "Int64", "bigint": "Int64", "smallint": "Int64",
            "double": "Double", "float": "Double", "decimal": "Double",
            "boolean": "Boolean",
            "timestamp": "DateTime", "date": "DateTime",
        }
        columns = []
        for col in hive_schema:
            col_name = col.get("col_name", "")
            data_type = col.get("data_type", "string")
            if col_name and not col_name.startswith("#"):
                pbi_type = "String"
                for hive_t, pbi_t in type_map.items():
                    if hive_t in data_type.lower():
                        pbi_type = pbi_t
                        break
                columns.append({"name": col_name, "dataType": pbi_type})
        return columns

    # ── MOCK MODE ────────────────────────────────────────────────────────────
    @staticmethod
    def mock_list_datasets() -> list:
        return [
            {"id": "ds001", "name": "AWM_PCOS_Dataset", "configuredBy": "sagar@pwc.com", "isRefreshable": True},
            {"id": "ds002", "name": "AWM_PTS_Dataset", "configuredBy": "sagar@pwc.com", "isRefreshable": True},
            {"id": "ds003", "name": "AWM_PUNCHLIST_Dataset", "configuredBy": "sagar@pwc.com", "isRefreshable": False},
        ]

    @staticmethod
    def mock_list_reports() -> list:
        return [
            {"id": "rpt001", "name": "PCOS_Executive_Dashboard", "datasetId": "ds001", "webUrl": "#"},
            {"id": "rpt002", "name": "PTS_Test_Progress", "datasetId": "ds002", "webUrl": "#"},
            {"id": "rpt003", "name": "AWM_Paginated_Summary", "datasetId": "ds001", "webUrl": "#"},
        ]

    @staticmethod
    def mock_refresh_history() -> list:
        import datetime, random
        return [
            {
                "requestId": f"REF{i:04d}",
                "status": random.choice(["Completed", "Completed", "Failed"]),
                "startTime": str(datetime.datetime(2025, 6, 17 - i, 2, 0, 0)),
                "endTime": str(datetime.datetime(2025, 6, 17 - i, 2, 10, 0)),
            }
            for i in range(7)
        ]
