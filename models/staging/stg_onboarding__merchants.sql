select
    merchant_id,
    legal_name,
    industry,
    upper(country)               as country,          -- DQ-004: some codes captured in lower case
    cast(onboarded_at as date)   as onboarded_date,
    status                       as merchant_status
from {{ source('raw', 'onboarding_merchants') }}
