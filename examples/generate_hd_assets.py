"""Generate high-resolution README and portfolio visuals."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ctv_simulator import Scenario, simulate  # noqa: E402

ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)


def draw_turbine(axis, x: float, y: float, scale: float = 1.0) -> None:
    height = 8.2 * scale
    axis.plot([x, x], [y, y], [0, height], color="#f8fbff", linewidth=3.6, zorder=18)
    for angle in (90, 210, 330):
        radians = np.deg2rad(angle)
        axis.plot(
            [x, x],
            [y, y + 3.4 * scale * np.cos(radians)],
            [height, height + 3.4 * scale * np.sin(radians)],
            color="white",
            linewidth=3.0,
            zorder=19,
        )
    axis.scatter([x], [y], [height], color="#ffb703", s=28, depthshade=False)


def draw_vessel(axis, x: float = 25.0, y: float = 0.0) -> None:
    hull_vertices = np.array(
        [
            [x - 3.0, y - 0.9, 0.35],
            [x + 1.8, y - 0.9, 0.35],
            [x + 3.4, y, 0.55],
            [x + 1.8, y + 0.9, 0.35],
            [x - 3.0, y + 0.9, 0.35],
            [x - 3.0, y - 0.78, 1.55],
            [x + 1.8, y - 0.78, 1.55],
            [x + 3.4, y, 1.75],
            [x + 1.8, y + 0.78, 1.55],
            [x - 3.0, y + 0.78, 1.55],
        ]
    )
    hull_faces = [
        [0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8],
        [4, 0, 5, 9], [5, 6, 7, 8, 9],
    ]
    axis.add_collection3d(
        Poly3DCollection(
            [hull_vertices[face] for face in hull_faces],
            facecolors="#f4a261",
            edgecolors="#7f4f24",
            linewidths=0.7,
            alpha=0.98,
            zorder=20,
        )
    )

    cabin_vertices = np.array(
        [
            [x - 1.6, y - 0.62, 1.55], [x + 1.0, y - 0.62, 1.55],
            [x + 1.0, y + 0.62, 1.55], [x - 1.6, y + 0.62, 1.55],
            [x - 1.45, y - 0.54, 3.15], [x + 0.85, y - 0.54, 3.15],
            [x + 0.85, y + 0.54, 3.15], [x - 1.45, y + 0.54, 3.15],
        ]
    )
    cabin_faces = [
        [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6],
        [3, 0, 4, 7], [4, 5, 6, 7],
    ]
    axis.add_collection3d(
        Poly3DCollection(
            [cabin_vertices[face] for face in cabin_faces],
            facecolors="#eef6f9",
            edgecolors="#47617a",
            linewidths=0.7,
            alpha=0.98,
            zorder=21,
        )
    )

    wake_x = np.linspace(x - 11, x - 3, 60)
    wake_width = np.linspace(2.1, 0.45, 60)
    axis.plot(wake_x, y + wake_width, np.full_like(wake_x, 0.05), color="white", alpha=0.9, linewidth=2.5, zorder=15)
    axis.plot(wake_x, y - wake_width, np.full_like(wake_x, 0.05), color="white", alpha=0.9, linewidth=2.5, zorder=15)


def create_operations_image() -> Path:
    """Create a polished HD isometric operations illustration.

    A hand-built vector-style scene is clearer and more reliable in a README
    than a transparent 3D surface render. The live dashboard contains the
    fully rotatable Plotly 3D version.
    """
    from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

    figure, axis = plt.subplots(figsize=(16, 9), dpi=200)
    figure.subplots_adjust(left=0, right=1, bottom=0, top=1)
    figure.patch.set_facecolor("#06283d")
    axis.set_xlim(0, 1600)
    axis.set_ylim(0, 900)
    axis.axis("off")

    # Sky / sea gradient background.
    gradient = np.linspace(0, 1, 900).reshape(-1, 1)
    axis.imshow(
        gradient,
        extent=[0, 1600, 0, 900],
        origin="lower",
        cmap=LinearSegmentedColormap.from_list(
            "scene", ["#0b6e8c", "#073b5a", "#041c2c"]
        ),
        aspect="auto",
        zorder=0,
    )

    # Perspective sea plane.
    sea = Polygon(
        [(0, 90), (1600, 90), (1600, 430), (0, 330)],
        closed=True,
        facecolor="#0a7ea4",
        edgecolor="none",
        alpha=0.88,
        zorder=1,
    )
    axis.add_patch(sea)
    for offset in range(-500, 1700, 95):
        axis.plot(
            [offset, offset + 420],
            [92, 438],
            color="white",
            alpha=0.10,
            linewidth=1.4,
            zorder=2,
        )
    for y_value in (135, 185, 240, 300, 365, 420):
        axis.plot([0, 1600], [y_value - 28, y_value + 55], color="white", alpha=0.10, linewidth=1.2, zorder=2)

    # Sun glow and clouds.
    axis.add_patch(Circle((1390, 735), 62, facecolor="#ffd166", edgecolor="none", alpha=0.92, zorder=2))
    axis.add_patch(Circle((1390, 735), 105, facecolor="#ffd166", edgecolor="none", alpha=0.16, zorder=1))
    for x_value, y_value, width in [(250, 745, 190), (620, 790, 230), (1040, 745, 180)]:
        axis.add_patch(Ellipse((x_value, y_value), width, 42, facecolor="white", alpha=0.16, edgecolor="none", zorder=2))
        axis.add_patch(Ellipse((x_value + 45, y_value + 18), width * 0.62, 48, facecolor="white", alpha=0.13, edgecolor="none", zorder=2))

    # Port quay, buildings and crane on the left.
    axis.add_patch(Polygon([(0, 300), (300, 345), (355, 285), (0, 225)], closed=True, facecolor="#8d99ae", edgecolor="#dbe4ee", linewidth=1.5, zorder=5))
    for x_value, y_value, width, height, colour in [
        (38, 330, 92, 92, "#dbe4ee"),
        (142, 345, 74, 128, "#b8c7d9"),
        (226, 350, 62, 76, "#eef6f9"),
    ]:
        axis.add_patch(Rectangle((x_value, y_value), width, height, facecolor=colour, edgecolor="#47617a", linewidth=1.2, zorder=6))
        for row in range(3):
            for col in range(3):
                axis.add_patch(Rectangle((x_value + 12 + col * 24, y_value + 14 + row * 25), 13, 14, facecolor="#48cae4", edgecolor="none", alpha=0.85, zorder=7))
    axis.plot([300, 300, 455], [345, 560, 560], color="#ffd166", linewidth=8, solid_capstyle="round", zorder=8)
    axis.plot([455, 455], [560, 455], color="#ffd166", linewidth=4, zorder=8)
    axis.add_patch(Rectangle((425, 420), 62, 36, facecolor="#f4a261", edgecolor="white", linewidth=1.2, zorder=9))

    # Wind turbines.
    def turbine(x_value: float, base_y: float, scale: float = 1.0, alpha: float = 1.0) -> None:
        hub_y = base_y + 245 * scale
        axis.plot([x_value, x_value], [base_y, hub_y], color="white", linewidth=7 * scale, alpha=alpha, solid_capstyle="round", zorder=7)
        axis.add_patch(Ellipse((x_value, base_y), 72 * scale, 17 * scale, facecolor="white", alpha=0.28 * alpha, edgecolor="none", zorder=6))
        for angle in (90, 210, 330):
            radians = np.deg2rad(angle)
            axis.plot(
                [x_value, x_value + 112 * scale * np.cos(radians)],
                [hub_y, hub_y + 112 * scale * np.sin(radians)],
                color="white",
                linewidth=6 * scale,
                alpha=alpha,
                solid_capstyle="round",
                zorder=8,
            )
        axis.add_patch(Circle((x_value, hub_y), 11 * scale, facecolor="#ffb703", edgecolor="white", linewidth=1.5, alpha=alpha, zorder=9))

    turbine(1120, 285, 0.78, 0.82)
    turbine(1260, 255, 0.95, 0.95)
    turbine(1410, 300, 0.82, 0.88)
    turbine(1515, 235, 1.05, 1.0)
    turbine(1185, 405, 0.55, 0.55)
    turbine(1360, 420, 0.62, 0.62)

    # Dashed transit route.
    route_x = np.linspace(330, 1190, 100)
    route_y = 285 + 42 * np.sin((route_x - 330) / 210) - (route_x - 330) * 0.035
    axis.plot(route_x, route_y, color="#ffd166", linewidth=5, linestyle=(0, (8, 7)), zorder=10)

    # Detailed stylised CTV in the centre.
    vessel_x, vessel_y = 735, 255
    # Wake.
    axis.add_patch(Polygon([(vessel_x - 300, vessel_y - 28), (vessel_x - 95, vessel_y + 18), (vessel_x - 95, vessel_y - 42)], closed=True, facecolor="white", alpha=0.34, edgecolor="none", zorder=9))
    for wake_offset in (-24, 8, 34):
        axis.plot([vessel_x - 285, vessel_x - 105], [vessel_y + wake_offset - 18, vessel_y + wake_offset], color="white", alpha=0.72, linewidth=3, zorder=10)
    # Twin hulls and main hull.
    axis.add_patch(Polygon([(vessel_x - 125, vessel_y - 28), (vessel_x + 105, vessel_y - 28), (vessel_x + 175, vessel_y + 28), (vessel_x + 92, vessel_y + 58), (vessel_x - 112, vessel_y + 58)], closed=True, facecolor="#f4a261", edgecolor="#7f4f24", linewidth=2.2, zorder=12))
    axis.add_patch(Polygon([(vessel_x - 112, vessel_y + 58), (vessel_x + 92, vessel_y + 58), (vessel_x + 70, vessel_y + 82), (vessel_x - 88, vessel_y + 82)], closed=True, facecolor="#e76f51", edgecolor="#7f4f24", linewidth=1.6, zorder=13))
    # Cabin / wheelhouse.
    axis.add_patch(Polygon([(vessel_x - 72, vessel_y + 82), (vessel_x + 58, vessel_y + 82), (vessel_x + 42, vessel_y + 158), (vessel_x - 48, vessel_y + 158)], closed=True, facecolor="#eef6f9", edgecolor="#47617a", linewidth=2, zorder=14))
    axis.add_patch(Polygon([(vessel_x - 48, vessel_y + 158), (vessel_x + 42, vessel_y + 158), (vessel_x + 28, vessel_y + 178), (vessel_x - 34, vessel_y + 178)], closed=True, facecolor="#47617a", edgecolor="white", linewidth=1.2, zorder=15))
    for index in range(4):
        axis.add_patch(Rectangle((vessel_x - 52 + index * 27, vessel_y + 118), 19, 25, facecolor="#123c55", edgecolor="#48cae4", linewidth=1.2, zorder=16))
    axis.plot([vessel_x - 5, vessel_x - 5], [vessel_y + 178, vessel_y + 245], color="white", linewidth=4, zorder=15)
    axis.plot([vessel_x - 5, vessel_x + 48], [vessel_y + 232, vessel_y + 218], color="#ffd166", linewidth=4, zorder=15)
    axis.text(vessel_x + 8, vessel_y + 28, "HYBRID CTV", color="#123c55", fontsize=13, weight="bold", ha="center", zorder=17)

    # Labels.
    axis.text(175, 505, "UK SERVICE PORT", color="white", fontsize=17, weight="bold", ha="center", zorder=20)
    axis.text(1345, 650, "OFFSHORE WIND FARM", color="white", fontsize=19, weight="bold", ha="center", zorder=20)
    axis.add_patch(FancyBboxPatch((550, 545), 380, 72, boxstyle="round,pad=12,rounding_size=18", facecolor="#041c2c", edgecolor="#ffd166", linewidth=1.8, alpha=0.88, zorder=20))
    axis.text(740, 590, "25 nm each way · 24 knots", color="#ffd166", fontsize=16, weight="bold", ha="center", zorder=21)
    axis.text(740, 562, "Diesel vs hybrid vs battery-electric", color="white", fontsize=13.5, ha="center", zorder=21)

    # Title block.
    axis.text(55, 848, "Hybrid Crew Transfer Vessel", color="white", fontsize=31, weight="bold", va="center", zorder=25)
    axis.text(55, 798, "Energy & Emissions Simulator", color="#ffd166", fontsize=28, weight="bold", va="center", zorder=25)
    axis.text(57, 750, "UK offshore-wind operations · practical graduate engineering project", color="#bde0fe", fontsize=16.5, va="center", zorder=25)

    output = ASSETS / "hybrid_ctv_3d_operations_hd.png"
    figure.savefig(output, facecolor=figure.get_facecolor())
    plt.close(figure)
    return output


def create_results_image() -> Path:
    result = simulate(Scenario())
    labels = [item.technology for item in result.technologies]
    emissions = [item.co2_kg for item in result.technologies]
    costs = [item.total_cost_gbp for item in result.technologies]
    colours = ["#f4a261", "#2a9d8f", "#48cae4"]

    figure, axes = plt.subplots(1, 2, figsize=(16, 7.2), dpi=200)
    figure.patch.set_facecolor("#06283d")
    for axis in axes:
        axis.set_facecolor("#0a3550")
        axis.tick_params(colors="white", labelsize=12)
        for spine in axis.spines.values():
            spine.set_color("#7fb3c8")
        axis.grid(axis="y", color="white", alpha=0.16)

    bars = axes[0].bar(labels, emissions, color=colours, edgecolor="white", linewidth=1.2)
    axes[0].set_title("CO₂ emissions per round trip", color="white", fontsize=18, weight="bold")
    axes[0].set_ylabel("kg CO₂", color="white", fontsize=13)
    for bar, value in zip(bars, emissions, strict=True):
        axes[0].text(bar.get_x() + bar.get_width() / 2, value + 35, f"{value:,.0f} kg", ha="center", color="white", fontsize=13, weight="bold")
    axes[0].set_ylim(0, max(emissions) * 1.18)

    bars = axes[1].bar(labels, costs, color=colours, edgecolor="white", linewidth=1.2)
    axes[1].set_title("Operating cost per round trip", color="white", fontsize=18, weight="bold")
    axes[1].set_ylabel("£ per trip", color="white", fontsize=13)
    for bar, value in zip(bars, costs, strict=True):
        axes[1].text(bar.get_x() + bar.get_width() / 2, value + 18, f"£{value:,.0f}", ha="center", color="white", fontsize=13, weight="bold")
    axes[1].set_ylim(0, max(costs) * 1.18)

    figure.suptitle(
        "Default UK offshore-wind CTV scenario — 25 nm each way at 24 knots",
        color="white",
        fontsize=22,
        weight="bold",
    )
    figure.tight_layout(rect=[0.02, 0.04, 0.98, 0.9])
    output = ASSETS / "default_scenario_results_hd.png"
    figure.savefig(output, facecolor=figure.get_facecolor(), bbox_inches="tight", pad_inches=0.15)
    plt.close(figure)
    return output


if __name__ == "__main__":
    print(create_operations_image())
    print(create_results_image())
