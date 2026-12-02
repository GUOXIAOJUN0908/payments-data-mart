-- Merchant dimension.
--   Type 2 (history kept, one row per version): risk rating, from the KYC system.
--   Type 1 (overwritten, current value only): legal name, industry, country from onboarding; owner and segment from CRM.
select
    md5(h.merchant_id || '|' || cast(h.version as varchar))   as merchant_sk,
    h.merchant_id,
    m.legal_name,
    m.industry,
    m.country,
    m.onboarded_date,
    c.segment,
    c.bd_owner,
    h.risk_rating,
    h.version,
    h.valid_from,
    h.valid_to,
    h.is_current
from {{ ref('int_merchant_risk_history') }} as h
join {{ ref('stg_onboarding__merchants') }} as m using (merchant_id)
left join {{ ref('stg_crm__accounts') }} as c using (merchant_id)
