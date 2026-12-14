# Biomass Potentials and Availability Scaling

PyPSA-AT derives its biomass supply from the JRC ENSPRESO dataset and Eurostat energy
balances, exactly as PyPSA-Eur does. On top of that, this fork can scale the resulting
regional potentials by a configurable factor, so that sensitivity campaigns can probe how
the system reacts when more or less biomass is available.

## Where the potentials come from

`rule build_biomass_potentials` reads ENSPRESO, groups its commodities into the classes
defined under `biomass.classes`, adds the unsustainable potentials derived from Eurostat,
and maps everything onto the model regions. It writes

```
resources/{prefix}/{scenario}/biomass_potentials_{horizon}.csv
```

with one row per model region (`AT111`, `DE1`, `AL`, ...) and one column per carrier, in
MWh/a. This single file is the source of truth for biomass availability: `add_biomass()`
in `prepare_sector_network.py` turns it into non-extendable biomass generators, one per
region and carrier.

## Sustainable and unsustainable potentials

ENSPRESO potentials are phased in over time while today's unsustainable use is phased
out. Both shares live in `config/config.default.yaml`:

- `biomass.share_sustainable_potential_available` — 0 in 2025, 1 from 2040 on
- `biomass.share_unsustainable_use_retained` — 1 in 2025, 0 from 2040 on

The two groups behave very differently in the optimisation:

| Carrier | `e_sum_min` | `e_sum_max` | Character |
|---|---|---|---|
| `solid biomass` | 0 | potential | upper bound |
| `biogas` | 0 | potential | upper bound |
| `municipal solid waste` | potential | potential | **must-run** |
| `unsustainable solid biomass` | potential | potential | **must-run** |
| `unsustainable biogas` | potential | potential | **must-run** |
| `unsustainable bioliquids` | potential | potential | **must-run** |

For the upper-bound carriers the potential is an offer the optimiser may decline. For the
must-run carriers `e_sum_min == e_sum_max`, so the potential is consumed in full.

This matters because the split shifts strongly over the planning horizons. Austrian
totals in TWh/a at `AT35DE5` clustering:

| Horizon | solid biomass | biogas | unsust. solid | unsust. biogas | unsust. bioliquids |
|---|---|---|---|---|---|
| 2025 | 0.00 | 0.00 | 54.28 | 2.50 | 4.62 |
| 2030 | 11.83 | 0.45 | 35.82 | 1.65 | 3.05 |
| 2040 | 34.32 | 1.37 | 0.00 | 0.00 | 0.00 |
| 2050 | 35.38 | 1.37 | 0.00 | 0.00 | 0.00 |

Austrian municipal solid waste is zero in every horizon.

## Scaling the potentials

The rule `scale_biomass_potentials` sits between `build_biomass_potentials` and
`compose_network`:

```
build_biomass_potentials_cross_sec  →  biomass_potentials_{horizon}_raw.csv
scale_biomass_potentials  →  biomass_potentials_{horizon}.csv
```

Scaling the table rather than the network keeps generator `p_nom`, `e_sum_min` and
`e_sum_max` consistent across every planning horizon of the myopic loop without touching
PyPSA component internals. The business logic lives in `mods/cross_sec/biomass.py`.

Defaults, under `mods.cross_sec` in `config/config.cross-sec.yaml`. The `Snakefile` loads
this file on every run; scaling is off there, and the campaign configs switch it on:

```yaml
  biomass_potential_scaling:
    enable: false
    carriers:
    - solid biomass
    - biogas
    - unsustainable solid biomass
    - unsustainable biogas
    - unsustainable bioliquids
    factors:
      default: 1.0
```

- `factors` maps a two-letter country code to a multiplier. A region belongs to the
  country given by the first two characters of its name, so the same factors work in
  every clustering mode.
- `factors.default` applies to every country without its own entry. To scale Austria
  alone, keep `default: 1.0` and add `AT: 0.5`.
- `carriers` selects which columns are scaled. `municipal solid waste` is deliberately
  excluded from the default list: it is mixed waste with a non-biogenic fraction,
  incinerated as waste-to-energy rather than sourced as a biomass feedstock, so it is a
  weak fit for a *biomass availability* sensitivity even though it shares this file and
  is added the same way in `add_biomass`. `not included` is never read by `add_biomass`
  and is never scaled either way.
- A factor of `1.0` everywhere, or `enable: false`, passes the table through unchanged.
- `unsustainable bioliquids` cannot be scaled together with
  `sector.unsustainable_biomass_upstream_emissions: true`: the emissions per MWh would be
  wrong, so the rule stops with an error.

> [!WARNING]
> **Scaling up must-run carriers**
>
> Raising the factor above 1.0 while the must-run carriers are in the `carriers` list
> increases *forced* biomass combustion in 2025 and 2030, not just availability. At
> factor 4.0 the 2025 Austrian potential of 61 TWh/a becomes 245 TWh/a that the model
> has to burn. The mod logs a warning whenever this combination is active. Restricting
> `carriers` to `solid biomass` and `biogas` gives clean upper-bound semantics, at the
> price of a weak signal in 2030 and none at all in 2025.

## Running a sensitivity campaign

`config/config.biomass-sensitivities.yaml` together with
`config/scenarios.biomass-sensitivities.yaml` defines 13 runs
from factor 0.6 to 3.0, with `BIO_100` as the unscaled reference.
`config/config.biomass-at-sensitivities.yaml` does the same for Austria only. Both overlay
the [minimal model for sensitivities](../../docs-sensitivities/how-to-guides/sensitivity-model.md), so pass
both files:

```bash
pixi run snakemake all_at -call --configfile config/config.sensitivities.yaml config/config.biomass-sensitivities.yaml
pixi run evals "results/biomass-sensitivities/BIO_100"
```

The campaigns run at AT10 clustering (from the minimal model) and `6h` temporal
resolution. They switch off the must-run unsustainable biomass and the Austrian EAG
targets, so the factor scales a pure availability ceiling in every horizon.

Compare the solved runs with the marimo notebook:

```bash
pixi run marimo edit evals/cross_sec/biomass_sensitivity/biomass_sensitivity_analysis.py
```

Two interactions to keep in mind when interpreting the results:

- **Biomass crosses borders.** `sector.biomass_transport: true` adds
  `solid biomass transport` links between regions, so an Austria-only reduction is partly
  offset by imports from neighbouring countries. Report Austrian biomass imports next to
  the results, or scale all modelled countries via `factors.default`.
- **Minimum production targets can bind.** `solving.constraints.limits_volume_min.biomass`
  sets a floor of 5.6 TWh of Austrian biomass-to-electricity in 2030, counted over the
  carriers `solid biomass`, `biogas` and `renewable gas` only. Strong downscaling can make
  that floor infeasible, so the campaigns set it to 0.
