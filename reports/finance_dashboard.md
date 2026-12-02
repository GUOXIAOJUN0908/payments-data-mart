# Finance Dashboard: Harbourline Pay, Oct 2025 to Sep 2026

*Harbourline Pay and all figures are simulated. This page stands in for the first Holistics dashboard: every
number is read from the dbt marts (`mart_kpis_monthly`, `mart_corridor_monthly`, `mart_finance_monthly` and the
reconciliation models) by `python -m dashboard.build`.*

## Headline

- **GMV grew 73%** from SGD 14.2m in Oct 2025 to SGD 24.7m in Sep 2026; net revenue grew
  63%, from SGD 174.2k to SGD 283.4k.
- **Revenue grew slower than volume.** The take rate fell from 1.22% (Oct 2025 to Mar 2026) to 1.15%
  (Apr to Sep 2026), almost entirely because of the SG to PH pricing change.
- **Active merchants rose from 300 to 400**; the success rate held at about 97.1%.
- **SG to IN settlement slowed from about 25 hours to 75 hours** from Jul 2026.
- **The numbers tie to Finance.** Every difference with Finance's revenue report is explained (section 4).

| KPI | Oct 2025 | Sep 2026 |
|---|--:|--:|
| GMV | SGD 14.2m | SGD 24.7m |
| Net revenue | SGD 174.2k | SGD 283.4k |
| Take rate | 1.22% | 1.15% |
| Active merchants | 300 | 400 |
| Success rate | 97.1% | 97.1% |
| Median settlement (hours) | 30 | 30 |
| KYT alerts per 1,000 cross-border payments | 9.1 | 10.0 |

![Company KPIs](figures/kpi_trends.png)

## 1. How are corridors performing?

Q3 2026 (Jul to Sep) against Q2 2026 (Apr to Jun). ⚠ marks a turnaround more than 1.5x slower than the
previous quarter.

| Corridor | GMV Q3 | vs Q2 | Take rate Q3 | vs Q2 | Median TAT Q3 | Q2 | KYT alerts / 1,000 |
|---|--:|--:|--:|--:|--:|--:|--:|
| SG to CN | SGD 18.5m | +16% | 1.08% | 0.00 pts | 7h | 7h | 8.0 |
| SG to MY | SGD 9.0m | +10% | 0.88% | 0.00 pts | 4h | 4h | 13.7 |
| SG to PH | SGD 8.1m | +16% | 0.88% | 0.00 pts | 13h | 13h | 15.1 |
| SG to ID | SGD 7.9m | +13% | 1.28% | +0.01 pts | 25h | 26h | 10.6 |
| SG to IN | SGD 7.7m | +17% | 1.28% | +0.01 pts | 75h | 25h ⚠ | 9.0 |
| SG to HK | SGD 6.1m | +10% | 0.78% | 0.00 pts | 4h | 4h | 9.4 |
| SG domestic | SGD 5.6m | +18% | 1.57% | -0.01 pts | 30h | 29h | 0.0 |
| SG to US | SGD 5.0m | +13% | 0.78% | +0.01 pts | 25h | 25h | 5.4 |
| CN to SG | SGD 3.7m | +18% | 2.75% | -0.01 pts | 52h | 52h | 10.4 |

### SG to IN: settlement slowed threefold

![Settlement by corridor](figures/settlement_by_corridor.png)

Median settlement time on SG to IN payouts went from about 25 hours to 75 hours from
July, with the slowest 10% taking about 88 hours. Every other corridor is unchanged, which points to
the payout partner on this corridor rather than to our own processing. **Action:** raise with the partner bank
and Operations; add a settlement-time alert to the dashboard.

### SG to PH: volume up, revenue down

![SG to PH pricing](figures/ph_pricing.png)

After the FX margin cut on 1 Apr 2026, monthly GMV on SG to PH rose +37% but net revenue fell
-19%; the take rate went from 1.48% to 0.88%. The volume gained has not paid for the
price cut so far. **Action:** Product and Finance to review the pricing decision against a target take rate.

## 2. Risk view: why the merchant dimension keeps history

![GMV by risk rating](figures/risk_rating_gmv.png)

Merchants re-rated to high risk in June 2026 had a KYT alert rate of 76 per 1,000 cross-border
payments in April and May, against 8 in earlier months. That is what triggered the re-rating.

If payments were reported by today's rating, high-risk merchants would account for 23.6% of GMV, and their
GMV would be overstated by 55%. Using the rating in force when each payment was made (a type 2
dimension), the figure is 15.2%. Compliance reports exposure on the second basis.

## 3. Data quality and definitions

- **One clock.** Source systems log UTC; Finance reports Singapore months. Reporting by UTC month would shift
  revenue between months by up to SGD 614 (in Sep 26): small, but enough to fail a reconciliation.
  All marts use Singapore time.
- **Retries removed.** The gateway logs retried payments twice; staging keeps the final event (DQ-001).
- **Ratios are recomputed, never summed.** Take rate and FX margin are calculated from summed revenue and GMV
  at the level shown.
- Incidents are logged in [`seeds/data_quality_incidents.csv`](../seeds/data_quality_incidents.csv) with an
  owner and a status.

## 4. Reconciliation with Finance

Months where the mart and Finance's revenue report differ by more than 50 cents. Every other month matches to
within 50 cents.

| Month | Product | Finance | Mart | Difference | Manual journal | Ledger break | Unexplained |
|---|---|--:|--:|--:|--:|--:|--:|
| 2025-12 | payout | SGD 150.6k | SGD 149.4k | SGD 1,250 | SGD 1,250 | SGD 0 | SGD 0 |
| 2026-05 | acquiring | SGD 49.6k | SGD 55.2k | -SGD 5,552 | SGD 0 | -SGD 5,552 | SGD 0 |
| 2026-05 | payout | SGD 160.6k | SGD 181.7k | -SGD 21.1k | SGD 0 | -SGD 21.1k | SGD 0 |
| 2026-06 | acquiring | SGD 54.9k | SGD 54.9k | SGD 9 | SGD 0 | SGD 9 | SGD 0 |

- **Ledger posting failure (DQ-003):** 3,585 payments completed between 2026-05-12 and
  2026-05-14 were never posted to the ledger, so Finance's May revenue is understated by SGD 26.7k. The
  mart has them because it reads the gateway. The list is in `rec_payments_vs_ledger`, and the incident is open
  with the Finance systems owner. A small amount moves to June because some of those payments were refunded
  then.
- **Manual journal (MJ-2025-118):** Finance accrued an annual volume rebate in Dec 2025 with no payment behind it.
- The dbt test `assert_finance_revenue_reconciles` fails the build if any month has an unexplained difference
  above SGD 1.
