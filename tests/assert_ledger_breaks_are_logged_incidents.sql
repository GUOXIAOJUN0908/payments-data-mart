-- Every payment missing from the ledger must fall inside a logged ledger incident.
select r.*
from {{ ref('rec_payments_vs_ledger') }} as r
left join {{ ref('data_quality_incidents') }} as i
    on  i.source_system = 'ledger'
    and r.completed_date between cast(i.start_date as date) and cast(i.end_date as date)
where i.incident_id is null
