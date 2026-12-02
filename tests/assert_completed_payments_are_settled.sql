-- Completed payments must reach a settlement batch.
select payment_id
from {{ ref('fct_payments') }}
where is_completed and settled_at_sgt is null
