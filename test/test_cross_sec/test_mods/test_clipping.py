# SPDX-FileCopyrightText: 2026 Austrian Gas Grid Management AG
#
# SPDX-License-Identifier: MIT
# For license information, see the LICENSE.txt file in the project root.
"""Unit tests for the Cross-Sec hook in mods/network/common.py."""

from mods.network.common import clip_negative_loads_for_edge_cases
from test.test_mods.network.test_common import (
    _clipping_snakemake,
    _network_with_negative_loads,
)


def test_clipping_uncalibrated_averaging_clips_all_negative_loads():
    n = _network_with_negative_loads()
    clip_negative_loads_for_edge_cases(
        n, _clipping_snakemake(base_load_enabled=False, averaging="6h")
    )
    assert (n.loads_t.p_set >= 0).all().all()
