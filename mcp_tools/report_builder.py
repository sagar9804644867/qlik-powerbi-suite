"""
mcp_tools/report_builder.py
MCP Tool 5 — Paginated Report Builder
Generate RDL templates, parameterized paginated reports, and export via Power BI REST API.
"""
import json
import time
from datetime import datetime
from typing import Optional, List
import xml.etree.ElementTree as ET


class PaginatedReportBuilder:
    def __init__(self, powerbi_client=None):
        self.pbi = powerbi_client

    def generate_rdl(
        self,
        report_name: str,
        table_name: str,
        columns: list,
        parameters: Optional[list] = None,
        group_by: Optional[str] = None,
        title: Optional[str] = None,
    ) -> str:
        """
        Generate a basic RDL (Report Definition Language) XML for a paginated report.
        columns: list of {name, dataType, label}
        parameters: list of {name, type, label, defaultValue}
        """
        title = title or report_name
        params_xml = ""
        if parameters:
            params_xml = "\n".join([
                f"""    <ReportParameter Name="{p['name']}">
      <DataType>{p.get('type', 'String')}</DataType>
      <DefaultValue><Values><Value>{p.get('defaultValue', '')}</Value></Values></DefaultValue>
      <Prompt>{p.get('label', p['name'])}</Prompt>
    </ReportParameter>"""
                for p in parameters
            ])

        col_headers = "\n".join([
            f"""              <TableCell>
                <ReportItems>
                  <Textbox Name="hdr_{c['name']}">
                    <Value>{c.get('label', c['name'])}</Value>
                    <Style><FontWeight>Bold</FontWeight><BackgroundColor>#1A3A5C</BackgroundColor><Color>White</Color></Style>
                  </Textbox>
                </ReportItems>
              </TableCell>"""
            for c in columns
        ])

        col_data = "\n".join([
            f"""              <TableCell>
                <ReportItems>
                  <Textbox Name="fld_{c['name']}">
                    <Value>=Fields!{c['name']}.Value</Value>
                    <Style><BorderStyle><Default>Solid</Default></BorderStyle><BorderColor><Default>#E0E0E0</Default></BorderColor></Style>
                  </Textbox>
                </ReportItems>
              </TableCell>"""
            for c in columns
        ])

        rdl = f"""<?xml version="1.0" encoding="UTF-8"?>
<Report xmlns="http://schemas.microsoft.com/sqlserver/reporting/2010/01/reportdefinition"
        xmlns:rd="http://schemas.microsoft.com/SQLServer/reporting/reportdesigner">
  <ReportParameters>
{params_xml}
  </ReportParameters>
  <DataSources>
    <DataSource Name="AWM_DataSource">
      <ConnectionProperties>
        <DataProvider>OLEDB-MD</DataProvider>
        <ConnectString>Data Source=powerbi://api.powerbi.com/v1.0/myorg/AWM_Workspace;Initial Catalog={table_name}_Dataset</ConnectString>
      </ConnectionProperties>
    </DataSource>
  </DataSources>
  <DataSets>
    <DataSet Name="{table_name}_DS">
      <Query>
        <DataSourceName>AWM_DataSource</DataSourceName>
        <CommandText>SELECT * FROM {table_name}</CommandText>
      </Query>
      <Fields>
{chr(10).join([f'        <Field Name="{c["name"]}"><DataField>{c["name"]}</DataField><rd:TypeName>System.String</rd:TypeName></Field>' for c in columns])}
      </Fields>
    </DataSet>
  </DataSets>
  <Body>
    <ReportItems>
      <Textbox Name="ReportTitle">
        <Value>{title}</Value>
        <Style>
          <FontSize>16pt</FontSize>
          <FontWeight>Bold</FontWeight>
          <Color>#1A3A5C</Color>
          <PaddingBottom>10pt</PaddingBottom>
        </Style>
      </Textbox>
      <Table Name="{table_name}_Table">
        <DataSetName>{table_name}_DS</DataSetName>
        <Header>
          <TableRows>
            <TableRow>
              <TableCells>
{col_headers}
              </TableCells>
            </TableRow>
          </TableRows>
        </Header>
        <Details>
          <TableRows>
            <TableRow>
              <TableCells>
{col_data}
              </TableCells>
            </TableRow>
          </TableRows>
        </Details>
      </Table>
    </ReportItems>
  </Body>
  <Page>
    <PageWidth>11in</PageWidth>
    <PageHeight>8.5in</PageHeight>
    <LeftMargin>0.5in</LeftMargin>
    <RightMargin>0.5in</RightMargin>
    <TopMargin>0.5in</TopMargin>
    <BottomMargin>0.5in</BottomMargin>
    <PageHeader>
      <ReportItems>
        <Textbox Name="PageHeaderTitle">
          <Value>AWM Quality Management Information System — {title}</Value>
          <Style><FontWeight>Bold</FontWeight><Color>#1A3A5C</Color></Style>
        </Textbox>
        <Textbox Name="PrintedOn">
          <Value>=Now()</Value>
          <Style><Format>yyyy-MM-dd HH:mm</Format></Style>
        </Textbox>
      </ReportItems>
    </PageHeader>
    <PageFooter>
      <ReportItems>
        <Textbox Name="PageNumber">
          <Value>=Globals!PageNumber &amp; " of " &amp; Globals!TotalPages</Value>
        </Textbox>
        <Textbox Name="Confidential">
          <Value>CONFIDENTIAL — PwC AWM Internal Use Only</Value>
          <Style><Color>#888888</Color><FontSize>8pt</FontSize></Style>
        </Textbox>
      </ReportItems>
    </PageFooter>
  </Page>
</Report>"""
        return rdl

    def generate_subreport_rdl(
        self,
        parent_table: str,
        child_table: str,
        parent_key: str,
        child_key: str,
        parent_cols: list,
        child_cols: list,
    ) -> dict:
        """Generate parent + subreport RDL pair for drill-through paginated reports."""
        parent_rdl = self.generate_rdl(
            report_name=f"{parent_table}_ParentReport",
            table_name=parent_table,
            columns=parent_cols,
            title=f"{parent_table} Summary with Drill-Through",
            parameters=[{"name": "FilterKey", "type": "String", "label": "Filter", "defaultValue": "ALL"}],
        )
        child_rdl = self.generate_rdl(
            report_name=f"{child_table}_SubReport",
            table_name=child_table,
            columns=child_cols,
            parameters=[{"name": parent_key, "type": "String", "label": "Parent Key", "defaultValue": ""}],
            title=f"{child_table} Detail",
        )
        return {
            "parent_rdl": parent_rdl,
            "child_rdl": child_rdl,
            "parent_table": parent_table,
            "child_table": child_table,
            "link_key": {"parent": parent_key, "child": child_key},
        }

    def generate_all_awm_reports(self) -> dict:
        """Generate all standard AWM paginated report RDLs."""
        reports = {}

        # PCOS Report
        reports["PCOS_Summary"] = self.generate_rdl(
            report_name="PCOS_Summary",
            table_name="T_PCOS",
            columns=[
                {"name": "PROJECT_ID", "label": "Project ID"},
                {"name": "PROJECT_NAME", "label": "Project Name"},
                {"name": "COMPLETION_PCT", "label": "Completion %"},
                {"name": "STATUS", "label": "Status"},
                {"name": "LOAD_DT", "label": "Last Updated"},
            ],
            parameters=[
                {"name": "StartDate", "type": "DateTime", "label": "Start Date", "defaultValue": "2025-01-01"},
                {"name": "EndDate", "type": "DateTime", "label": "End Date", "defaultValue": "2025-12-31"},
                {"name": "Status", "type": "String", "label": "Status Filter", "defaultValue": "ALL"},
            ],
            title="PCOS Project Completion Overview",
        )

        # PTS Report
        reports["PTS_Progress"] = self.generate_rdl(
            report_name="PTS_Progress",
            table_name="t_pts",
            columns=[
                {"name": "TEST_ID", "label": "Test ID"},
                {"name": "TEST_NAME", "label": "Test Name"},
                {"name": "PASS_RATE", "label": "Pass Rate %"},
                {"name": "EXECUTED_DT", "label": "Executed Date"},
            ],
            parameters=[
                {"name": "MinPassRate", "type": "Float", "label": "Min Pass Rate", "defaultValue": "0"},
            ],
            title="PTS Test Progress Report",
        )

        # Punch List Report
        reports["NCR_PunchList"] = self.generate_rdl(
            report_name="NCR_PunchList",
            table_name="PUNCHLISTPOINTS",
            columns=[
                {"name": "PUNCH_ID", "label": "Punch ID"},
                {"name": "CATEGORY", "label": "Category"},
                {"name": "STATUS", "label": "Status"},
                {"name": "PRIORITY", "label": "Priority"},
            ],
            parameters=[
                {"name": "Category", "type": "String", "label": "Category", "defaultValue": "ALL"},
                {"name": "Status", "type": "String", "label": "Status", "defaultValue": "Open"},
            ],
            title="NCR Punch List Report",
        )

        # Audit Calendar Report
        reports["Audit_Calendar"] = self.generate_rdl(
            report_name="Audit_Calendar",
            table_name="project_audit_t2",
            columns=[
                {"name": "AUDIT_ID", "label": "Audit ID"},
                {"name": "AUDIT_ORG", "label": "Organization"},
                {"name": "AUDIT_DATE", "label": "Audit Date"},
                {"name": "STATUS", "label": "Status"},
                {"name": "FINDINGS", "label": "Findings"},
            ],
            parameters=[
                {"name": "AuditYear", "type": "Integer", "label": "Year", "defaultValue": "2025"},
                {"name": "Organization", "type": "String", "label": "Organization", "defaultValue": "ALL"},
            ],
            title="Audit Calendar Report",
        )

        return reports

    # ── MOCK ─────────────────────────────────────────────────────────────────
    def mock_generate_all(self) -> dict:
        return self.generate_all_awm_reports()
