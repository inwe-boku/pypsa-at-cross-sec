# SPDX-FileCopyrightText: 2026 Austrian Gas Grid Management AG
#
# SPDX-License-Identifier: MIT
# For license information, see the LICENSE.txt file in the project root.
"""
Cross-Sec extensions of PyPSA-AT.

Orchestrators are re-exported here; ``mods/__init__.py`` stays untouched.
"""

from mods.cross_sec.biomass import scale_biomass_potentials

__all__ = ["scale_biomass_potentials"]
