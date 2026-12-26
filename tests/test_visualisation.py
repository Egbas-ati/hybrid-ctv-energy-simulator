import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ctv_simulator.visualisation import create_3d_operations_scene  # noqa: E402


class VisualisationTests(unittest.TestCase):
    def test_3d_scene_contains_port_route_vessel_and_turbines(self) -> None:
        figure = create_3d_operations_scene(25, 24)
        names = [trace.name for trace in figure.data if trace.name]
        self.assertIn("UK service port", names)
        self.assertIn("Crew transfer vessel", names)
        self.assertTrue(any("Transit route" in name for name in names))
        self.assertGreater(len(figure.data), 20)


if __name__ == "__main__":
    unittest.main()
