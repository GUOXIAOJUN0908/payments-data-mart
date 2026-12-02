-- One row per period in which a merchant held a risk rating (the basis of the type 2 merchant dimension).
-- The first version starts at the beginning of time, so every payment finds a version.
with ordered as (
    select
        merchant_id,
        risk_rating,
        changed_at_sgt,
        row_number() over (partition by merchant_id order by changed_at_sgt) as version,
        lead(changed_at_sgt) over (partition by merchant_id order by changed_at_sgt) as next_change
    from {{ ref('stg_kyc__risk_rating_changes') }}
)

select
    merchant_id,
    risk_rating,
    version,
    case when version = 1 then timestamp '1900-01-01' else changed_at_sgt end   as valid_from,
    coalesce(next_change, timestamp '9999-12-31')                                as valid_to,
    next_change is null                                                          as is_current
from ordered
