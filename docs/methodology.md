# Methodology, assumptions and limitations

## Purpose

This model supports early-stage comparison of diesel, hybrid and battery-electric crew transfer vessels. It answers questions such as:

- How much energy does a representative round trip require?
- How do fuel use, emissions and operating cost change by technology?
- How large would the battery need to be?
- Which assumptions most strongly affect the answer?

It is not a substitute for naval-architecture design, machinery selection, safety assessment or classification approval.

## Core equations

Sailing time:

```text
t_sail = 2 × one-way distance / speed
```

Average propulsion power:

```text
P_propulsion = P_reference × operating load factor
               × (speed / reference speed)^3
               × payload factor × sea margin
```

Useful energy demand:

```text
E_useful = P_propulsion × t_sail
           + P_hotel × (t_sail + port/standby time)
```

Diesel volume:

```text
V_diesel = E_useful / (engine efficiency × 9.9 kWh/litre)
```

Electric-drive demand:

```text
E_electric = E_useful / electric-drive efficiency
```

Required battery nameplate capacity:

```text
E_battery = E_battery-supplied / usable depth of discharge
            × (1 + reserve fraction)
```

Simple payback:

```text
Payback = capital-cost premium / annual operating saving
```

If annual operating saving is zero or negative, the model reports that there is no payback on operating savings.

## Default assumptions

| Assumption | Default |
|---|---:|
| One-way distance | 25 nautical miles |
| Service speed | 24 knots |
| Reference speed | 25 knots |
| Reference propulsion power | 1,400 kW |
| Operating load factor | 70% |
| Sea margin | 10% |
| Hotel load | 50 kW |
| Port and standby time | 1 hour |
| Diesel engine efficiency | 38% |
| Hybrid genset efficiency | 42% |
| Electric-drive efficiency | 90% |
| Charging efficiency | 92% |
| Hybrid shore-energy fraction | 25% |
| Usable battery depth of discharge | 80% |
| Battery reserve | 15% |
| Diesel energy content | 9.9 kWh/litre |
| Diesel emissions factor | 2.68 kg CO₂/litre |
| Grid emissions factor | 0.207 kg CO₂/kWh |
| Annual round trips | 250 |

Prices, maintenance allowances and capital premiums are scenario inputs, not forecasts. Users should replace them with vessel- and contract-specific values.

## Interpretation

The model intentionally exposes trade-offs:

- A technology can reduce emissions while increasing capital cost.
- A battery-electric vessel can have lower operating emissions but be impractical for a long route because of battery capacity, weight, charging time or reserve requirements.
- Reducing speed can save substantial energy, but may reduce the number of transfers possible in a weather window.
- Hybrid performance depends heavily on how much energy can genuinely be charged from shore between trips.

## Validation strategy

A production version should be calibrated using:

1. Vessel noon reports and fuel-flow meter data
2. GPS/AIS speed and route records
3. Engine load and generator output logs
4. Weather and sea-state observations
5. Shore-meter electricity consumption
6. Maintenance and downtime records

Model error should then be reported by route and operating condition, rather than as a single headline percentage.

## Interview talking points

- Why a cubic speed–power relationship was used, and where it breaks down
- Why hotel load and standby time were included
- Why battery capacity includes depth of discharge and reserve
- Why simple payback is useful for screening but insufficient for investment approval
- Which real vessel data would most improve confidence in the model


## Professional lifecycle extension

### Weather and current

Significant wave height and headwind increase propulsion power through transparent
screening factors normalised to Hs = 1.0 m and 8 m/s wind. Current changes speed
over ground separately on outbound and inbound legs. These factors should be
replaced with vessel-specific added-resistance data for design work.

### Financial appraisal

Lifecycle analysis includes CAPEX premium, escalating diesel, electricity,
maintenance and carbon costs, battery replacement, residual value and discounting.
Outputs include NPV versus diesel, ROI, IRR and discounted payback. A negative NPV
is reported honestly where operating savings do not recover the capital premium.

### Battery degradation

Battery state of health declines annually at the selected degradation rate.
Replacement is triggered when state of health falls below the end-of-life threshold.
Replacement cost and manufacturing emissions are included in lifecycle results.

### Lifecycle emissions

Lifecycle CO₂ includes well-to-wake diesel uplift, grid lifecycle emissions,
conversion embodied carbon, battery manufacturing and replacement battery sets.

### Uncertainty and evidence quality

Monte Carlo analysis varies speed, machinery loading, sea margin, wave height,
energy prices and conversion efficiencies. The assumptions register labels each
parameter as a user input, assumed value, standard factor, financial assumption or
calculated output. No representative assumption should be presented as measured
vessel performance.
