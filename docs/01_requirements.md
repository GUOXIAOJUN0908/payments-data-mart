# Requirements: Finance dashboard

**Requested by:** Head of Finance and Head of Product
**Original question:** "How are our corridors performing, and can Finance and Product stop arguing about revenue numbers?"

## From the question to testable definitions

| Business question | Metric | Definition (see [glossary](business_glossary.md)) | Grain | Model |
|---|---|---|---|---|
| How much volume do we process? | GMV | Completed payments in SGD at the payment date's mid rate | Month x product x corridor | `mart_finance_monthly` |
| How much do we earn? | Net revenue | Fee + FX revenue; reversed in the refund month | Month x product x corridor | `mart_finance_monthly` |
| How much do we keep per dollar? | Take rate | Net revenue / GMV, computed after summing | Any level, recomputed | `mart_finance_monthly`, `mart_corridor_monthly` |
| Is the customer base growing? | Active merchants | Distinct merchants with a completed payment in the month | Month (distinct count, not additive) | `mart_kpis_monthly` |
| Are payments going through? | Success rate | Payments not failed / attempted | Month, corridor x month | `mart_kpis_monthly`, `mart_corridor_monthly` |
| How fast do beneficiaries get paid? | Settlement TAT | Hours from completion to settlement; median and 90th percentile | Corridor x month | `mart_corridor_monthly` |
| Where is financial crime risk? | KYT alert rate | Alerts per 1,000 payments | Corridor x month | `mart_corridor_monthly` |
| Do our numbers match Finance's? | Reconciliation | Mart vs ledger by payment; mart vs Finance report by month, every difference explained | Payment; month x product | `rec_payments_vs_ledger`, `rec_revenue_vs_finance` |

## Decisions made with the business

These are the places where the request was ambiguous and a definition had to be agreed:

1. **Which month does revenue belong to?** Finance books revenue when a payment completes and reverses it in the
   month of a refund. Product had been counting refunds against the original month. Agreed: follow Finance, so the
   dashboard ties to the ledger.
2. **Which clock?** Source systems log UTC; Finance closes the books on Singapore months. Agreed: all dates and
   months are Singapore time. A payment at 01:00 on 1 May in Singapore is 17:00 on 30 April UTC.
3. **Which FX rate?** Mid-market rate of the payment date; weekends and holidays use the last published rate.
4. **Which risk rating does a payment belong to?** The merchant's rating *when the payment was made*, not today's.
   Otherwise merchants re-rated to high risk in June 2026 would make earlier months look riskier than they were.
5. **Does GMV include refunded payments?** Yes. GMV is gross; refunds reduce revenue, not GMV.

## Refresh and delivery

- **Refresh:** daily after the ledger close (06:00 SGT); the dashboard shows the last complete month by default.
- **Acceptance (UAT):** Finance signs off when `rec_revenue_vs_finance` shows no unexplained difference above
  SGD 1 for any month, and Product signs off the corridor scorecard against three sample corridors.
- **Out of scope for the first release:** merchant-level profitability (needs cost allocation from Finance).
