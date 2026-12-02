-- Company KPIs per month. Grain: one row per month. Active merchants is a distinct count, so it is computed
-- here at month level rather than summed from the corridor-level mart (a merchant uses several corridors).
with fin as (
    select month,
           sum(gmv_sgd) as gmv_sgd,
           sum(net_revenue_sgd) as net_revenue_sgd,
           sum(fx_revenue_sgd) as fx_revenue_sgd
    from {{ ref('mart_finance_monthly') }}
    group by month
),

payments as (
    select
        strftime(created_at_sgt, '%Y-%m')                              as month,
        count(*)                                                       as payments_attempted,
        avg(case when status = 'failed' then 0 else 1 end)             as success_rate,
        count(distinct merchant_id) filter (where is_completed)        as active_merchants,
        1000.0 * sum(kyt_alerts) filter (where corridor_key <> 'SG-SG')
            / nullif(count(*) filter (where corridor_key <> 'SG-SG'), 0) as kyt_alerts_per_1000_cross_border,
        median(settlement_hours)                                       as median_settlement_hours
    from {{ ref('fct_payments') }}
    group by 1
)

select
    fin.month,
    fin.gmv_sgd,
    fin.net_revenue_sgd,
    fin.fx_revenue_sgd,
    fin.net_revenue_sgd / nullif(fin.gmv_sgd, 0)   as take_rate,
    p.active_merchants,
    p.payments_attempted,
    p.success_rate,
    p.median_settlement_hours,
    p.kyt_alerts_per_1000_cross_border
from fin
join payments as p using (month)
