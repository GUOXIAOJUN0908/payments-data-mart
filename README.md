# Payments Data Mart

The reporting data layer for a simulated cross-border payment institution, built with **dbt and DuckDB** on a
**Kimball star schema**. It covers the full path:

1. turn a broad business question into testable metric definitions,
2. map each metric to its source systems,
3. model facts and dimensions, including a type 2 slowly changing dimension,
4. reconcile against the ledger and Finance's figures,
5. publish a Finance dashboard and a business glossary.

**Dashboard:** [`reports/finance_dashboard.md`](reports/finance_dashboard.md) ·
**dbt docs with lineage (live):** https://guoxiaojun0908.github.io/payments-data-mart/ ·
**Specs:** [`docs/`](docs) ·
**Glossary:** [`docs/business_glossary.md`](docs/business_glossary.md)

[![CI](https://github.com/GUOXIAOJUN0908/payments-data-mart/actions/workflows/ci.yml/badge.svg)](https://github.com/GUOXIAOJUN0908/payments-data-mart/actions/workflows/ci.yml)

## The question

Harbourline Pay (fictional) offers merchant acquiring and cross-border payouts from Singapore. Finance and
Product asked: *"How are our corridors performing, and can we stop arguing about revenue numbers?"*

## What the data layer showed

| Finding | Evidence | Action |
|---|---|---|
| Volume grew faster than revenue | GMV +73% from Oct 2025 to Sep 2026; take rate down from 1.22% to 1.15% | Review pricing against a target take rate |
| The SG to PH price cut has not paid off yet | After the FX margin cut, GMV +37% but net revenue -19% | Product and Finance pricing review |
| SG to IN settlement slowed threefold | Median 25 hours to 75 hours from Jul 2026; every other corridor unchanged | Raise with the payout partner; add an alert |
| Reporting by today's risk rating misleads | High-risk GMV overstated by 55% when merchants re-rated in Jun 2026 are counted as high-risk for the whole year | Type 2 merchant dimension |
| A ledger posting failure understated May revenue | 3,585 payments (12 to 14 May 2026) missing from the ledger; SGD 26.7k of revenue | Incident logged with the owner; listed for reposting |
| Every difference with Finance is explained | Mart vs Finance's revenue report: only the ledger break and one manual journal; nothing unexplained above SGD 1 | Finance sign-off criterion |

![Settlement by corridor](reports/figures/settlement_by_corridor.png)

## How it is built

| Step | Artefact |
|---|---|
| Requirements: question to metric definitions, with the decisions agreed with the business | [`docs/01_requirements.md`](docs/01_requirements.md) |
| Data mart spec: bus matrix, grain, facts, dimensions, keys, SCD rules | [`docs/02_finance_mart_spec.md`](docs/02_finance_mart_spec.md) |
| Source-to-target mapping with column logic and sample SQL | [`docs/03_source_to_target_mapping.md`](docs/03_source_to_target_mapping.md) |
| ERD and lineage diagrams | [`docs/04_erd.md`](docs/04_erd.md), plus the dbt docs site |
| Business glossary: GMV, net revenue, take rate, FX margin, active merchants, settlement TAT | [`docs/business_glossary.md`](docs/business_glossary.md), also attached to dbt columns |
| Data quality incident log, with owners and status | [`seeds/data_quality_incidents.csv`](seeds/data_quality_incidents.csv) |
| Finance dashboard | [`reports/finance_dashboard.md`](reports/finance_dashboard.md) |

**Source systems** (simulated by [`generate_sources.py`](generate_sources.py)):
- payment gateway (420,000 events, with retries)
- ledger (1.3 million postings)
- merchant onboarding
- KYC risk ratings
- KYT alerts
- settlement
- CRM
- FX rates
- Finance's monthly revenue report

Eight data issues are planted so the models and tests can be checked against a known truth.

**dbt layers** ([`models/`](models)):

```
staging/         one model per source table: de-duplicate retries, UTC to Singapore time, standardise codes
intermediate/    FX rates for every day (weekend gaps filled), payments valued in SGD, risk rating history,
                 revenue events (completion and refund months)
marts/core/      dim_date, dim_corridor, dim_merchant (type 2 on risk rating, type 1 on the rest),
                 fct_payments (accumulating snapshot), fct_merchant_monthly (periodic snapshot)
marts/finance/   mart_finance_monthly (ties to the ledger), mart_kpis_monthly, mart_corridor_monthly
reconciliation/  rec_payments_vs_ledger, rec_revenue_vs_finance
```

**Tests:**
- **68 dbt tests and models.** Generic tests check unique keys, not-null keys, relationships from every fact to
  its dimensions, and accepted values. Singular tests check:
  - type 2 versions are contiguous, and each payment matches exactly one version,
  - the finance mart ties to the fact,
  - every ledger break sits in a logged incident,
  - every difference with Finance is explained.
- **9 pytest checks** that the planted issues are caught exactly and that reporting by UTC month would not tie
  to Finance.

## Run it

Requires Python 3.9 or later.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py      # simulate sources, dbt build (models + tests), dbt docs, dashboard (about 10 seconds)
pytest -q          # 9 checks against the planted truth
```

`python run.py` also writes the dbt docs site to `target/static_index.html`: open it in a browser for the
lineage graph and the column-level glossary. CI rebuilds everything on every push and publishes the same
site to GitHub Pages.

## Project structure

```
generate_sources.py        simulated source systems -> data/warehouse.duckdb (schema raw)
dbt_project.yml, profiles.yml
models/                    staging, intermediate, marts, reconciliation; glossary.md (dbt docs blocks)
seeds/                     Finance manual journals; data quality incident log
tests/                     dbt singular tests
macros/                    UTC to Singapore time; schema naming
dashboard/                 Finance dashboard page and figures (stand-in for the first BI dashboard)
reports/                   finance_dashboard.md (generated; edit dashboard_template.md), figures/
docs/                      requirements, mart spec, source-to-target mapping, ERD and lineage, glossary
tests_py/                  pytest checks against the planted truth
run.py                     whole pipeline
```

## Notes

- Harbourline Pay, its merchants and every figure are fictional. The project is not affiliated with any payment
  company.
- The dashboard page stands in for a BI tool such as Holistics, Looker or Power BI. The marts are shaped as BI
  datasets: one grain per model, ratios recomputed at the level shown, and distinct counts kept at their own
  grain.
