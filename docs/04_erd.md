# Entity relationship diagram and lineage

## Star schema

```mermaid
erDiagram
    dim_date ||--o{ fct_payments : "date_key"
    dim_merchant ||--o{ fct_payments : "merchant_sk (version at payment time)"
    dim_corridor ||--o{ fct_payments : "corridor_key"
    dim_date ||--o{ fct_merchant_monthly : "month"
    dim_merchant ||--o{ fct_merchant_monthly : "merchant_id"

    dim_date {
        date date_day PK
        text month
        int quarter
        bool is_weekend
    }
    dim_merchant {
        text merchant_sk PK
        text merchant_id
        text risk_rating "type 2"
        timestamp valid_from
        timestamp valid_to
        bool is_current
        text segment "type 1"
        text bd_owner "type 1"
    }
    dim_corridor {
        text corridor_key PK
        text source_country
        text destination_country
        text send_currency
        text receive_currency
        text direction
    }
    fct_payments {
        text payment_id PK
        date date_key FK
        text merchant_sk FK
        text corridor_key FK
        decimal gmv_sgd
        decimal net_revenue_sgd
        decimal settlement_hours
        int kyt_alerts
    }
    fct_merchant_monthly {
        text merchant_id FK
        text month FK
        int completed_payments
        decimal gmv_sgd
        bool is_active
    }
```

## Lineage

```mermaid
flowchart LR
    subgraph Sources
        GW[gateway_payments]
        LED[ledger_entries]
        ONB[onboarding_merchants]
        KYC[kyc_risk_rating_changes]
        KYT[kyt_alerts]
        SET[settlement_batches / items]
        CRM[crm_accounts]
        FX[fx_rates]
        FIN[finance_monthly_revenue]
    end
    GW --> stg_pay[stg_gateway__payments]
    FX --> int_fx[int_fx_rates_daily]
    stg_pay --> int_val[int_payments_valued]
    int_fx --> int_val
    KYC --> int_risk[int_merchant_risk_history]
    int_risk --> dim_m[dim_merchant]
    ONB --> dim_m
    CRM --> dim_m
    stg_pay --> dim_c[dim_corridor]
    int_val --> fct[fct_payments]
    dim_m --> fct
    SET --> fct
    KYT --> fct
    int_val --> ev[int_revenue_events]
    ev --> mfm[mart_finance_monthly]
    fct --> kpi[mart_kpis_monthly]
    mfm --> kpi
    fct --> cor[mart_corridor_monthly]
    dim_c --> cor
    fct --> rpl[rec_payments_vs_ledger]
    LED --> rpl
    mfm --> rrf[rec_revenue_vs_finance]
    FIN --> rrf
    rpl --> rrf
```

The full column-level lineage is in the dbt docs site (`dbt docs generate`).
