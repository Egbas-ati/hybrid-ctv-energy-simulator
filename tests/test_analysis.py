import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ctv_simulator import (  # noqa: E402
    LifecycleAssumptions,
    Scenario,
    assumption_register,
    create_excel_report,
    lifecycle_analysis,
    monte_carlo_uncertainty,
    simulate,
)


class AnalysisTests(unittest.TestCase):
    def test_weather_increases_power_demand(self) -> None:
        calm = simulate(Scenario(significant_wave_height_m=0.5, wind_speed_ms=5))
        rough = simulate(
            Scenario(significant_wave_height_m=2.5, wind_speed_ms=16, wind_angle_degrees=0)
        )
        self.assertGreater(rough.useful_energy_kwh, calm.useful_energy_kwh)
        self.assertGreater(rough.weather_power_factor, calm.weather_power_factor)

    def test_current_changes_sailing_time(self) -> None:
        no_current = simulate(Scenario())
        adverse = simulate(Scenario(current_speed_knots=1.5, current_angle_degrees=180))
        self.assertGreater(adverse.sailing_hours, no_current.sailing_hours)

    def test_lifecycle_analysis_includes_finance_and_emissions(self) -> None:
        results = lifecycle_analysis(simulate(Scenario()))
        self.assertEqual(len(results), 3)
        hybrid = next(item for item in results if item.technology == "Hybrid")
        self.assertIsNotNone(hybrid.roi_percent)
        self.assertGreater(hybrid.lifecycle_co2_saving_vs_diesel_tonnes, 0)
        self.assertEqual(len(hybrid.cashflows), 15)

    def test_battery_replacement_is_modelled(self) -> None:
        assumptions = LifecycleAssumptions(battery_annual_degradation=0.05)
        results = lifecycle_analysis(simulate(Scenario()), assumptions)
        electric = next(item for item in results if item.technology == "Battery-electric")
        self.assertTrue(electric.battery_replacement_years)

    def test_monte_carlo_percentiles_are_ordered(self) -> None:
        result = monte_carlo_uncertainty(Scenario(), samples=100, seed=7)
        self.assertLessEqual(
            result.hybrid_co2_saving_percent_p10,
            result.hybrid_co2_saving_percent_p50,
        )
        self.assertLessEqual(
            result.hybrid_co2_saving_percent_p50,
            result.hybrid_co2_saving_percent_p90,
        )

    def test_assumption_register_separates_evidence_types(self) -> None:
        register = assumption_register(Scenario())
        types = {row["Type"] for row in register}
        self.assertIn("User input", types)
        self.assertIn("Assumed", types)
        self.assertIn("Calculated", types)

    def test_excel_report_is_created(self) -> None:
        report = create_excel_report(simulate(Scenario()))
        self.assertGreater(len(report), 5_000)
        self.assertEqual(report[:2], b"PK")


if __name__ == "__main__":
    unittest.main()
