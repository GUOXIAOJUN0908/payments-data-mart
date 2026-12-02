select
    alert_id,
    payment_id,
    rule,
    status                     as alert_status,
    {{ to_sgt('created_at') }} as created_at_sgt
from {{ source('raw', 'kyt_alerts') }}
