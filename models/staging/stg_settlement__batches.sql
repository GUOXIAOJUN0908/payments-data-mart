select
    settlement_id,
    merchant_id,
    currency,
    payments                   as payments_in_batch,
    {{ to_sgt('settled_at') }} as settled_at_sgt
from {{ source('raw', 'settlement_batches') }}
