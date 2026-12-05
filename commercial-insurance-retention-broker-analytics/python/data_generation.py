"""Synthetic commercial insurance portfolio generator (shared data model v1.0).

Produces a RAW layer of CSV files in data/raw/. Every customer, policy, broker, premium, claim and
transaction is SYNTHETIC. Nothing here is carrier data or an industry statistic.

    python python/data_generation.py            # full-size dataset (~1-2 minutes)
    python python/data_generation.py --small    # ~5% sample for quick tests

The generator is deterministic for a given seed (config/config.json).
Design notes are in docs/methodology.md (section "Simulation design").
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference_data import *  # noqa: F401,F403  (lookup data)
import reference_data as R

ONE_DAY = np.timedelta64(1, "D")


# ------------------------------------------------------------------ helpers
def add_years(arr, n):
    """Add n years to a datetime64[D] array (days are always <= 28 so this is safe)."""
    idx = pd.DatetimeIndex(np.asarray(arr, dtype="datetime64[D]"))
    out = pd.to_datetime(pd.DataFrame({"year": idx.year + n, "month": idx.month, "day": idx.day}))
    return out.to_numpy().astype("datetime64[D]")


def norm_day28(arr):
    idx = pd.DatetimeIndex(np.asarray(arr, dtype="datetime64[D]"))
    out = pd.to_datetime(pd.DataFrame({"year": idx.year, "month": idx.month, "day": np.minimum(idx.day, 28)}))
    return out.to_numpy().astype("datetime64[D]")


def year_of(arr):
    return pd.DatetimeIndex(np.asarray(arr, dtype="datetime64[D]")).year.to_numpy()


def month_start(arr):
    return np.asarray(arr, dtype="datetime64[D]").astype("datetime64[M]").astype("datetime64[D]")


def weighted_choice(rng, items, size):
    names = [i[0] for i in items]
    p = np.array([i[1] for i in items], dtype=float)
    return rng.choice(names, size=size, p=p / p.sum())


def cfg_load(root):
    p = os.path.join(root, "config", "config.json")
    cfg = {"seed": R.SEED, "targets": R.TARGETS}
    if os.path.exists(p):
        with open(p) as f:
            cfg.update(json.load(f))
    return cfg


# ------------------------------------------------------------------ dimensions
def gen_brokers(rng, n):
    idx = rng.choice(len(NAME_A) * len(NAME_B), n, replace=False)
    names = [f"{NAME_A[i // len(NAME_B)]} {NAME_B[i % len(NAME_B)]} {BROKER_SUFFIX[j % len(BROKER_SUFFIX)]}"
             for j, i in enumerate(idx)]
    btype = weighted_choice(rng, BROKER_TYPES, n)
    st_p = np.array([s[4] for s in STATES]) / sum(s[4] for s in STATES)
    hq = np.array([s[0] for s in STATES])[rng.choice(len(STATES), n, p=st_p)]
    w = np.exp(rng.normal(0, 1.15, n))
    w[btype == "National Brokerage"] *= 2.5
    w[btype == "Wholesale / MGA"] *= 1.5
    q = np.exp(rng.normal(0, 0.14, n))            # hidden risk-quality multiplier (NOT stored in data)
    growth = rng.random(n) < 0.05                  # hidden "fast-growth" brokers: big production, worse risk quality
    w[growth] *= 3.0
    q[growth] *= 1.30
    conv = np.clip(np.exp(rng.normal(np.log(0.31), 0.22, n)), 0.12, 0.65)   # hidden quote-to-bind propensity
    rank = (-w).argsort().argsort()
    tier = np.where(rank < n * 0.02, "Platinum", np.where(rank < n * 0.10, "Gold", np.where(rank < n * 0.40, "Silver", "Bronze")))
    appointed = np.where(rng.random(n) < 0.88,
                         np.datetime64("2008-01-01") + rng.integers(0, 4017, n).astype("timedelta64[D]"),
                         np.datetime64("2019-03-01") + rng.integers(0, 1950, n).astype("timedelta64[D]"))
    term = np.full(n, np.datetime64("NaT", "D"), dtype="datetime64[D]")
    t_mask = (rng.random(n) < 0.06) & (appointed < np.datetime64("2019-01-01"))
    term[t_mask] = np.datetime64("2021-01-01") + rng.integers(0, 1400, t_mask.sum()).astype("timedelta64[D]")
    df = pd.DataFrame({
        "broker_id": np.arange(1, n + 1), "broker_name": names, "broker_type": btype, "hq_state": hq,
        "appointment_tier": tier, "appointed_date": appointed, "terminated_date": term,
    })
    hidden = dict(w=w, q=q, conv=conv, reliable=(pd.isna(df.terminated_date) & (appointed < np.datetime64("2019-01-01"))).to_numpy())
    return df, hidden


def gen_customers(rng, n, brokers, bhid):
    ind_w = np.array([i[3] for i in INDUSTRIES], float)
    ind = rng.choice(len(INDUSTRIES), n, p=ind_w / ind_w.sum())
    st_w = np.array([s[4] for s in STATES], float)
    st = rng.choice(len(STATES), n, p=st_w / st_w.sum())
    emp = np.clip(np.round(np.exp(rng.normal(np.log(14), 1.15, n))), 1, 2500).astype(int)
    wage = np.array([i[5] for i in INDUSTRIES])[ind] * np.exp(rng.normal(0, 0.12, n))
    rev_pe = np.array([i[6] for i in INDUSTRIES])[ind] * np.exp(rng.normal(0, 0.25, n))
    veh_pe = np.array([i[7] for i in INDUSTRIES])[ind]
    revenue = np.round(emp * rev_pe, -3)
    payroll = np.round(emp * wage * 0.92, -2)
    vehicles = np.clip(np.round(emp * veh_pe * np.exp(rng.normal(0, .5, n)) + rng.random(n) * 1.5), 1, 400).astype(int)
    tiv = np.clip(np.exp(rng.normal(np.log(900_000) + 0.55 * np.log(emp / 12), 0.6, n)), 100_000, 60_000_000)
    tiv = np.round(tiv, -3)
    yrs = np.clip(np.round(rng.gamma(2.2, 5.0, n)), 0, 80).astype(int)
    # inception date (first policy effective date): growth-skewed over 2019-2024
    yw = np.array([0.08, 0.10, 0.13, 0.18, 0.24, 0.27])
    y = 2019 + rng.choice(6, n, p=yw)
    m = rng.integers(1, 13, n)
    m = np.where(y == 2024, np.minimum(m, 10), m)
    d = rng.integers(1, 29, n)
    d = np.where((y == 2019) & (m == 1), np.maximum(d, 20), d)
    incep = pd.to_datetime(pd.DataFrame({"year": y, "month": m, "day": d})).to_numpy().astype("datetime64[D]")
    # names: unique within industry via sampling without replacement; the industry noun differs across industries
    inames = np.array([INDUSTRY_NOUN[i[0]] for i in INDUSTRIES])[ind]
    names = np.empty(n, object)
    space = len(NAME_A) * len(NAME_B) * len(CUST_SUFFIX)
    for k in range(len(INDUSTRIES)):
        sel = np.where(ind == k)[0]
        pick = rng.choice(space, len(sel), replace=False)
        a_, b_, c_ = pick // (len(NAME_B) * len(CUST_SUFFIX)), (pick // len(CUST_SUFFIX)) % len(NAME_B), pick % len(CUST_SUFFIX)
        for q, i in enumerate(sel):
            names[i] = f"{NAME_A[a_[q]]} {NAME_B[b_[q]]} {inames[i]} {CUST_SUFFIX[c_[q]]}"
        if k == 0:
            c = np.zeros(n, int)
        c[sel] = c_
    # broker of record (prefers a broker headquartered in the customer's state)
    state_codes = np.array([s[0] for s in STATES])
    cbroker = np.zeros(n, int)
    w = bhid["w"]
    allp = w / w.sum()
    in_state = rng.random(n) < 0.65
    for k, code in enumerate(state_codes):
        pool = np.where(brokers.hq_state.to_numpy() == code)[0]
        sel = np.where(in_state & (st == k))[0]
        if len(sel) and len(pool):
            cbroker[sel] = rng.choice(pool, len(sel), p=w[pool] / w[pool].sum())
        rest = np.where(~in_state & (st == k))[0]
        cbroker[rest] = rng.choice(len(w), len(rest), p=allp)
    df = pd.DataFrame({
        "customer_id": np.arange(1, n + 1), "customer_name": names, "industry_id": ind + 1,
        "state_code": state_codes[st], "employee_count": emp, "annual_revenue": revenue,
        "years_in_business": yrs,
        "legal_entity_type": np.array(["Limited Liability Company", "Corporation", "Corporation", "Partnership", "Corporation",
                                       "Corporation", "Corporation", "Sole Proprietorship"])[c],
    })
    hidden = dict(ind=ind, st=st, emp=emp, revenue=revenue, payroll=payroll, vehicles=vehicles, tiv=tiv, incep=incep,
                  broker_idx=cbroker, u=rng.normal(0, 0.45, n))
    return df, hidden


# ------------------------------------------------------------------ policy-term simulation
LEVEL = {p["product_id"]: np.cumprod([1.0] + [1 + r for r in RATE_CHANGE[p["product_id"]][1:]]) for p in PRODUCTS}
PROD = {p["product_id"]: p for p in PRODUCTS}
IND_H = np.array([i[2] for i in INDUSTRIES])
ST_RATE = np.array([s[5] for s in STATES]); ST_FREQ = np.array([s[6] for s in STATES]); ST_SEV = np.array([s[7] for s in STATES])
ST_CODE = np.array([s[0] for s in STATES]); ST_CAT = np.array([s[3] for s in STATES])
SIZE_REF = {1: 12000.0, 2: 2200.0, 3: 5500.0, 4: 5.0, 5: 4500.0}      # median-ish exposure per product (for size scaling)


def _prod_weights(mult):
    pw = np.array([i[4] for i in INDUSTRIES], float) * mult
    return pw / pw.sum(axis=1, keepdims=True)


def calibrate_product_mix(cust_ind, iters=25):
    mult = np.ones(5)
    counts = np.bincount(cust_ind, minlength=len(INDUSTRIES)) / len(cust_ind)
    for _ in range(iters):
        pw = _prod_weights(mult)
        mix = (counts[:, None] * pw).sum(axis=0)
        mult *= (PROD_TARGET_MIX / mix) ** 0.8
    return mult


def simulate_terms(seed, s, cust, chid, bro, bhid, mult, n_extra=3):
    """Simulate policy-term chains. Returns (terms DataFrame, chain-level arrays)."""
    rng = np.random.default_rng(seed)
    n = len(cust)
    pw = _prod_weights(mult)[chid["ind"]]
    rank = np.argsort(-(np.log(pw) + rng.gumbel(size=(n, 5))), axis=1)
    chain_cust = np.tile(np.arange(n), n_extra + 1)
    chain_j = np.repeat(np.arange(n_extra + 1), n)
    prod = rank[chain_cust, chain_j] + 1
    nc = len(chain_cust)
    incep = chid["incep"][chain_cust]
    off = (rng.exponential(260, nc) + 25).astype(int) * chain_j
    start = norm_day28(incep + off.astype("timedelta64[D]"))
    valid = start <= np.datetime64("2024-11-15")
    ind = chid["ind"][chain_cust]
    h = IND_H[ind]
    state = np.where(rng.random(nc) < 0.95, chid["st"][chain_cust], rng.integers(0, len(STATES), nc))
    hz = np.clip((h - 0.4) / 1.6, 0, 1)
    ptier = np.column_stack([0.40 - 0.28 * hz, 0.42 - 0.02 * hz, 0.13 + 0.07 * hz, 0.05 + 0.23 * hz])
    ptier /= ptier.sum(axis=1, keepdims=True)
    tier = (rng.random(nc)[:, None] > np.cumsum(ptier, axis=1)).sum(axis=1).clip(0, 3)
    broker = chid["broker_idx"][chain_cust].copy()
    other = (chain_j > 0) & (rng.random(nc) < 0.15)
    broker[other] = rng.choice(len(bhid["w"]), other.sum(), p=bhid["w"] / bhid["w"].sum())
    bq = bhid["q"][broker]
    emp = chid["emp"][chain_cust]
    sizef = np.clip((emp / 14.0) ** 0.25, 0.6, 2.2)
    expo = np.where(prod == 1, chid["tiv"][chain_cust] / 100, np.where(prod == 2, chid["revenue"][chain_cust] / 1000,
                    np.where(prod == 3, chid["payroll"][chain_cust] / 100, np.where(prod == 4, chid["vehicles"][chain_cust].astype(float),
                    chid["tiv"][chain_cust] * 0.5 / 100))))
    expo = expo * np.exp(rng.normal(0, 0.10, nc))
    expo = np.where(prod == 4, np.maximum(1, np.round(expo)), expo)
    base_rate = np.array([PROD[p]["base_rate"] for p in prod])
    hpr = np.where(prod == 3, 1 + 0.80 * (h - 1), 1 + 0.55 * (h - 1))
    yr0 = year_of(start)
    lvl = np.array([LEVEL[p][min(max(y - 2019, 0), 5)] for p, y in zip(prod, yr0)])
    prem = expo * base_rate * hpr * ST_RATE[state] * TIER_PREM[tier] * lvl * np.exp(rng.normal(0, 0.10, nc))
    u_c = chid["u"][chain_cust]
    cancel_p = np.array([PROD[p]["cancel"] for p in prod]) * (1 + 0.6 * (tier == 3))
    base_logit = np.array([PROD[p]["base_logit"] for p in prod])
    freq_b = np.array([PROD[p]["freq"] for p in prod]); freq_tr = np.array([PROD[p]["freq_trend"] for p in prod])
    expo_rel = np.clip((expo / np.array([SIZE_REF[p] for p in prod])) ** 0.30, 0.55, 2.4)

    active = valid.copy()
    eff = start.copy()
    rows = []
    cat_codes = [c for c in CAT_EVENTS]
    t = 0
    last_rate = np.zeros(nc); last_pc = np.zeros(nc)
    while active.any() and t < 8:
        ix = np.where(active)[0]
        e = eff[ix]
        x = add_years(e, 1)
        tdays = (x - e).astype(int)
        pr = prod[ix]; tr = tier[ix]
        canc = rng.random(len(ix)) < cancel_p[ix]
        cd = e + rng.integers(45, 300, len(ix)).astype("timedelta64[D]")
        canc &= cd <= ASOF
        cov_end = np.where(canc, cd, np.minimum(x, ASOF + ONE_DAY))
        cdays = (cov_end - e).astype(int)
        frac = cdays / tdays
        yr = year_of(e)
        lam = s * freq_b[ix] * (1 + freq_tr[ix]) ** (yr - 2019 + 0.5) * h[ix] ** 0.85 * ST_FREQ[state[ix]] * \
            TIER_FREQ[tr] * sizef[ix] * expo_rel[ix] * bq[ix] * frac
        flag = rng.random(len(ix)) < (1 - np.exp(-lam))
        n_nc = np.where(flag, 1 + rng.poisson(0.8 * lam), 0)
        cat_ev = np.full(len(ix), -1)
        for k, (code, ed, sts, lab, pe) in enumerate(CAT_EVENTS):
            edd = np.datetime64(ed)
            msk = np.isin(pr, [1, 5]) & np.isin(ST_CODE[state[ix]], sts) & (edd >= e) & (edd < cov_end) & (cat_ev < 0)
            hit = msk & (rng.random(len(ix)) < pe * sizef[ix] ** 0.5)
            cat_ev[hit] = k
        cat_hit = cat_ev >= 0
        n_tot = n_nc + cat_hit
        # renewal economics for the NEXT term (computed for every non-cancelled term)
        yr_next = np.clip(year_of(x) - 2019, 0, 5)
        rate = np.array([RATE_CHANGE[p][yn] for p, yn in zip(pr, yr_next)]) + np.where(tr == 3, 0.03, np.where(tr == 0, -0.01, 0.0)) \
            + 0.04 * (n_tot > 0) + rng.normal(0, 0.02, len(ix))
        eg = np.array([EXPOSURE_GROWTH[p][yn] for p, yn in zip(pr, yr_next)]) + rng.normal(0, 0.04, len(ix))
        pc = (1 + rate) * (1 + eg) - 1
        elapsed = (x <= ASOF)
        logit = base_logit[ix] - 3.2 * np.maximum(0, pc - 0.06) - 0.35 * (n_tot > 0) - 0.20 * (n_tot >= 2) + 0.10 * np.minimum(t + 1, 5) \
            + np.array([0.10, 0.0, -0.10, -0.30])[tr] + 0.15 * np.log(sizef[ix]) + u_c[ix] - 0.8 * (bq[ix] - 1) \
            - np.where(np.isin(pr, [1, 4]) & (year_of(x) == 2023), 0.30, 0) - np.where(np.isin(pr, [1, 4]) & (year_of(x) >= 2024), 0.45, 0)
        p_ren = 1 / (1 + np.exp(-logit))
        p_car = 0.012 + 0.05 * (n_nc > 0) + 0.07 * (tr == 3) + 0.03 * (bq[ix] > 1.3) + 0.04 * cat_hit
        carrier = rng.random(len(ix)) < p_car
        renewed = (~carrier) & (rng.random(len(ix)) < p_ren)
        outcome = np.zeros(len(ix), int)       # 0 none/pending, 1 renewed, 2 insured non-renewal, 3 carrier non-renewal
        decided = elapsed & ~canc
        outcome[decided & renewed] = 1
        outcome[decided & ~renewed & carrier] = 3
        outcome[decided & ~renewed & ~carrier] = 2
        rows.append(pd.DataFrame({
            "chain": ix, "t": t, "eff": e, "exp": x, "cov_end": cov_end, "term_days": tdays, "cancelled": canc,
            "cancel_date": np.where(canc, cd, np.datetime64("NaT")), "expo": expo[ix], "prem_raw": prem[ix],
            "rate_chg": last_rate[ix] if t else np.nan, "prem_chg": last_pc[ix] if t else np.nan,
            "n_noncat": n_nc, "cat_hit": cat_hit, "cat_ev": cat_ev, "outcome": outcome,
            "quoted_pc": pc, "quoted_rate": rate, "broker": broker[ix]}))
        cont = outcome == 1
        nxt = ix[cont]
        prem[nxt] = prem[nxt] * (1 + pc[cont]); expo[nxt] = expo[nxt] * (1 + eg[cont])
        expo[nxt] = np.where(prod[nxt] == 4, np.maximum(1, np.round(expo[nxt])), expo[nxt])
        last_rate[nxt] = rate[cont]; last_pc[nxt] = pc[cont]
        eff[nxt] = x[cont]
        active[:] = False
        active[nxt] = True
        t += 1
    terms = pd.concat(rows, ignore_index=True)
    chain = pd.DataFrame({"cust": chain_cust, "j": chain_j, "prod": prod, "tier": tier, "state": state, "start": start,
                          "valid": valid, "ind": ind})
    return terms, chain


def select_chains(terms, chain, target, rng):
    """All first chains (one per customer) + extra chains (in random order) until exactly `target` terms."""
    nterm = terms.groupby("chain").size().reindex(range(len(chain)), fill_value=0).to_numpy()
    first = (chain.j.to_numpy() == 0)
    total = nterm[first].sum()
    if total > target:
        raise RuntimeError(f"first chains alone give {total} terms > target {target}; adjust retention")
    extras = np.where(~first & chain.valid.to_numpy() & (nterm > 0))[0]
    extras = extras[rng.permutation(len(extras))]
    chosen = list(np.where(first)[0])
    for c in extras:
        if total + nterm[c] <= target:
            chosen.append(c); total += nterm[c]
        if total == target:
            break
    if total != target:  # fill remaining gap with the smallest chains
        gap = target - total
        small = [c for c in extras if c not in set(chosen) and nterm[c] <= gap]
        for c in small:
            if nterm[c] <= target - total:
                chosen.append(c); total += nterm[c]
            if total == target:
                break
    if total != target:
        raise RuntimeError(f"could not hit exact policy target ({total} vs {target})")
    return np.array(sorted(chosen))


# ------------------------------------------------------------------ earned premium (shared with database_setup)
def earned_premium_monthly(pol):
    """Pro-rata earned premium by policy-month. `pol` needs: policy_id, effective_date, expiration_date,
    cancellation_date, written_premium. Cent-exact (cumulative rounding) so monthly sums reconcile to policy totals."""
    eff = pd.to_datetime(pol["effective_date"]).to_numpy().astype("datetime64[D]")
    exp = pd.to_datetime(pol["expiration_date"]).to_numpy().astype("datetime64[D]")
    canc = pd.to_datetime(pol["cancellation_date"]).to_numpy().astype("datetime64[D]")
    cov_end = np.where(~np.isnat(canc), canc, np.minimum(exp, ASOF + ONE_DAY))
    wp = np.round(pol["written_premium"].to_numpy(float) * 100).astype(np.int64)
    tdays = (exp - eff).astype(int)
    m0 = eff.astype("datetime64[M]"); m1 = (cov_end - ONE_DAY).astype("datetime64[M]")
    nm = (m1 - m0).astype(int) + 1
    pid = np.repeat(pol["policy_id"].to_numpy(), nm)
    rep = np.repeat(np.arange(len(pol)), nm)
    k = np.arange(nm.sum()) - np.repeat(np.cumsum(nm) - nm, nm)
    month = (m0[rep] + k.astype("timedelta64[M]"))
    mstart = month.astype("datetime64[D]")
    mend = (month + np.timedelta64(1, "M")).astype("datetime64[D]")
    through = (np.minimum(cov_end[rep], mend) - eff[rep]).astype(np.int64)
    prev = np.maximum(0, (np.minimum(cov_end[rep], mstart) - eff[rep]).astype(np.int64))
    cum = np.floor(wp[rep] * through / tdays[rep] + 0.5).astype(np.int64)
    cum_prev = np.where(k == 0, 0, np.floor(wp[rep] * prev / tdays[rep] + 0.5).astype(np.int64))
    return pd.DataFrame({"policy_id": pid, "earned_month": mstart, "earned_premium": (cum - cum_prev) / 100.0})


# ------------------------------------------------------------------ claim lifecycle
def build_closed(U, R0, m, rnd):
    ev = []
    if U == 0:
        E = R0
        for j in range(m - 1):
            newE = max(1, int(E * (0.4 + 0.4 * rnd[j])))
            ev.append(("RESERVE_CHANGE", 0, newE - E)); E = newE
        ev.append(("RESERVE_CHANGE", 0, -E))
        return ev
    if m == 1:
        return [("PAYMENT", U, -U)]
    nrc = 0 if R0 == U else max(1, (m - 1) // 2)
    npay = m - nrc
    kinds = ["RC"] * nrc + ["PAY"] * (npay - 1)
    order = np.argsort(rnd[: len(kinds)] + 0.001 * np.arange(len(kinds)))
    kinds = [kinds[i] for i in order]
    E, paid, rcd, j = R0, 0, 0, len(kinds)
    for kind in kinds:
        r = rnd[(j := j + 1) % len(rnd)]
        if kind == "RC":
            rcd += 1
            newE = U if rcd == nrc else E + int((U - E) * (0.3 + 0.5 * r))
            newE = max(newE, paid + 2 + (U - paid) // 20) if rcd != nrc else U
            ev.append(("RESERVE_CHANGE", 0, newE - E)); E = newE
        else:
            cap = min(E, U) - paid
            amt = max(1, int(cap * (0.25 + 0.35 * r)))
            ev.append(("PAYMENT", amt, -amt)); paid += amt
    final = E - paid
    assert final > 0, (U, R0, m, E, paid)
    ev.append(("PAYMENT", final, -final))
    return ev


def build_open(Eo, R0, m, rnd):
    ev = []
    if m == 0:
        return ev
    nrc = 0 if R0 == Eo else max(1, int(round(0.45 * m)))
    kinds = ["RC"] * nrc + ["PAY"] * (m - nrc)
    order = np.argsort(rnd[: len(kinds)] + 0.001 * np.arange(len(kinds)))
    kinds = [kinds[i] for i in order]
    if nrc:  # make sure the final reserve change is the last RC (sets E = Eo)
        pass
    E, paid, rcd, j = R0, 0, 0, len(kinds)
    for kind in kinds:
        r = rnd[(j := j + 1) % len(rnd)]
        if kind == "RC":
            rcd += 1
            newE = Eo if rcd == nrc else E + int((Eo - E) * (0.3 + 0.5 * r))
            newE = max(newE, paid + 2 + (Eo - paid) // 20) if rcd != nrc else Eo
            ev.append(("RESERVE_CHANGE", 0, newE - E)); E = newE
        else:
            cap = min(E, Eo) - paid
            amt = max(1, int(cap * (0.20 + 0.30 * r)))
            ev.append(("PAYMENT", amt, -amt)); paid += amt
    return ev


# ------------------------------------------------------------------ main generation
def generate(root, small=False, verbose=True):
    t0 = time.time()
    cfg = cfg_load(root)
    seed = int(cfg["seed"])
    T = dict(R.TARGETS); T.update(cfg.get("targets", {}))
    if small:
        T = {k: max(200, int(v * 0.05)) for k, v in T.items()}
    log = (lambda *a: print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)) if verbose else (lambda *a: None)
    rng = np.random.default_rng(seed)

    brokers, bhid = gen_brokers(rng, T["brokers"])
    customers, chid = gen_customers(rng, T["customers"], brokers, bhid)
    mult = calibrate_product_mix(chid["ind"])
    log("dimensions done; calibrating claim-frequency scale")

    # calibrate frequency scale `s` so that realised claim count is just above the target
    s = 1.0
    for it in range(12):
        terms, chain = simulate_terms(seed + 1, s, customers, chid, brokers, bhid, mult)
        sel = select_chains(terms, chain, T["policies"], np.random.default_rng(seed + 2))
        tt = terms[terms.chain.isin(sel)]
        ncl = int((tt.n_noncat + tt.cat_hit).sum())
        log(f"  iter {it}: s={s:.4f} claims={ncl} terms={len(tt)}")
        if T["claims"] <= ncl <= T["claims"] * 1.012:
            break
        s *= (T["claims"] * 1.005 / ncl) ** 0.9
    terms = tt.copy()
    chain_sel = chain.loc[sel].copy()
    log(f"terms={len(terms)} chains={len(sel)}")

    # ---- policies -------------------------------------------------------------
    terms = terms.merge(chain_sel[["cust", "prod", "tier", "state", "j"]].rename_axis("chain").reset_index(), on="chain")
    terms = terms.sort_values(["eff", "chain", "t"]).reset_index(drop=True)
    terms["policy_id"] = np.arange(1, len(terms) + 1)
    chain_rank = {c: i + 1 for i, c in enumerate(terms.sort_values(["eff", "chain"]).drop_duplicates("chain").chain)}
    pid_by_key = dict(zip(zip(terms.chain, terms.t), terms.policy_id))
    terms["prior_policy_id"] = [pid_by_key.get((c, t - 1)) if t > 0 else None for c, t in zip(terms.chain, terms.t)]
    code = {p["product_id"]: p["product_code"] for p in PRODUCTS}
    terms["policy_number"] = [f"{code[p]}-{chain_rank[c]:06d}" for p, c in zip(terms["prod"], terms.chain)]
    # broker validity (appointed <= effective < terminated): otherwise move to a reliable broker
    bapp = brokers.appointed_date.to_numpy().astype("datetime64[D]"); bter = brokers.terminated_date.to_numpy().astype("datetime64[D]")
    b = terms.broker.to_numpy()
    bad = (bapp[b] > terms.eff.to_numpy()) | (~np.isnat(bter[b]) & (bter[b] <= terms.eff.to_numpy()))
    rel = np.where(bhid["reliable"])[0]
    terms.loc[bad, "broker"] = rng.choice(rel, bad.sum(), p=bhid["w"][rel] / bhid["w"][rel].sum())
    log(f"broker reassignments for validity: {int(bad.sum())}")

    # ---- claims ---------------------------------------------------------------
    cl = terms.loc[terms.index.repeat((terms.n_noncat + terms.cat_hit.astype(int)).to_numpy())].copy()
    cl["is_cat"] = False
    # mark cat claim as the last claim of each term with cat_hit
    first_of_term = ~cl.index.duplicated(keep="first")
    last_of_term = ~cl.index.duplicated(keep="last")
    cl.loc[last_of_term & cl.cat_hit.to_numpy(), "is_cat"] = True
    cl = cl.reset_index(drop=True)
    N = len(cl)
    if N > T["claims"]:  # trim surplus claims from terms that have >= 2 claims (never removes a term's only claim)
        cnt = cl.groupby("policy_id").policy_id.transform("size")
        cand = np.where((cnt.to_numpy() >= 2) & ~cl.is_cat.to_numpy())[0]
        drop = rng.choice(cand, N - T["claims"], replace=False)
        cl = cl.drop(index=drop).reset_index(drop=True)
    elif N < T["claims"]:
        raise RuntimeError("too few claims; raise the claims target margin")
    N = len(cl)
    pr = cl["prod"].to_numpy()
    ev_dates = np.array([np.datetime64(e[1]) for e in CAT_EVENTS])
    eff = cl.eff.to_numpy().astype("datetime64[D]"); cov_end = cl.cov_end.to_numpy().astype("datetime64[D]")
    cdays = (cov_end - eff).astype(int)
    loss = eff + np.floor(rng.random(N) * cdays).astype(int).astype("timedelta64[D]")
    cat_idx = cl.cat_ev.to_numpy()
    isc = cl.is_cat.to_numpy()
    loss = np.where(isc, np.minimum(ev_dates[np.maximum(cat_idx, 0)] + rng.integers(0, 3, N).astype("timedelta64[D]"), cov_end - ONE_DAY), loss)
    lag_med = np.array([REPORT_LAG[p][0] for p in pr], float); lag_sig = np.array([REPORT_LAG[p][1] for p in pr])
    lag = np.minimum(np.floor(np.exp(rng.normal(np.log(lag_med), lag_sig))).astype(int), 540)
    lag = np.where(isc, rng.integers(0, 9, N), lag)
    room = (ASOF - loss).astype(int)
    lag = np.where(lag > room, (rng.random(N) * (room + 1)).astype(int), lag)
    report = loss + lag.astype("timedelta64[D]")
    cause = np.empty(N, object); part = np.empty(N, object); catg = np.empty(N, object)
    sev_mult_cause = np.ones(N); mean_sev = np.zeros(N); sig = np.zeros(N)
    for p in range(1, 6):
        ix = np.where((pr == p) & ~isc)[0]
        names = list(CAUSES[p].keys()); pp = np.array([CAUSES[p][c][0] for c in names]); pp /= pp.sum()
        ci = rng.choice(len(names), len(ix), p=pp)
        for k, nm in enumerate(names):
            sub = ix[ci == k]
            cause[sub] = nm
            parts = list(CAUSES[p][nm][2].keys()); pprob = np.array(list(CAUSES[p][nm][2].values())); pprob /= pprob.sum()
            part[sub] = np.array(parts)[rng.choice(len(parts), len(sub), p=pprob)]
            sev_mult_cause[sub] = CAUSES[p][nm][1]
        ixc = np.where((pr == p) & isc)[0]
        for i in ixc:
            lab = CAT_EVENTS[cat_idx[i]][3]
            cause[i] = lab
            part[i] = "Property Damage" if p == 1 and rng.random() < 0.9 else ("Business Income" if p == 1 else "Property")
            sev_mult_cause[i] = R.CAT_SEV_MULT
    for i_p in range(1, 6):
        for nm, (m_, s_, cat_) in COVERAGE_PARTS[i_p].items():
            mk = (pr == i_p) & (part == nm)
            mean_sev[mk] = m_; sig[mk] = s_; catg[mk] = cat_
    # guarantee no duplicate claims (same policy, loss date, cause, coverage part): shift loss+report date by one day
    for _ in range(10):
        key = pd.Series(list(zip(cl.policy_id.to_numpy(), loss.astype("datetime64[D]").astype(int), cause, part)))
        dup = key.duplicated(keep="first").to_numpy()
        if not dup.any():
            break
        fwd = dup & (loss + ONE_DAY < cov_end) & (report + ONE_DAY <= ASOF)
        bwd = dup & ~fwd & (loss - ONE_DAY >= eff)
        loss = np.where(fwd, loss + ONE_DAY, np.where(bwd, loss - ONE_DAY, loss))
        report = np.where(fwd, report + ONE_DAY, np.where(bwd, report - ONE_DAY, report))
    assert not key.duplicated().any(), "duplicate claims remain"
    yrs = (loss - np.datetime64("2019-01-01")).astype(int) / 365.25
    infl = np.array([PROD[p]["sev_infl"] for p in pr])
    h = IND_H[chain_sel.loc[cl.chain.to_numpy(), "ind"].to_numpy()]
    bq = bhid["q"][cl.broker.to_numpy()]
    st_sev = ST_SEV[cl.state.to_numpy()]
    mu = np.log(mean_sev) - sig ** 2 / 2
    U = np.exp(rng.normal(mu, sig)) * (1 + infl) ** yrs * st_sev * h ** 0.40 * bq ** 0.5 * sev_mult_cause * \
        np.array([0.9, 1.0, 1.15, 1.35])[cl.tier.to_numpy()] ** 0.5
    big = rng.random(N) < np.array([PROD[p]["large_p"] for p in pr])
    U = np.where(big, U * rng.uniform(6, 22, N), U)
    U = np.clip(U, 75, 15_000_000)
    Uc = np.round(U * 100).astype(np.int64)
    # settlement duration and status
    smed = np.array([SETTLE_DAYS[p][0] for p in pr], float); ssig = np.array([SETTLE_DAYS[p][1] for p in pr])
    pmult = np.array([LONG_SETTLE_PARTS.get(x, 1.0) for x in part])
    dur = np.maximum(1, np.floor(np.exp(rng.normal(np.log(smed * pmult * (U / mean_sev) ** 0.25), ssig)))).astype(int)
    close_d = report + dur.astype("timedelta64[D]")
    closed = close_d <= ASOF
    cwp = closed & (rng.random(N) < 0.06) & ~np.isin(part, ["Lost Time", "Liability - Bodily Injury", "Bodily Injury"])
    Uc = np.where(cwp, 0, Uc)
    # reopen structure: 0 none, 1 reopened-open no payment, 2 reopened-open with partial payment, 3 reopened then closed again
    reo = np.zeros(N, int)
    can_reo = closed & ~cwp & (rng.random(N) < 0.040)
    reopen_d = close_d + rng.integers(20, 400, N).astype("timedelta64[D]")
    can_reo &= reopen_d <= ASOF
    close2_d = reopen_d + rng.integers(15, 200, N).astype("timedelta64[D]")
    rtype = rng.choice([1, 2, 3], N, p=[0.30, 0.25, 0.45])
    rtype = np.where(close2_d > ASOF, np.where(rtype == 3, 2, rtype), rtype)
    reo = np.where(can_reo, rtype, 0)
    extras = np.select([reo == 1, reo == 2, reo == 3], [1, 2, 2], 0)
    # number of events per claim
    lam_k = 0.08 + 0.45 * (Uc > 2_000_000) + 0.9 * (Uc > 10_000_000)
    elapsed = (ASOF - report).astype(int)
    kc = 2 + rng.poisson(lam_k)
    ko = 1 + rng.poisson(elapsed / 200.0 * (0.3 + 0.7 * (Uc > 1_000_000)))
    k = np.where(closed, kc, ko).astype(int)
    mink = np.where(closed, 2, 1)
    total = int((k + extras).sum())
    need = T["claims_transactions"] - total
    log(f"claims={N} closed={int(closed.sum())} txns(before adjust)={total} need={need}")
    if need > 0:
        cand = np.where(k < 12)[0]
        pick = rng.choice(cand, need, replace=need > len(cand))
        np.add.at(k, pick, 1)
    elif need < 0:
        for _ in range(-need):
            cand = np.where(k > mink)[0]
            k[rng.choice(cand)] -= 1
    assert int((k + extras).sum()) == T["claims_transactions"]
    adq_mu = np.array([PROD[p]["adq_mu"] for p in pr])
    adq = np.exp(rng.normal(adq_mu, 0.35))
    adq_open = np.exp(rng.normal(adq_mu + 0.05, 0.30))
    rnd_all = rng.random((N, 40))
    pay_med = rng.random(N)
    # claim ids ordered by report date
    order = np.lexsort((np.arange(N), report))
    inv = np.empty(N, int); inv[order] = np.arange(N)
    claim_id = inv + 1
    rows = []; incurred = np.zeros(N, np.int64); paid_tot = np.zeros(N, np.int64); outst = np.zeros(N, np.int64)
    status = np.empty(N, object); closed_final = np.full(N, np.datetime64("NaT"), dtype="datetime64[D]")
    reopen_date = np.full(N, np.datetime64("NaT"), dtype="datetime64[D]"); reopen_count = np.zeros(N, int)
    is_wc_lt = (part == "Lost Time")
    for i in range(N):
        rnd = rnd_all[i]
        rep = report[i]
        cid = claim_id[i]
        if closed[i]:
            U_i = int(Uc[i]); kk = int(k[i]); m = kk - 1
            if cwp[i]:
                R0 = int(max(5000, mean_sev[i] * 0.4 * 100 * (0.5 + rnd[0])))
            elif kk == 2:
                R0 = U_i
            else:
                R0 = max(100, int(U_i * adq[i]))
            ev = build_closed(U_i, R0, m, rnd[5:])
            span = int((close_d[i] - rep).astype(int))
            days = sorted(int(rnd[20 + j] * span) for j in range(len(ev) - 1)) + [span]
            first = [("INITIAL_RESERVE", 0, R0, rep)]
            seq = [(t_, p_, r_, rep + np.timedelta64(d_, "D")) for (t_, p_, r_), d_ in zip(ev, days)]
            seq = first + seq
            paid = U_i; os_ = 0; fin = close_d[i]; stat = "Closed"
            if reo[i]:
                rd = reopen_d[i]
                ramt = max(50000, int(U_i * (0.15 + 0.6 * rnd[39])))
                seq.append(("REOPEN_RESERVE", 0, ramt, rd))
                reopen_date[i] = rd; reopen_count[i] = 1
                if reo[i] == 1:
                    os_ = ramt; stat = "Reopened"; fin = np.datetime64("NaT")
                elif reo[i] == 2:
                    pa = max(1, int(ramt * (0.15 + 0.4 * rnd[38])))
                    pdy = rd + np.timedelta64(int(rnd[37] * 30) + 1, "D")
                    pdy = min(pdy, ASOF)
                    seq.append(("PAYMENT", pa, -pa, pdy)); paid += pa; os_ = ramt - pa; stat = "Reopened"; fin = np.datetime64("NaT")
                else:
                    seq.append(("PAYMENT", ramt, -ramt, close2_d[i])); paid += ramt; os_ = 0; fin = close2_d[i]
            paid_tot[i] = paid; outst[i] = os_; incurred[i] = paid + os_
            status[i] = stat; closed_final[i] = fin
        else:
            E_o = max(100, int(Uc[i] * adq_open[i])); kk = int(k[i]); m = kk - 1
            R0 = E_o if (m == 0 or rnd[1] < 0.15) else max(100, int(E_o * adq[i]))
            ev = build_open(E_o, R0, m, rnd[5:])
            span = int(max(0, (ASOF - rep).astype(int)))
            days = sorted(int(rnd[20 + j] * (span + 1)) for j in range(len(ev)))
            seq = [("INITIAL_RESERVE", 0, R0, rep)] + [(t_, p_, r_, rep + np.timedelta64(d_, "D")) for (t_, p_, r_), d_ in zip(ev, days)]
            paid = sum(x[1] for x in seq)
            paid_tot[i] = paid; outst[i] = sum(x[2] for x in seq); incurred[i] = paid + outst[i]
            status[i] = "Open"
        for (t_, p_, r_, d_) in seq:
            if t_ == "PAYMENT":
                if is_wc_lt[i]:
                    c_ = "MEDICAL" if rnd[len(rows) % 40] < 0.55 else "INDEMNITY"
                else:
                    c_ = catg[i]
            else:
                c_ = None
            rows.append((cid, d_, t_, c_, p_, r_))
    # keep original generation order within a claim (stable on index) so running reserves never go negative
    tx = pd.DataFrame(rows, columns=["claim_id", "transaction_date", "transaction_type", "loss_category", "paid_c", "res_c"])
    tx["reserve_change_c"] = np.where(tx.transaction_type == "PAYMENT", -tx.paid_c, tx.res_c)
    tx["seq"] = np.arange(len(tx))
    tx = tx.sort_values(["claim_id", "seq"]).reset_index(drop=True)
    tx["transaction_id"] = np.arange(1, len(tx) + 1)
    assert len(tx) == T["claims_transactions"], (len(tx), T["claims_transactions"])
    claims = pd.DataFrame({
        "claim_id": claim_id, "claim_number": [f"CLM-{d.astype('datetime64[Y]').astype(int) + 1970}-{c:06d}" for d, c in zip(report, claim_id)],
        "policy_id": cl.policy_id.to_numpy(), "loss_date": loss, "report_date": report, "claim_status": status,
        "closed_date": closed_final, "reopen_date": reopen_date, "reopen_count": reopen_count, "cause_of_loss": cause,
        "coverage_part": part, "cat_event_code": np.where(isc, np.array([c[0] for c in CAT_EVENTS])[np.maximum(cat_idx, 0)], None),
    }).sort_values("claim_id").reset_index(drop=True)
    log("claims + transactions built")

    # ---- reserve snapshots (quarter-end) --------------------------------------
    tx["d"] = pd.to_datetime(tx.transaction_date)
    qends = pd.date_range("2019-03-31", "2024-12-31", freq="QE")
    snaps = []
    rep_s = pd.to_datetime(claims.report_date)
    for q in qends:
        sub = tx[tx.d <= q].groupby("claim_id").agg(paid_c=("paid_c", "sum"), res_c=("reserve_change_c", "sum")).reset_index()
        sub["snapshot_date"] = q
        snaps.append(sub)
    snap = pd.concat(snaps, ignore_index=True)
    snap["incurred_c"] = snap.paid_c + snap.res_c
    snap["snapshot_id"] = np.arange(1, len(snap) + 1)
    log(f"snapshots={len(snap)}")

    # ---- premium level calibration per product -------------------------------
    terms["inc_c"] = 0
    inc_by_pol = pd.Series(incurred, index=cl.policy_id.to_numpy()).groupby(level=0).sum()
    terms["inc_c"] = terms.policy_id.map(inc_by_pol).fillna(0).astype(np.int64)
    elapsed_days = (terms.cov_end.to_numpy().astype("datetime64[D]") - terms.eff.to_numpy().astype("datetime64[D]")).astype(int)
    terms["ep_raw"] = terms.prem_raw * elapsed_days / terms.term_days
    scale = {}
    for p in PRODUCTS:
        mk = terms["prod"] == p["product_id"]
        scale[p["product_id"]] = (terms.loc[mk, "inc_c"].sum() / 100.0 / p["target_lr"]) / terms.loc[mk, "ep_raw"].sum()
    terms["written"] = np.round(terms.prem_raw * terms["prod"].map(scale), 2)
    terms["quoted_prem"] = np.round(terms.written * (1 + terms.quoted_pc), 2)
    log("premium scale factors: " + ", ".join(f"{k}:{v:.3f}" for k, v in scale.items()))

    # ---- policies table -------------------------------------------------------
    status_p = np.where(terms.cancelled, "Cancelled", np.where(terms.exp.to_numpy().astype("datetime64[D]") <= ASOF, "Expired", "In Force"))
    policies = pd.DataFrame({
        "policy_id": terms.policy_id, "policy_number": terms.policy_number, "term_number": terms.t + 1,
        "prior_policy_id": terms.prior_policy_id, "customer_id": terms.cust + 1, "product_id": terms["prod"],
        "broker_id": terms.broker + 1, "state_code": ST_CODE[terms.state.to_numpy()], "risk_tier": np.array(RISK_TIERS)[terms.tier.to_numpy()],
        "effective_date": terms.eff, "expiration_date": terms.exp, "policy_status": status_p,
        "cancellation_date": terms.cancel_date, "exposure_units": np.round(terms.expo, 2), "written_premium": terms.written,
        "rate_change_pct": np.round(terms.rate_chg, 4), "premium_change_pct": np.round(terms.prem_chg, 4),
        "new_or_renewal": np.where(terms.t == 0, "New Business", "Renewal"),
    })
    policies["prior_policy_id"] = policies.prior_policy_id.astype("Int64")

    # ---- premium transactions + commissions -----------------------------------
    bk_tier = brokers.set_index("broker_id")
    lagd = rng.integers(0, 19, len(terms))
    tdate = terms.eff.to_numpy().astype("datetime64[D]") - lagd.astype("timedelta64[D]")
    prem_tx = pd.DataFrame({"transaction_id": np.arange(1, len(terms) + 1), "policy_id": terms.policy_id,
                            "transaction_date": tdate, "transaction_type": np.where(terms.t == 0, "NEW_BUSINESS", "RENEWAL"),
                            "written_premium": terms.written})
    t_adj = {"Platinum": 0.015, "Gold": 0.010, "Silver": 0.0, "Bronze": -0.005}
    btype_adj = {"Wholesale / MGA": 0.02, "National Brokerage": 0.005}
    brk = bk_tier.loc[policies.broker_id]
    rate = np.array([PROD[p]["comm"] for p in policies.product_id]) + brk.appointment_tier.map(t_adj).to_numpy() + \
        brk.broker_type.map(btype_adj).fillna(0).to_numpy() + np.where(terms.t == 0, 0.015, 0.0) + rng.normal(0, 0.003, len(terms))
    commissions = pd.DataFrame({"commission_id": prem_tx.transaction_id, "transaction_id": prem_tx.transaction_id, "policy_id": policies.policy_id,
                                "broker_id": policies.broker_id, "commission_rate": np.round(rate, 4),
                                "commission_amount": np.round(terms.written.to_numpy() * np.round(rate, 4), 2)})

    # ---- cancellations ---------------------------------------------------------
    cc = terms[terms.cancelled]
    reasons = weighted_choice(rng, CANCEL_REASONS, len(cc))
    cancellations = pd.DataFrame({"cancellation_id": np.arange(1, len(cc) + 1), "policy_id": cc.policy_id.to_numpy(),
                                  "cancellation_date": cc.cancel_date.to_numpy(), "cancellation_reason": reasons,
                                  "initiated_by": np.where(np.isin(reasons, ["Underwriting Action"]), "Carrier", "Insured"),
                                  "return_premium": np.round(cc.written.to_numpy() * (cc.exp.to_numpy().astype("datetime64[D]") - cc.cancel_date.to_numpy().astype("datetime64[D]")).astype(int) / cc.term_days.to_numpy(), 2)})

    # ---- renewals --------------------------------------------------------------
    dec = terms[terms.outcome > 0].copy()
    pending_need = T["renewals"] - len(dec)
    pend_pool = terms[(~terms.cancelled) & (terms.outcome == 0) & (terms.exp.to_numpy().astype("datetime64[D]") > ASOF)].sort_values("exp")
    if pending_need < 0 or pending_need > len(pend_pool):
        raise RuntimeError(f"renewal target infeasible: decided={len(dec)} pool={len(pend_pool)} need={pending_need}")
    pend = pend_pool.head(pending_need).copy()
    ren = pd.concat([dec, pend], ignore_index=True)
    renewed_id = {pid: nid for pid, nid in zip(policies.prior_policy_id.dropna().astype(int), policies.policy_id[policies.prior_policy_id.notna()])}
    outc = np.select([ren.outcome == 1, ren.outcome == 2, ren.outcome == 3], ["Renewed", "Non-Renewed - Insured Declined", "Non-Renewed - Carrier Action"], "Pending")
    nr_reason = np.empty(len(ren), object)
    ins = outc == "Non-Renewed - Insured Declined"; car = outc == "Non-Renewed - Carrier Action"
    nr_reason[ins] = weighted_choice(rng, NONRENEWAL_INSURED, ins.sum()); nr_reason[car] = weighted_choice(rng, NONRENEWAL_CARRIER, car.sum())
    offer = np.minimum(ren.exp.to_numpy().astype("datetime64[D]") - rng.integers(45, 76, len(ren)).astype("timedelta64[D]"), ASOF)
    renewals = pd.DataFrame({
        "renewal_id": np.arange(1, len(ren) + 1), "expiring_policy_id": ren.policy_id.to_numpy(),
        "renewed_policy_id": pd.array([renewed_id.get(p) for p in ren.policy_id], dtype="Int64"),
        "renewal_offer_date": offer, "expiring_premium": ren.written.to_numpy(),
        "renewal_quoted_premium": np.where(car, np.nan, ren.quoted_prem.to_numpy()),
        "renewal_outcome": outc, "non_renewal_reason": nr_reason,
    })
    renewals.loc[renewals.renewal_outcome == "Renewed", "renewal_quoted_premium"] = \
        policies.set_index("policy_id").loc[renewals.loc[renewals.renewal_outcome == "Renewed", "renewed_policy_id"].astype(int), "written_premium"].to_numpy()
    log(f"renewals={len(renewals)} pending={int((outc == 'Pending').sum())}")

    # ---- quotes ----------------------------------------------------------------
    newbiz = policies[policies.term_number == 1]
    bidx = newbiz.broker_id.to_numpy() - 1
    conv = bhid["conv"][bidx] * np.array([1.15, 1.0, 0.92, 0.78])[newbiz.risk_tier.map({t: i for i, t in enumerate(RISK_TIERS)}).to_numpy()]
    conv = np.clip(conv, 0.08, 0.7)
    n_unb = rng.geometric(conv) - 1
    cust_ind = chid["ind"][newbiz.customer_id.to_numpy() - 1]
    bound_q = pd.DataFrame({
        "customer_id": newbiz.customer_id.to_numpy(), "product_id": newbiz.product_id.to_numpy(), "broker_id": newbiz.broker_id.to_numpy(),
        "state_code": newbiz.state_code.to_numpy(), "industry_id": cust_ind + 1, "risk_tier": newbiz.risk_tier.to_numpy(),
        "quote_date": newbiz.effective_date.to_numpy().astype("datetime64[D]") - rng.integers(7, 60, len(newbiz)).astype("timedelta64[D]"),
        "effective_date_requested": newbiz.effective_date.to_numpy(), "quoted_premium": np.round(newbiz.written_premium.to_numpy() * np.exp(rng.normal(0, .02, len(newbiz))), 2),
        "quote_status": "Bound", "bound_policy_id": newbiz.policy_id.to_numpy(), "decline_reason": None, "lost_reason": None})
    rep_i = np.repeat(np.arange(len(newbiz)), n_unb)
    unb = bound_q.iloc[rep_i].copy().reset_index(drop=True)
    nu = len(unb)
    unb["customer_id"] = pd.array([None] * nu, dtype="Int64")
    shift = rng.integers(-420, 420, nu).astype("timedelta64[D]")
    unb["quote_date"] = np.minimum(unb.quote_date.to_numpy().astype("datetime64[D]") + shift, ASOF)
    unb["quote_date"] = np.maximum(unb.quote_date.to_numpy().astype("datetime64[D]"), np.datetime64("2018-11-01"))
    unb["effective_date_requested"] = unb.quote_date.to_numpy().astype("datetime64[D]") + rng.integers(7, 60, nu).astype("timedelta64[D]")
    hz_u = IND_H[unb.industry_id.to_numpy() - 1]
    p_dec = np.clip(0.08 + 0.07 * (hz_u - 1) + 0.10 * (unb.risk_tier == "High Hazard").to_numpy(), 0.02, 0.45)
    dec_u = rng.random(nu) < p_dec
    unb["quote_status"] = np.where(dec_u, "Declined by Underwriting", "Quoted - Not Bound")
    unb["quoted_premium"] = np.where(dec_u, np.nan, np.round(unb.quoted_premium.to_numpy() * np.exp(rng.normal(0.04, 0.12, nu)), 2))
    unb["decline_reason"] = np.where(dec_u, weighted_choice(rng, UW_DECLINE_REASONS, nu), None)
    unb["lost_reason"] = np.where(~dec_u, weighted_choice(rng, QUOTE_LOST_REASONS, nu), None)
    unb["bound_policy_id"] = pd.array([None] * nu, dtype="Int64")
    quotes = pd.concat([bound_q, unb], ignore_index=True)
    quotes["bound_policy_id"] = quotes.bound_policy_id.astype("Int64")
    quotes["customer_id"] = quotes.customer_id.astype("Int64")
    quotes = quotes.sort_values(["quote_date"], kind="stable").reset_index(drop=True)
    quotes.insert(0, "quote_id", np.arange(1, len(quotes) + 1))
    quotes = quotes.drop(columns=["risk_tier"])
    log(f"quotes={len(quotes)} (bound={len(bound_q)})")

    # ---- locations / exposures -------------------------------------------------
    pol2 = policies.merge(terms[["policy_id", "chain"]], on="policy_id")
    prop = pol2[pol2.product_id.isin([1, 5])]
    others = pol2[~pol2.product_id.isin([1, 5])]
    need_o = T["locations_exposures"] - len(prop)
    ch_cnt = others.groupby("chain").size()
    chs = ch_cnt.index.to_numpy()[rng.permutation(len(ch_cnt))]
    pick, tot = [], 0
    for c in chs:
        if tot + ch_cnt[c] <= need_o:
            pick.append(c); tot += ch_cnt[c]
        if tot == need_o:
            break
    if tot != need_o:
        for c in chs:
            if c not in set(pick) and ch_cnt[c] <= need_o - tot:
                pick.append(c); tot += ch_cnt[c]
            if tot == need_o:
                break
    loc_pol = pd.concat([prop, others[others.chain.isin(pick)]]).sort_values("policy_id").reset_index(drop=True)
    assert len(loc_pol) == T["locations_exposures"], (len(loc_pol), T["locations_exposures"])
    nl = len(loc_pol)
    isprop = loc_pol.product_id.isin([1, 5]).to_numpy()
    tiv = np.where(isprop, np.round(loc_pol.exposure_units.to_numpy() * 100, 2), np.nan)
    bshare = np.clip(rng.normal(0.62, 0.08, nl), 0.4, 0.8)
    loc_type = np.select([loc_pol.product_id == 1, loc_pol.product_id == 5, loc_pol.product_id == 2, loc_pol.product_id == 3],
                         ["Insured Building", "Insured Building", "Premises", "Payroll Location"], "Garaging Location")
    st_idx = {c: i for i, c in enumerate(ST_CODE)}
    cust_ind_l = chid["ind"][loc_pol.customer_id.to_numpy() - 1]
    locations = pd.DataFrame({
        "location_id": np.arange(1, nl + 1), "policy_id": loc_pol.policy_id.to_numpy(), "location_number": 1, "location_type": loc_type,
        "state_code": loc_pol.state_code.to_numpy(), "cat_zone": ST_CAT[[st_idx[s_] for s_ in loc_pol.state_code]],
        "construction_type": np.where(isprop, rng.choice(["Frame", "Joisted Masonry", "Non-Combustible", "Masonry Non-Combustible", "Fire Resistive"], nl, p=[.28, .30, .20, .15, .07]), None),
        "year_built": np.where(isprop, rng.integers(1925, 2022, nl), -1), "stories": np.where(isprop, rng.choice([1, 2, 3, 4, 6], nl, p=[.55, .27, .10, .05, .03]), -1),
        "protection_class": np.where(isprop, rng.integers(1, 11, nl), -1),
        "building_value": np.where(isprop, np.round(tiv * bshare, 2), np.nan), "contents_value": np.where(isprop, np.round(tiv * (1 - bshare) * 0.8, 2), np.nan),
        "business_income_value": np.where(isprop, np.round(tiv - tiv * bshare - tiv * (1 - bshare) * 0.8, 2), np.nan),
        "total_insured_value": tiv,
        "employee_count": np.where(loc_pol.product_id == 3, np.maximum(1, np.round(chid["emp"][loc_pol.customer_id.to_numpy() - 1] * np.exp(rng.normal(0, 0.1, nl)))), -1),
        "vehicle_count": np.where(loc_pol.product_id == 4, loc_pol.exposure_units.round().astype(int), -1),
    })
    for c in ["year_built", "stories", "protection_class", "employee_count", "vehicle_count"]:
        locations[c] = locations[c].replace(-1, np.nan).astype("Int64")

    # ---- expenses --------------------------------------------------------------
    epm = earned_premium_monthly(policies)
    epm = epm.merge(policies[["policy_id", "product_id", "state_code"]], on="policy_id")
    cell = epm.groupby(["earned_month", "product_id", "state_code"], as_index=False).earned_premium.sum()
    cats = [("Underwriting & Policy Administration", 0.36), ("Technology & Operations", 0.20), ("Premium Taxes & Fees", 0.10),
            ("Claims Handling (ULAE)", 0.22), ("General Overhead", 0.12)]
    ex_rows = []
    for name, shr in cats:
        d = cell.copy()
        d["expense_category"] = name
        d["amount"] = np.round(d.earned_premium * d.product_id.map({p["product_id"]: p["other_exp"] for p in PRODUCTS}) * shr *
                               np.exp(rng.normal(0, 0.05, len(d))), 2)
        ex_rows.append(d)
    expenses = pd.concat(ex_rows, ignore_index=True).rename(columns={"earned_month": "expense_month"})[["expense_month", "product_id", "state_code", "expense_category", "amount"]]
    expenses = expenses.sort_values(["expense_month", "product_id", "state_code", "expense_category"]).reset_index(drop=True)
    expenses.insert(0, "expense_id", np.arange(1, len(expenses) + 1))
    log(f"expenses={len(expenses)}")

    # ---- assemble output tables -----------------------------------------------
    first_eff = policies.groupby("customer_id").effective_date.min()
    customers["customer_since"] = customers.customer_id.map(first_eff)
    assert customers.customer_since.notna().all()
    claims_tx = pd.DataFrame({
        "transaction_id": tx.transaction_id, "claim_id": tx.claim_id, "transaction_date": tx.transaction_date,
        "transaction_type": tx.transaction_type, "loss_category": tx.loss_category,
        "paid_amount": tx.paid_c / 100.0, "reserve_change": tx.reserve_change_c / 100.0})
    snapshots = pd.DataFrame({
        "snapshot_id": snap.snapshot_id, "claim_id": snap.claim_id, "snapshot_date": snap.snapshot_date.dt.strftime("%Y-%m-%d"),
        "paid_to_date": snap.paid_c / 100.0, "case_reserve": snap.res_c / 100.0, "incurred_to_date": snap.incurred_c / 100.0})
    products = pd.DataFrame([{k: p[k] for k in ("product_id", "product_name", "product_code", "exposure_basis")} for p in PRODUCTS])
    states = pd.DataFrame([dict(state_code=s_[0], state_name=s_[1], region=s_[2], cat_zone=s_[3]) for s_ in STATES])
    industries = pd.DataFrame([dict(industry_id=i + 1, industry_name=x[0], naics_sector=x[1],
                                    hazard_group=("High" if x[2] >= 1.5 else "Moderate" if x[2] >= 0.9 else "Low")) for i, x in enumerate(INDUSTRIES)])
    cat_events = pd.DataFrame([dict(cat_event_code=c[0], event_date=c[1], event_type=c[3], states_affected=",".join(c[2]),
                                    note="FICTIONAL synthetic event; not calibrated to any real event") for c in CAT_EVENTS])
    tables = dict(products=products, states=states, industries=industries, brokers=brokers, customers=customers, policies=policies,
                  premium_transactions=prem_tx, commissions=commissions, cancellations=cancellations, quotes=quotes,
                  renewals=renewals, locations_exposures=locations, claims=claims, claims_transactions=claims_tx,
                  claim_reserve_snapshots=snapshots, expenses=expenses, cat_events=cat_events)
    stats = dict(premium_scale=scale, claim_freq_scale=s)
    return tables, stats


def inject_raw_defects(tables, seed):
    """Inject a SMALL, DOCUMENTED set of source-system defects into the RAW layer so the cleaning and data-quality
    pipeline has something real to detect. No keys, dates or financial amounts are corrupted."""
    rng = np.random.default_rng(seed + 99)
    t = {k: v.copy() for k, v in tables.items()}
    log = {}
    c = t["customers"]
    i = rng.choice(len(c), int(len(c) * 0.004), replace=False)
    c.loc[i[: len(i) // 2], "state_code"] = c.loc[i[: len(i) // 2], "state_code"].str.lower()
    c.loc[i[len(i) // 2:], "state_code"] = " " + c.loc[i[len(i) // 2:], "state_code"] + " "
    log["customers.state_code lower-case or padded"] = len(i)
    j = rng.choice(len(c), int(len(c) * 0.012), replace=False)
    c["annual_revenue"] = c["annual_revenue"].astype(float); c.loc[j, "annual_revenue"] = np.nan
    log["customers.annual_revenue missing"] = len(j)
    k = rng.choice(len(c), int(len(c) * 0.006), replace=False)
    c["employee_count"] = c["employee_count"].astype(float); c.loc[k, "employee_count"] = np.nan
    log["customers.employee_count missing"] = len(k)
    b = t["brokers"]
    w = rng.choice(len(b), int(len(b) * 0.015), replace=False)
    b.loc[w, "broker_name"] = b.loc[w, "broker_name"] + "  "
    log["brokers.broker_name trailing whitespace"] = len(w)
    cl = t["claims"]
    q = rng.choice(len(cl), int(len(cl) * 0.0025), replace=False)
    cl.loc[q, "cause_of_loss"] = ""
    log["claims.cause_of_loss blank"] = len(q)
    t["customers"], t["brokers"], t["claims"] = c, b, cl
    return t, log


DATE_COLS = {"brokers": ["appointed_date", "terminated_date"], "customers": ["customer_since"], "policies": ["effective_date", "expiration_date", "cancellation_date"],
             "premium_transactions": ["transaction_date"], "cancellations": ["cancellation_date"],
             "quotes": ["quote_date", "effective_date_requested"], "renewals": ["renewal_offer_date"],
             "claims": ["loss_date", "report_date", "closed_date", "reopen_date"], "claims_transactions": ["transaction_date"],
             "expenses": ["expense_month"]}


def write_tables(tables, outdir):
    os.makedirs(outdir, exist_ok=True)
    counts = {}
    for name, df in tables.items():
        d = df.copy()
        for col in DATE_COLS.get(name, []):
            d[col] = pd.to_datetime(d[col]).dt.strftime("%Y-%m-%d")
        d.to_csv(os.path.join(outdir, f"{name}.csv"), index=False)
        counts[name] = len(d)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--small", action="store_true", help="generate a ~5%% sample for quick tests")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = cfg_load(root)
    tables, stats = generate(root, small=a.small)
    raw, defects = inject_raw_defects(tables, int(cfg["seed"]))
    out = a.out or os.path.join(root, "data", "raw")
    counts = write_tables(raw, out)
    gl = {"seed": int(cfg["seed"]), "small": a.small, "row_counts": counts, "injected_defects": defects, **{k: v for k, v in stats.items()}}
    os.makedirs(os.path.join(root, "data", "raw"), exist_ok=True)
    with open(os.path.join(out, "_generation_log.json"), "w") as f:
        json.dump(gl, f, indent=2, default=float)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
