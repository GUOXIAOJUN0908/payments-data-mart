-- Finance dashboard dataset. Grain: one row per month, product and corridor.
-- Revenue follows Finance's rule (recognised on completion, reversed in the refund month), so it ties to the
-- ledger. GMV and payment counts are additive; take rate is a ratio, so re-compute it after summing.
select
    e.month,
    e.product,
    e.corridor_code                                       as corridor_key,
    count(*) filter (where e.event_type = 'completion')   as completed_payments,
    count(*) filter (where e.event_type = 'refund')       as refunds,
    sum(e.gmv_sgd)                                        as gmv_sgd,
    sum(e.fee_revenue_sgd)                                as fee_revenue_sgd,
    sum(e.fx_revenue_sgd)                                 as fx_revenue_sgd,
    sum(e.fee_revenue_sgd + e.fx_revenue_sgd)             as net_revenue_sgd,
    sum(e.fee_revenue_sgd + e.fx_revenue_sgd) / nullif(sum(e.gmv_sgd), 0) as take_rate
from {{ ref('int_revenue_events') }} as e
group by 1, 2, 3
