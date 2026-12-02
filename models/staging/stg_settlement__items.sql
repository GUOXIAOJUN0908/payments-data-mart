select settlement_id, payment_id
from {{ source('raw', 'settlement_items') }}
