"""Professional lifecycle, financial, battery and uncertainty analysis.

This module deliberately separates:
- user inputs and engineering assumptions,
- standard conversion/emissions factors, and
- calculated outputs.

The default values are screening assumptions for a graduate engineering
portfolio project. They must be replaced with project-specific quotations,
measured vessel data and supplier data before investment decisions.
"""

from __future__ import annotations

import random
import statistics
from dataclasses import dataclass, replace

from .model import Scenario, SimulationResult, TechnologyResult, simulate


@dataclass(frozen=True)
class LifecycleAssumptions:
    project_life_years: int = 15
    discount_rate: float = 0.07
    diesel_price_escalation: float = 0.02
    electricity_price_escalation: float = 0.015
    maintenance_escalation: float = 0.02
    carbon_price_escalation: float = 0.03
    residual_value_fraction_of_capex_premium: float = 0.10

    battery_cost_gbp_per_kwh: float = 450.0
    battery_annual_degradation: float = 0.025
    battery_end_of_life_soh: float = 0.80
    battery_manufacturing_kg_co2_per_kwh: float = 75.0
    hybrid_conversion_embodied_tonnes_co2: float = 35.0
    electric_conversion_embodied_tonnes_co2: float = 55.0
    diesel_upstream_emissions_uplift: float = 0.18
    grid_lifecycle_kg_co2_per_kwh: float = 0.23

    def validate(self) -> None:
        if self.project_life_years <= 0:
            raise ValueError("project_life_years must be positive")
        for name in (
            "discount_rate",
            "diesel_price_escalation",
            "electricity_price_escalation",
            "maintenance_escalation",
            "carbon_price_escalation",
            "residual_value_fraction_of_capex_premium",
            "battery_annual_degradation",
            "battery_end_of_life_soh",
            "diesel_upstream_emissions_uplift",
        ):
            value = getattr(self, name)
            if not -0.5 < value < 1:
                raise ValueError(f"{name} is outside the supported range")
        if self.battery_cost_gbp_per_kwh < 0:
            raise ValueError("battery_cost_gbp_per_kwh cannot be negative")


@dataclass(frozen=True)
class AnnualCashflow:
    year: int
    operating_saving_gbp: float
    battery_replacement_cost_gbp: float
    net_cashflow_gbp: float
    discounted_cashflow_gbp: float
    cumulative_discounted_gbp: float
    battery_state_of_health: float | None


@dataclass(frozen=True)
class LifecycleResult:
    technology: str
    capex_premium_gbp: float
    npv_vs_diesel_gbp: float
    roi_percent: float | None
    irr_percent: float | None
    discounted_payback_years: float | None
    battery_replacement_years: tuple[int, ...]
    annual_operational_co2_tonnes: float
    lifecycle_co2_tonnes: float
    lifecycle_co2_saving_vs_diesel_tonnes: float
    cashflows: tuple[AnnualCashflow, ...]


def _capex_premium(scenario: Scenario, technology: str) -> float:
    if technology == "Hybrid":
        return scenario.hybrid_capex_premium_gbp
    if technology == "Battery-electric":
        return scenario.electric_capex_premium_gbp
    return 0.0


def _annual_cost_components(
    result: SimulationResult, item: TechnologyResult, year: int, a: LifecycleAssumptions
) -> float:
    """Annual OPEX in a future year, with component-specific escalation."""

    scenario = result.scenario
    exponent = year - 1
    diesel_cost = (
        item.diesel_litres
        * scenario.annual_trips
        * scenario.diesel_price_gbp_per_litre
        * (1 + a.diesel_price_escalation) ** exponent
    )
    electricity_cost = (
        item.shore_electricity_kwh
        * scenario.annual_trips
        * scenario.electricity_price_gbp_per_kwh
        * (1 + a.electricity_price_escalation) ** exponent
    )
    maintenance_cost = (
        item.maintenance_cost_gbp
        * scenario.annual_trips
        * (1 + a.maintenance_escalation) ** exponent
    )
    carbon_cost = (
        item.carbon_cost_gbp
        * scenario.annual_trips
        * (1 + a.carbon_price_escalation) ** exponent
    )
    return diesel_cost + electricity_cost + maintenance_cost + carbon_cost


def battery_degradation_profile(
    item: TechnologyResult, assumptions: LifecycleAssumptions
) -> tuple[list[float | None], tuple[int, ...]]:
    """State of health by year and replacement years.

    A battery is replaced at the start of the year after its modelled state
    of health falls below the end-of-life threshold. The replacement resets
    state of health to 100% for the following operating year.
    """

    if item.required_battery_kwh is None:
        return [None] * assumptions.project_life_years, ()

    soh = 1.0
    profile: list[float | None] = []
    replacements: list[int] = []
    for year in range(1, assumptions.project_life_years + 1):
        profile.append(soh)
        soh *= 1 - assumptions.battery_annual_degradation
        if soh < assumptions.battery_end_of_life_soh and year < assumptions.project_life_years:
            replacements.append(year + 1)
            soh = 1.0
    return profile, tuple(replacements)


def _irr(cashflows: list[float]) -> float | None:
    """Internal rate of return by bisection, where a sign change exists."""

    def npv(rate: float) -> float:
        return sum(cf / (1 + rate) ** index for index, cf in enumerate(cashflows))

    low, high = -0.9, 5.0
    if npv(low) * npv(high) > 0:
        return None
    for _ in range(100):
        mid = (low + high) / 2
        if npv(low) * npv(mid) <= 0:
            high = mid
        else:
            low = mid
    return (low + high) / 2 * 100


def _lifecycle_emissions(
    result: SimulationResult,
    item: TechnologyResult,
    assumptions: LifecycleAssumptions,
    replacement_count: int,
) -> tuple[float, float]:
    scenario = result.scenario
    annual_diesel_co2_tonnes = (
        item.diesel_litres * scenario.annual_trips * 2.68 / 1_000
    )
    annual_grid_co2_tonnes = (
        item.shore_electricity_kwh
        * scenario.annual_trips
        * assumptions.grid_lifecycle_kg_co2_per_kwh
        / 1_000
    )
    annual_operational = annual_diesel_co2_tonnes + annual_grid_co2_tonnes
    annual_well_to_wake = (
        annual_diesel_co2_tonnes * (1 + assumptions.diesel_upstream_emissions_uplift)
        + annual_grid_co2_tonnes
    )

    embodied = 0.0
    if item.technology == "Hybrid":
        embodied += assumptions.hybrid_conversion_embodied_tonnes_co2
    elif item.technology == "Battery-electric":
        embodied += assumptions.electric_conversion_embodied_tonnes_co2
    if item.required_battery_kwh:
        battery_sets = 1 + replacement_count
        embodied += (
            item.required_battery_kwh
            * battery_sets
            * assumptions.battery_manufacturing_kg_co2_per_kwh
            / 1_000
        )
    lifecycle = annual_well_to_wake * assumptions.project_life_years + embodied
    return annual_operational, lifecycle


def lifecycle_analysis(
    result: SimulationResult,
    assumptions: LifecycleAssumptions | None = None,
) -> tuple[LifecycleResult, ...]:
    """Calculate NPV, ROI, IRR, discounted payback and lifecycle emissions."""

    a = assumptions or LifecycleAssumptions()
    a.validate()
    diesel = result.by_name("Diesel")
    preliminary: dict[str, dict] = {}

    for item in result.technologies:
        capex = _capex_premium(result.scenario, item.technology)
        soh_profile, replacement_years = battery_degradation_profile(item, a)
        cashflows: list[AnnualCashflow] = []
        cumulative = -capex
        discounted_payback: float | None = 0.0 if capex == 0 else None

        for year in range(1, a.project_life_years + 1):
            saving = _annual_cost_components(result, diesel, year, a) - _annual_cost_components(
                result, item, year, a
            )
            replacement_cost = 0.0
            if year in replacement_years and item.required_battery_kwh:
                replacement_cost = item.required_battery_kwh * a.battery_cost_gbp_per_kwh
            residual = (
                capex * a.residual_value_fraction_of_capex_premium
                if year == a.project_life_years
                else 0.0
            )
            net = saving - replacement_cost + residual
            discounted = net / (1 + a.discount_rate) ** year
            previous_cumulative = cumulative
            cumulative += discounted
            if (
                discounted_payback is None
                and previous_cumulative < 0 <= cumulative
                and discounted > 0
            ):
                fraction = abs(previous_cumulative) / discounted
                discounted_payback = (year - 1) + fraction
            cashflows.append(
                AnnualCashflow(
                    year=year,
                    operating_saving_gbp=saving,
                    battery_replacement_cost_gbp=replacement_cost,
                    net_cashflow_gbp=net,
                    discounted_cashflow_gbp=discounted,
                    cumulative_discounted_gbp=cumulative,
                    battery_state_of_health=soh_profile[year - 1],
                )
            )

        annual_operational, lifecycle = _lifecycle_emissions(
            result, item, a, len(replacement_years)
        )
        raw_cashflows = [-capex] + [cf.net_cashflow_gbp for cf in cashflows]
        preliminary[item.technology] = {
            "capex": capex,
            "npv": cumulative,
            "roi": None if capex == 0 else cumulative / capex * 100,
            "irr": None if capex == 0 else _irr(raw_cashflows),
            "payback": discounted_payback,
            "replacements": replacement_years,
            "annual_operational": annual_operational,
            "lifecycle": lifecycle,
            "cashflows": tuple(cashflows),
        }

    diesel_lifecycle = preliminary["Diesel"]["lifecycle"]
    return tuple(
        LifecycleResult(
            technology=item.technology,
            capex_premium_gbp=preliminary[item.technology]["capex"],
            npv_vs_diesel_gbp=preliminary[item.technology]["npv"],
            roi_percent=preliminary[item.technology]["roi"],
            irr_percent=preliminary[item.technology]["irr"],
            discounted_payback_years=preliminary[item.technology]["payback"],
            battery_replacement_years=preliminary[item.technology]["replacements"],
            annual_operational_co2_tonnes=preliminary[item.technology]["annual_operational"],
            lifecycle_co2_tonnes=preliminary[item.technology]["lifecycle"],
            lifecycle_co2_saving_vs_diesel_tonnes=(
                diesel_lifecycle - preliminary[item.technology]["lifecycle"]
            ),
            cashflows=preliminary[item.technology]["cashflows"],
        )
        for item in result.technologies
    )


@dataclass(frozen=True)
class UncertaintyResult:
    samples: int
    hybrid_co2_saving_percent_p10: float
    hybrid_co2_saving_percent_p50: float
    hybrid_co2_saving_percent_p90: float
    hybrid_annual_saving_gbp_p10: float
    hybrid_annual_saving_gbp_p50: float
    hybrid_annual_saving_gbp_p90: float
    electric_battery_kwh_p10: float
    electric_battery_kwh_p50: float
    electric_battery_kwh_p90: float


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    index = (len(ordered) - 1) * percentile
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = index - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def monte_carlo_uncertainty(
    scenario: Scenario, samples: int = 500, seed: int = 42
) -> UncertaintyResult:
    """Screening Monte Carlo analysis with documented parameter variation."""

    if samples < 50:
        raise ValueError("Use at least 50 Monte Carlo samples")
    rng = random.Random(seed)
    co2_savings: list[float] = []
    annual_savings: list[float] = []
    battery_sizes: list[float] = []

    def varied(value: float, relative_sd: float, low: float, high: float) -> float:
        return min(high, max(low, rng.gauss(value, abs(value) * relative_sd)))

    for _ in range(samples):
        sample = replace(
            scenario,
            speed_knots=varied(scenario.speed_knots, 0.03, 8, 32),
            operating_load_factor=varied(scenario.operating_load_factor, 0.08, 0.3, 1.0),
            sea_margin_factor=varied(scenario.sea_margin_factor, 0.04, 1.0, 1.45),
            significant_wave_height_m=varied(
                scenario.significant_wave_height_m, 0.35, 0.1, 4.5
            ),
            diesel_price_gbp_per_litre=varied(
                scenario.diesel_price_gbp_per_litre, 0.18, 0.2, 3.0
            ),
            electricity_price_gbp_per_kwh=varied(
                scenario.electricity_price_gbp_per_kwh, 0.20, 0.03, 1.0
            ),
            diesel_engine_efficiency=varied(
                scenario.diesel_engine_efficiency, 0.05, 0.25, 0.48
            ),
            hybrid_genset_efficiency=varied(
                scenario.hybrid_genset_efficiency, 0.04, 0.3, 0.5
            ),
            electric_drive_efficiency=varied(
                scenario.electric_drive_efficiency, 0.02, 0.75, 0.97
            ),
        )
        result = simulate(sample)
        diesel = result.by_name("Diesel")
        hybrid = result.by_name("Hybrid")
        electric = result.by_name("Battery-electric")
        co2_savings.append((1 - hybrid.co2_kg / diesel.co2_kg) * 100)
        annual_savings.append(hybrid.annual_saving_vs_diesel_gbp)
        battery_sizes.append(electric.required_battery_kwh or 0)

    return UncertaintyResult(
        samples=samples,
        hybrid_co2_saving_percent_p10=_percentile(co2_savings, 0.10),
        hybrid_co2_saving_percent_p50=statistics.median(co2_savings),
        hybrid_co2_saving_percent_p90=_percentile(co2_savings, 0.90),
        hybrid_annual_saving_gbp_p10=_percentile(annual_savings, 0.10),
        hybrid_annual_saving_gbp_p50=statistics.median(annual_savings),
        hybrid_annual_saving_gbp_p90=_percentile(annual_savings, 0.90),
        electric_battery_kwh_p10=_percentile(battery_sizes, 0.10),
        electric_battery_kwh_p50=statistics.median(battery_sizes),
        electric_battery_kwh_p90=_percentile(battery_sizes, 0.90),
    )


def assumption_register(
    scenario: Scenario, assumptions: LifecycleAssumptions | None = None
) -> list[dict[str, str]]:
    """Transparent register separating inputs, factors and calculated values."""

    a = assumptions or LifecycleAssumptions()
    return [
        {"Parameter": "One-way distance", "Value": f"{scenario.one_way_distance_nm:.1f} nm", "Type": "User input", "Basis": "Selected operating route", "Uncertainty": "Route dependent"},
        {"Parameter": "Service speed", "Value": f"{scenario.speed_knots:.1f} knots", "Type": "User input", "Basis": "Selected operating profile", "Uncertainty": "±3% in Monte Carlo"},
        {"Parameter": "Reference propulsion power", "Value": f"{scenario.reference_propulsion_power_kw:,.0f} kW", "Type": "Assumed", "Basis": "Representative CTV screening value", "Uncertainty": "Replace with vessel data"},
        {"Parameter": "Operating load factor", "Value": f"{scenario.operating_load_factor:.0%}", "Type": "Assumed", "Basis": "Average machinery loading", "Uncertainty": "±8% relative in Monte Carlo"},
        {"Parameter": "Sea margin", "Value": f"{scenario.sea_margin_factor:.2f}", "Type": "Assumed", "Basis": "Weather and fouling allowance", "Uncertainty": "±4% relative in Monte Carlo"},
        {"Parameter": "Significant wave height", "Value": f"{scenario.significant_wave_height_m:.1f} m", "Type": "User input", "Basis": "Selected metocean condition", "Uncertainty": "±35% in Monte Carlo"},
        {"Parameter": "Diesel emissions factor", "Value": "2.68 kg CO₂/litre", "Type": "Standard factor", "Basis": "Tank-to-wake combustion factor", "Uncertainty": "Fuel dependent"},
        {"Parameter": "Grid emissions factor", "Value": f"{scenario.grid_kg_co2_per_kwh:.3f} kg CO₂/kWh", "Type": "Assumed factor", "Basis": "UK grid screening assumption", "Uncertainty": "Time and location dependent"},
        {"Parameter": "Battery degradation", "Value": f"{a.battery_annual_degradation:.1%}/year", "Type": "Assumed", "Basis": "Screening degradation rate", "Uncertainty": "Supplier and duty-cycle dependent"},
        {"Parameter": "Battery manufacturing emissions", "Value": f"{a.battery_manufacturing_kg_co2_per_kwh:.0f} kg CO₂/kWh", "Type": "Assumed factor", "Basis": "Lifecycle screening factor", "Uncertainty": "Chemistry and factory dependent"},
        {"Parameter": "Discount rate", "Value": f"{a.discount_rate:.1%}", "Type": "Financial assumption", "Basis": "Project appraisal screening rate", "Uncertainty": "Investor dependent"},
        {"Parameter": "Energy demand, emissions, NPV and payback", "Value": "Model outputs", "Type": "Calculated", "Basis": "Equations documented in methodology", "Uncertainty": "See Monte Carlo results"},
    ]
