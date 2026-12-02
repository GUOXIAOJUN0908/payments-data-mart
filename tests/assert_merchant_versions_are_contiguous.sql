-- Type 2 dimension: each merchant's versions must follow one another with no gap or overlap.
select *
from (
    select
        merchant_id,
        version,
        valid_to,
        lead(valid_from) over (partition by merchant_id order by version) as next_valid_from
    from {{ ref('dim_merchant') }}
)
where next_valid_from is not null and next_valid_from <> valid_to
