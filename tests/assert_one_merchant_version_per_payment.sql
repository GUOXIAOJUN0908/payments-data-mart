-- Each payment must match exactly one merchant version.
select p.payment_id, count(*) as versions
from {{ ref('fct_payments') }} as p
join {{ ref('dim_merchant') }} as m
    on  m.merchant_id = p.merchant_id
    and p.created_at_sgt >= m.valid_from
    and p.created_at_sgt <  m.valid_to
group by p.payment_id
having count(*) <> 1
