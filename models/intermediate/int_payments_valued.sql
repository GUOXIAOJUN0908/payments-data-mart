-- Payments valued in SGD at the mid-market rate of the payment date.
-- GMV = what the payer sent, in SGD. FX revenue = GMV minus what the beneficiary received, in SGD.
select
    p.*,
    round(p.send_amount * s.sgd_per_unit, 2) as gmv_sgd,
    round(
        case
            when p.product = 'payout'     then round(p.send_amount * s.sgd_per_unit, 2) - p.receive_amount * r.sgd_per_unit
            when p.source_country <> 'SG' then round(p.send_amount * s.sgd_per_unit, 2) - p.receive_amount
            else 0
        end, 2)                              as fx_revenue_sgd
from {{ ref('stg_gateway__payments') }} as p
left join {{ ref('int_fx_rates_daily') }} as s
    on s.rate_date = p.payment_date and s.currency = p.send_currency
left join {{ ref('int_fx_rates_daily') }} as r
    on r.rate_date = p.payment_date and r.currency = p.receive_currency
