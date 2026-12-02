# Finance Dashboard: Harbourline Pay, {period}

*Harbourline Pay and all figures are simulated. This page stands in for the first Holistics dashboard: every
number is read from the dbt marts (`mart_kpis_monthly`, `mart_corridor_monthly`, `mart_finance_monthly` and the
reconciliation models) by `python -m dashboard.build`.*

## Headline

- **GMV grew {gmv_growth}** from {gmv_first} in Oct 2025 to {gmv_last} in Sep 2026; net revenue grew
  {rev_growth}, from {rev_first} to {rev_last}.
- **Revenue grew slower than volume.** The take rate fell from {tr_h1} (Oct 2025 to Mar 2026) to {tr_h2}
  (Apr to Sep 2026), almost entirely because of the SG to PH pricing change.
- **Active merchants rose from {merchants_first} to {merchants_last}**; the success rate held at about {success}.
- **SG to IN settlement slowed from about {in_tat_before} hours to {in_tat_after} hours** from Jul 2026.
- **The numbers tie to Finance.** Every difference with Finance's revenue report is explained (section 4).

{kpi_table}

![Company KPIs](figures/kpi_trends.png)

## 1. How are corridors performing?

Q3 2026 (Jul to Sep) against Q2 2026 (Apr to Jun). ⚠ marks a turnaround more than 1.5x slower than the
previous quarter.

{scorecard}

### SG to IN: settlement slowed threefold

![Settlement by corridor](figures/settlement_by_corridor.png)

Median settlement time on SG to IN payouts went from about {in_tat_before} hours to {in_tat_after} hours from
July, with the slowest 10% taking about {in_p90_after} hours. Every other corridor is unchanged, which points to
the payout partner on this corridor rather than to our own processing. **Action:** raise with the partner bank
and Operations; add a settlement-time alert to the dashboard.

### SG to PH: volume up, revenue down

![SG to PH pricing](figures/ph_pricing.png)

After the FX margin cut on 1 Apr 2026, monthly GMV on SG to PH rose {ph_gmv_change} but net revenue fell
{ph_rev_change}; the take rate went from {ph_tr_before} to {ph_tr_after}. The volume gained has not paid for the
price cut so far. **Action:** Product and Finance to review the pricing decision against a target take rate.

## 2. Risk view: why the merchant dimension keeps history

![GMV by risk rating](figures/risk_rating_gmv.png)

Merchants re-rated to high risk in June 2026 had a KYT alert rate of {alerts_spring} per 1,000 cross-border
payments in April and May, against {alerts_rest} in earlier months. That is what triggered the re-rating.

If payments were reported by today's rating, high-risk merchants would account for {hi_now} of GMV, and their
GMV would be overstated by {hi_overstated}. Using the rating in force when each payment was made (a type 2
dimension), the figure is {hi_then}. Compliance reports exposure on the second basis.

## 3. Data quality and definitions

- **One clock.** Source systems log UTC; Finance reports Singapore months. Reporting by UTC month would shift
  revenue between months by up to {utc_gap_max} (in {utc_gap_month}): small, but enough to fail a reconciliation.
  All marts use Singapore time.
- **Retries removed.** The gateway logs retried payments twice; staging keeps the final event (DQ-001).
- **Ratios are recomputed, never summed.** Take rate and FX margin are calculated from summed revenue and GMV
  at the level shown.
- Incidents are logged in [`seeds/data_quality_incidents.csv`](../seeds/data_quality_incidents.csv) with an
  owner and a status.

## 4. Reconciliation with Finance

Months where the mart and Finance's revenue report differ by more than 50 cents. Every other month matches to
within 50 cents.

{rec_table}

- **Ledger posting failure (DQ-003):** {break_payments} payments completed between {break_first} and
  {break_last} were never posted to the ledger, so Finance's May revenue is understated by {break_revenue}. The
  mart has them because it reads the gateway. The list is in `rec_payments_vs_ledger`, and the incident is open
  with the Finance systems owner. A small amount moves to June because some of those payments were refunded
  then.
- **Manual journal (MJ-2025-118):** Finance accrued an annual volume rebate in Dec 2025 with no payment behind it.
- The dbt test `assert_finance_revenue_reconciles` fails the build if any month has an unexplained difference
  above SGD 1.
