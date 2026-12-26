# Hybrid Crew Transfer Vessel Energy & Emissions Simulator

An interactive engineering screening tool comparing **diesel**, **hybrid**, and **battery-electric** propulsion for a crew transfer vessel (CTV) travelling between a UK port and an offshore wind farm.

The project combines marine engineering, renewable-energy systems, energy modelling, and Python development. It is designed to make the assumptions visible rather than hide them behind a dashboard.

![Hybrid CTV realistic operations hero](assets/hybrid_ctv_realistic_hero.svg)

*Illustrative photorealistic render of an unbranded hybrid CTV operating in a UK offshore wind farm. The live dashboard also includes a rotatable 3D operations model.*




**▶ Watch the narrated HD project presentation — professional audio explains the engineering work, methods and headline results.**

https://github.com/user-attachments/assets/bfdf7143-5355-485e-a4d8-ffd28ccfa083


## Skills demonstrated

- Marine and offshore-wind operations knowledge
- Renewable-energy and battery-system modelling
- Python software development with a tested calculation engine
- Interactive data visualisation with Streamlit and Plotly, including a photorealistic HD hero visual and rotatable 3D operations view
- UK-focused scenario analysis using nautical miles, knots, pounds sterling and grid-carbon assumptions
- Engineering judgement: emissions, cost, battery feasibility, reserve margins and limitations are assessed together

## Professional engineering version

This version follows a credibility-first approach: measured data, user inputs,
assumed parameters, standard factors and calculated outputs are explicitly
separated in an assumptions register. It adds lifecycle finance, battery
degradation and replacement, well-to-wake and embodied emissions, weather and
current effects, Monte Carlo uncertainty, scenario comparison, and downloadable
PDF and Excel engineering reports.

## What it calculates

For a representative round trip, the simulator estimates:

- Sailing time and average propulsion power
- Useful propulsion and hotel-load energy demand
- Diesel consumption
- Shore-electricity consumption
- CO₂ emissions per trip and per year
- Energy, maintenance, carbon, and total operating cost
- Required battery nameplate capacity, including reserve
- Whether the installed battery is large enough
- Annual operating saving versus diesel
- Simple payback on an assumed capital-cost premium
- Sensitivity to vessel speed and other inputs
- CAPEX/OPEX lifecycle analysis with NPV, ROI, IRR and discounted payback
- Battery degradation, replacement timing and replacement cost
- Operational, well-to-wake, embodied and lifecycle CO₂ emissions
- Significant wave height, wind and current effects
- Monte Carlo P10/P50/P90 uncertainty ranges
- Saved scenario comparison and CSV export
- Professional PDF and Excel report downloads

## Default scenario

The default case represents a 25-nautical-mile trip each way at 24 knots, using a vessel with 1,400 kW reference propulsion power, a 70% operating load factor, a 10% sea margin, and a 50 kW hotel load.

| Technology | Diesel (L/trip) | Shore electricity (kWh/trip) | CO₂ (kg/trip) | Operating cost (£/trip) | Required battery |
|---|---:|---:|---:|---:|---:|
| Diesel | 569 | 0 | 1,525 | £806 | — |
| Hybrid | 429 | 647 | 1,284 | £799 | 855 kWh |
| Battery-electric | 0 | 2,586 | 535 | £756 | 3,420 kWh |

### Key findings from the default case

1. **Hybridisation cuts diesel use by about 25%** and trip CO₂ emissions by about 16%, because part of the electrical demand is supplied from shore and the gensets operate more efficiently.
2. **Battery-electric operation gives the largest emissions reduction**, about 65% versus diesel under the default grid-carbon assumption.
3. **Battery size is the main constraint.** Full electric operation needs roughly 3.4 MWh of nameplate capacity for this route once usable depth of discharge and reserve are included.
4. **Operating-cost savings alone do not justify the assumed capital premiums** in the default case. The result is sensitive to diesel price, electricity price, carbon price, utilisation, and battery cost.
5. **Speed matters disproportionately.** Propulsion power is modelled using a cubic speed–power relationship, so modest speed reductions can produce large energy savings, at the cost of longer transit times.

These are screening results, not design guarantees.

![Default scenario results](assets/default_scenario_results.svg)

## Run the dashboard

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run the example without the dashboard

```bash
python examples/run_example.py
```

This prints the default comparison and writes `examples/default_scenario_results.csv`.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## Model approach

Average propulsion power is estimated from a reference vessel condition:

```text
P = P_reference × load factor × (speed / reference speed)³
    × payload factor × sea margin
```

Useful energy demand combines propulsion energy with hotel load during sailing, port, and standby time. Technology-specific conversion efficiencies are then applied:

- Diesel: useful energy divided by engine efficiency
- Hybrid: electric-drive demand split between shore-charged battery energy and onboard gensets
- Battery-electric: all electric-drive demand supplied through shore charging

Battery nameplate capacity includes usable depth of discharge and an operating reserve.

See [`docs/methodology.md`](docs/methodology.md) for equations, assumptions, limitations, and validation ideas.

## Project structure

```text
.
├── app.py                         # Streamlit dashboard
├── src/ctv_simulator/model.py     # Auditable vessel energy calculation engine
├── src/ctv_simulator/analysis.py  # Finance, battery, lifecycle and uncertainty
├── src/ctv_simulator/reporting.py # PDF and Excel engineering reports
├── src/ctv_simulator/visualisation.py # Interactive 3D operations scene
├── tests/test_model.py            # Unit tests
├── examples/run_example.py        # Command-line example
├── examples/default_scenario_results.csv
├── assets/                        # HD portfolio and README visuals
└── docs/methodology.md            # Assumptions and limitations
```

## Limitations and next steps

This is a first-pass screening model. It does not yet include:

- Hull resistance curves or computational fluid dynamics
- Detailed engine and genset fuel-consumption maps
- Weather routing, tides, currents, or dynamic positioning loads
- Detailed battery thermal limits, weight distribution, or volume constraints
- Charging availability and turnaround-time constraints
- Classification-society, safety, and redundancy requirements
- Full tax, financing-structure and residual-value appraisal

Next-stage improvements include vessel-specific calibration against fuel logs, charging-window optimisation, operational optimisation, and comparison with alternative fuels such as HVO and methanol.

## Author

Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer

## Licence

MIT
