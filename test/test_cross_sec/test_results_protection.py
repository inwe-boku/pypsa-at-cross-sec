# SPDX-FileCopyrightText: 2026 Austrian Gas Grid Management AG
#
# SPDX-License-Identifier: MIT
# For license information, see the LICENSE.txt file in the project root.
"""
Results are curated manually: no cleanup command may delete ``results/``.

The commands are ``pixi run reset`` and the Snakemake rules ``purge`` and ``clean``.
"""

import re
import shlex
import subprocess
from pathlib import Path

import pytest
import tomllib

REPO_ROOT = next(p for p in Path(__file__).parents if (p / "pixi.toml").exists())


def test_reset_keeps_results(tmp_path):
    """Run the reset script on dummy folders."""
    folders = ["logs", "resources", "benchmarks", "results", ".snakemake"]
    for folder in folders:
        (tmp_path / folder / "run").mkdir(parents=True)
        (tmp_path / folder / "run" / "file").touch()
    task = tomllib.loads((REPO_ROOT / "pixi.toml").read_text())["tasks"]["reset"]

    subprocess.run(shlex.split(task), cwd=tmp_path, input="y\n", text=True, check=True)

    kept = [f for f in folders if (tmp_path / f / "run" / "file").exists()]
    assert kept == ["results"]


@pytest.mark.parametrize("rule", ["purge", "clean"])
def test_snakemake_cleanup_rules_keep_results(rule):
    """A rule must not exist, stop with an error first, or not touch results."""
    snakefile = (REPO_ROOT / "Snakefile").read_text()
    match = re.search(rf"^rule {rule}:\n((?:[ \t]+.*\n|\n)*)", snakefile, re.MULTILINE)
    if match is None:
        pytest.skip(f"rule {rule} does not exist")
    code = re.sub(r"#.*", "", match[1])
    before_error = code.split("raise Exception(")[0] if rule == "purge" else code
    assert not re.search(r"rmtree\(.*results|\"results/?\"", before_error)
    assert "rmtree" not in before_error or rule == "clean"
