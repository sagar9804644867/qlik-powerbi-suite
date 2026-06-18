"""
mcp_tools/qlik_file_parser.py
Parse uploaded Qlik export files — QVD (metadata), QVF manifest, CSV, Excel, JSON.
No API key or server connection needed.
"""
import pandas as pd
import json
import zipfile
import io
import xml.etree.ElementTree as ET
from pathlib import Path


class QlikFileParser:
    """
    Handles Qlik exports that users upload directly:
    - .qvf  → ZIP containing app manifest JSON + sheet metadata
    - .qvd  → XML header + binary data (we parse the header only)
    - .csv / .xlsx / .xls → direct tabular data
    - .json → Qlik REST API export format
    - .txt  → Qlik load script
    """

    SUPPORTED = [".qvf", ".qvd", ".csv", ".xlsx", ".xls", ".json", ".txt"]

    @staticmethod
    def detect_type(filename: str) -> str:
        return Path(filename).suffix.lower()

    @staticmethod
    def parse(uploaded_file) -> dict:
        """
        Main entry point. Takes a Streamlit UploadedFile object.
        Returns a unified result dict with keys:
          file_type, tables, fields, metadata, raw_data (dict of df per table), errors
        """
        filename = uploaded_file.name
        ext = Path(filename).suffix.lower()
        content = uploaded_file.read()

        result = {
            "file_type": ext,
            "filename": filename,
            "tables": [],
            "fields": [],
            "metadata": {},
            "raw_data": {},   # table_name -> pd.DataFrame
            "load_script": "",
            "errors": [],
        }

        try:
            if ext == ".qvf":
                QlikFileParser._parse_qvf(content, result)
            elif ext == ".qvd":
                QlikFileParser._parse_qvd(content, result)
            elif ext in (".csv",):
                QlikFileParser._parse_csv(content, filename, result)
            elif ext in (".xlsx", ".xls"):
                QlikFileParser._parse_excel(content, filename, result)
            elif ext == ".json":
                QlikFileParser._parse_json(content, filename, result)
            elif ext == ".txt":
                QlikFileParser._parse_script(content, filename, result)
            else:
                result["errors"].append(f"Unsupported file type: {ext}")
        except Exception as e:
            result["errors"].append(f"Parse error: {str(e)}")

        return result

    @staticmethod
    def _parse_qvf(content: bytes, result: dict):
        """QVF is a ZIP. Extract manifest, sheets, script."""
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                names = zf.namelist()
                result["metadata"]["zip_contents"] = names

                # Try app.json or manifest
                for candidate in ["app.json", "AppProperties.json", "manifest.json"]:
                    if candidate in names:
                        with zf.open(candidate) as f:
                            app_json = json.load(f)
                        result["metadata"]["app_name"] = app_json.get("title") or app_json.get("qTitle", "Unknown App")
                        result["metadata"]["description"] = app_json.get("description", "")
                        result["metadata"]["created"] = app_json.get("createdDate", "")
                        result["metadata"]["modified"] = app_json.get("modifiedDate", "")
                        break

                # Extract sheets
                sheets = []
                for name in names:
                    if "sheet" in name.lower() and name.endswith(".json"):
                        with zf.open(name) as f:
                            try:
                                sheet_data = json.load(f)
                                sheets.append({
                                    "id": sheet_data.get("qInfo", {}).get("qId", name),
                                    "name": sheet_data.get("qMeta", {}).get("title", name),
                                    "description": sheet_data.get("qMeta", {}).get("description", ""),
                                })
                            except Exception:
                                pass
                result["tables"] = sheets

                # Extract load script
                for name in names:
                    if "script" in name.lower() or name.endswith(".qvs"):
                        with zf.open(name) as f:
                            result["load_script"] = f.read().decode("utf-8", errors="replace")
                        break

                # Extract fields from any embedded data JSON
                for name in names:
                    if "datamodel" in name.lower() or "field" in name.lower():
                        with zf.open(name) as f:
                            try:
                                dm = json.load(f)
                                for tbl in dm.get("tables", []):
                                    for fld in tbl.get("fields", []):
                                        result["fields"].append({
                                            "table": tbl.get("name", "Unknown"),
                                            "field": fld.get("name"),
                                            "type": fld.get("type", "dimension"),
                                            "cardinal": fld.get("cardinal", 0),
                                        })
                            except Exception:
                                pass

        except zipfile.BadZipFile:
            result["errors"].append("QVF file appears corrupted or is not a valid ZIP.")

    @staticmethod
    def _parse_qvd(content: bytes, result: dict):
        """
        QVD = XML header + binary. We parse only the XML header (before the binary section).
        The header ends at </QvdTableHeader> tag.
        """
        try:
            raw = content.decode("utf-8", errors="replace")
            end_tag = "</QvdTableHeader>"
            end_idx = raw.find(end_tag)
            if end_idx == -1:
                result["errors"].append("Could not find QVD XML header. File may be binary-only.")
                return

            xml_str = raw[:end_idx + len(end_tag)]
            root = ET.fromstring(xml_str)

            table_name = root.findtext("TableName") or "QVD_Table"
            created = root.findtext("CreateUtcTime") or ""
            row_count = root.findtext("NoOfRecords") or "0"

            result["metadata"] = {
                "app_name": table_name,
                "created": created,
                "row_count": int(row_count),
                "source_file": root.findtext("SourceFiles/QvdSourceFile/Filename") or "",
            }
            result["tables"] = [{"id": table_name, "name": table_name, "description": f"{row_count} records"}]

            fields_elem = root.find("Fields")
            if fields_elem is not None:
                for field in fields_elem.findall("QvdFieldHeader"):
                    result["fields"].append({
                        "table": table_name,
                        "field": field.findtext("FieldName") or "",
                        "type": field.findtext("Type") or "dimension",
                        "cardinal": int(field.findtext("NoOfSymbols") or 0),
                        "tags": field.findtext("Tags") or "",
                    })

            result["load_script"] = f"// QVD Source\nLOAD * FROM [{table_name}.qvd] (qvd);"

        except ET.ParseError as e:
            result["errors"].append(f"XML parse error in QVD header: {e}")

    @staticmethod
    def _parse_csv(content: bytes, filename: str, result: dict):
        """Parse CSV — auto-detect delimiter and encoding."""
        for enc in ["utf-8", "latin-1", "cp1252"]:
            try:
                df = pd.read_csv(io.BytesIO(content), encoding=enc, sep=None, engine="python")
                break
            except Exception:
                df = None

        if df is None:
            result["errors"].append("Could not parse CSV file.")
            return

        table_name = Path(filename).stem.upper()
        result["raw_data"][table_name] = df
        result["tables"].append({"id": table_name, "name": table_name,
                                  "description": f"{len(df)} rows × {len(df.columns)} columns"})
        result["metadata"] = {"app_name": filename, "row_count": len(df), "col_count": len(df.columns)}
        for col in df.columns:
            dtype = str(df[col].dtype)
            result["fields"].append({
                "table": table_name,
                "field": col,
                "type": "measure" if "int" in dtype or "float" in dtype else "dimension",
                "cardinal": df[col].nunique(),
            })
        result["load_script"] = f"LOAD\n  " + ",\n  ".join(df.columns.tolist()) + f"\nFROM [{filename}] (txt, utf8, embedded labels, delimiter is ',');"

    @staticmethod
    def _parse_excel(content: bytes, filename: str, result: dict):
        """Parse Excel — each sheet becomes a table."""
        try:
            xl = pd.ExcelFile(io.BytesIO(content))
        except Exception as e:
            result["errors"].append(f"Excel parse error: {e}")
            return

        result["metadata"]["app_name"] = filename
        result["metadata"]["sheets_count"] = len(xl.sheet_names)

        for sheet in xl.sheet_names:
            try:
                df = xl.parse(sheet)
                if df.empty:
                    continue
                table_name = str(sheet).upper().replace(" ", "_")
                result["raw_data"][table_name] = df
                result["tables"].append({
                    "id": table_name, "name": table_name,
                    "description": f"{len(df)} rows × {len(df.columns)} cols (sheet: {sheet})",
                })
                for col in df.columns:
                    dtype = str(df[col].dtype)
                    result["fields"].append({
                        "table": table_name,
                        "field": str(col),
                        "type": "measure" if any(t in dtype for t in ["int", "float"]) else "dimension",
                        "cardinal": df[col].nunique(),
                    })
            except Exception as e:
                result["errors"].append(f"Sheet '{sheet}' error: {e}")

        result["load_script"] = "\n".join([
            f"LOAD * FROM [{filename}] (ooxml, embedded labels, table is [{s}]);"
            for s in xl.sheet_names
        ])

    @staticmethod
    def _parse_json(content: bytes, filename: str, result: dict):
        """Parse Qlik REST API export JSON or generic JSON array."""
        try:
            data = json.loads(content.decode("utf-8", errors="replace"))
        except Exception as e:
            result["errors"].append(f"JSON parse error: {e}")
            return

        result["metadata"]["app_name"] = filename

        # Qlik REST format: {"value": [...]} or {"data": [...]} or direct list
        rows = None
        if isinstance(data, list):
            rows = data
        elif isinstance(data, dict):
            for key in ["value", "data", "rows", "records", "items"]:
                if key in data and isinstance(data[key], list):
                    rows = data[key]
                    break
            # Qlik app metadata format
            if "attributes" in data:
                attrs = data["attributes"]
                result["metadata"] = {
                    "app_name": attrs.get("name", filename),
                    "description": attrs.get("description", ""),
                    "owner": attrs.get("owner", {}).get("name", "") if isinstance(attrs.get("owner"), dict) else "",
                    "created": attrs.get("createdDate", ""),
                    "modified": attrs.get("modifiedDate", ""),
                }
                return

        if rows and len(rows) > 0 and isinstance(rows[0], dict):
            table_name = Path(filename).stem.upper()
            df = pd.DataFrame(rows)
            result["raw_data"][table_name] = df
            result["tables"].append({"id": table_name, "name": table_name, "description": f"{len(df)} records"})
            for col in df.columns:
                dtype = str(df[col].dtype)
                result["fields"].append({
                    "table": table_name, "field": col,
                    "type": "measure" if any(t in dtype for t in ["int", "float"]) else "dimension",
                    "cardinal": df[col].nunique(),
                })
        else:
            result["metadata"]["raw_json"] = str(data)[:500]

    @staticmethod
    def _parse_script(content: bytes, filename: str, result: dict):
        """Parse a Qlik load script (.txt or .qvs)."""
        script = content.decode("utf-8", errors="replace")
        result["load_script"] = script
        result["metadata"]["app_name"] = filename

        # Extract table names from LOAD ... FROM patterns
        import re
        from_pattern = re.findall(r'FROM\s+\[?([^\]\s;]+)\]?', script, re.IGNORECASE)
        load_pattern = re.findall(r'(\w+):\s*\n?\s*LOAD', script, re.IGNORECASE)

        tables = []
        for t in load_pattern:
            tables.append({"id": t, "name": t, "description": "From load script"})
        result["tables"] = tables

        # Extract field names from SELECT/LOAD lines
        lines = script.split("\n")
        for line in lines:
            line = line.strip()
            if line and not line.startswith("//") and not any(k in line.upper() for k in ["FROM", "WHERE", "LOAD", "SELECT", "JOIN"]):
                fields = [f.strip().strip(",").strip('"').strip("'") for f in line.split(",")]
                for f in fields:
                    if f and len(f) < 80 and not f.startswith("//"):
                        result["fields"].append({
                            "table": "SCRIPT",
                            "field": f,
                            "type": "dimension",
                            "cardinal": 0,
                        })

    @staticmethod
    def generate_powerbi_schema(parse_result: dict) -> list:
        """
        Convert parsed Qlik data into Power BI push dataset table schema.
        Returns list of {name, columns: [{name, dataType}]} for Power BI REST API.
        """
        from collections import defaultdict
        tables_map = defaultdict(list)

        for field in parse_result.get("fields", []):
            table = field.get("table", "Unknown")
            ftype = field.get("type", "dimension")
            card = field.get("cardinal", 0)

            # Infer Power BI data type
            if ftype == "measure" or (isinstance(card, int) and card > 50):
                pbi_type = "Double"
            else:
                pbi_type = "String"

            tables_map[table].append({"name": field["field"], "dataType": pbi_type})

        return [{"name": tbl, "columns": cols} for tbl, cols in tables_map.items()]

    @staticmethod
    def generate_hive_ddl(parse_result: dict) -> str:
        """Generate HiveQL CREATE TABLE statements from parsed schema."""
        from collections import defaultdict
        tables_map = defaultdict(list)

        for field in parse_result.get("fields", []):
            table = field.get("table", "UNKNOWN")
            ftype = field.get("type", "dimension")
            hive_type = "DOUBLE" if ftype == "measure" else "STRING"
            tables_map[table].append(f"  {field['field']} {hive_type}")

        ddl_parts = []
        for table, cols in tables_map.items():
            ddl = f"CREATE TABLE IF NOT EXISTS {table} (\n"
            ddl += ",\n".join(cols)
            ddl += "\n)\nSTORED AS ORC;"
            ddl_parts.append(ddl)

        return "\n\n".join(ddl_parts)

    @staticmethod
    def get_supported_formats() -> list:
        return [
            {"ext": ".qvf", "name": "Qlik App Export", "desc": "Full app bundle — contains sheets, script, data model"},
            {"ext": ".qvd", "name": "Qlik Data File", "desc": "Table-level data export with XML header"},
            {"ext": ".xlsx / .xls", "name": "Excel Export", "desc": "Data exported from Qlik to Excel"},
            {"ext": ".csv", "name": "CSV Export", "desc": "Flat file export from Qlik table"},
            {"ext": ".json", "name": "REST API Export", "desc": "Qlik REST API JSON response export"},
            {"ext": ".txt", "name": "Load Script", "desc": "Qlik load script (.qvs or .txt)"},
        ]
