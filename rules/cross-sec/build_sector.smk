# SPDX-FileCopyrightText: 2026 Austrian Gas Grid Management AG
#
# SPDX-License-Identifier: MIT
# For license information, see the LICENSE.txt file in the project root.
"""
Cross-Sec sector build rules.
"""


# build_biomass_potentials: redirect the regional potentials to a "_raw" file so
# scale_biomass_potentials can apply the configured biomass availability factors.
# The potentials CSV is the single source of truth for biomass availability, so
# scaling it here keeps the generator p_nom/e_sum_min/e_sum_max consistent.
use rule build_biomass_potentials as build_biomass_potentials_cross_sec with:
    output:
        **{
            **rules.build_biomass_potentials.output,
            "biomass_potentials": resources("biomass_potentials_{horizon}_raw.csv"),
        },


ruleorder: build_biomass_potentials_cross_sec > build_biomass_potentials  # Cross-Sec wins for the raw potentials


rule scale_biomass_potentials:
    input:
        biomass_potentials_raw=resources("biomass_potentials_{horizon}_raw.csv"),
    output:
        biomass_potentials=resources("biomass_potentials_{horizon}.csv"),
    log:
        logs("scale_biomass_potentials_{horizon}.log"),
    benchmark:
        benchmarks("scale_biomass_potentials_{horizon}")
    threads: 1
    resources:
        mem_mb=1000,
    params:
        biomass_potential_scaling=config_provider(
            "mods", "cross_sec", "biomass_potential_scaling"
        ),
    message:
        "Scaling biomass potentials for {wildcards.horizon} planning horizon"
    script:
        scripts("cross-sec/scale_biomass_potentials.py")


ruleorder: scale_biomass_potentials > build_biomass_potentials  # Cross-Sec wins for the final .csv
