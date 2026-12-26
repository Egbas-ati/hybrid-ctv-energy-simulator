"""Transparent first-pass energy model for offshore-wind crew transfer vessels.

The model is deliberately simple enough to audit in an interview. It estimates
round-trip propulsion and hotel-load energy, then applies technology-specific
conversion efficiencies, energy prices, emissions factors and maintenance
allowances. It is a screening tool, not a vessel-design or class-approval model.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import cos, inf, isfinite, radians

DIESEL_KWH_PER_LITRE = 9.9
DIESEL_KG_CO2_PER_LITRE = 2.68


@dataclass(frozen=True)
class Scenario:
    """Inputs for one representative round trip."""

    one_way_distance_nm: float = 25.0
    speed_knots: float = 24.0
    reference_speed_knots: float = 25.0
    reference_propulsion_power_kw: float = 1_400.0
    operating_load_factor: float = 0.70
    payload_factor: float = 1.00
    sea_margin_factor: float = 1.10
    hotel_load_kw: float = 50.0
    port_and_standby_hours: float = 1.0

    # Weather and metocean screening inputs. Defaults are neutral so the
    # original reference case remains reproducible.
    significant_wave_height_m: float = 1.0
    wind_speed_ms: float = 8.0
    wind_angle_degrees: float = 45.0  # 0=headwind, 90=beam, 180=following
    current_speed_knots: float = 0.0
    current_angle_degrees: float = 0.0  # 0=favourable outbound, 180=adverse

    diesel_engine_efficiency: float = 0.38
    hybrid_genset_efficiency: float = 0.42
    electric_drive_efficiency: float = 0.90
    charging_efficiency: float = 0.92

    # Fraction of hybrid electrical demand supplied from shore-charged battery.
    # The remainder is generated onboard by the gensets.
    hybrid_shore_energy_fraction: float = 0.25
    installed_battery_kwh: float = 600.0
    usable_depth_of_discharge: float = 0.80
    battery_reserve_fraction: float = 0.15

    diesel_price_gbp_per_litre: float = 1.10
    electricity_price_gbp_per_kwh: float = 0.25
    grid_kg_co2_per_kwh: float = 0.207
    carbon_price_gbp_per_tonne: float = 0.0

    diesel_maintenance_gbp_per_trip: float = 180.0
    hybrid_maintenance_gbp_per_trip: float = 165.0
    electric_maintenance_gbp_per_trip: float = 110.0

    annual_trips: int = 250
    hybrid_capex_premium_gbp: float = 750_000.0
    electric_capex_premium_gbp: float = 2_500_000.0

    def validate(self) -> None:
        positive = {
            "one_way_distance_nm": self.one_way_distance_nm,
            "speed_knots": self.speed_knots,
            "reference_speed_knots": self.reference_speed_knots,
            "reference_propulsion_power_kw": self.reference_propulsion_power_kw,
            "payload_factor": self.payload_factor,
            "sea_margin_factor": self.sea_margin_factor,
            "installed_battery_kwh": self.installed_battery_kwh,
        }
        for name, value in positive.items():
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")

        fractions = {
            "operating_load_factor": self.operating_load_factor,
            "diesel_engine_efficiency": self.diesel_engine_efficiency,
            "hybrid_genset_efficiency": self.hybrid_genset_efficiency,
            "electric_drive_efficiency": self.electric_drive_efficiency,
            "charging_efficiency": self.charging_efficiency,
            "hybrid_shore_energy_fraction": self.hybrid_shore_energy_fraction,
            "usable_depth_of_discharge": self.usable_depth_of_discharge,
            "battery_reserve_fraction": self.battery_reserve_fraction,
        }
        for name, value in fractions.items():
            if not isfinite(value) or not 0 < value <= 1:
                raise ValueError(f"{name} must be greater than 0 and no more than 1")

        non_negative = {
            "hotel_load_kw": self.hotel_load_kw,
            "port_and_standby_hours": self.port_and_standby_hours,
            "diesel_price_gbp_per_litre": self.diesel_price_gbp_per_litre,
            "electricity_price_gbp_per_kwh": self.electricity_price_gbp_per_kwh,
            "grid_kg_co2_per_kwh": self.grid_kg_co2_per_kwh,
            "carbon_price_gbp_per_tonne": self.carbon_price_gbp_per_tonne,
            "diesel_maintenance_gbp_per_trip": self.diesel_maintenance_gbp_per_trip,
            "hybrid_maintenance_gbp_per_trip": self.hybrid_maintenance_gbp_per_trip,
            "electric_maintenance_gbp_per_trip": self.electric_maintenance_gbp_per_trip,
            "hybrid_capex_premium_gbp": self.hybrid_capex_premium_gbp,
            "electric_capex_premium_gbp": self.electric_capex_premium_gbp,
            "significant_wave_height_m": self.significant_wave_height_m,
            "wind_speed_ms": self.wind_speed_ms,
            "current_speed_knots": self.current_speed_knots,
        }
        for name, value in non_negative.items():
            if not isfinite(value) or value < 0:
                raise ValueError(f"{name} must be a non-negative finite number")

        if self.annual_trips <= 0:
            raise ValueError("annual_trips must be positive")
        for name, value in {
            "wind_angle_degrees": self.wind_angle_degrees,
            "current_angle_degrees": self.current_angle_degrees,
        }.items():
            if not isfinite(value) or not 0 <= value <= 180:
                raise ValueError(f"{name} must be between 0 and 180 degrees")
        if self.current_speed_knots >= self.speed_knots:
            raise ValueError("current_speed_knots must be lower than vessel speed")


@dataclass(frozen=True)
class TechnologyResult:
    technology: str
    useful_energy_kwh: float
    diesel_litres: float
    shore_electricity_kwh: float
    co2_kg: float
    energy_cost_gbp: float
    maintenance_cost_gbp: float
    carbon_cost_gbp: float
    total_cost_gbp: float
    annual_cost_gbp: float
    annual_co2_tonnes: float
    required_battery_kwh: float | None
    battery_feasible: bool | None
    annual_saving_vs_diesel_gbp: float
    simple_payback_years: float | None


@dataclass(frozen=True)
class SimulationResult:
    scenario: Scenario
    sailing_hours: float
    average_propulsion_power_kw: float
    useful_energy_kwh: float
    weather_power_factor: float
    technologies: tuple[TechnologyResult, ...]

    def by_name(self, name: str) -> TechnologyResult:
        for result in self.technologies:
            if result.technology == name:
                return result
        raise KeyError(name)


def _payback(capex_premium: float, annual_saving: float) -> float | None:
    if annual_saving <= 0:
        return None
    if capex_premium == 0:
        return 0.0
    return capex_premium / annual_saving


def simulate(scenario: Scenario) -> SimulationResult:
    """Compare diesel, hybrid and battery-electric operation for a round trip."""

    scenario.validate()

    # Current changes speed over ground differently outbound and inbound.
    current_component = scenario.current_speed_knots * cos(
        radians(scenario.current_angle_degrees)
    )
    sailing_hours = scenario.one_way_distance_nm / (
        scenario.speed_knots + current_component
    ) + scenario.one_way_distance_nm / (scenario.speed_knots - current_component)
    speed_ratio = scenario.speed_knots / scenario.reference_speed_knots

    # Transparent metocean screening factors, normalised to 1.00 at
    # Hs=1.0 m and an 8 m/s reference wind. These are not substitutes for
    # vessel-specific added-resistance calculations or model tests.
    wave_factor = 1 + 0.055 * max(0.0, scenario.significant_wave_height_m - 1.0) ** 1.3
    headwind_component = max(0.0, cos(radians(scenario.wind_angle_degrees)))
    wind_factor = 1 + 0.0045 * max(0.0, scenario.wind_speed_ms - 8.0) * headwind_component
    weather_power_factor = wave_factor * wind_factor

    # Cubic speed-power relationship: a standard first-pass approximation for
    # displacement and semi-displacement vessels over a modest speed range.
    propulsion_power_kw = (
        scenario.reference_propulsion_power_kw
        * scenario.operating_load_factor
        * speed_ratio**3
        * scenario.payload_factor
        * scenario.sea_margin_factor
        * weather_power_factor
    )
    useful_energy_kwh = (
        propulsion_power_kw * sailing_hours
        + scenario.hotel_load_kw * (sailing_hours + scenario.port_and_standby_hours)
    )

    # Conventional diesel: useful shaft/hotel energy divided by engine efficiency.
    diesel_fuel_energy_kwh = useful_energy_kwh / scenario.diesel_engine_efficiency
    diesel_litres = diesel_fuel_energy_kwh / DIESEL_KWH_PER_LITRE
    diesel_co2_kg = diesel_litres * DIESEL_KG_CO2_PER_LITRE
    diesel_energy_cost = diesel_litres * scenario.diesel_price_gbp_per_litre
    diesel_carbon_cost = diesel_co2_kg / 1_000 * scenario.carbon_price_gbp_per_tonne
    diesel_total = (
        diesel_energy_cost
        + scenario.diesel_maintenance_gbp_per_trip
        + diesel_carbon_cost
    )

    # Hybrid: electric drive demand is split between shore-charged battery
    # energy and onboard gensets operating nearer their efficient load point.
    electrical_demand_kwh = useful_energy_kwh / scenario.electric_drive_efficiency
    hybrid_shore_kwh = (
        electrical_demand_kwh
        * scenario.hybrid_shore_energy_fraction
        / scenario.charging_efficiency
    )
    hybrid_genset_output_kwh = electrical_demand_kwh * (
        1 - scenario.hybrid_shore_energy_fraction
    )
    hybrid_diesel_litres = (
        hybrid_genset_output_kwh
        / scenario.hybrid_genset_efficiency
        / DIESEL_KWH_PER_LITRE
    )
    hybrid_co2_kg = (
        hybrid_diesel_litres * DIESEL_KG_CO2_PER_LITRE
        + hybrid_shore_kwh * scenario.grid_kg_co2_per_kwh
    )
    hybrid_energy_cost = (
        hybrid_diesel_litres * scenario.diesel_price_gbp_per_litre
        + hybrid_shore_kwh * scenario.electricity_price_gbp_per_kwh
    )
    hybrid_carbon_cost = hybrid_co2_kg / 1_000 * scenario.carbon_price_gbp_per_tonne
    hybrid_total = (
        hybrid_energy_cost
        + scenario.hybrid_maintenance_gbp_per_trip
        + hybrid_carbon_cost
    )
    hybrid_battery_required = (
        electrical_demand_kwh
        * scenario.hybrid_shore_energy_fraction
        / scenario.usable_depth_of_discharge
        * (1 + scenario.battery_reserve_fraction)
    )

    # Battery-electric: all electrical demand is charged from shore. Required
    # nameplate capacity includes usable depth of discharge and reserve.
    electric_shore_kwh = electrical_demand_kwh / scenario.charging_efficiency
    electric_co2_kg = electric_shore_kwh * scenario.grid_kg_co2_per_kwh
    electric_energy_cost = electric_shore_kwh * scenario.electricity_price_gbp_per_kwh
    electric_carbon_cost = (
        electric_co2_kg / 1_000 * scenario.carbon_price_gbp_per_tonne
    )
    electric_total = (
        electric_energy_cost
        + scenario.electric_maintenance_gbp_per_trip
        + electric_carbon_cost
    )
    electric_battery_required = (
        electrical_demand_kwh
        / scenario.usable_depth_of_discharge
        * (1 + scenario.battery_reserve_fraction)
    )

    def finish(
        *,
        technology: str,
        fuel_litres: float,
        shore_kwh: float,
        co2_kg: float,
        energy_cost: float,
        maintenance_cost: float,
        carbon_cost: float,
        total_cost: float,
        required_battery: float | None,
        capex_premium: float,
    ) -> TechnologyResult:
        annual_saving = (diesel_total - total_cost) * scenario.annual_trips
        return TechnologyResult(
            technology=technology,
            useful_energy_kwh=useful_energy_kwh,
            diesel_litres=fuel_litres,
            shore_electricity_kwh=shore_kwh,
            co2_kg=co2_kg,
            energy_cost_gbp=energy_cost,
            maintenance_cost_gbp=maintenance_cost,
            carbon_cost_gbp=carbon_cost,
            total_cost_gbp=total_cost,
            annual_cost_gbp=total_cost * scenario.annual_trips,
            annual_co2_tonnes=co2_kg * scenario.annual_trips / 1_000,
            required_battery_kwh=required_battery,
            battery_feasible=(
                None
                if required_battery is None
                else required_battery <= scenario.installed_battery_kwh
            ),
            annual_saving_vs_diesel_gbp=annual_saving,
            simple_payback_years=_payback(capex_premium, annual_saving),
        )

    technologies = (
        finish(
            technology="Diesel",
            fuel_litres=diesel_litres,
            shore_kwh=0.0,
            co2_kg=diesel_co2_kg,
            energy_cost=diesel_energy_cost,
            maintenance_cost=scenario.diesel_maintenance_gbp_per_trip,
            carbon_cost=diesel_carbon_cost,
            total_cost=diesel_total,
            required_battery=None,
            capex_premium=0.0,
        ),
        finish(
            technology="Hybrid",
            fuel_litres=hybrid_diesel_litres,
            shore_kwh=hybrid_shore_kwh,
            co2_kg=hybrid_co2_kg,
            energy_cost=hybrid_energy_cost,
            maintenance_cost=scenario.hybrid_maintenance_gbp_per_trip,
            carbon_cost=hybrid_carbon_cost,
            total_cost=hybrid_total,
            required_battery=hybrid_battery_required,
            capex_premium=scenario.hybrid_capex_premium_gbp,
        ),
        finish(
            technology="Battery-electric",
            fuel_litres=0.0,
            shore_kwh=electric_shore_kwh,
            co2_kg=electric_co2_kg,
            energy_cost=electric_energy_cost,
            maintenance_cost=scenario.electric_maintenance_gbp_per_trip,
            carbon_cost=electric_carbon_cost,
            total_cost=electric_total,
            required_battery=electric_battery_required,
            capex_premium=scenario.electric_capex_premium_gbp,
        ),
    )

    return SimulationResult(
        scenario=scenario,
        sailing_hours=sailing_hours,
        average_propulsion_power_kw=propulsion_power_kw,
        useful_energy_kwh=useful_energy_kwh,
        weather_power_factor=weather_power_factor,
        technologies=technologies,
    )


def sensitivity(
    scenario: Scenario, field: str, values: list[float]
) -> list[SimulationResult]:
    """Run the same scenario while varying one numeric input."""

    if field not in Scenario.__dataclass_fields__:
        raise ValueError(f"Unknown scenario field: {field}")
    return [simulate(replace(scenario, **{field: value})) for value in values]


def format_payback(years: float | None) -> str:
    if years is None or years == inf:
        return "No payback on operating savings"
    return f"{years:.1f} years"
