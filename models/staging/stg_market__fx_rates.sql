select
    cast(rate_date as date) as rate_date,
    currency,
    sgd_per_unit
from {{ source('raw', 'fx_rates') }}
