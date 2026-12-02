-- Grain: one row per merchant per month from the month it was onboarded (a periodic snapshot).
-- A merchant with no payments in a month still has a row, with zeros, so inactivity is visible.
with months as (
    select distinct month, min(date_day) over (partition by month) as month_start from {{ ref('dim_date') }}
),

merchants as (
    select distinct merchant_id, onboarded_date from {{ ref('dim_merchant') }}
),

activity as (
    select
        merchant_id,
        strftime(completed_at_sgt, '%Y-%m')   as month,
        count(*)                              as completed_payments,
        sum(gmv_sgd)                          as gmv_sgd,
        sum(net_revenue_sgd)                  as net_revenue_sgd
    from {{ ref('fct_payments') }}
    where is_completed
    group by 1, 2
)

select
    m.merchant_id,
    mo.month,
    coalesce(a.completed_payments, 0)        as completed_payments,
    coalesce(a.gmv_sgd, 0)                   as gmv_sgd,
    coalesce(a.net_revenue_sgd, 0)           as net_revenue_sgd,
    coalesce(a.completed_payments, 0) > 0    as is_active
from merchants as m
join months as mo on mo.month >= strftime(m.onboarded_date, '%Y-%m')
left join activity as a on a.merchant_id = m.merchant_id and a.month = mo.month
