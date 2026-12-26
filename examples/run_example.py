"""Run the default scenario without installing the dashboard dependencies."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ctv_simulator import Scenario, simulate  # noqa: E402
from ctv_simulator.model import format_payback  # noqa: E402


def main() -> None:
    result = simulate(Scenario())
    print(f"Sailing time: {result.sailing_hours:.2f} hours")
    print(f"Average propulsion power: {result.average_propulsion_power_kw:,.0f} kW")
    print(f"Useful energy demand: {result.useful_energy_kwh:,.0f} kWh\n")

    rows = []
    for item in result.technologies:
        row = {
            "technology": item.technology,
            "diesel_litres_per_trip": round(item.diesel_litres, 1),
            "shore_electricity_kwh_per_trip": round(item.shore_electricity_kwh, 1),
            "co2_kg_per_trip": round(item.co2_kg, 1),
            "operating_cost_gbp_per_trip": round(item.total_cost_gbp, 2),
            "annual_co2_tonnes": round(item.annual_co2_tonnes, 1),
            "required_battery_kwh": (
                "" if item.required_battery_kwh is None else round(item.required_battery_kwh)
            ),
            "simple_payback": format_payback(item.simple_payback_years),
        }
        rows.append(row)
        print(row)

    output = Path(__file__).with_name("default_scenario_results.csv")
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {output.name}")


if __name__ == "__main__":
    main()
