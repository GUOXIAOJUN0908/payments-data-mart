select
    merchant_id,
    coalesce(bd_owner, 'Unassigned') as bd_owner,     -- DQ-005
    segment,
    region
from {{ source('raw', 'crm_accounts') }}
