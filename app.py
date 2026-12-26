"""Interactive Streamlit dashboard for the CTV energy simulator."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ctv_simulator import (  # noqa: E402
    LifecycleAssumptions,
    Scenario,
    assumption_register,
    create_excel_report,
    create_pdf_report,
    lifecycle_analysis,
    monte_carlo_uncertainty,
    sensitivity,
    simulate,
)
from ctv_simulator.model import format_payback  # noqa: E402
from ctv_simulator.visualisation import create_3d_operations_scene  # noqa: E402

st.set_page_config(
    page_title="Hybrid CTV Energy Simulator",
    page_icon="⚓",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(circle at 85% 0%, rgba(0, 180, 216, .20), transparent 34rem),
            linear-gradient(145deg, #041c2c 0%, #073b5a 48%, #0b6e8c 100%);
        color: #f4fbff;
    }
    [data-testid="stSidebar"] {
        background: rgba(3, 32, 51, .96);
        border-right: 1px solid rgba(255,255,255,.14);
    }
    [data-testid="stMetric"] {
        background: rgba(255,255,255,.09);
        border: 1px solid rgba(255,255,255,.18);
        border-radius: 18px;
        padding: 18px;
        box-shadow: 0 18px 45px rgba(0,0,0,.22);
        backdrop-filter: blur(12px);
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color: #ffffff; }
    .hero {
        padding: 2.1rem 2.3rem;
        border: 1px solid rgba(255,255,255,.18);
        border-radius: 26px;
        background: linear-gradient(120deg, rgba(255,255,255,.13), rgba(255,255,255,.04));
        box-shadow: 0 24px 70px rgba(0,0,0,.28);
        margin-bottom: 1.2rem;
    }
    .hero h1 { font-size: clamp(2rem, 4vw, 3.7rem); line-height: 1.02; margin: 0 0 .7rem; }
    .hero p { font-size: 1.08rem; max-width: 980px; color: #d9f2fb; margin: 0; }
    .eyebrow { letter-spacing: .18em; font-weight: 800; color: #ffd166; font-size: .78rem; }
    .insight {
        background: rgba(255,209,102,.13);
        border-left: 5px solid #ffd166;
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin: .8rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

assets_dir = Path(__file__).parent / "assets"
hero_image = assets_dir / "hybrid_ctv_realistic_hero.jpg"
if not hero_image.exists():
    hero_image = assets_dir / "hybrid_ctv_realistic_hero.svg"
if hero_image.exists():
    st.image(str(hero_image), use_container_width=True)

st.markdown(
    """
    <section class="hero">
      <div class="eyebrow">UK OFFSHORE WIND · MARINE ENGINEERING · ENERGY SYSTEMS</div>
      <h1>Hybrid Crew Transfer Vessel<br>Energy & Emissions Simulator</h1>
      <p>
        A practical graduate engineering project comparing diesel, hybrid and
        battery-electric propulsion for offshore-wind crew transfer operations.
        Adjust the route, vessel and energy prices to see the engineering,
        environmental and commercial trade-offs clearly.
      </p>
    </section>
    """,
    unsafe_allow_html=True,
)

PRESETS = {
    "Typical UK offshore route — 25 nm": {"distance": 25.0, "speed": 24.0, "trips": 250},
    "Nearshore wind farm — 12 nm": {"distance": 12.0, "speed": 22.0, "trips": 320},
    "Far-offshore route — 45 nm": {"distance": 45.0, "speed": 25.0, "trips": 200},
    "Custom scenario": {"distance": 25.0, "speed": 24.0, "trips": 250},
}

with st.sidebar:
    st.header("⚙️ Scenario controls")
    preset_name = st.selectbox("UK operating scenario", list(PRESETS))
    preset = PRESETS[preset_name]

    st.subheader("Route and vessel")
    distance = st.slider(
        "One-way distance (nautical miles)", 5.0, 60.0, preset["distance"], 1.0
    )
    speed = st.slider("Service speed (knots)", 12.0, 30.0, preset["speed"], 0.5)
    reference_power = st.slider("Reference propulsion power (kW)", 600, 2_500, 1_400, 50)
    load_factor = st.slider("Operating load factor", 0.40, 1.00, 0.70, 0.05)
    sea_margin = st.slider("Sea/weather margin", 1.00, 1.35, 1.10, 0.01)
    hotel_load = st.slider("Hotel load (kW)", 10, 150, 50, 5)

    st.subheader("Energy system")
    shore_fraction = st.slider("Hybrid energy supplied from shore", 0.05, 0.80, 0.25, 0.05)
    battery = st.slider("Installed battery capacity (kWh)", 100, 5_000, 900, 50)
    diesel_price = st.number_input("Diesel price (£/litre)", 0.0, 3.0, 1.10, 0.01)
    electricity_price = st.number_input("Electricity price (£/kWh)", 0.0, 1.0, 0.25, 0.01)
    carbon_price = st.number_input("Carbon price (£/tonne CO₂)", 0, 250, 0, 5)
    annual_trips = st.slider("Round trips per year", 50, 500, preset["trips"], 10)

    st.subheader("Weather and metocean conditions")
    wave_height = st.slider("Significant wave height (m)", 0.1, 4.0, 1.0, 0.1)
    wind_speed = st.slider("Wind speed (m/s)", 0.0, 25.0, 8.0, 0.5)
    wind_angle = st.slider("Wind angle (0=headwind, 180=following)", 0, 180, 45, 5)
    current_speed = st.slider("Current speed (knots)", 0.0, 3.0, 0.0, 0.1)
    current_angle = st.slider("Current angle (0=favourable outbound)", 0, 180, 0, 5)

    st.subheader("Lifecycle and finance")
    project_life = st.slider("Project life (years)", 5, 25, 15, 1)
    discount_rate = st.slider("Discount rate", 0.0, 0.15, 0.07, 0.005, format="%.3f")
    battery_cost = st.number_input("Battery cost (£/kWh)", 0, 1200, 450, 10)
    battery_degradation = st.slider("Battery degradation per year", 0.0, 0.08, 0.025, 0.005, format="%.3f")

scenario = Scenario(
    one_way_distance_nm=distance,
    speed_knots=speed,
    reference_propulsion_power_kw=float(reference_power),
    operating_load_factor=load_factor,
    sea_margin_factor=sea_margin,
    hotel_load_kw=float(hotel_load),
    hybrid_shore_energy_fraction=shore_fraction,
    installed_battery_kwh=float(battery),
    diesel_price_gbp_per_litre=diesel_price,
    electricity_price_gbp_per_kwh=electricity_price,
    carbon_price_gbp_per_tonne=float(carbon_price),
    annual_trips=annual_trips,
    significant_wave_height_m=wave_height,
    wind_speed_ms=wind_speed,
    wind_angle_degrees=float(wind_angle),
    current_speed_knots=current_speed,
    current_angle_degrees=float(current_angle),
)
lifecycle_assumptions = LifecycleAssumptions(
    project_life_years=project_life,
    discount_rate=discount_rate,
    battery_cost_gbp_per_kwh=float(battery_cost),
    battery_annual_degradation=battery_degradation,
)
result = simulate(scenario)
diesel = result.by_name("Diesel")
hybrid = result.by_name("Hybrid")
electric = result.by_name("Battery-electric")

metric_columns = st.columns(4)
metric_columns[0].metric("Round-trip sailing time", f"{result.sailing_hours:.2f} h")
metric_columns[1].metric("Average propulsion power", f"{result.average_propulsion_power_kw:,.0f} kW")
metric_columns[2].metric("Useful energy demand", f"{result.useful_energy_kwh:,.0f} kWh")
metric_columns[3].metric(
    "Hybrid CO₂ saving",
    f"{(1 - hybrid.co2_kg / diesel.co2_kg) * 100:.0f}%",
    f"{diesel.co2_kg - hybrid.co2_kg:,.0f} kg/trip",
)

rows = []
for item in result.technologies:
    rows.append(
        {
            "Technology": item.technology,
            "Diesel (litres/trip)": round(item.diesel_litres),
            "Shore electricity (kWh/trip)": round(item.shore_electricity_kwh),
            "CO₂ (kg/trip)": round(item.co2_kg),
            "Operating cost (£/trip)": round(item.total_cost_gbp),
            "Annual CO₂ (tonnes)": round(item.annual_co2_tonnes),
            "Required battery (kWh)": (
                "—" if item.required_battery_kwh is None else f"{item.required_battery_kwh:,.0f}"
            ),
            "Battery feasible": (
                "—" if item.battery_feasible is None else ("✅ Yes" if item.battery_feasible else "❌ No")
            ),
            "Simple payback": format_payback(item.simple_payback_years),
        }
    )
frame = pd.DataFrame(rows)

overview_tab, operations_tab, finance_tab, compare_tab, sensitivity_tab, reports_tab, method_tab = st.tabs(
    [
        "📊 Results dashboard",
        "🌊 3D operations view",
        "💷 Finance & lifecycle",
        "🗂️ Compare scenarios",
        "📈 Sensitivity & uncertainty",
        "📄 Reports & assumptions",
        "🧭 Engineering method",
    ]
)

with overview_tab:
    st.subheader("Technology comparison")
    st.dataframe(frame, use_container_width=True, hide_index=True)

    chart_columns = st.columns(2)
    with chart_columns[0]:
        cost_chart = px.bar(
            frame,
            x="Technology",
            y="Operating cost (£/trip)",
            color="Technology",
            title="Operating cost per round trip",
            color_discrete_sequence=["#f4a261", "#2a9d8f", "#48cae4"],
        )
        cost_chart.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(cost_chart, use_container_width=True)
    with chart_columns[1]:
        emissions_chart = px.bar(
            frame,
            x="Technology",
            y="CO₂ (kg/trip)",
            color="Technology",
            title="CO₂ emissions per round trip",
            color_discrete_sequence=["#f4a261", "#2a9d8f", "#48cae4"],
        )
        emissions_chart.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(emissions_chart, use_container_width=True)

    st.markdown(
        f"""
        <div class="insight">
        <strong>Engineering interpretation:</strong> the hybrid vessel uses
        <strong>{hybrid.diesel_litres:,.0f} litres</strong> of diesel per round trip versus
        <strong>{diesel.diesel_litres:,.0f} litres</strong> for conventional diesel.
        Full battery-electric operation reduces CO₂ to
        <strong>{electric.co2_kg:,.0f} kg/trip</strong>, but requires approximately
        <strong>{electric.required_battery_kwh:,.0f} kWh</strong> of installed battery
        capacity after reserve allowances. That capacity, weight and charging-time
        trade-off is the central practical constraint.
        </div>
        """,
        unsafe_allow_html=True,
    )

with operations_tab:
    st.plotly_chart(
        create_3d_operations_scene(distance, speed),
        use_container_width=True,
        config={"displaylogo": False, "scrollZoom": True},
    )
    st.caption(
        "Drag to rotate, scroll to zoom. This is a stylised operations visual for "
        "engineering communication, not a navigational chart or scale CAD model."
    )

with finance_tab:
    st.subheader("Lifecycle finance, battery degradation and emissions")
    lifecycle_results = lifecycle_analysis(result, lifecycle_assumptions)
    lifecycle_rows = []
    for item in lifecycle_results:
        lifecycle_rows.append(
            {
                "Technology": item.technology,
                "CAPEX premium (£)": round(item.capex_premium_gbp),
                "NPV vs diesel (£)": round(item.npv_vs_diesel_gbp),
                "ROI (%)": "—" if item.roi_percent is None else round(item.roi_percent, 1),
                "IRR (%)": "—" if item.irr_percent is None else round(item.irr_percent, 1),
                "Discounted payback": (
                    "No payback"
                    if item.discounted_payback_years is None
                    else f"{item.discounted_payback_years:.1f} years"
                ),
                "Battery replacement years": (
                    "None" if not item.battery_replacement_years else ", ".join(map(str, item.battery_replacement_years))
                ),
                "Lifecycle CO₂ (tonnes)": round(item.lifecycle_co2_tonnes),
                "Lifecycle CO₂ saving (tonnes)": round(item.lifecycle_co2_saving_vs_diesel_tonnes),
            }
        )
    lifecycle_frame = pd.DataFrame(lifecycle_rows)
    st.dataframe(lifecycle_frame, use_container_width=True, hide_index=True)
    finance_columns = st.columns(2)
    with finance_columns[0]:
        npv_chart = px.bar(
            lifecycle_frame,
            x="Technology",
            y="NPV vs diesel (£)",
            color="Technology",
            title="Net present value versus diesel",
            color_discrete_sequence=["#f4a261", "#2a9d8f", "#48cae4"],
        )
        npv_chart.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(npv_chart, use_container_width=True)
    with finance_columns[1]:
        lifecycle_chart = px.bar(
            lifecycle_frame,
            x="Technology",
            y="Lifecycle CO₂ (tonnes)",
            color="Technology",
            title=f"Lifecycle CO₂ over {project_life} years",
            color_discrete_sequence=["#f4a261", "#2a9d8f", "#48cae4"],
        )
        lifecycle_chart.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(lifecycle_chart, use_container_width=True)
    st.info(
        "Lifecycle emissions include well-to-wake diesel uplift, grid lifecycle emissions, "
        "conversion embodied carbon, battery manufacturing and battery replacements. "
        "Negative NPV means the assumed CAPEX premium is not recovered from operating savings "
        "under the selected prices and discount rate."
    )

with compare_tab:
    st.subheader("Save and compare vessel configurations")
    if "saved_scenarios" not in st.session_state:
        st.session_state.saved_scenarios = []
    scenario_name = st.text_input("Scenario name", value=f"{preset_name} · {speed:.0f} knots")
    if st.button("Save current scenario"):
        st.session_state.saved_scenarios.append(
            {
                "Scenario": scenario_name,
                "Distance (nm)": distance,
                "Speed (knots)": speed,
                "Wave height (m)": wave_height,
                "Diesel CO₂ (kg/trip)": round(diesel.co2_kg),
                "Hybrid CO₂ (kg/trip)": round(hybrid.co2_kg),
                "Electric CO₂ (kg/trip)": round(electric.co2_kg),
                "Hybrid cost (£/trip)": round(hybrid.total_cost_gbp),
                "Electric battery (kWh)": round(electric.required_battery_kwh or 0),
            }
        )
        st.success("Scenario saved for comparison.")
    if st.session_state.saved_scenarios:
        comparison_frame = pd.DataFrame(st.session_state.saved_scenarios)
        st.dataframe(comparison_frame, use_container_width=True, hide_index=True)
        st.download_button(
            "Download scenario comparison CSV",
            comparison_frame.to_csv(index=False).encode("utf-8"),
            file_name="ctv_scenario_comparison.csv",
            mime="text/csv",
        )
        if st.button("Clear saved scenarios"):
            st.session_state.saved_scenarios = []
            st.rerun()
    else:
        st.caption("Adjust the controls, name the configuration and save it. Save several routes, speeds or weather conditions to compare them side by side.")

with sensitivity_tab:
    st.subheader("How vessel speed changes the answer")
    speeds = [16, 18, 20, 22, 24, 26, 28]
    speed_results = sensitivity(scenario, "speed_knots", [float(value) for value in speeds])
    sensitivity_rows = []
    for speed_value, item in zip(speeds, speed_results, strict=True):
        for technology in item.technologies:
            sensitivity_rows.append(
                {
                    "Speed (knots)": speed_value,
                    "Technology": technology.technology,
                    "CO₂ (kg/trip)": technology.co2_kg,
                    "Operating cost (£/trip)": technology.total_cost_gbp,
                }
            )
    sensitivity_frame = pd.DataFrame(sensitivity_rows)
    sensitivity_chart = px.line(
        sensitivity_frame,
        x="Speed (knots)",
        y="CO₂ (kg/trip)",
        color="Technology",
        markers=True,
        title="Round-trip emissions rise rapidly with speed",
        color_discrete_sequence=["#f4a261", "#2a9d8f", "#48cae4"],
    )
    sensitivity_chart.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(sensitivity_chart, use_container_width=True)
    st.info(
        "Propulsion power follows a cubic speed–power relationship in this screening "
        "model. Slowing down can save substantial energy, but the operator must also "
        "consider weather windows, technician transfer schedules and vessel utilisation."
    )

    st.subheader("Monte Carlo uncertainty analysis")
    st.caption(
        "500 samples varying speed, machinery loading, sea margin, wave height, energy prices "
        "and conversion efficiencies. P10/P50/P90 show the spread, not a guarantee."
    )
    if st.button("Run uncertainty analysis"):
        uncertainty = monte_carlo_uncertainty(scenario, samples=500)
        uncertainty_columns = st.columns(3)
        uncertainty_columns[0].metric(
            "Hybrid CO₂ saving P50",
            f"{uncertainty.hybrid_co2_saving_percent_p50:.1f}%",
            f"P10 {uncertainty.hybrid_co2_saving_percent_p10:.1f}% · P90 {uncertainty.hybrid_co2_saving_percent_p90:.1f}%",
        )
        uncertainty_columns[1].metric(
            "Hybrid annual saving P50",
            f"£{uncertainty.hybrid_annual_saving_gbp_p50:,.0f}",
            f"P10 £{uncertainty.hybrid_annual_saving_gbp_p10:,.0f} · P90 £{uncertainty.hybrid_annual_saving_gbp_p90:,.0f}",
        )
        uncertainty_columns[2].metric(
            "Electric battery P50",
            f"{uncertainty.electric_battery_kwh_p50:,.0f} kWh",
            f"P10 {uncertainty.electric_battery_kwh_p10:,.0f} · P90 {uncertainty.electric_battery_kwh_p90:,.0f} kWh",
        )

with reports_tab:
    st.subheader("Professional engineering reports")
    report_columns = st.columns(2)
    with report_columns[0]:
        st.download_button(
            "Download Excel engineering report",
            create_excel_report(result, lifecycle_assumptions),
            file_name="hybrid_ctv_engineering_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with report_columns[1]:
        try:
            pdf_report = create_pdf_report(result, lifecycle_assumptions)
            st.download_button(
                "Download PDF engineering report",
                pdf_report,
                file_name="hybrid_ctv_engineering_report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except ImportError:
            st.warning("Install the project requirements to enable PDF export.")
    st.subheader("Assumptions and evidence register")
    st.caption(
        "Measured data, user inputs, assumed parameters, standard factors and calculated outputs "
        "are distinguished so the model can withstand technical scrutiny."
    )
    st.dataframe(
        pd.DataFrame(assumption_register(scenario, lifecycle_assumptions)),
        use_container_width=True,
        hide_index=True,
    )

with method_tab:
    st.subheader("Transparent engineering method")
    st.markdown(
        """
        1. Estimate average propulsion power from a reference vessel condition using a cubic speed–power relationship.
        2. Add payload and sea/weather margins.
        3. Combine propulsion energy with hotel load during sailing, port and standby time.
        4. Apply diesel, genset, electric-drive and charging efficiencies.
        5. Size batteries using usable depth of discharge and an operating reserve.
        6. Calculate emissions, operating cost, annual impact and simple payback.

        **Limitations:** this is a screening model. It does not replace hull-resistance
        analysis, machinery fuel maps, weather routing, battery degradation modelling,
        charging-infrastructure design, safety assessment or classification approval.
        """
    )

st.caption(
    "Built by Atigbi Egbaseimokumor · Marine & Renewable Energy Engineer · "
    "Python · Streamlit · Plotly · Engineering energy modelling"
)
