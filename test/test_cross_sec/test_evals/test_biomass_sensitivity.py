# SPDX-FileCopyrightText: 2026 Austrian Gas Grid Management AG
#
# SPDX-License-Identifier: MIT
# For license information, see the LICENSE.txt file in the project root.
"""Unit tests for evals/cross_sec/biomass_sensitivity/biomass_sensitivity_helpers.py."""

import pytest

from evals.cross_sec.biomass_sensitivity.biomass_sensitivity_helpers import (
    parse_solve_status,
)


@pytest.mark.parametrize(
    "log, has_network, expected",
    [
        ("Termination condition: optimal", True, "optimal"),
        ("Termination condition: optimal", False, "incomplete"),
        ("Termination condition: infeasible", False, "infeasible"),
        ("Termination condition: infeasible_or_unbounded", False, "infeasible"),
        ("Termination condition: time_limit", False, "failed"),
        ("Set parameter Threads", False, "incomplete"),
        (None, False, "not run"),
    ],
)
def test_parse_solve_status(tmp_path, log, has_network, expected):
    if log is not None:
        path = tmp_path / "logs" / "solve_network" / "python_2030.log"
        path.parent.mkdir(parents=True)
        path.write_text(log)
    if has_network:
        (tmp_path / "networks").mkdir()
        (tmp_path / "networks" / "solved_2030.nc").touch()

    status = parse_solve_status(tmp_path).set_index("year")["status"]

    assert status["2030"] == expected
    assert status["2050"] == "not run"
