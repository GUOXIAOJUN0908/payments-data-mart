# Source-to-target mapping

Column-level logic from each source system to the star schema. All timestamps leave staging in Singapore time.

## fct_payments

| Target column | Source system.table.column | Logic | Sample SQL |
|---|---|---|---|
| payment_id | gateway.gateway_payments.payment_id | Keep the latest event per payment (retries log `pending` first, DQ-001) | `row_number() over (partition by payment_id order by updated_at desc, status = 'pending') = 1` (a final status wins a tie) |
| date_key | gateway.gateway_payments.created_at | UTC to Singapore time, then date | `cast(created_at + interval 8 hour as date)` |
| merchant_sk | kyc.kyc_risk_rating_changes + onboarding + crm | Version valid at creation | `p.created_at_sgt >= m.valid_from and p.created_at_sgt < m.valid_to` |
| corridor_key | gateway.source_country, destination_country | Concatenate | `source_country \|\| '-' \|\| destination_country` |
| status | gateway.status | As is (pending removed by de-duplication) | |
| gmv_sgd | gateway.send_amount, send_currency; market_data.fx_rates | Send amount x mid rate of payment date; weekend rates carried forward (DQ-002); 0 if not completed | `round(send_amount * s.sgd_per_unit, 2)` |
| fee_revenue_sgd | gateway.fee_amount | Already SGD; 0 if not completed | |
| fx_revenue_sgd | gateway.receive_amount, receive_currency; fx_rates | Payout: GMV - receive amount x mid rate. Inbound acquiring: GMV - SGD received. Domestic: 0 | `round(gmv_sgd - receive_amount * r.sgd_per_unit, 2)` |
| net_revenue_sgd | derived | fee + FX revenue | |
| completed_at_sgt, refunded_at_sgt | gateway.completed_at, refunded_at | UTC + 8 hours | `completed_at + interval 8 hour` |
| settled_at_sgt | settlement.settlement_items + settlement_batches.settled_at | Batch time of the batch holding the payment, UTC + 8 hours | join on settlement_id |
| settlement_hours | derived | completed to settled, in hours | `date_diff('minute', completed_at_sgt, settled_at_sgt) / 60.0` |
| kyt_alerts | kyt.kyt_alerts | Count per payment | `count(*) group by payment_id` |

## dim_merchant

| Target column | Source | Logic |
|---|---|---|
| merchant_sk | kyc.kyc_risk_rating_changes | `md5(merchant_id \|\| '\|' \|\| version)` |
| risk_rating, valid_from, valid_to, is_current | kyc.kyc_risk_rating_changes | One row per rating period; `valid_to` = next change time or 9999-12-31; first `valid_from` = 1900-01-01 |
| legal_name, industry, onboarded_date | onboarding.onboarding_merchants | As is (type 1) |
| country | onboarding.country | Upper case (DQ-004) |
| segment, bd_owner | crm.crm_accounts | As is; missing owner shown as `Unassigned` (DQ-005) |

## Reconciliation inputs

| Target | Source | Logic |
|---|---|---|
| rec_payments_vs_ledger | ledger.ledger_entries | Per payment: cash_clearing debits = GMV; fee_revenue credits = fee; fx_revenue credits = FX revenue |
| rec_revenue_vs_finance | finance.finance_monthly_revenue; seed finance_manual_journals | Difference = Finance - mart; explained by manual journals and by payments missing from the ledger |
