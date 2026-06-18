"""
mcp_tools/hive_client.py
MCP Tool 3 — Hive Query Engine
Run HiveQL, validate schemas, preview data, profile data quality.
"""
import pandas as pd
from typing import Optional, List


class HiveClient:
    def __init__(self, config: dict):
        self.host = config["host"]
        self.port = config.get("port", 10000)
        self.database = config.get("database", "default")
        self.username = config.get("username", "")
        self.password = config.get("password", "")
        self.auth = config.get("auth", "NOSASL")
        self.conn = None

    def connect(self) -> dict:
        """Establish Hive connection via pyhive."""
        try:
            from pyhive import hive
            self.conn = hive.Connection(
                host=self.host,
                port=self.port,
                database=self.database,
                username=self.username,
                password=self.password,
                auth=self.auth,
            )
            return {"status": "connected", "host": self.host, "database": self.database}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    def execute_query(self, sql: str, limit: int = 500) -> dict:
        """Execute a HiveQL query and return results as dict."""
        try:
            if not self.conn:
                result = self.connect()
                if result["status"] != "connected":
                    return result
            cursor = self.conn.cursor()
            cursor.execute(sql)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchmany(limit)
            df = pd.DataFrame(rows, columns=columns)
            return {
                "status": "success",
                "columns": columns,
                "row_count": len(df),
                "data": df.to_dict(orient="records"),
                "sql": sql,
            }
        except Exception as e:
            return {"status": "error", "detail": str(e), "sql": sql}

    def list_tables(self, database: Optional[str] = None) -> list:
        """List all tables in the specified database."""
        db = database or self.database
        result = self.execute_query(f"SHOW TABLES IN {db}")
        if result["status"] == "success":
            return [row.get("tab_name", list(row.values())[0]) for row in result["data"]]
        return []

    def describe_table(self, table: str, database: Optional[str] = None) -> list:
        """Get column schema for a table."""
        db = database or self.database
        result = self.execute_query(f"DESCRIBE {db}.{table}")
        if result["status"] == "success":
            return result["data"]
        return [{"error": result.get("detail")}]

    def preview_table(self, table: str, rows: int = 20, database: Optional[str] = None) -> dict:
        """Preview first N rows of a table."""
        db = database or self.database
        return self.execute_query(f"SELECT * FROM {db}.{table} LIMIT {rows}")

    def profile_table(self, table: str, database: Optional[str] = None) -> dict:
        """Run data quality profiling on a table."""
        db = database or self.database
        try:
            # Get schema first
            schema = self.describe_table(table, db)
            numeric_cols = [c["col_name"] for c in schema if any(t in c.get("data_type", "") for t in ["int", "double", "float", "decimal", "bigint"])]
            string_cols = [c["col_name"] for c in schema if "string" in c.get("data_type", "")]

            profile = {"table": table, "schema": schema}

            # Row count
            rc = self.execute_query(f"SELECT COUNT(*) as cnt FROM {db}.{table}")
            profile["row_count"] = rc["data"][0]["cnt"] if rc["status"] == "success" else "N/A"

            # Null checks for all columns
            null_checks = []
            for col in schema:
                col_name = col.get("col_name", "")
                if col_name and not col_name.startswith("#"):
                    r = self.execute_query(f"SELECT COUNT(*) - COUNT({col_name}) as nulls FROM {db}.{table}")
                    null_count = r["data"][0]["nulls"] if r["status"] == "success" else "N/A"
                    null_checks.append({"column": col_name, "null_count": null_count})
            profile["null_analysis"] = null_checks

            # Numeric stats
            if numeric_cols:
                stats_sql = "SELECT " + ", ".join([
                    f"MIN({c}) as {c}_min, MAX({c}) as {c}_max, AVG({c}) as {c}_avg"
                    for c in numeric_cols[:5]  # limit to 5 cols
                ]) + f" FROM {db}.{table}"
                stats = self.execute_query(stats_sql)
                profile["numeric_stats"] = stats.get("data", [])

            return profile
        except Exception as e:
            return {"error": str(e)}

    def get_partition_info(self, table: str, database: Optional[str] = None) -> list:
        """Get partition information for a table."""
        db = database or self.database
        result = self.execute_query(f"SHOW PARTITIONS {db}.{table}")
        return result.get("data", [{"info": "No partitions or error"}])

    # ── MOCK MODE ────────────────────────────────────────────────────────────
    @staticmethod
    def mock_list_tables() -> list:
        return ["T_PCOS", "CITEL_OK", "PROJECT_RECAP", "T_TEST_PROGRESS",
                "t_pts", "project_audit_t2", "t_fms_ok", "PUNCHLISTPOINTS", "temp2"]

    @staticmethod
    def mock_preview(table: str) -> dict:
        import random
        import datetime
        data_map = {
            "T_PCOS": [
                {"PROJECT_ID": f"PRJ{i:04d}", "PROJECT_NAME": f"AWM Project {i}",
                 "COMPLETION_PCT": round(random.uniform(10, 100), 1),
                 "STATUS": random.choice(["Active", "Completed", "On Hold", "Delayed"]),
                 "LOAD_DT": str(datetime.date(2025, 6, random.randint(1, 17)))}
                for i in range(1, 21)
            ],
            "t_pts": [
                {"TEST_ID": f"TST{i:05d}", "TEST_NAME": f"Test Case {i}",
                 "PASS_RATE": round(random.uniform(60, 100), 1),
                 "EXECUTED_DT": str(datetime.date(2025, 6, random.randint(1, 17)))}
                for i in range(1, 21)
            ],
            "PUNCHLISTPOINTS": [
                {"PUNCH_ID": f"PL{i:04d}", "CATEGORY": random.choice(["Safety", "Quality", "Env", "Technical"]),
                 "STATUS": random.choice(["Open", "Closed", "In Review"]),
                 "PRIORITY": random.choice(["High", "Medium", "Low"])}
                for i in range(1, 21)
            ],
        }
        rows = data_map.get(table, [{"ID": f"ROW{i}", "NAME": f"Record {i}"} for i in range(1, 21)])
        return {
            "status": "success",
            "columns": list(rows[0].keys()) if rows else [],
            "row_count": len(rows),
            "data": rows,
            "sql": f"SELECT * FROM {table} LIMIT 20",
        }

    @staticmethod
    def mock_profile(table: str) -> dict:
        import random
        return {
            "table": table,
            "row_count": random.randint(500, 50000),
            "schema": [
                {"col_name": "PROJECT_ID", "data_type": "string", "comment": ""},
                {"col_name": "PROJECT_NAME", "data_type": "string", "comment": ""},
                {"col_name": "COMPLETION_PCT", "data_type": "double", "comment": ""},
                {"col_name": "STATUS", "data_type": "string", "comment": ""},
                {"col_name": "LOAD_DT", "data_type": "timestamp", "comment": ""},
            ],
            "null_analysis": [
                {"column": "PROJECT_ID", "null_count": 0},
                {"column": "PROJECT_NAME", "null_count": random.randint(0, 5)},
                {"column": "COMPLETION_PCT", "null_count": random.randint(0, 20)},
                {"column": "STATUS", "null_count": 0},
                {"column": "LOAD_DT", "null_count": 0},
            ],
            "numeric_stats": [
                {"COMPLETION_PCT_min": 2.5, "COMPLETION_PCT_max": 100.0, "COMPLETION_PCT_avg": 67.3}
            ],
        }
