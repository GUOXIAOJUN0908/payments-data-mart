-- Revenue recognised by month, following Finance's rule: revenue when a payment completes, reversed in the
-- month it is refunded. One row per payment per event (completion, refund).
select
    payment_id,
    product,
    corridor_code,
    'completion'                                  as event_type,
    strftime(completed_at_sgt, '%Y-%m')           as month,
    gmv_sgd,
    fee_amount_sgd                                as fee_revenue_sgd,
    fx_revenue_sgd
from {{ ref('int_payments_valued') }}
where completed_at_sgt is not null

union all

select
    payment_id,
    product,
    corridor_code,
    'refund',
    strftime(refunded_at_sgt, '%Y-%m'),
    0,
    -fee_amount_sgd,
    -fx_revenue_sgd
from {{ ref('int_payments_valued') }}
where refunded_at_sgt is not null
