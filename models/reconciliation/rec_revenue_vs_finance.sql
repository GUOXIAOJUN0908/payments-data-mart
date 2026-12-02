-- Monthly revenue: mart vs the Finance report, by product. Every difference must be explained by a manual
-- journal (seed finance_manual_journals) or by payments missing from the ledger (rec_payments_vs_ledger).
with mart as (
    select month, product, sum(net_revenue_sgd) as net_revenue_sgd
    from {{ ref('mart_finance_monthly') }}
    group by 1, 2
),

breaks as (
    select e.month, e.product, sum(e.fee_revenue_sgd + e.fx_revenue_sgd) as revenue_sgd
    from {{ ref('int_revenue_events') }} as e
    join {{ ref('rec_payments_vs_ledger') }} as r
        on r.payment_id = e.payment_id and r.issue = 'missing_in_ledger'
    group by 1, 2
),

journals as (
    select month, product, sum(amount_sgd) as amount_sgd
    from {{ ref('finance_manual_journals') }}
    group by 1, 2
)

select
    coalesce(m.month, f.month)                                 as month,
    coalesce(m.product, f.product)                             as product,
    m.net_revenue_sgd                                          as mart_net_revenue_sgd,
    f.net_revenue_sgd                                          as finance_net_revenue_sgd,
    coalesce(f.net_revenue_sgd, 0) - coalesce(m.net_revenue_sgd, 0)   as difference_sgd,
    coalesce(j.amount_sgd, 0)                                  as explained_by_manual_journals_sgd,
    -coalesce(b.revenue_sgd, 0)                                as explained_by_ledger_breaks_sgd,
    coalesce(f.net_revenue_sgd, 0) - coalesce(m.net_revenue_sgd, 0)
        - coalesce(j.amount_sgd, 0) + coalesce(b.revenue_sgd, 0)      as unexplained_sgd
from mart as m
full outer join {{ ref('stg_finance__monthly_revenue') }} as f
    on f.month = m.month and f.product = m.product
left join journals as j
    on j.month = coalesce(m.month, f.month) and j.product = coalesce(m.product, f.product)
left join breaks as b
    on b.month = coalesce(m.month, f.month) and b.product = coalesce(m.product, f.product)
