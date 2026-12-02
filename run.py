"""Build everything from scratch:

    python run.py

1. Simulate the source systems into data/warehouse.duckdb (schema raw).
2. dbt build: seeds, staging, intermediate, star schema, marts, reconciliations, and every test.
3. dbt docs: a static docs site with the lineage graph and glossary (target/static_index.html).
4. Build the Finance dashboard page (reports/finance_dashboard.md and figures).
"""
from __future__ import annotations

import sys
from pathlib import Path

from dbt.cli.main import dbtRunner

import generate_sources
from dashboard import build

ROOT = Path(__file__).resolve().parent
DBT_ARGS = ["--project-dir", str(ROOT), "--profiles-dir", str(ROOT)]


def dbt(*args: str):
    result = dbtRunner().invoke([*args, *DBT_ARGS])
    if not result.success:
        raise SystemExit(f"dbt {' '.join(args)} failed")
    return result


def main():
    generate_sources.write(generate_sources.generate())
    dbt("build")
    dbt("docs", "generate", "--static")
    build.main()
    print("Done: reports/finance_dashboard.md, target/static_index.html")


if __name__ == "__main__":
    sys.exit(main())
