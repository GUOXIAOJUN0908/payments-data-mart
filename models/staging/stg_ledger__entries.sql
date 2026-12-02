-- Ledger postings with a signed amount: credits positive, debits negative.
select
    entry_id,
    payment_id,
    account,
    direction,
    amount_sgd,
    case when direction = 'credit' then amount_sgd else -amount_sgd end   as signed_amount_sgd,
    {{ to_sgt('posted_at') }}                                             as posted_at_sgt
from {{ source('raw', 'ledger_entries') }}
