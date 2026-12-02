# Data mart specification: payments (Kimball star schema)

## Bus matrix

| Fact | Grain | dim_date | dim_merchant | dim_corridor | Type |
|---|---|:-:|:-:|:-:|---|
| `fct_payments` | One row per payment | x | x | x | Accumulating snapshot (created, completed, settled, refunded) |
| `fct_merchant_monthly` | One row per merchant per month since onboarding | x (month) | x (merchant_id) | | Periodic snapshot |

`dim_date`, `dim_merchant` and `dim_corridor` are **conformed**: every fact and mart uses the same keys and
definitions, so a corridor or a merchant means the same thing on every report.

## Dimensions

| Dimension | Key | Attributes | Slowly changing |
|---|---|---|---|
| `dim_date` | `date_day` (Singapore date) | month, quarter, year, day name, weekend flag | Static |
| `dim_corridor` | `corridor_key` (e.g. `SG-IN`) | source and destination country, currencies, direction, name | Static |
| `dim_merchant` | `merchant_sk` (surrogate: merchant + version) | merchant_id, legal name, industry, country, onboarded date, segment, BD owner, risk rating, valid_from, valid_to, is_current | **Type 2** on risk rating (new row per change). **Type 1** on the rest (overwritten). |

**Why type 2 on risk rating:** compliance and Finance report exposure by the rating that applied when the payment
was made. **Why type 1 on owner and segment:** the CRM keeps no history, and reports always want today's owner.

**Lookup rule:** a payment joins the merchant version where `valid_from <= created_at_sgt < valid_to`. The first
version starts at 1900-01-01 so every payment finds one; the open version ends at 9999-12-31.

## Facts

### fct_payments

| Column | Type | Rule |
|---|---|---|
| payment_id | text | Natural key; unique |
| date_key | date | Singapore date the payment was created |
| merchant_sk | text | Merchant version in force at creation |
| corridor_key | text | `source_country-destination_country` |
| product, status | text | `acquiring` / `payout`; `succeeded` / `failed` / `refunded` |
| created_at_sgt, completed_at_sgt, settled_at_sgt, refunded_at_sgt | timestamp | Life-cycle milestones in Singapore time |
| gmv_sgd, fee_revenue_sgd, fx_revenue_sgd, net_revenue_sgd | decimal | Zero when the payment never completed |
| settlement_hours | decimal | completed to settled |
| kyt_alerts, kyt_alerts_escalated | integer | From the KYT system |

Measures are **additive** except `settlement_hours` (use median or percentile, never sum).

### fct_merchant_monthly

One row per merchant per month from onboarding, including months with no activity (zeros), so churn and
inactivity are visible. `is_active` drives the active merchants KPI.

## Marts built on the star

| Mart | Grain | Purpose |
|---|---|---|
| `mart_finance_monthly` | Month x product x corridor | Finance dashboard; ties to the ledger |
| `mart_kpis_monthly` | Month | Company KPIs including distinct counts |
| `mart_corridor_monthly` | Corridor x month | Corridor scorecard |

## Tests (run on every build)

- Keys: unique and not null on every primary key; relationships from facts to every dimension.
- Type 2: versions contiguous with no gap or overlap; every payment matches exactly one version.
- Tie-outs: finance mart totals equal the payment fact; mart vs ledger by payment; mart vs Finance report by month.
- Accepted values on status, product, direction, risk rating; country codes standardised.
