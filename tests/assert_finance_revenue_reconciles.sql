-- Mart revenue must match the Finance report within SGD 1 a month, after the documented explanations.
select *
from {{ ref('rec_revenue_vs_finance') }}
where abs(unexplained_sgd) > 1.00
