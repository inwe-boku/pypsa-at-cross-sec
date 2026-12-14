# CLAUDE.cross-sec.md — Cross-Sec Fork

This repository is a **soft fork of PyPSA-AT** (`upstream` = `AGGM-AG/pypsa-at`). It adds
the biomass sensitivities of the Cross-Sec project.
Everything in `CLAUDE.md` applies, except where this file says otherwise. This file wins.
The structure is the same in all soft forks and comes from `pypsa-at-carbon-accounting`.

## Path ownership

Every path is either **fork-owned** (edit freely; PyPSA-AT never touches it) or
**AT-owned** (identical to `upstream/main`, apart from fenced hook blocks).

| Fork-owned path | Content |
|---|---|
| `mods/cross_sec/` | business logic; orchestrators re-exported from its `__init__.py` |
| `scripts/cross-sec/`, `rules/cross-sec/` | scripts and Snakemake rules, 1:1, one rule file per phase like `rules/pypsa-at/` |
| `evals/cross_sec/` | evaluation helpers and notebooks |
| `config/config.cross-sec.yaml` | defaults of the fork, loaded after the PyPSA-AT config |
| `evals/sensitivities/` | solving times of finished runs (`solve_benchmarks.py`) |
| `config/config.biomass-sensitivities.yaml`, `config/config.biomass-at-sensitivities.yaml` and their `scenarios.*` files | biomass availability campaigns (`--configfile` overlay on `config/config.sensitivities.yaml`) |
| `config/config.sensitivities.yaml` | minimal model for sensitivity runs (`--configfile` overlay) |
| `test/test_sensitivities/`, `docs-sensitivities/` | tests and docs of the sensitivity tools |
| `test/test_cross_sec/` | all tests of the fork, mirroring the packages above |
| `docs-cross-sec/` | specs, explanations, how-to guides; plain Markdown, not rendered |
| `CHANGELOG.cross-sec.md`, `CLAUDE.cross-sec.md` | changelog and rules of this fork |
| `.github/workflows/cross-sec-fork-guard.yaml` | CI: fork guard and weekly merge check against PyPSA-AT |

Everything else is AT-owned. Do not edit AT logic in place. When the fork needs to change
AT behaviour, add code in a fork-owned path and call it from a hook.

`evals/sensitivities/`, `test/test_sensitivities/`, `docs-sensitivities/` and
`config/config.sensitivities.yaml` are copies from `maxnutz/pypsa-at`. Change them there
first, so that the forks do not drift apart.

## Hooks in AT-owned files

AT-owned files may differ from `upstream/main` only inside fenced blocks. Keep hooks
one-liners where possible, and explain why in the block:

```python
# --- START: Block Maintained by Cross-Sec ---
# why the hook is needed
...
# --- END: Block Maintained by Cross-Sec ---
```

Use the comment syntax of the file (`#` in Python, YAML, TOML and Snakemake,
`<!-- ... -->` in Markdown). The current hooks:

| File | Hook |
|---|---|
| `Snakefile` | `configfile:` for `config/config.cross-sec.yaml`; includes the rules of the fork after the PyPSA-AT rules; `purge`, which deletes `results/`, is disabled |
| `pixi.toml` | `solve-benchmarks` and `workflow-sensitivities` tasks; `pixi run reset` keeps `results/` |
| `mods/network/common.py` | clips negative electricity loads for averaging without calibrated locations (6h in the biomass sensitivities); could go to PyPSA-AT |
| `.gitignore` | local helper scripts of sensitivity runs |
| `CLAUDE.md` | imports this file |
| `.github/pull_request_template.md` | changelog and docs item for changes of the fork |

A new hook needs a reason why no fork-owned path can do the job. Add it to this table and
to `HOOKED` in `test/test_cross_sec/test_fork_guard.py`; a hook that replaces PyPSA-AT
lines lists them in `REPLACED` there; a new fork-owned path goes to `FORK_OWNED`.

## Results

Results are kept and curated manually. Never delete anything in `results/`.

- `pixi run reset` wipes `logs/`, `resources/`, `benchmarks/` and `.snakemake/`, but keeps
  `results/` (`CLAUDE.md` still lists it, as in PyPSA-AT)
- `snakemake purge` is disabled
- `test/test_cross_sec/test_results_protection.py` checks this

## Guards

- `test/test_cross_sec/test_fork_guard.py` fails when a file outside the fork-owned paths
  differs from PyPSA-AT (merge base with `upstream/main`) without being listed as hooked,
  when a hooked file changes outside a fenced block, or when it drops or changes a
  PyPSA-AT line that is not listed in `REPLACED` there. It skips without the
  `upstream/main` ref; run it locally after `git fetch upstream`.
- `.github/workflows/cross-sec-fork-guard.yaml` runs the guard on every PR and push to
  `main`, and every Monday checks with `git merge-tree` that `main` still merges
  `upstream/main` without conflicts. A failing merge check means: open a sync PR now.

## Rules that differ from CLAUDE.md

- **Changelog:** changes of the fork go to `CHANGELOG.cross-sec.md`. `CHANGELOG.AT.md` stays identical
  to PyPSA-AT.
- **Orchestrators:** re-export them from `mods/cross_sec/__init__.py` and import them from
  `mods.cross_sec`. `mods/__init__.py` stays untouched.
- **Config:** new keys go to `config/config.cross-sec.yaml` under `mods.cross_sec`, with
  `enable` as the first key of every feature. Never add them to `config/config.at.yaml`.
- **Tests:** tests of the fork go to `test/test_cross_sec/`.
- **Docs:** docs of the fork go to `docs-cross-sec/` as plain Markdown (GitHub alerts, relative
  links). Do not add pages to `docs-at/` or `mkdocs.yml`.

## Branches and upstream sync

`main` is the fork. There is no mirror branch and no rebasing. PyPSA-AT updates come in
through a sync PR:

```bash
git fetch upstream
git switch -c chore/sync-upstream-$(date +%F) origin/main
git merge upstream/main          # conflicts only inside fenced hooks, if any
pixi run pytest test/test_cross_sec   # includes the fork guard
```

Then add an entry to `CHANGELOG.cross-sec.md` naming the synced upstream commit, and open the PR.
Generally useful changes go to PyPSA-AT as a PR and come back with the next sync.

Workflows that need AGGM infrastructure (Push images, Release, Update locked envs,
Validator Bot) and the Link Check are disabled in the GitHub settings of the fork. Their
files stay identical to PyPSA-AT.
