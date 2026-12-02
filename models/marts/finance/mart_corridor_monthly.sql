-- "How are corridors performing?" Grain: one row per corridor per month (month of payment creation).
select
    strftime(f.created_at_sgt, '%Y-%m')                           as month,
    f.corridor_key,
    c.corridor_name,
    c.direction,
    count(*)                                                      as payments_attempted,
    count(*) filter (where f.is_completed)                        as completed_payments,
    avg(case when f.status = 'failed' then 0 else 1 end)          as success_rate,
    sum(f.gmv_sgd)                                                as gmv_sgd,
    sum(f.net_revenue_sgd)                                        as net_revenue_sgd,
    sum(f.fx_revenue_sgd)                                         as fx_revenue_sgd,
    sum(f.net_revenue_sgd) / nullif(sum(f.gmv_sgd), 0)            as take_rate,
    sum(f.fx_revenue_sgd) / nullif(sum(f.gmv_sgd), 0)             as fx_margin,
    median(f.settlement_hours)                                    as median_settlement_hours,
    quantile_cont(f.settlement_hours, 0.9)                        as p90_settlement_hours,
    1000.0 * sum(f.kyt_alerts) / count(*)                         as kyt_alerts_per_1000
from {{ ref('fct_payments') }} as f
join {{ ref('dim_corridor') }} as c using (corridor_key)
group by 1, 2, 3, 4
