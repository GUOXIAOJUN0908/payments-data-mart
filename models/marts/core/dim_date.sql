-- Calendar dimension, one row per Singapore calendar day.
select
    cast(d as date)                       as date_day,
    strftime(d, '%Y-%m')                  as month,
    year(d)                               as year,
    quarter(d)                            as quarter,
    strftime(d, '%a')                     as day_name,
    isodow(d) >= 6                        as is_weekend
from range(timestamp '{{ var("start_date") }}', timestamp '{{ var("end_date") }}' + interval 1 day, interval 1 day) as t(d)
