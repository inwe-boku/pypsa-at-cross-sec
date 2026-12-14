# SPDX-FileCopyrightText: 2026 Austrian Gas Grid Management AG
#
# SPDX-License-Identifier: MIT
# For license information, see the LICENSE.txt file in the project root.
"""Unit tests for evals/cross_sec/biomass_sensitivity/biomass_sensitivity_helpers.py."""

import pandas as pd
import pytest

from evals.cross_sec.biomass_sensitivity.biomass_sensitivity_helpers import (
    add_sectors,
    discover_campaigns,
    parse_solve_status,
    write_cache,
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


def test_discover_campaigns_without_results(tmp_path):
    assert discover_campaigns(tmp_path) == []
    assert discover_campaigns(tmp_path / "missing") == []


def test_add_sectors_labels_sector_use_only():
    frame = pd.DataFrame(
        {
            "metric": ["sector_use", "sector_use", "carrier_supply"],
            "carrier": ["boiler", "new carrier", "boiler"],
        }
    )

    sectors = add_sectors(frame, {"boiler": "Heat"})["sector"]

    assert sectors[:2].tolist() == ["Heat", "(unmapped)"]
    assert pd.isna(sectors[2])


class TestWriteCache:
    """Cache entries are complete or absent, never partial."""

    def test_replaces_the_entry_and_leaves_no_temporary_files(self, tmp_path):
        path = tmp_path / ".cache" / "BIO_100_2030.parquet"
        write_cache(pd.DataFrame({"value": [1.0]}), path)
        write_cache(pd.DataFrame({"value": [2.0]}), path)

        assert pd.read_parquet(path)["value"].tolist() == [2.0]
        assert list(path.parent.iterdir()) == [path]

    def test_interrupted_write_keeps_the_old_entry(self, tmp_path, monkeypatch):
        path = tmp_path / "BIO_100_2030.parquet"
        write_cache(pd.DataFrame({"value": [1.0]}), path)

        def interrupt(self, target):
            target.write_bytes(b"partial")
            raise KeyboardInterrupt

        monkeypatch.setattr(pd.DataFrame, "to_parquet", interrupt)
        with pytest.raises(KeyboardInterrupt):
            write_cache(pd.DataFrame({"value": [2.0]}), path)

        assert pd.read_parquet(path)["value"].tolist() == [1.0]
        assert list(tmp_path.iterdir()) == [path]
