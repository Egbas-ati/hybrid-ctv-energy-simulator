"""Interactive 3D operations scene for the CTV simulator.

The scene is an engineering communication visual, not a navigational chart or
a scale CAD model. It shows the operating concept: port, transit route, crew
transfer vessel and offshore wind turbines.
"""

from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go


def _turbine_traces(x: float, y: float, scale: float = 1.0) -> list[go.BaseTraceType]:
    tower_height = 4.6 * scale
    hub_z = tower_height
    blade_length = 2.1 * scale
    traces: list[go.BaseTraceType] = [
        go.Scatter3d(
            x=[x, x],
            y=[y, y],
            z=[0, tower_height],
            mode="lines",
            line={"color": "#e8f1f5", "width": 7},
            hoverinfo="skip",
            showlegend=False,
        )
    ]
    # Three rotor blades in the y-z plane, facing the approaching vessel.
    for angle_degrees in (90, 210, 330):
        angle = math.radians(angle_degrees)
        traces.append(
            go.Scatter3d(
                x=[x, x],
                y=[y, y + blade_length * math.cos(angle)],
                z=[hub_z, hub_z + blade_length * math.sin(angle)],
                mode="lines",
                line={"color": "#ffffff", "width": 5},
                hoverinfo="skip",
                showlegend=False,
            )
        )
    traces.append(
        go.Scatter3d(
            x=[x],
            y=[y],
            z=[hub_z],
            mode="markers",
            marker={"size": 5, "color": "#ffb703"},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    return traces


def _vessel_traces(x: float, y: float) -> list[go.BaseTraceType]:
    """A stylised twin-hull CTV built from Plotly meshes and lines."""

    # Main hull/deck as a tapered prism.
    hull_x = [x - 2.2, x + 1.4, x + 2.5, x + 1.4, x - 2.2, x - 2.2, x + 1.4, x + 2.5, x + 1.4, x - 2.2]
    hull_y = [y - 0.75, y - 0.75, y, y + 0.75, y + 0.75, y - 0.65, y - 0.65, y, y + 0.65, y + 0.65]
    hull_z = [0.12, 0.12, 0.18, 0.12, 0.12, 0.62, 0.62, 0.68, 0.62, 0.62]
    hull_i = [0, 0, 1, 2, 3, 4, 5, 5, 6, 7, 8, 9, 0, 1, 2, 3, 4]
    hull_j = [1, 4, 2, 3, 4, 0, 6, 9, 7, 8, 9, 5, 5, 6, 7, 8, 9]
    hull_k = [4, 3, 3, 4, 0, 1, 9, 8, 8, 9, 5, 6, 1, 2, 3, 4, 0]

    # Wheelhouse / passenger cabin.
    cabin_x = [x - 1.15, x + 0.75, x + 0.75, x - 1.15, x - 1.15, x + 0.75, x + 0.75, x - 1.15]
    cabin_y = [y - 0.52, y - 0.52, y + 0.52, y + 0.52, y - 0.45, y - 0.45, y + 0.45, y + 0.45]
    cabin_z = [0.62, 0.62, 0.62, 0.62, 1.28, 1.28, 1.28, 1.28]
    cabin_i = [0, 0, 1, 2, 3, 4, 4, 5, 6, 7, 0, 1, 2, 3]
    cabin_j = [1, 3, 2, 3, 0, 5, 7, 6, 7, 4, 4, 5, 6, 7]
    cabin_k = [3, 2, 5, 6, 7, 7, 6, 1, 2, 3, 1, 2, 3, 0]

    wake_x = np.linspace(x - 7.5, x - 2.1, 40)
    wake_width = np.linspace(1.5, 0.35, 40)
    traces: list[go.BaseTraceType] = [
        go.Mesh3d(
            x=hull_x,
            y=hull_y,
            z=hull_z,
            i=hull_i,
            j=hull_j,
            k=hull_k,
            color="#f4a261",
            opacity=0.98,
            flatshading=True,
            name="Crew transfer vessel",
            hovertemplate="Hybrid CTV<extra></extra>",
        ),
        go.Mesh3d(
            x=cabin_x,
            y=cabin_y,
            z=cabin_z,
            i=cabin_i,
            j=cabin_j,
            k=cabin_k,
            color="#eef6f9",
            opacity=0.98,
            flatshading=True,
            hoverinfo="skip",
            showlegend=False,
        ),
        go.Scatter3d(
            x=wake_x,
            y=y + wake_width,
            z=np.full_like(wake_x, 0.035),
            mode="lines",
            line={"color": "rgba(255,255,255,0.75)", "width": 3},
            hoverinfo="skip",
            showlegend=False,
        ),
        go.Scatter3d(
            x=wake_x,
            y=y - wake_width,
            z=np.full_like(wake_x, 0.035),
            mode="lines",
            line={"color": "rgba(255,255,255,0.75)", "width": 3},
            hoverinfo="skip",
            showlegend=False,
        ),
    ]
    return traces


def create_3d_operations_scene(
    one_way_distance_nm: float = 25.0,
    speed_knots: float = 24.0,
) -> go.Figure:
    """Create a polished, rotatable 3D port-to-wind-farm scene."""

    # Stylised sea surface with gentle waves.
    grid_x = np.linspace(-8, 58, 90)
    grid_y = np.linspace(-22, 22, 60)
    xx, yy = np.meshgrid(grid_x, grid_y)
    zz = 0.10 * np.sin(xx / 4.5) * np.cos(yy / 5.5)

    figure = go.Figure(
        data=[
            go.Surface(
                x=xx,
                y=yy,
                z=zz,
                colorscale=[
                    [0.0, "#073b5a"],
                    [0.45, "#0b6e8c"],
                    [0.75, "#1199b5"],
                    [1.0, "#7fd1d9"],
                ],
                opacity=0.96,
                showscale=False,
                hoverinfo="skip",
                name="Sea",
            )
        ]
    )

    # Port/quay on the left.
    figure.add_trace(
        go.Mesh3d(
            x=[-8, -1, -1, -8, -8, -1, -1, -8],
            y=[-13, -13, 13, 13, -13, -13, 13, 13],
            z=[0, 0, 0, 0, 0.55, 0.55, 0.55, 0.55],
            i=[0, 0, 1, 2, 4, 4, 5, 6, 0, 1, 2, 3],
            j=[1, 3, 2, 3, 5, 7, 6, 7, 4, 5, 6, 7],
            k=[3, 2, 5, 6, 7, 6, 1, 2, 1, 2, 3, 0],
            color="#8d99ae",
            opacity=1,
            flatshading=True,
            name="UK service port",
            hovertemplate="UK service port<extra></extra>",
        )
    )

    # Transit route. Scene units are illustrative; labels carry the real inputs.
    route_x = np.linspace(0, 43, 100)
    route_y = 2.2 * np.sin(route_x / 11)
    figure.add_trace(
        go.Scatter3d(
            x=route_x,
            y=route_y,
            z=np.full_like(route_x, 0.18),
            mode="lines",
            line={"color": "#ffd166", "width": 7, "dash": "dash"},
            name=f"Transit route · {one_way_distance_nm:.0f} nm each way",
            hovertemplate=(
                f"{one_way_distance_nm:.0f} nautical miles each way<br>"
                f"Service speed: {speed_knots:.1f} knots<extra></extra>"
            ),
        )
    )

    vessel_x = 24.0
    vessel_y = float(2.2 * math.sin(vessel_x / 11))
    for trace in _vessel_traces(vessel_x, vessel_y):
        figure.add_trace(trace)

    turbine_positions = [
        (46, -13), (46, -4), (46, 5), (46, 14),
        (52, -17), (52, -8), (52, 1), (52, 10), (52, 18),
    ]
    for index, (x, y) in enumerate(turbine_positions):
        for trace in _turbine_traces(float(x), float(y), 1.0 if index % 2 else 0.92):
            figure.add_trace(trace)

    figure.add_trace(
        go.Scatter3d(
            x=[-4.5, 49],
            y=[0, 0],
            z=[2.2, 8.2],
            mode="text",
            text=["UK SERVICE PORT", "OFFSHORE WIND FARM"],
            textfont={"color": "#ffffff", "size": 13},
            hoverinfo="skip",
            showlegend=False,
        )
    )

    figure.update_layout(
        title={
            "text": "3D Operations View — Port to Offshore Wind Farm",
            "x": 0.02,
            "font": {"size": 21, "color": "#ffffff"},
        },
        paper_bgcolor="#06283d",
        plot_bgcolor="#06283d",
        font={"color": "#ffffff", "family": "Arial, sans-serif"},
        margin={"l": 0, "r": 0, "t": 55, "b": 0},
        height=680,
        legend={
            "x": 0.02,
            "y": 0.98,
            "bgcolor": "rgba(3,32,51,0.72)",
            "bordercolor": "rgba(255,255,255,0.25)",
            "borderwidth": 1,
        },
        scene={
            "xaxis": {"visible": False, "range": [-9, 58]},
            "yaxis": {"visible": False, "range": [-23, 23]},
            "zaxis": {"visible": False, "range": [0, 9]},
            "aspectmode": "manual",
            "aspectratio": {"x": 2.2, "y": 1.25, "z": 0.42},
            "camera": {"eye": {"x": 1.15, "y": -1.55, "z": 0.78}},
            "bgcolor": "#06283d",
        },
    )
    return figure
