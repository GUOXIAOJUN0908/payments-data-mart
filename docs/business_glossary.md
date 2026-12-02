# Business glossary

One definition per metric, used by every report. The same definitions are attached to the dbt columns, so they
appear in the dbt docs site.

| Metric | Definition | Formula | Additive? | Owner |
|---|---|---|---|---|
| GMV | Value of completed payments (succeeded or later refunded), in SGD at the payment date's mid rate | `sum(gmv_sgd)` | Yes | Finance |
| Fee revenue | Fees charged on completed payments; reversed in the refund month | `sum(fee_revenue_sgd)` | Yes | Finance |
| FX revenue | Payout: GMV minus the beneficiary amount at mid rate. Inbound acquiring: GMV minus SGD paid to the merchant | `sum(fx_revenue_sgd)` | Yes | Treasury |
| Net revenue | Fee revenue + FX revenue, net of refund reversals | `sum(net_revenue_sgd)` | Yes | Finance |
| Take rate | Net revenue per dollar of GMV | `sum(net revenue) / sum(GMV)` | **No**: recompute after summing | Finance |
| FX margin | FX revenue per dollar of GMV | `sum(FX revenue) / sum(GMV)` | **No** | Treasury |
| Active merchants | Distinct merchants with at least one completed payment in the month | `count(distinct merchant_id)` | **No**: a merchant can use several corridors | Product |
| Success rate | Attempted payments that did not fail | `1 - failed / attempted` | **No** | Product |
| Settlement TAT | Hours from completion to settlement | median and 90th percentile of `settlement_hours` | **No** | Operations |
| KYT alert rate | Transaction monitoring alerts per 1,000 payments | `1000 * alerts / payments` | **No** | Compliance |
| Corridor | Source country to destination country, with currencies (e.g. SG to IN, SGD/INR) | `corridor_key` | n/a | Product |
