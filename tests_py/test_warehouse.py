"""The warehouse catches every planted issue, and the numbers tie out."""
import re

import pytest

from dashboard import build


def test_dbt_build_and_all_dbt_tests_pass(built):
    r = built["dbt"]
    assert r.success
    statuses = {str(x.status) for x in r.result.results}
    assert statuses <= {"success", "pass"}


def test_retries_are_removed(built):
    n = built["q"]("select count(*) as n from staging.stg_gateway__payments").n[0]
    raw = built["q"]("select count(*) as n from raw.gateway_payments").n[0]
    assert n == built["truth"]["payments"]
    assert raw - n == built["truth"]["duplicate_rows"]


def test_ledger_break_is_found_exactly(built):
    r = built["q"]("select payment_id, issue from reconciliation.rec_payments_vs_ledger")
    assert set(r.payment_id) == set(built["truth"]["ledger_break_payments"])
    assert set(r.issue) == {"missing_in_ledger"}


def test_every_finance_difference_is_explained(built):
    rec = built["q"]("select * from reconciliation.rec_revenue_vs_finance")
    assert rec.unexplained_sgd.abs().max() <= 1.0
    diff = rec[rec.difference_sgd.abs() > 1]
    assert set(diff.month) <= {"2025-12", "2026-05", "2026-06"}
    mj = built["truth"]["manual_journal"]
    row = rec[(rec.month == mj["month"]) & (rec["product"] == mj["product"])].iloc[0]
    assert row.explained_by_manual_journals_sgd == pytest.approx(mj["amount_sgd"])


def test_type2_dimension_attributes_payments_to_the_rating_at_the_time(built):
    q = built["q"]
    versions = q("select merchant_id, count(*) as n from marts.dim_merchant group by 1")
    rerated = set(built["truth"]["rerated_to_high"])
    assert (versions.set_index("merchant_id").n.loc[sorted(rerated)] >= 2).all()
    at_time = q("""select sum(f.gmv_sgd) as g from marts.fct_payments f join marts.dim_merchant m using (merchant_sk)
                   where m.risk_rating = 'high'""").g[0]
    current = q("""select sum(f.gmv_sgd) as g from marts.fct_payments f join marts.dim_merchant m
                   on m.merchant_id = f.merchant_id and m.is_current where m.risk_rating = 'high'""").g[0]
    assert current > 1.3 * at_time


def test_corridor_findings(built):
    c = built["q"]("select * from marts.mart_corridor_monthly")
    ind = c[c.corridor_key == "SG-IN"]
    assert ind[ind.month >= "2026-07"].median_settlement_hours.mean() > 2.5 * ind[ind.month <= "2026-06"].median_settlement_hours.mean()
    ph = c[c.corridor_key == "SG-PH"]
    before, after = ph[ph.month <= "2026-03"], ph[ph.month >= "2026-04"]
    assert before.net_revenue_sgd.sum() / before.gmv_sgd.sum() - after.net_revenue_sgd.sum() / after.gmv_sgd.sum() > 0.005


def test_take_rate_is_recomputed_not_averaged(built):
    q = built["q"]
    k = q("select month, take_rate from marts.mart_kpis_monthly order by month").set_index("month").take_rate
    f = q("""select month, sum(net_revenue_sgd) / sum(gmv_sgd) as tr from marts.mart_finance_monthly
             group by month order by month""").set_index("month").tr
    assert k.to_numpy() == pytest.approx(f.to_numpy())


def test_utc_months_would_not_tie_to_finance(built):
    """Reporting by UTC month instead of Singapore month moves revenue between months."""
    q = built["q"]
    by_utc = q("""select strftime(completed_at_sgt - interval 8 hour, '%Y-%m') as month, sum(net_revenue_sgd) as r
                  from marts.fct_payments where is_completed group by 1""").set_index("month").r
    by_sgt = q("""select strftime(completed_at_sgt, '%Y-%m') as month, sum(net_revenue_sgd) as r
                  from marts.fct_payments where is_completed group by 1""").set_index("month").r
    common = by_sgt.index.intersection(by_utc.index)[1:]
    assert (by_utc[common] - by_sgt[common]).abs().max() > 1.0


def test_dashboard_has_no_unfilled_numbers(built):
    d = build.load(built["con"])
    text = (build.REPORTS / "dashboard_template.md").read_text(encoding="utf-8").format_map(build.context(d))
    assert "{" not in text and "}" not in text
    assert not re.search(r"\bnan\b", text, re.IGNORECASE)
