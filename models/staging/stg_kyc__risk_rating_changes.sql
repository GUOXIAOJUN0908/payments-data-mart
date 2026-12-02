-- Already in Singapore time in the KYC system.
select
    merchant_id,
    risk_rating,
    changed_at as changed_at_sgt
from {{ source('raw', 'kyc_risk_rating_changes') }}
