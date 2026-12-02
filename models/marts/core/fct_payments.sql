-- Grain: one row per payment. An accumulating snapshot of the payment's life: created, completed, settled,
-- refunded. The merchant key points to the merchant version (risk rating) in force when the payment was made.
with settlement as (
    select i.payment_id, b.settlement_id, b.settled_at_sgt
    from {{ ref('stg_settlement__items') }} as i
    join {{ ref('stg_settlement__batches') }} as b using (settlement_id)
),

alerts as (
    select
        payment_id,
        count(*)                                     as kyt_alerts,
        count(*) filter (where alert_status = 'escalated') as kyt_alerts_escalated
    from {{ ref('stg_kyt__alerts') }}
    group by payment_id
)

select
    p.payment_id,
    p.payment_date                                                  as date_key,
    m.merchant_sk,
    p.merchant_id,
    p.corridor_code                                                 as corridor_key,
    p.product,
    p.status,
    p.status in ('succeeded', 'refunded')                           as is_completed,
    p.status = 'refunded'                                           as is_refunded,
    p.created_at_sgt,
    p.completed_at_sgt,
    s.settled_at_sgt,
    p.refunded_at_sgt,
    s.settlement_id,
    case when p.completed_at_sgt is not null then p.gmv_sgd else 0 end          as gmv_sgd,
    case when p.completed_at_sgt is not null then p.fee_amount_sgd else 0 end   as fee_revenue_sgd,
    case when p.completed_at_sgt is not null then p.fx_revenue_sgd else 0 end   as fx_revenue_sgd,
    case when p.completed_at_sgt is not null then p.fee_amount_sgd + p.fx_revenue_sgd else 0 end
                                                                    as net_revenue_sgd,
    date_diff('minute', p.completed_at_sgt, s.settled_at_sgt) / 60.0 as settlement_hours,
    coalesce(a.kyt_alerts, 0)                                       as kyt_alerts,
    coalesce(a.kyt_alerts_escalated, 0)                             as kyt_alerts_escalated
from {{ ref('int_payments_valued') }} as p
left join {{ ref('dim_merchant') }} as m
    on  m.merchant_id = p.merchant_id
    and p.created_at_sgt >= m.valid_from
    and p.created_at_sgt <  m.valid_to
left join settlement as s using (payment_id)
left join alerts as a using (payment_id)
