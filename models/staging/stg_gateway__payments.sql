-- One row per payment: the latest event the gateway logged for it (retries first log the payment as pending).
-- A retry and its final event can share the same second, so a final status wins any tie.
-- Timestamps are converted from UTC to Singapore time, which is how Finance reports.
with ranked as (
    select
        *,
        row_number() over (
            partition by payment_id
            order by updated_at desc, case when status = 'pending' then 1 else 0 end
        ) as event_rank
    from {{ source('raw', 'gateway_payments') }}
)

select
    payment_id,
    merchant_id,
    product,
    source_country,
    destination_country,
    source_country || '-' || destination_country          as corridor_code,
    send_currency,
    send_amount,
    receive_currency,
    receive_amount,
    fee_amount                                             as fee_amount_sgd,
    status,
    {{ to_sgt('created_at') }}                             as created_at_sgt,
    {{ to_sgt('completed_at') }}                           as completed_at_sgt,
    {{ to_sgt('refunded_at') }}                            as refunded_at_sgt,
    cast({{ to_sgt('created_at') }} as date)               as payment_date
from ranked
where event_rank = 1
