import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ctv_simulator import Scenario, sensitivity, simulate  # noqa: E402


class SimulatorTests(unittest.TestCase):
    def test_default_scenario_produces_three_technologies(self) -> None:
        result = simulate(Scenario())
        self.assertEqual(
            [item.technology for item in result.technologies],
            ["Diesel", "Hybrid", "Battery-electric"],
        )
        self.assertGreater(result.useful_energy_kwh, 0)

    def test_hybrid_uses_less_diesel_than_conventional(self) -> None:
        result = simulate(Scenario())
        self.assertLess(
            result.by_name("Hybrid").diesel_litres,
            result.by_name("Diesel").diesel_litres,
        )

    def test_battery_electric_uses_no_diesel(self) -> None:
        result = simulate(Scenario())
        self.assertEqual(result.by_name("Battery-electric").diesel_litres, 0)

    def test_higher_speed_increases_energy_demand(self) -> None:
        slow, fast = sensitivity(Scenario(), "speed_knots", [18.0, 26.0])
        self.assertGreater(fast.useful_energy_kwh, slow.useful_energy_kwh)

    def test_longer_route_requires_larger_electric_battery(self) -> None:
        short, long = sensitivity(Scenario(), "one_way_distance_nm", [10.0, 40.0])
        self.assertGreater(
            long.by_name("Battery-electric").required_battery_kwh,
            short.by_name("Battery-electric").required_battery_kwh,
        )

    def test_invalid_efficiency_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            simulate(Scenario(diesel_engine_efficiency=1.2))

    def test_payback_is_none_when_there_is_no_saving(self) -> None:
        result = simulate(
            Scenario(
                diesel_price_gbp_per_litre=0.01,
                electricity_price_gbp_per_kwh=2.0,
                hybrid_maintenance_gbp_per_trip=10_000,
            )
        )
        self.assertIsNone(result.by_name("Hybrid").simple_payback_years)


if __name__ == "__main__":
    unittest.main()
