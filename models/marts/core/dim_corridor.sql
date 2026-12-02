-- Payment corridors: where money comes from and goes to, and the currencies on each side.
select distinct
    corridor_code                                         as corridor_key,
    source_country,
    destination_country,
    send_currency,
    receive_currency,
    case
        when source_country = destination_country then 'Domestic'
        when source_country = 'SG'                then 'Outbound'
        else 'Inbound'
    end                                                   as direction,
    source_country || ' to ' || destination_country
        || ' (' || send_currency || '/' || receive_currency || ')' as corridor_name
from {{ ref('stg_gateway__payments') }}
