"""Simulated source systems of a fictional Singapore payment institution, Harbourline Pay.

Writes raw tables into data/warehouse.duckdb (schema `raw`), the way they would land from each system:

    gateway_payments          payment gateway: one row per payment event, timestamps in UTC, with retries
    ledger_entries            core ledger: double-entry postings in SGD, timestamps in UTC
    onboarding_merchants      merchant onboarding: current merchant record
    kyc_risk_rating_changes   KYC system: every risk rating a merchant has had, with the date it changed
    kyt_alerts                transaction monitoring (KYT) alerts
    settlement_batches        settlement system: one row per payout batch
    settlement_items          settlement system: which payments are in which batch
    crm_accounts              CRM: business development owner and segment (current values only)
    fx_rates                  market data: mid rates in SGD per unit, business days only
    finance_monthly_revenue   Finance team's monthly revenue report, from the ledger plus manual journals

Planted so the models and tests can be checked against a known truth:

1. Gateway retries: some payments appear twice, first as `pending` and then with their final status.
2. FX rates are missing on weekends and on 1 Jan 2026.
3. Ledger break: payments completed 12 to 14 May 2026 (SGT) were never posted to the ledger.
4. Finance booked a manual rebate accrual in Dec 2025 that has no payment behind it.
5. Some merchants were re-rated to high risk in Jun 2026 after a rise in KYT alerts.
6. SG to Philippines payouts: FX margin cut from 1.2% to 0.6% on 1 Apr 2026.
7. SG to India payouts: settlement slowed from about 1 day to about 3 days from 1 Jul 2026.
8. Gateway timestamps are UTC, Finance reports by Singapore month, so month totals differ if UTC is used.
"""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

SEED = 20261203
ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "warehouse.duckdb"
TRUTH = ROOT / "data" / "truth.json"
START, END = pd.Timestamp("2025-10-01"), pd.Timestamp("2026-09-30")     # Singapore dates, inclusive
DAYS = pd.date_range(START, END, freq="D")
SGT = pd.Timedelta(hours=8)

BASE_RATE = {"CNY": 0.185, "MYR": 0.29, "IDR": 0.0000835, "PHP": 0.0235, "INR": 0.0157, "HKD": 0.172, "USD": 1.34}
PAYOUT = {   # destination: currency, share of payouts, FX margin, settlement hours
    "CN": ("CNY", 0.30, 0.008, 6), "MY": ("MYR", 0.15, 0.006, 4), "ID": ("IDR", 0.12, 0.010, 24),
    "PH": ("PHP", 0.13, 0.012, 12), "IN": ("INR", 0.12, 0.010, 24), "HK": ("HKD", 0.10, 0.005, 4),
    "US": ("USD", 0.08, 0.005, 24),
}
PH_PRICE_CUT, PH_MARGIN_AFTER = pd.Timestamp("2026-04-01"), 0.006
IN_DELAY_FROM, IN_HOURS_AFTER = pd.Timestamp("2026-07-01"), 72
LEDGER_BREAK = (pd.Timestamp("2026-05-12"), pd.Timestamp("2026-05-14"))
CN_SG_MARGIN = 0.008
INDUSTRIES = {"acquiring": ["Retail", "Food & beverage", "Travel", "Education", "E-commerce"],
              "payout": ["Trading", "Logistics", "Marketplace sellers", "Education agents"]}


def _merchants(rng):
    n_acq, n_pay = 280, 120
    n = n_acq + n_pay
    product = np.array(["acquiring"] * n_acq + ["payout"] * n_pay)
    during = rng.random(n) < 0.25
    before = pd.to_datetime(rng.integers(pd.Timestamp("2019-01-01").value // 10**9,
                                         pd.Timestamp("2025-09-30").value // 10**9, n), unit="s").normalize()
    within = START + pd.to_timedelta(rng.integers(0, len(DAYS) - 30, n), unit="D")
    onboarded = np.where(during, within, before)
    enterprise = rng.random(n) < 0.15
    industry = [rng.choice(INDUSTRIES[p]) for p in product]
    country = np.where(rng.random(n) < 0.01, "sg", "SG")          # a few lower-case codes from the old form
    m = pd.DataFrame({
        "merchant_id": [f"M{i:04d}" for i in range(1, n + 1)],
        "legal_name": [f"Merchant {i:04d} Pte Ltd" for i in range(1, n + 1)],
        "product": product, "industry": industry, "country": country,
        "onboarded_at": pd.to_datetime(onboarded), "status": "active", "enterprise": enterprise,
    })

    # Risk ratings: initial rating at onboarding, then re-ratings during the year.
    initial = rng.choice(["low", "medium", "high"], n, p=[0.6, 0.3, 0.1])
    changes = [pd.DataFrame({"merchant_id": m.merchant_id, "risk_rating": initial, "changed_at": m.onboarded_at})]
    eligible = np.flatnonzero((initial != "high") & (m.onboarded_at < pd.Timestamp("2026-03-01")))
    up = rng.choice(eligible, 30, replace=False, p=np.where(product[eligible] == "payout", 3, 1) / np.where(product[eligible] == "payout", 3, 1).sum())
    up_at = pd.Timestamp("2026-06-01") + pd.to_timedelta(rng.integers(0, 29, 30), unit="D")
    changes.append(pd.DataFrame({"merchant_id": m.merchant_id.iloc[up].values, "risk_rating": "high", "changed_at": up_at}))
    down = rng.choice(np.flatnonzero(initial == "high"), 10, replace=False)
    down_at = pd.Timestamp("2026-02-01") + pd.to_timedelta(rng.integers(0, 27, 10), unit="D")
    changes.append(pd.DataFrame({"merchant_id": m.merchant_id.iloc[down].values, "risk_rating": "medium",
                                 "changed_at": down_at}))
    ratings = pd.concat(changes, ignore_index=True)
    ratings["changed_at"] = ratings.changed_at + pd.to_timedelta(rng.integers(9, 18, len(ratings)), unit="h")

    owners = [f"BD-{i:02d}" for i in range(1, 7)]
    crm = pd.DataFrame({"merchant_id": m.merchant_id,
                        "bd_owner": rng.choice(owners, n),
                        "segment": np.where(enterprise, "Enterprise", "SME"),
                        "region": "Singapore"})
    crm.loc[rng.random(n) < 0.03, "bd_owner"] = None                # unassigned accounts
    return m, ratings, crm, set(m.merchant_id.iloc[up]), set(m.merchant_id.iloc[down])


def _fx(rng):
    rows = []
    for ccy, base in BASE_RATE.items():
        walk = base * np.exp(np.cumsum(rng.normal(0, 0.003, len(DAYS))))
        rows.append(pd.DataFrame({"rate_date": DAYS, "currency": ccy, "sgd_per_unit": walk}))
    fx = pd.concat(rows, ignore_index=True)
    published = (fx.rate_date.dt.dayofweek < 5) & (fx.rate_date != pd.Timestamp("2026-01-01"))
    # Payments use the latest published rate, as the warehouse will after filling the gaps.
    fx["sgd_per_unit"] = fx.sgd_per_unit.where(published).groupby(fx.currency).ffill()
    fx["sgd_per_unit"] = fx.sgd_per_unit.round(8)
    return fx, fx[published].reset_index(drop=True)


def _payments(rng, m, rerated, fx_full):
    n_days = len(DAYS)
    enterprise = m.enterprise.to_numpy()
    acq = m["product"].to_numpy() == "acquiring"
    rate = np.where(acq, rng.lognormal(np.log(2.2), 0.6, len(m)), rng.lognormal(np.log(0.7), 0.6, len(m)))
    rate *= np.where(enterprise, 3.5, 1.0)
    growth = 1.02 ** (np.arange(n_days) / 30.4)
    lam = rate[:, None] * growth[None, :]
    lam *= (DAYS.values[None, :] >= m.onboarded_at.values[:, None].astype("datetime64[D]"))
    counts = rng.poisson(lam)
    mi, di = np.nonzero(counts)
    reps = counts[mi, di]
    mi, di = np.repeat(mi, reps), np.repeat(di, reps)
    n = len(mi)
    day = DAYS[di]

    # Time of day in Singapore: mostly daytime, some overnight (these fall on the previous UTC date).
    hours = np.where(rng.random(n) < 0.12, rng.uniform(0, 8, n), 8 + 15.9 * rng.beta(2, 2, n))
    created_sgt = day + pd.to_timedelta(hours * 3600, unit="s").round("s")
    p = pd.DataFrame({"merchant_idx": mi, "payment_date": day, "created_at": created_sgt - SGT})
    p["merchant_id"] = m.merchant_id.to_numpy()[mi]
    p["product"] = m["product"].to_numpy()[mi]
    ent = enterprise[mi]
    is_acq = p["product"].to_numpy() == "acquiring"

    # Corridors.
    dest = np.array(list(PAYOUT))
    w = np.array([v[1] for v in PAYOUT.values()])
    payout_dest = rng.choice(dest, n, p=w / w.sum())
    inbound_cn = is_acq & (rng.random(n) < 0.2)
    p["source_country"] = np.where(inbound_cn, "CN", "SG")
    p["destination_country"] = np.where(is_acq, "SG", payout_dest)
    p["send_currency"] = np.where(inbound_cn, "CNY", "SGD")
    p["receive_currency"] = np.where(is_acq, "SGD", [PAYOUT[d][0] for d in payout_dest])

    rates = fx_full.pivot(index="rate_date", columns="currency", values="sgd_per_unit")
    rates["SGD"] = 1.0

    def mid(ccy):
        return rates.to_numpy()[rates.index.get_indexer(day), [list(rates.columns).index(c) for c in ccy]]

    send_mid, recv_mid = mid(p.send_currency), mid(p.receive_currency)

    # Amounts. Acquiring: the merchant receives A in SGD. Payout: the sender pays S in SGD.
    a = np.where(inbound_cn, rng.lognormal(np.log(120), 0.8, n), rng.lognormal(np.log(45), 0.8, n))
    s = rng.lognormal(np.log(2_500), 1.0, n)
    margin = np.array([PAYOUT[d][2] for d in payout_dest])
    margin = np.where((payout_dest == "PH") & (day >= PH_PRICE_CUT), PH_MARGIN_AFTER, margin)
    send = np.where(is_acq, np.where(inbound_cn, a * (1 + CN_SG_MARGIN) / send_mid, a), s)
    receive = np.where(is_acq, a, s * (1 - margin) / recv_mid)
    mdr = np.where(ent, 0.012, 0.018) + np.where(inbound_cn, 0.004, 0)
    fee = np.where(is_acq, a * mdr, np.where(ent, 3 + 0.0015 * s, 5 + 0.002 * s))
    p["send_amount"] = send.round(2)
    p["receive_amount"] = receive.round(2)
    p["fee_amount"] = fee.round(2)
    p["fee_currency"] = "SGD"

    status = np.where(rng.random(n) < np.where(is_acq, 0.03, 0.025), "failed", "succeeded")
    refunded = is_acq & (status == "succeeded") & (rng.random(n) < 0.01)
    completed = p.created_at + pd.to_timedelta(rng.integers(1, 120, n), unit="s")
    refund_at = completed + pd.to_timedelta(rng.integers(1, 21, n), unit="D")
    refunded &= (refund_at + SGT) <= END + pd.Timedelta(days=1)
    p["status"] = np.where(refunded, "refunded", status)
    p["completed_at"] = completed.where(status == "succeeded")
    p["refunded_at"] = refund_at.where(refunded)
    p["updated_at"] = p.refunded_at.fillna(p.completed_at).fillna(p.created_at + pd.Timedelta(seconds=30))
    p = p.sort_values("created_at", kind="stable").reset_index(drop=True)
    p["payment_id"] = [f"P{i:08d}" for i in range(1, len(p) + 1)]

    # KYT alerts: cross-border payments only. Merchants later re-rated had more alerts in Apr-May 2026.
    xb = (p.source_country != "SG") | (p.destination_country != "SG")
    pr = np.full(len(p), 0.01)
    pr = np.where(p.destination_country == "PH", 0.015, pr)
    flagged_period = p.merchant_id.isin(rerated) & p.payment_date.between("2026-04-01", "2026-05-31")
    pr = np.where(flagged_period, 0.08, pr)
    alert = xb & (rng.random(len(p)) < pr)
    return p, alert


def _settlements(rng, p):
    done = p[p.status.isin(["succeeded", "refunded"])].copy()
    hours = np.select([done.source_country == "CN", done["product"] == "acquiring"], [48, 24],
                      done.destination_country.map({k: v[3] for k, v in PAYOUT.items()}).fillna(24).to_numpy())
    slow = (done.destination_country == "IN") & ((done.completed_at + SGT) >= IN_DELAY_FROM)
    hours = np.where(slow, IN_HOURS_AFTER, hours) * rng.uniform(0.8, 1.25, len(done))
    done["settle_time"] = done.completed_at + pd.to_timedelta(hours * 3600, unit="s").round("s")
    done["settle_day"] = (done.settle_time + SGT).dt.normalize()
    done["corridor"] = done.source_country + "-" + done.destination_country
    keys = ["merchant_id", "corridor", "settle_day"]
    batches = (done.groupby(keys).agg(settled_at=("settle_time", "max"), payments=("payment_id", "size"),
                                      currency=("receive_currency", "first"))
               .reset_index())
    batches["settlement_id"] = [f"S{i:07d}" for i in range(1, len(batches) + 1)]
    items = done.merge(batches[keys + ["settlement_id"]], on=keys)[["settlement_id", "payment_id"]]
    return batches[["settlement_id", "merchant_id", "currency", "settled_at", "payments"]], items


def _ledger(p, fx_full):
    rates = fx_full.pivot(index="rate_date", columns="currency", values="sgd_per_unit")
    rates["SGD"] = 1.0
    cols = list(rates.columns)
    day = p.payment_date
    send_mid = rates.to_numpy()[rates.index.get_indexer(day), [cols.index(c) for c in p.send_currency]]
    recv_mid = rates.to_numpy()[rates.index.get_indexer(day), [cols.index(c) for c in p.receive_currency]]
    gmv = (p.send_amount * send_mid).round(2)
    fx_rev = np.where(p["product"] == "payout", gmv - p.receive_amount * recv_mid,
                      np.where(p.source_country == "CN", gmv - p.receive_amount, 0.0)).round(2)
    d = p.assign(gmv=gmv, fx=fx_rev, net_payable=(gmv - p.fee_amount - fx_rev).round(2))
    completed = d[d.status.isin(["succeeded", "refunded"])]
    sgt_day = (completed.completed_at + SGT).dt.normalize()
    broken = completed[sgt_day.between(*LEDGER_BREAK)]
    posted = completed[~completed.payment_id.isin(broken.payment_id)]

    def entries(df, when, sign):
        parts = [("cash_clearing", "debit", df.gmv), ("fee_revenue", "credit", df.fee_amount),
                 ("fx_revenue", "credit", df.fx), ("counterparty_payable", "credit", df.net_payable)]
        out = []
        for account, side, amount in parts:
            keep = amount != 0
            if sign < 0:
                side = "credit" if side == "debit" else "debit"
            out.append(pd.DataFrame({"payment_id": df.payment_id[keep], "account": account, "direction": side,
                                     "amount_sgd": amount[keep], "posted_at": df[when][keep]}))
        return out

    refunds = posted[posted.status == "refunded"]
    led = pd.concat(entries(posted, "completed_at", 1) + entries(refunds, "refunded_at", -1), ignore_index=True)
    led = led.sort_values(["posted_at", "payment_id"], kind="stable").reset_index(drop=True)
    led.insert(0, "entry_id", np.arange(1, len(led) + 1))
    return led, d, broken.payment_id.tolist()


def _finance(ledger, p):
    led = ledger.merge(p[["payment_id", "product"]], on="payment_id")
    led["month"] = (led.posted_at + SGT).dt.strftime("%Y-%m")
    led["signed"] = np.where(led.direction == "credit", led.amount_sgd, -led.amount_sgd)
    rev = led[led.account.isin(["fee_revenue", "fx_revenue"])]
    fin = rev.pivot_table(index=["month", "product"], columns="account", values="signed", aggfunc="sum").reset_index()
    fin.columns.name = None
    fin = fin.rename(columns={"fee_revenue": "fee_revenue_sgd", "fx_revenue": "fx_revenue_sgd"}).fillna(0)
    # Finance's manual journal: annual volume rebate accrual (see seeds/finance_manual_journals.csv).
    hit = (fin.month == "2025-12") & (fin["product"] == "payout")
    fin.loc[hit, "fee_revenue_sgd"] += 1_250.00
    fin["net_revenue_sgd"] = fin.fee_revenue_sgd + fin.fx_revenue_sgd
    return fin.round(2)


def generate(seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    m, ratings, crm, rerated, downgraded = _merchants(rng)
    fx_full, fx_published = _fx(rng)
    p, alert = _payments(rng, m, rerated, fx_full)
    batches, items = _settlements(rng, p)
    ledger, valued, broken = _ledger(p, fx_full)
    finance = _finance(ledger, valued)

    alerts = p[alert][["payment_id", "created_at"]].copy()
    alerts["created_at"] = alerts.created_at + pd.to_timedelta(rng.integers(60, 7200, len(alerts)), unit="s")
    alerts["rule"] = rng.choice(["velocity", "high_risk_corridor", "amount_threshold", "structuring"], len(alerts))
    alerts["status"] = rng.choice(["closed_false_positive", "escalated", "open"], len(alerts), p=[0.9, 0.08, 0.02])
    alerts.insert(0, "alert_id", [f"A{i:06d}" for i in range(1, len(alerts) + 1)])

    gateway = p[["payment_id", "merchant_id", "product", "source_country", "destination_country", "send_currency",
                 "send_amount", "receive_currency", "receive_amount", "fee_amount", "fee_currency", "status",
                 "created_at", "completed_at", "refunded_at", "updated_at"]]
    # Planted 1: retries. The first attempt was logged as pending, then the final status.
    dup = gateway.sample(frac=0.004, random_state=seed).copy()
    dup["status"], dup["completed_at"], dup["refunded_at"] = "pending", pd.NaT, pd.NaT
    dup["updated_at"] = dup.created_at + pd.Timedelta(seconds=1)
    gateway = pd.concat([gateway, dup]).sort_values(["created_at", "updated_at"], kind="stable")

    merchants = m.drop(columns=["product", "enterprise"])
    tables = {
        "gateway_payments": gateway.reset_index(drop=True),
        "ledger_entries": ledger,
        "onboarding_merchants": merchants,
        "kyc_risk_rating_changes": ratings.sort_values(["merchant_id", "changed_at"]).reset_index(drop=True),
        "kyt_alerts": alerts,
        "settlement_batches": batches,
        "settlement_items": items,
        "crm_accounts": crm,
        "fx_rates": fx_published,
        "finance_monthly_revenue": finance,
    }
    truth = {
        "payments": int(len(p)),
        "duplicate_rows": int(len(dup)),
        "ledger_break_payments": sorted(broken),
        "rerated_to_high": sorted(rerated),
        "downgraded": sorted(downgraded),
        "manual_journal": {"month": "2025-12", "product": "payout", "amount_sgd": 1250.00},
    }
    return {"tables": tables, "truth": truth}


def write(out: dict, db: Path = DB) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        db.unlink()
    con = duckdb.connect(str(db))
    con.execute("CREATE SCHEMA raw")
    for name, df in out["tables"].items():
        df = df.copy()
        for col in df.select_dtypes(include=["datetime64[ns]"]).columns:
            df[col] = df[col].astype("datetime64[us]")      # land as TIMESTAMP (microseconds), like most sources
        con.register("df", df)
        con.execute(f"CREATE TABLE raw.{name} AS SELECT * FROM df")
        con.unregister("df")
    con.close()
    TRUTH.write_text(json.dumps(out["truth"], indent=2))


if __name__ == "__main__":
    import time
    t0 = time.time()
    out = generate()
    write(out)
    for k, v in out["tables"].items():
        print(f"raw.{k:26s} {len(v):>10,} rows")
    print(f"written to {DB.relative_to(ROOT)} in {time.time() - t0:.1f}s")
