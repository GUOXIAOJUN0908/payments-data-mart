-- One rate per currency per calendar day: the latest rate published on or before that day (DQ-002).
with days as (
    select cast(d as date) as rate_date
    from range(timestamp '{{ var("start_date") }}', timestamp '{{ var("end_date") }}' + interval 1 day, interval 1 day) as t(d)
),

currencies as (
    select distinct currency from {{ ref('stg_market__fx_rates') }}
),

spine as (
    select days.rate_date, currencies.currency
    from days
    cross join currencies
)

select
    spine.rate_date,
    spine.currency,
    last_value(r.sgd_per_unit ignore nulls) over (
        partition by spine.currency order by spine.rate_date
        rows between unbounded preceding and current row
    )                                   as sgd_per_unit,
    r.sgd_per_unit is null              as is_carried_forward
from spine
left join {{ ref('stg_market__fx_rates') }} as r
    on r.rate_date = spine.rate_date and r.currency = spine.currency

union all

select rate_date, 'SGD', 1.0, false from days
