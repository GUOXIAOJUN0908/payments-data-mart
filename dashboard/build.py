"""Build the Finance dashboard page from the marts.

    python -m dashboard.build   ->  reports/finance_dashboard.md, reports/figures/*.png

Every number on the page is read from the dbt marts and filled into reports/dashboard_template.md.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from dashboard import charts

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "warehouse.duckdb"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
NAMES = {"SG-SG": "SG domestic", "CN-SG": "CN to SG", "SG-CN": "SG to CN", "SG-MY": "SG to MY", "SG-ID": "SG to ID",
         "SG-PH": "SG to PH", "SG-IN": "SG to IN", "SG-HK": "SG to HK", "SG-US": "SG to US"}


def pct(v, d=1):
    return f"{v * 100:.{d}f}%"


def sgd(v):
    a = abs(v)
    s = "-" if v < 0 and a >= 0.5 else ""
    if a >= 1e6:
        return f"{s}SGD {a / 1e6:.1f}m"
    if a >= 1e4:
        return f"{s}SGD {a / 1e3:.1f}k"
    return f"{s}SGD {a:,.0f}"


def pts(diff, d=2):
    v = round(diff * 100, d)
    return f"{v:+.{d}f} pts" if v else f"{0:.{d}f} pts"


def table(header, rows, align=None):
    align = align or ["---"] * len(header)
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "|".join(align) + "|"]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def load(con) -> dict:
    q = lambda s: con.execute(s).df()  # noqa: E731
    d = {
        "kpis": q("select * from marts.mart_kpis_monthly order by month"),
        "corridor": q("select * from marts.mart_corridor_monthly order by month, corridor_key"),
        "rec": q("select * from reconciliation.rec_revenue_vs_finance order by month, product"),
        "breaks": q("""select count(*) as payments, min(completed_date) as first_day, max(completed_date) as last_day
                       from reconciliation.rec_payments_vs_ledger"""),
        "quarters": q("""
            select corridor_key,
                   case when created_at_sgt >= timestamp '2026-07-01' then 'Q3' else 'Q2' end as q,
                   sum(gmv_sgd) as gmv, sum(net_revenue_sgd) as revenue,
                   median(settlement_hours) as tat,
                   1000.0 * sum(kyt_alerts) / count(*) as alerts
            from marts.fct_payments
            where created_at_sgt >= timestamp '2026-04-01'
            group by 1, 2"""),
        "rating": q("""
            select m.risk_rating, 'at_payment' as basis, sum(f.gmv_sgd) as gmv
            from marts.fct_payments f join marts.dim_merchant m using (merchant_sk) group by 1
            union all
            select m.risk_rating, 'current', sum(f.gmv_sgd)
            from marts.fct_payments f join marts.dim_merchant m on m.merchant_id = f.merchant_id and m.is_current
            group by 1"""),
        "utc": q("""
            select strftime(completed_at_sgt, '%Y-%m') as sgt_month,
                   strftime(completed_at_sgt - interval 8 hour, '%Y-%m') as utc_month,
                   sum(net_revenue_sgd) as revenue
            from marts.fct_payments where is_completed group by 1, 2"""),
        "alerts": q("""
            select strftime(created_at_sgt, '%Y-%m') as month,
                   1000.0 * sum(kyt_alerts) / count(*) as rate
            from marts.fct_payments f join marts.dim_merchant m on m.merchant_id = f.merchant_id and m.is_current
            where m.version > 1 and m.risk_rating = 'high' and corridor_key <> 'SG-SG'
            group by 1 order by 1"""),
    }
    return d


def context(d: dict) -> dict:
    k, c = d["kpis"], d["corridor"]
    first, last = k.iloc[0], k.iloc[-1]
    h1 = k[k.month <= "2026-03"]
    h2 = k[k.month >= "2026-04"]

    # Corridor scorecard: Q3 2026 vs Q2 2026.
    qt = d["quarters"].pivot(index="corridor_key", columns="q")
    rows = []
    for key in sorted(qt.index, key=lambda x: -qt.at[x, ("gmv", "Q3")]):
        g2, g3 = qt.at[key, ("gmv", "Q2")], qt.at[key, ("gmv", "Q3")]
        tr2, tr3 = qt.at[key, ("revenue", "Q2")] / g2, qt.at[key, ("revenue", "Q3")] / g3
        t2, t3 = qt.at[key, ("tat", "Q2")], qt.at[key, ("tat", "Q3")]
        flag = " ⚠" if t3 > 1.5 * t2 else ""
        rows.append((NAMES[key], sgd(g3), f"{(g3 / g2 - 1) * 100:+.0f}%", pct(tr3, 2), pts(tr3 - tr2),
                     f"{t3:.0f}h", f"{t2:.0f}h{flag}", f"{qt.at[key, ('alerts', 'Q3')]:.1f}"))
    scorecard = table(["Corridor", "GMV Q3", "vs Q2", "Take rate Q3", "vs Q2", "Median TAT Q3", "Q2", "KYT alerts / 1,000"],
                      rows, ["---"] + ["--:"] * 7)

    ph = c[c.corridor_key == "SG-PH"]
    ph_before, ph_after = ph[ph.month <= "2026-03"], ph[ph.month >= "2026-04"]
    inn = c[c.corridor_key == "SG-IN"]

    r = d["rating"].pivot(index="risk_rating", columns="basis", values="gmv")
    hi_now, hi_then = r.at["high", "current"] / r.current.sum(), r.at["high", "at_payment"] / r.at_payment.sum()

    rec = d["rec"]
    shown = rec[rec.difference_sgd.abs() > 0.5]
    rec_rows = [(row.month, row.product, sgd(row.finance_net_revenue_sgd), sgd(row.mart_net_revenue_sgd),
                 sgd(row.difference_sgd), sgd(row.explained_by_manual_journals_sgd),
                 sgd(row.explained_by_ledger_breaks_sgd), sgd(row.unexplained_sgd)) for row in shown.itertuples()]
    b = d["breaks"].iloc[0]
    may = rec[(rec.month == "2026-05")].explained_by_ledger_breaks_sgd.sum()

    u = d["utc"]
    by_sgt = u.groupby("sgt_month").revenue.sum()
    by_utc = u.groupby("utc_month").revenue.sum()
    gap = (by_utc.reindex(by_sgt.index) - by_sgt).abs()
    gap = gap[gap.index > gap.index.min()]          # first UTC month is partial by construction

    al = d["alerts"].set_index("month").rate
    spring = al.loc["2026-04":"2026-05"].mean()
    rest = al.drop(index=["2026-04", "2026-05"]).loc[:"2026-05"].mean()

    return {
        "period": "Oct 2025 to Sep 2026",
        "gmv_first": sgd(first.gmv_sgd), "gmv_last": sgd(last.gmv_sgd),
        "gmv_growth": f"{(last.gmv_sgd / first.gmv_sgd - 1) * 100:.0f}%",
        "rev_first": sgd(first.net_revenue_sgd), "rev_last": sgd(last.net_revenue_sgd),
        "rev_growth": f"{(last.net_revenue_sgd / first.net_revenue_sgd - 1) * 100:.0f}%",
        "tr_h1": pct(h1.net_revenue_sgd.sum() / h1.gmv_sgd.sum(), 2),
        "tr_h2": pct(h2.net_revenue_sgd.sum() / h2.gmv_sgd.sum(), 2),
        "merchants_first": f"{first.active_merchants:.0f}", "merchants_last": f"{last.active_merchants:.0f}",
        "success": pct(k.success_rate.mean(), 1),
        "kpi_table": table(
            ["KPI", "Oct 2025", "Sep 2026"],
            [("GMV", sgd(first.gmv_sgd), sgd(last.gmv_sgd)),
             ("Net revenue", sgd(first.net_revenue_sgd), sgd(last.net_revenue_sgd)),
             ("Take rate", pct(first.take_rate, 2), pct(last.take_rate, 2)),
             ("Active merchants", f"{first.active_merchants:.0f}", f"{last.active_merchants:.0f}"),
             ("Success rate", pct(first.success_rate), pct(last.success_rate)),
             ("Median settlement (hours)", f"{first.median_settlement_hours:.0f}", f"{last.median_settlement_hours:.0f}"),
             ("KYT alerts per 1,000 cross-border payments", f"{first.kyt_alerts_per_1000_cross_border:.1f}",
              f"{last.kyt_alerts_per_1000_cross_border:.1f}")],
            ["---", "--:", "--:"]),
        "scorecard": scorecard,
        "ph_gmv_change": f"{(ph_after.gmv_sgd.mean() / ph_before.gmv_sgd.mean() - 1) * 100:+.0f}%",
        "ph_rev_change": f"{(ph_after.net_revenue_sgd.mean() / ph_before.net_revenue_sgd.mean() - 1) * 100:+.0f}%",
        "ph_tr_before": pct(ph_before.net_revenue_sgd.sum() / ph_before.gmv_sgd.sum(), 2),
        "ph_tr_after": pct(ph_after.net_revenue_sgd.sum() / ph_after.gmv_sgd.sum(), 2),
        "in_tat_before": f"{inn[inn.month <= '2026-06'].median_settlement_hours.mean():.0f}",
        "in_tat_after": f"{inn[inn.month >= '2026-07'].median_settlement_hours.mean():.0f}",
        "in_p90_after": f"{inn[inn.month >= '2026-07'].p90_settlement_hours.mean():.0f}",
        "hi_then": pct(hi_then), "hi_now": pct(hi_now),
        "hi_overstated": f"{(r.at['high', 'current'] / r.at['high', 'at_payment'] - 1) * 100:.0f}%",
        "alerts_spring": f"{spring:.0f}", "alerts_rest": f"{rest:.0f}",
        "break_payments": f"{int(b.payments):,}", "break_first": str(b.first_day)[:10], "break_last": str(b.last_day)[:10],
        "break_revenue": sgd(-may),
        "rec_table": table(["Month", "Product", "Finance", "Mart", "Difference", "Manual journal", "Ledger break",
                            "Unexplained"], rec_rows, ["---", "---"] + ["--:"] * 6),
        "utc_gap_max": sgd(gap.max()), "utc_gap_month": charts.label(gap.idxmax()),
    }


def main():
    con = duckdb.connect(str(DB))   # same config as dbt's in-process connection
    d = load(con)
    con.close()
    FIGURES.mkdir(parents=True, exist_ok=True)
    charts.kpi_trends(d["kpis"], FIGURES / "kpi_trends.png")
    charts.settlement_by_corridor(d["corridor"], "SG-IN", "SG to IN", FIGURES / "settlement_by_corridor.png")
    charts.corridor_pricing(d["corridor"], "SG-PH", "SG to PH", "2026-04", FIGURES / "ph_pricing.png")
    r = d["rating"].pivot(index="risk_rating", columns="basis", values="gmv")
    charts.risk_rating_gmv(r, FIGURES / "risk_rating_gmv.png")
    text = (REPORTS / "dashboard_template.md").read_text(encoding="utf-8").format_map(context(d))
    (REPORTS / "finance_dashboard.md").write_text(text, encoding="utf-8")
    print(f"Wrote {REPORTS / 'finance_dashboard.md'}")


if __name__ == "__main__":
    main()
