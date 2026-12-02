-- The finance mart must tie to the payment fact: same GMV and same net revenue in total.
with mart as (
    select sum(gmv_sgd) as gmv, sum(net_revenue_sgd) as revenue from {{ ref('mart_finance_monthly') }}
),
fact as (
    select
        sum(gmv_sgd) as gmv,
        sum(net_revenue_sgd) - sum(case when is_refunded then net_revenue_sgd else 0 end) as revenue
    from {{ ref('fct_payments') }}
)
select *
from mart, fact
where abs(mart.gmv - fact.gmv) > 0.01 or abs(mart.revenue - fact.revenue) > 0.01
