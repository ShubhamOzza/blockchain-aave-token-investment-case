"""Recompute the deck's numbers from my archived 28 November pull, with the same formulas as the re-pull.

This separates two questions: did the deck compute its numbers correctly from the data it had, and has the data
changed since. The archived files are my own API responses, kept locally in _archive_old_version/final_work/data.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

import pandas as pd

from aavecase import measures as M
from aavecase.config import ROOT

ARCH = ROOT / "_archive_old_version" / "final_work" / "data"


def available() -> bool:
    return (ARCH / "aave_dailyFees.json").exists()


def quantities(cfg: dict, daily, window_sum, supplied, day) -> dict:
    load = lambda n: json.loads((ARCH / f"{n}.json").read_text(encoding="utf-8"))  # noqa: E731
    P, D, PR = cfg["protocol"], cfg["decision"], cfg["prices"]
    deck_day = date.fromisoformat(D["deck_date"])
    ref = deck_day - timedelta(days=P["supplied_ref_lag_days"])
    Q: dict = {}
    fees, rev, hold = (daily(load(f"aave_{k}")) for k in ("dailyFees", "dailyRevenue", "dailyHoldersRevenue"))
    Q["fees_1y"], Q["rev_1y"], Q["hold_1y"] = (window_sum(s, ref, 365) for s in (fees, rev, hold))
    Q["take_rate"] = Q["rev_1y"] / Q["fees_1y"]
    paid = hold[(hold > 0) & (hold.index <= deck_day)]
    Q["days_without_buyback"] = (deck_day - paid.index.max()).days
    Q["rev_runrate"] = window_sum(rev, deck_day, P["runrate_days"]) / P["runrate_days"] * 365
    mon = pd.DataFrame({"fees": fees}).fillna(0.0)
    mon.index = pd.to_datetime(mon.index)
    mon = mon.resample("MS").sum()
    Q["fees_nov25"], Q["fees_oct26"] = float(mon.loc["2025-11-01", "fees"]), float(mon.loc["2026-10-01", "fees"])
    Q["fees_month_change"] = Q["fees_oct26"] / Q["fees_nov25"] - 1
    tvl, bor, sup = supplied(load("aave_protocol"))
    hack, hack_end = date.fromisoformat(P["hack_date"]), date.fromisoformat(P["hack_week_end"])
    Q.update(sup_now=float(sup[ref]), bor_now=float(bor[ref]), sup_1y=float(sup[ref - timedelta(days=365)]),
             sup_prehack=float(sup[hack]), sup_post_week=float(sup[hack_end]))
    Q["sup_change_1y"] = Q["sup_now"] / Q["sup_1y"] - 1
    Q["sup_hack_change"] = Q["sup_post_week"] / Q["sup_prehack"] - 1
    v4 = load("aave_v4")["currentChainTvls"]
    Q["v4_tvl_deck"] = sum(v for k, v in v4.items() if "-" not in k and k not in ("borrowed", "staking", "pool2"))
    cg = {c["id"]: c for c in load("cg_markets") + load("cg_markets2")}
    a = cg["aave"]
    Q["price"], Q["mcap"], circ = a["current_price"], a["market_cap"], a["circulating_supply"]
    oc = load("onchain_supply")
    Q["circ_share"] = circ / a["max_supply"]
    Q["eco_reserve"], Q["eco_share"] = oc["eco_reserve_balance"], oc["eco_reserve_balance"] / oc["aave_totalSupply"]
    Q["staked_share"] = oc["stkaave_holds_aave"] / oc["aave_totalSupply"]
    Q["usdc_supply_apr"], Q["usdc_borrow_apr"] = oc["usdc_supply_apr"], oc["usdc_variable_borrow_apr"]
    Q["mc_rev_1y"], Q["mc_rev_run"], Q["mc_hold_1y"] = Q["mcap"] / Q["rev_1y"], Q["mcap"] / Q["rev_runrate"], Q["mcap"] / Q["hold_1y"]
    Q["price_at_10x"] = cfg["triggers"]["buy_price_multiple"] * Q["rev_1y"] / circ
    ov = load("overview_rev")["protocols"]
    for name, (cid, parent) in P["peers"].items():
        r1 = sum((r.get("total1y") or 0) for r in ov if r.get("parentProtocol") == parent and r.get("category") in ("Lending", "CDP"))
        mc = cg[cid]["market_cap"]
        Q[f"mc_rev|{name}"] = mc / r1 if r1 > 1e5 else float("nan")
        Q[f"mcap_peer|{name}"] = mc

    def cgs(n):
        j = load(n)["prices"]
        s = pd.Series({pd.Timestamp(day(t // 1000)): v for t, v in j})
        return s[~s.index.duplicated(keep="first")].sort_index()
    sa, sb = cgs("cg_aave_365"), cgs("cg_btc_365")
    idx = sa.index.intersection(sb.index)
    sa, sb = sa[idx][sa[idx].index <= pd.Timestamp(deck_day)], sb[idx][sb[idx].index <= pd.Timestamp(deck_day)]
    rf, dpy = PR["risk_free"], PR["days_per_year"]
    Q["deck"] = {"AAVE": M.metrics(sa, rf, dpy), "BTC": M.metrics(sb, rf, dpy)}
    ra, rb = sa.pct_change().dropna(), sb.pct_change().dropna()
    Q["deck_corr"], Q["beta"], Q["var95"] = float(ra.corr(rb)), M.beta(ra, rb), float(-ra.quantile(1 - PR["var_level"]))
    Q["sleeve_loss"] = D["fund_usd"] * D["sleeve"] * Q["deck"]["AAVE"]["mdd"]
    a5 = pd.read_csv(ROOT / "_archive_old_version" / "crypto_analysis.csv", nrows=365, parse_dates=["date"], index_col="date")
    Q["a5"] = {c: M.metrics(a5[c], rf, dpy) for c in ("AAVE", "BTC")}
    Q["a5_corr"] = float(a5["AAVE"].pct_change().corr(a5["BTC"].pct_change()))
    wk = a5[["AAVE", "BTC"]].pct_change(7).dropna()
    Q["a5_week"] = {c: {"max": float(wk[c].max()), "min": float(wk[c].min())} for c in wk}
    return Q
