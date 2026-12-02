select
    month,
    product,
    fee_revenue_sgd,
    fx_revenue_sgd,
    net_revenue_sgd
from {{ source('raw', 'finance_monthly_revenue') }}
