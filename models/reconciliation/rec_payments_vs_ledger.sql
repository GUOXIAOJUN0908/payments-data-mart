-- Payment-level reconciliation between the mart and the ledger. Returns only exceptions:
--   missing_in_ledger   completed payment with no ledger postings
--   missing_in_mart     ledger postings for a payment the mart does not have as completed
--   amount_mismatch     GMV, fee or FX revenue differ by more than one cent
with ledger as (
    select
        payment_id,
        sum(amount_sgd) filter (where account = 'cash_clearing' and direction = 'debit')   as gmv_sgd,
        sum(amount_sgd) filter (where account = 'fee_revenue'   and direction = 'credit')  as fee_revenue_sgd,
        coalesce(sum(amount_sgd) filter (where account = 'fx_revenue' and direction = 'credit'), 0) as fx_revenue_sgd
    from {{ ref('stg_ledger__entries') }}
    group by payment_id
),

mart as (
    select payment_id, product, completed_at_sgt, gmv_sgd, fee_revenue_sgd, fx_revenue_sgd, net_revenue_sgd
    from {{ ref('fct_payments') }}
    where is_completed
),

compared as (
    select
        coalesce(m.payment_id, l.payment_id)                 as payment_id,
        m.product,
        cast(m.completed_at_sgt as date)                     as completed_date,
        m.net_revenue_sgd                                    as mart_net_revenue_sgd,
        l.fee_revenue_sgd + l.fx_revenue_sgd                 as ledger_net_revenue_sgd,
        case
            when l.payment_id is null then 'missing_in_ledger'
            when m.payment_id is null then 'missing_in_mart'
            when abs(m.gmv_sgd - l.gmv_sgd) > 0.01
              or abs(m.fee_revenue_sgd - l.fee_revenue_sgd) > 0.01
              or abs(m.fx_revenue_sgd - l.fx_revenue_sgd) > 0.01 then 'amount_mismatch'
        end                                                  as issue
    from mart as m
    full outer join ledger as l using (payment_id)
)

select * from compared where issue is not null
