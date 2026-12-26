"""Professional Excel and PDF engineering report exports."""

from __future__ import annotations

from io import BytesIO

from .analysis import LifecycleAssumptions, assumption_register, lifecycle_analysis
from .model import SimulationResult


def _technology_rows(result: SimulationResult) -> list[dict]:
    lifecycle = {item.technology: item for item in lifecycle_analysis(result)}
    rows = []
    for item in result.technologies:
        life = lifecycle[item.technology]
        rows.append(
            {
                "Technology": item.technology,
                "Diesel (litres/trip)": round(item.diesel_litres, 1),
                "Shore electricity (kWh/trip)": round(item.shore_electricity_kwh, 1),
                "Operational CO2 (kg/trip)": round(item.co2_kg, 1),
                "Operating cost (£/trip)": round(item.total_cost_gbp, 2),
                "Annual operating cost (£)": round(item.annual_cost_gbp),
                "Required battery (kWh)": (
                    None if item.required_battery_kwh is None else round(item.required_battery_kwh)
                ),
                "CAPEX premium (£)": round(life.capex_premium_gbp),
                "NPV vs diesel (£)": round(life.npv_vs_diesel_gbp),
                "ROI (%)": None if life.roi_percent is None else round(life.roi_percent, 1),
                "IRR (%)": None if life.irr_percent is None else round(life.irr_percent, 1),
                "Discounted payback (years)": (
                    None
                    if life.discounted_payback_years is None
                    else round(life.discounted_payback_years, 1)
                ),
                "Lifecycle CO2 (tonnes)": round(life.lifecycle_co2_tonnes, 1),
            }
        )
    return rows


def create_excel_report(
    result: SimulationResult,
    assumptions: LifecycleAssumptions | None = None,
) -> bytes:
    """Create a formatted multi-sheet Excel engineering report."""

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    navy = "073B5A"
    gold = "FFD166"
    header_fill = PatternFill("solid", fgColor=navy)
    header_font = Font(name="Calibri", bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=16, bold=True, color=navy)
    subtitle_font = Font(name="Calibri", size=11, italic=True, color="47617A")

    summary = workbook.active
    summary.title = "Executive summary"
    summary["A1"] = "Hybrid Crew Transfer Vessel Energy & Emissions Simulator"
    summary["A1"].font = title_font
    summary["A2"] = "Professional engineering screening report — UK offshore-wind operations"
    summary["A2"].font = subtitle_font
    summary["A4"] = "Scenario"
    summary["A4"].font = Font(bold=True, color=navy)
    scenario = result.scenario
    scenario_rows = [
        ("One-way distance", f"{scenario.one_way_distance_nm:.1f} nautical miles"),
        ("Service speed", f"{scenario.speed_knots:.1f} knots"),
        ("Round-trip sailing time", f"{result.sailing_hours:.2f} hours"),
        ("Average propulsion power", f"{result.average_propulsion_power_kw:,.0f} kW"),
        ("Useful energy demand", f"{result.useful_energy_kwh:,.0f} kWh"),
        ("Weather power factor", f"{result.weather_power_factor:.3f}"),
        ("Annual round trips", scenario.annual_trips),
    ]
    for row_index, (label, value) in enumerate(scenario_rows, start=5):
        summary.cell(row=row_index, column=1, value=label).font = Font(bold=True)
        summary.cell(row=row_index, column=2, value=value)
    summary.column_dimensions["A"].width = 34
    summary.column_dimensions["B"].width = 42
    summary.sheet_properties.pageSetUpPr.fitToPage = True

    results_sheet = workbook.create_sheet("Technology comparison")
    rows = _technology_rows(result)
    headers = list(rows[0].keys())
    for col, header in enumerate(headers, start=1):
        cell = results_sheet.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        results_sheet.column_dimensions[get_column_letter(col)].width = max(16, len(header) * 0.85)
    for row_index, row in enumerate(rows, start=2):
        for col, header in enumerate(headers, start=1):
            cell = results_sheet.cell(row=row_index, column=col, value=row[header])
            cell.alignment = Alignment(horizontal="center")
            if isinstance(row[header], (int, float)):
                cell.number_format = '#,##0.0' if isinstance(row[header], float) else '#,##0'
    results_sheet.freeze_panes = "A2"
    results_sheet.auto_filter.ref = results_sheet.dimensions
    results_sheet.sheet_properties.pageSetUpPr.fitToPage = True
    results_sheet.page_setup.orientation = "landscape"
    results_sheet.page_setup.fitToWidth = 1

    assumptions_sheet = workbook.create_sheet("Assumptions register")
    register = assumption_register(scenario, assumptions)
    register_headers = list(register[0].keys())
    for col, header in enumerate(register_headers, start=1):
        cell = assumptions_sheet.cell(row=1, column=col, value=header)
        cell.fill = PatternFill("solid", fgColor=gold)
        cell.font = Font(bold=True, color=navy)
        assumptions_sheet.column_dimensions[get_column_letter(col)].width = 30
    for row_index, row in enumerate(register, start=2):
        for col, header in enumerate(register_headers, start=1):
            cell = assumptions_sheet.cell(row=row_index, column=col, value=row[header])
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    assumptions_sheet.freeze_panes = "A2"
    assumptions_sheet.sheet_properties.pageSetUpPr.fitToPage = True
    assumptions_sheet.page_setup.orientation = "landscape"
    assumptions_sheet.page_setup.fitToWidth = 1

    cashflow_sheet = workbook.create_sheet("Lifecycle cashflows")
    cashflow_headers = [
        "Technology", "Year", "Operating saving (£)", "Battery replacement (£)",
        "Net cashflow (£)", "Discounted cashflow (£)", "Cumulative discounted (£)",
        "Battery state of health",
    ]
    for col, header in enumerate(cashflow_headers, start=1):
        cell = cashflow_sheet.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cashflow_sheet.column_dimensions[get_column_letter(col)].width = 24
    row_index = 2
    for life in lifecycle_analysis(result, assumptions):
        for cashflow in life.cashflows:
            values = [
                life.technology,
                cashflow.year,
                round(cashflow.operating_saving_gbp),
                round(cashflow.battery_replacement_cost_gbp),
                round(cashflow.net_cashflow_gbp),
                round(cashflow.discounted_cashflow_gbp),
                round(cashflow.cumulative_discounted_gbp),
                None if cashflow.battery_state_of_health is None else round(cashflow.battery_state_of_health, 3),
            ]
            for col, value in enumerate(values, start=1):
                cashflow_sheet.cell(row=row_index, column=col, value=value)
            row_index += 1
    cashflow_sheet.freeze_panes = "A2"
    cashflow_sheet.auto_filter.ref = cashflow_sheet.dimensions

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def create_pdf_report(
    result: SimulationResult,
    assumptions: LifecycleAssumptions | None = None,
) -> bytes:
    """Create a concise professional PDF engineering report."""

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Hybrid CTV Energy and Emissions Simulator Report",
        author="Atigbi Egbaseimokumor",
    )
    styles = getSampleStyleSheet()
    scenario = result.scenario
    story = [
        Paragraph("Hybrid Crew Transfer Vessel Energy & Emissions Simulator", styles["Title"]),
        Paragraph("Professional engineering screening report — UK offshore-wind operations", styles["Heading2"]),
        Spacer(1, 5 * mm),
        Paragraph(
            f"Scenario: {scenario.one_way_distance_nm:.0f} nautical miles each way at "
            f"{scenario.speed_knots:.0f} knots; {scenario.annual_trips} round trips per year; "
            f"significant wave height {scenario.significant_wave_height_m:.1f} m; "
            f"wind {scenario.wind_speed_ms:.0f} m/s; current {scenario.current_speed_knots:.1f} knots.",
            styles["BodyText"],
        ),
        Spacer(1, 4 * mm),
        Paragraph(
            f"Calculated round-trip sailing time is {result.sailing_hours:.2f} hours, average "
            f"propulsion power is {result.average_propulsion_power_kw:,.0f} kW and useful energy "
            f"demand is {result.useful_energy_kwh:,.0f} kWh.",
            styles["BodyText"],
        ),
        Spacer(1, 6 * mm),
    ]

    rows = _technology_rows(result)
    table_data = [
        ["Technology", "CO₂ kg/trip", "Cost £/trip", "Battery kWh", "NPV vs diesel", "Lifecycle CO₂"],
    ]
    for row in rows:
        table_data.append(
            [
                row["Technology"],
                f"{row['Operational CO2 (kg/trip)']:,.0f}",
                f"£{row['Operating cost (£/trip)']:,.0f}",
                "—" if row["Required battery (kWh)"] is None else f"{row['Required battery (kWh)']:,.0f}",
                f"£{row['NPV vs diesel (£)']:,.0f}",
                f"{row['Lifecycle CO2 (tonnes)']:,.0f} t",
            ]
        )
    table = Table(table_data, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#073B5A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#8D99AE")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EAF4F8")]),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend(
        [
            table,
            Spacer(1, 7 * mm),
            Paragraph("Engineering interpretation", styles["Heading2"]),
            Paragraph(
                "Hybridisation can reduce diesel consumption and operational emissions while retaining "
                "operational flexibility. Battery-electric operation can deliver deeper emissions reductions, "
                "but route length, reserve requirements, battery degradation, charging time, weight and "
                "capital cost must be assessed together. Financial results are sensitive to fuel and "
                "electricity prices, carbon price, utilisation, discount rate and battery replacement cost.",
                styles["BodyText"],
            ),
            Spacer(1, 5 * mm),
            Paragraph("Credibility and limitations", styles["Heading2"]),
            Paragraph(
                "This is a transparent screening model, not a vessel design or investment approval tool. "
                "Measured vessel fuel, speed, machinery-load and weather data should replace representative "
                "assumptions before operational or commercial decisions. The accompanying Excel report contains "
                "the assumptions register and lifecycle cashflows.",
                styles["BodyText"],
            ),
            Spacer(1, 8 * mm),
            Paragraph("Prepared by Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer", styles["Italic"]),
        ]
    )
    document.build(story)
    return output.getvalue()
