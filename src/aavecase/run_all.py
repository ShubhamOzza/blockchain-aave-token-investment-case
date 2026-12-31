"""Rebuild every deck number, the return and risk measures, the peer multiples and the follow-up trigger check.

    PYTHONPATH=src python -m aavecase.run_all
"""
from __future__ import annotations

import json
import shutil
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from aavecase import archive as A  # noqa: E402
from aavecase import measures as M  # noqa: E402
from aavecase import vizstyle as V  # noqa: E402
from aavecase.config import ROOT, load_config, load_targets, path  # noqa: E402

V.apply()
RAW = ROOT / "data" / "raw"
load = lambda n: json.loads((RAW / f"{n}.json").read_text(encoding="utf-8"))  # noqa: E731
day = lambda t: datetime.fromtimestamp(t, timezone.utc).date()  # noqa: E731


def daily(j: dict) -> pd.Series:
    s = pd.Series({day(t): float(v) for t, v in j["totalDataChart"]})
    return s.groupby(level=0).sum().sort_index()


def window_sum(s: pd.Series, end: date, days: int) -> float:
    return float(s[(s.index > end - timedelta(days=days)) & (s.index <= end)].sum())


def supplied(p: dict) -> tuple[pd.Series, pd.Series, pd.Series]:
    tvl = pd.Series({day(x["date"]): x["totalLiquidityUSD"] for x in p["tvl"]})
    bor = {}
    for k, v in p["chainTvls"].items():
        if k.endswith("-borrowed"):
            for x in v["tvl"]:
                d = day(x["date"])
                bor[d] = bor.get(d, 0.0) + x["totalLiquidityUSD"]
    bor = pd.Series(bor)
    tvl, bor = tvl.groupby(level=0).last(), bor.groupby(level=0).sum()
    common = tvl.index.intersection(bor.index)
    return tvl, bor, (tvl[common] + bor[common]).sort_index()


def snapshot(cid: str, at: int) -> dict:
    j = load(f"cg_snapshot_{cid}")
    i = int(np.argmin([abs(t / 1000 - at) for t, _ in j["prices"]]))
    return {"price": j["prices"][i][1], "mcap": j["market_caps"][i][1], "t": j["prices"][i][0] / 1000}


def save(fig, name: str) -> str:
    out = path(f"figures/{name}")
    fig.savefig(out)
    plt.close(fig)
    (ROOT / "docs" / "figures").mkdir(parents=True, exist_ok=True)
    shutil.copy(out, ROOT / "docs" / "figures" / name)
    return f"figures/{name}"


def main() -> dict:
    cfg, tgt = load_config(), load_targets()
    P, D, PR = cfg["protocol"], cfg["decision"], cfg["prices"]
    deck_day = date.fromisoformat(D["deck_date"])
    ref = deck_day - timedelta(days=P["supplied_ref_lag_days"])
    snap_t = int(datetime.fromisoformat(tgt["deck"]["snapshot_utc"].replace("Z", "+00:00")).timestamp())
    Q: dict = {}

    # Protocol cash flows (DefiLlama). The deck's 12-month totals cover the 365 full days before the deck date.
    fees, rev, hold = (daily(load(f"aave_{k}")) for k in ("dailyFees", "dailyRevenue", "dailyHoldersRevenue"))
    Q["fees_1y"], Q["rev_1y"], Q["hold_1y"] = (window_sum(s, ref, 365) for s in (fees, rev, hold))
    Q["take_rate"] = Q["rev_1y"] / Q["fees_1y"]
    paid = hold[(hold > 0) & (hold.index <= deck_day)]
    last_buyback = paid.index.max()
    Q["days_without_buyback"] = (deck_day - last_buyback).days
    Q["rev_runrate"] = window_sum(rev, deck_day, P["runrate_days"]) / P["runrate_days"] * 365
    monthly = pd.DataFrame({"fees": fees, "rev": rev, "hold": hold}).fillna(0.0)
    monthly = monthly[monthly.index <= deck_day]
    monthly.index = pd.to_datetime(monthly.index)
    mon = monthly.resample("MS").sum()
    Q["fees_nov25"], Q["fees_oct26"] = float(mon.loc["2025-11-01", "fees"]), float(mon.loc["2026-10-01", "fees"])
    Q["fees_month_change"] = Q["fees_oct26"] / Q["fees_nov25"] - 1

    # Deposits and borrows.
    proto = load("aave_protocol")
    tvl, bor, sup = supplied(proto)
    one_year = ref - timedelta(days=365)
    hack, hack_end = date.fromisoformat(P["hack_date"]), date.fromisoformat(P["hack_week_end"])
    Q.update(sup_now=float(sup[ref]), bor_now=float(bor[ref]), sup_1y=float(sup[one_year]),
             sup_prehack=float(sup[hack]), sup_post_week=float(sup[hack_end]))
    Q["sup_change_1y"] = Q["sup_now"] / Q["sup_1y"] - 1
    Q["sup_hack_change"] = Q["sup_post_week"] / Q["sup_prehack"] - 1
    v4 = load("aave_v4")
    v4tvl = pd.Series({day(x["date"]): x["totalLiquidityUSD"] for x in v4["tvl"]}).groupby(level=0).last()
    Q["v4_tvl_deck"] = float(v4tvl[v4tvl.index <= deck_day].iloc[-1])

    # Token, market value and multiples.
    oc = load("onchain")
    s = snapshot("aave", snap_t)
    Q["price"], Q["mcap"] = s["price"], s["mcap"]
    circ = s["mcap"] / s["price"]
    Q["circ_share"] = circ / oc["aave_total_supply"]
    Q["eco_reserve"], Q["eco_share"] = oc["eco_reserve_balance"], oc["eco_reserve_balance"] / oc["aave_total_supply"]
    Q["staked_share"] = oc["stk_aave_holds"] / oc["aave_total_supply"]
    Q["usdc_supply_apr"], Q["usdc_borrow_apr"] = oc["usdc_supply_apr"], oc["usdc_borrow_apr"]
    Q["mc_rev_1y"], Q["mc_rev_run"], Q["mc_hold_1y"] = Q["mcap"] / Q["rev_1y"], Q["mcap"] / Q["rev_runrate"], Q["mcap"] / Q["hold_1y"]
    Q["price_at_10x"] = cfg["triggers"]["buy_price_multiple"] * Q["rev_1y"] / circ
    children = load("peer_children")
    peers = []
    for name, (cid, parent) in P["peers"].items():
        r1 = sum(window_sum(daily(load(f"peer_rev_{c}")), ref, 365) for c, par in children.items() if par == parent)
        mc = snapshot(cid, snap_t)["mcap"]
        peers.append({"name": name, "mcap": mc, "rev_1y": r1, "mc_rev": mc / r1 if r1 > 1e5 else None})
        Q[f"mc_rev|{name}"] = peers[-1]["mc_rev"] if peers[-1]["mc_rev"] is not None else float("nan")
        Q[f"mcap_peer|{name}"] = mc
    with_rev = [p_ for p_ in peers if p_["mc_rev"] is not None and p_["name"] != "Aave"]
    peer_median = float(np.median([p_["mc_rev"] for p_ in with_rev]))

    # Returns and risk.
    px = pd.read_parquet(ROOT / "data" / "prices.parquet")
    rf, dpy = PR["risk_free"], PR["days_per_year"]
    win = lambda w: px.loc[w[0]:w[1]]  # noqa: E731
    a5, dk = win(PR["a5_window"]), win(PR["deck_window"])
    Q["a5"] = {c: M.metrics(a5[c], rf, dpy) for c in a5}
    Q["deck"] = {c: M.metrics(dk[c], rf, dpy) for c in dk}
    ra, rb = dk["AAVE"].pct_change().dropna(), dk["BTC"].pct_change().dropna()
    Q["deck_corr"], Q["beta"] = float(ra.corr(rb)), M.beta(ra, rb)
    Q["var95"] = float(-ra.quantile(1 - PR["var_level"]))
    Q["a5_corr"] = float(a5["AAVE"].pct_change().corr(a5["BTC"].pct_change()))
    wk = a5.pct_change(7).dropna()
    Q["a5_week"] = {c: {"max": float(wk[c].max()), "max_date": wk[c].idxmax().date().isoformat(),
                        "min": float(wk[c].min()), "min_date": wk[c].idxmin().date().isoformat()} for c in wk}
    Q["sleeve_loss"] = D["fund_usd"] * D["sleeve"] * Q["deck"]["AAVE"]["mdd"]
    boots = M.bootstrap_beta(ra, rb, PR["bootstrap"], PR["seed"])
    bblock = M.bootstrap_beta(ra, rb, PR["bootstrap"], PR["seed"], block=7)
    beta_ci = [float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))]
    beta_ci_block = [float(np.quantile(bblock, 0.025)), float(np.quantile(bblock, 0.975))]

    # Archived CoinGecko series (my pull for the deck) against Yahoo, same window and formulas.
    def cg(cid):
        j = json.loads((ROOT / "_archive_old_version" / "final_work" / "data" / f"cg_{cid}_365.json").read_text(encoding="utf-8"))
        s_ = pd.Series({pd.Timestamp(day(t // 1000)): v for t, v in j["prices"]})
        return s_[~s_.index.duplicated(keep="first")].sort_index()
    arch_ok = (ROOT / "_archive_old_version" / "final_work" / "data" / "cg_aave_365.json").exists()
    src_gap = None
    if arch_ok:
        ca, cb = cg("aave"), cg("btc")
        idx = ca.index.intersection(cb.index)
        ca, cb = ca[idx][ca[idx].index <= pd.Timestamp(deck_day)], cb[idx][cb[idx].index <= pd.Timestamp(deck_day)]
        arch = {"AAVE": M.metrics(ca, rf, dpy), "BTC": M.metrics(cb, rf, dpy)}
        src_gap = {c: {k: abs(arch[c][k] - Q["deck"][c][k]) * 100 for k in ("total", "vol", "mdd")} for c in arch}
        src_gap["max_pp"] = max(v for c in ("AAVE", "BTC") for v in src_gap[c].values())
        src_gap["archived"] = arch
        common = ca.index.intersection(dk.index)
        src_gap["max_price_gap_pct"] = float((dk.loc[common, "AAVE"] / ca[common] - 1).abs().max() * 100)

    AQ = A.quantities(cfg, daily, window_sum, supplied, day) if A.available() else None

    # Timing sensitivity (added after the first run): Yahoo's close for d is CoinGecko's 00:00 UTC price for d+1.
    shifted = px.copy()
    shifted.index = shifted.index + pd.Timedelta(days=1)
    timing_rows = []
    for wname, w in (("deck", PR["deck_window"]), ("a5", PR["a5_window"])):
        sh = shifted.loc[w[0]:w[1]]
        for c_ in ("AAVE", "BTC"):
            m_sh = M.metrics(sh[c_], rf, dpy)
            arch_m = (src_gap["archived"][c_] if wname == "deck" else None) if src_gap else None
            timing_rows.append({"Window": "deck" if wname == "deck" else "A5", "Asset": c_,
                                "Total return, Yahoo same date": f"{Q[wname][c_]['total']:+.1%}",
                                "Total return, Yahoo shifted a day": f"{m_sh['total']:+.1%}",
                                "Total return, my CoinGecko pull": f"{(arch_m or (AQ[wname][c_] if AQ else m_sh))['total']:+.1%}"})
    timing_spread = max(abs(float(r_[k].rstrip('%')) - float(r_[k2].rstrip('%'))) for r_ in timing_rows
                        for k in ("Total return, Yahoo same date", "Total return, Yahoo shifted a day")
                        for k2 in ("Total return, my CoinGecko pull",))

    # Follow-up: the deck's triggers a month later.
    T_ = cfg["triggers"]
    fu = date.fromisoformat(D["followup_date"])
    last_full = min(fu, max(fees.index) - timedelta(days=1))
    hold_after = hold[(hold.index > deck_day) & (hold.index <= last_full)]
    fu_cg = load("cg_followup_aave")["market_data"]
    fu_price, fu_mcap = fu_cg["current_price"]["usd"], fu_cg["market_cap"]["usd"]
    rev_1y_fu = window_sum(rev, last_full, 365)
    sup_fu_day = max(d for d in sup.index if d <= last_full)
    fu_ = {"last_full_day": last_full.isoformat(), "buyback_days": int((hold_after > 0).sum()),
           "buyback_usd": float(hold_after.sum()), "sup": float(sup[sup_fu_day]), "sup_day": sup_fu_day.isoformat(),
           "fees_30d": window_sum(fees, last_full, 30), "price": fu_price, "mcap": fu_mcap, "rev_1y": rev_1y_fu,
           "price_at_10x": T_["buy_price_multiple"] * rev_1y_fu / (fu_mcap / fu_price),
           "v4_tvl": float(v4tvl[v4tvl.index <= last_full].iloc[-1])}
    fu_["buy_buyback"] = fu_["buyback_days"] >= 90
    fu_["buy_supplied"] = fu_["sup"] >= Q["sup_prehack"] and fu_["fees_30d"] > T_["buy_fees_month"]
    fu_["buy_price"] = fu_["price"] <= fu_["price_at_10x"]
    fu_["avoid_v4"] = fu_["v4_tvl"] <= T_["avoid_v4_floor_usd"]
    fu_["n_buy"] = int(fu_["buy_buyback"] + fu_["buy_supplied"] + fu_["buy_price"])

    # Deck-number check: against my archived pull and against today's re-pull.

    def look(key, src):
        cur = src
        for part in key.split("."):
            cur = cur[part]
        return float(cur)
    rows, judged, judged_arch = [], {}, {}
    for c in tgt["claims"]:
        if c["kind"] == "outside":
            judged[c["id"]] = judged_arch[c["id"]] = "not re-checked"
            rows.append({"ID": c["id"], "Where": c["where"], "Deck says": c["deck_text"], "Archived pull": c["source"],
                         "Re-pulled": "", "Verdict (archived)": "not re-checked", "Verdict (re-pulled)": "not re-checked"})
            continue
        dec = max(-Decimal(c["deck"]).as_tuple().exponent, 0) + 1
        v = look(c["key"], Q) * c["scale"]
        judged[c["id"]] = M.verdict(c["deck"], v) if np.isfinite(v) else "differs"
        va = look(c["key"], AQ) * c["scale"] if AQ else float("nan")
        judged_arch[c["id"]] = M.verdict(c["deck"], va) if np.isfinite(va) else "differs"
        rows.append({"ID": c["id"], "Where": c["where"], "Deck says": c["deck_text"],
                     "Archived pull": f"{va:,.{dec}f} {c['unit']}".strip(), "Re-pulled": f"{v:,.{dec}f} {c['unit']}".strip(),
                     "Verdict (archived)": judged_arch[c["id"]], "Verdict (re-pulled)": judged[c["id"]]})
    nums = [c for c in tgt["claims"] if c["kind"] == "number"]
    n_match = sum(judged[c["id"]] == "matches" for c in nums)
    n_match_arch = sum(judged_arch[c["id"]] == "matches" for c in nums)

    claims = {
        "c1": n_match / len(nums) >= 0.8,
        "c2": all(Q[w]["AAVE"]["total"] < Q[w]["BTC"]["total"] and Q[w]["AAVE"]["mdd"] < Q[w]["BTC"]["mdd"] for w in ("a5", "deck")),
        "c3": beta_ci[0] > 1,
        "c4": Q["mc_rev_1y"] > peer_median,
        "c5": fu_["n_buy"] == 0,
        "c6": src_gap is not None and src_gap["max_pp"] <= 1.0,
    }

    # Figures.
    figs = {}
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    for c, col in (("AAVE", V.SERIES[0]), ("BTC", V.SERIES[1])):
        ax.plot(dk.index, dk[c] / dk[c].iloc[0], color=col, lw=2, label="AAVE" if c == "AAVE" else "Bitcoin")
    ax.axhline(1, color=V.NEUTRAL, lw=1, ls="--")
    ax.set_ylabel("value of $1 invested")
    ax.set_title("$1 in AAVE and in Bitcoin over the deck window")
    ax.legend(frameon=False)
    figs["value"] = save(fig, "fig1_value_of_1.png")

    wk_sup = sup[(sup.index >= date(2024, 12, 1)) & (sup.index <= ref)]
    wk_sup = wk_sup[[d.weekday() == 4 for d in wk_sup.index]]
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.plot(pd.to_datetime(wk_sup.index), wk_sup / 1e9, color=V.SERIES[0], lw=2, label="supplied")
    b_ = bor[wk_sup.index]
    ax.plot(pd.to_datetime(b_.index), b_ / 1e9, color=V.SERIES[1], lw=2, label="borrowed")
    ax.axvline(pd.Timestamp(hack), color=V.NEUTRAL, lw=1, ls="--")
    ax.annotate("KelpDAO rsETH exploit", (pd.Timestamp(hack), ax.get_ylim()[1] * 0.92), xytext=(5, 0),
                textcoords="offset points", fontsize=9, color=V.INK)
    ax.set_ylabel("$ billion")
    ax.set_title("Aave, all chains: supplied and borrowed, weekly")
    ax.legend(frameon=False, loc="upper left")
    figs["supplied"] = save(fig, "fig2_supplied_borrowed.png")

    m2 = mon[mon.index >= "2024-12-01"]
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    x = np.arange(len(m2))
    ax.bar(x - 0.2, m2["fees"] / 1e6, width=0.4, color=V.SERIES[0], label="fees paid by borrowers")
    ax.bar(x + 0.2, m2["hold"] / 1e6, width=0.4, color=V.SERIES[1], label="paid to AAVE holders (buybacks)")
    ax.set_xticks(x[::3], [d.strftime("%b %y") for d in m2.index[::3]])
    ax.set_ylabel("$ million per month")
    ax.set_title("Aave monthly fees and holder payouts (last month partial)")
    ax.legend(frameon=False)
    figs["fees"] = save(fig, "fig3_monthly_fees.png")

    pr = sorted([p_ for p_ in peers if p_["mc_rev"] is not None], key=lambda p_: p_["mc_rev"])
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.barh([p_["name"] for p_ in pr], [p_["mc_rev"] for p_ in pr],
            color=[V.SERIES[1] if p_["name"] == "Aave" else V.SERIES[0] for p_ in pr], height=0.6)
    ax.axvline(peer_median, color=V.INK, lw=1, ls="--")
    ax.annotate("peer median", (peer_median, len(pr) - 0.6), xytext=(4, 0), textcoords="offset points", fontsize=9)
    ax.set_xlabel("market cap / trailing 12-month revenue (x)")
    ax.set_title("What the market pays for a dollar of lending revenue")
    figs["multiples"] = save(fig, "fig4_peer_multiples.png")

    pct = lambda v: f"{v:+.1%}"  # noqa: E731
    tables = {
        "deck_check": {"columns": ["ID", "Where", "Deck says", "Archived pull", "Re-pulled", "Verdict (archived)", "Verdict (re-pulled)"], "rows": rows},
        "risk": {"columns": ["Measure", "AAVE, deck window", "Bitcoin, deck window", "AAVE, A5 window", "Bitcoin, A5 window"], "rows": [
            {"Measure": lab, "AAVE, deck window": f(Q["deck"]["AAVE"][k]), "Bitcoin, deck window": f(Q["deck"]["BTC"][k]),
             "AAVE, A5 window": f(Q["a5"]["AAVE"][k]), "Bitcoin, A5 window": f(Q["a5"]["BTC"][k])}
            for lab, k, f in [("Total return", "total", pct), ("Annualized return", "ann", pct),
                              ("Annualized volatility", "vol", lambda v: f"{v:.1%}"), ("Maximum drawdown", "mdd", pct),
                              ("Sharpe ratio (rf 4%)", "sharpe", lambda v: f"{v:.2f}")]]},
        "peers": {"columns": ["Protocol", "Market cap ($bn)", "12-month revenue ($m)", "Market cap / revenue"],
                  "rows": [{"Protocol": p_["name"], "Market cap ($bn)": f"{p_['mcap'] / 1e9:.2f}",
                            "12-month revenue ($m)": f"{p_['rev_1y'] / 1e6:,.1f}",
                            "Market cap / revenue": f"{p_['mc_rev']:.1f}x" if p_["mc_rev"] else "no revenue"}
                           for p_ in sorted(peers, key=lambda p_: (p_["mc_rev"] is None, p_["mc_rev"] or 0))]},
        "followup": {"columns": ["Trigger in the deck", "Value at follow-up", "Threshold", "Met"], "rows": [
            {"Trigger in the deck": "Buybacks restart and show on-chain for a full quarter",
             "Value at follow-up": f"{fu_['buyback_days']} days with buybacks since the deck", "Threshold": "a full quarter",
             "Met": "yes" if fu_["buy_buyback"] else "no"},
            {"Trigger in the deck": "Supplied back to the pre-hack level, with fees above the monthly bar",
             "Value at follow-up": f"${fu_['sup'] / 1e9:.1f}bn supplied; ${fu_['fees_30d'] / 1e6:.1f}m fees in 30 days",
             "Threshold": f"${Q['sup_prehack'] / 1e9:.1f}bn and ${T_['buy_fees_month'] / 1e6:.0f}m", "Met": "yes" if fu_["buy_supplied"] else "no"},
            {"Trigger in the deck": "Price falls to 10x trailing revenue per token",
             "Value at follow-up": f"${fu_['price']:.2f}", "Threshold": f"${fu_['price_at_10x']:.2f}",
             "Met": "yes" if fu_["buy_price"] else "no"},
            {"Trigger in the deck": "Avoid: Aave V4 fails to grow past its deck-day deposits",
             "Value at follow-up": f"${fu_['v4_tvl'] / 1e9:.2f}bn", "Threshold": f"${T_['avoid_v4_floor_usd'] / 1e9:.1f}bn",
             "Met": "yes" if fu_["avoid_v4"] else "no"}]},
        "timing": {"columns": ["Window", "Asset", "Total return, Yahoo same date", "Total return, Yahoo shifted a day",
                               "Total return, my CoinGecko pull"], "rows": timing_rows},
        "claims": {"columns": ["Claim", "Statement", "Holds"],
                   "rows": [{"Claim": k, "Statement": cfg["claims"][k], "Holds": "yes" if v else "no"} for k, v in claims.items()]},
    }
    differs = [r for r in rows if "differs" in (r["Verdict (archived)"], r["Verdict (re-pulled)"])]
    tables["differs"] = {"columns": ["ID", "Deck says", "Archived pull", "Re-pulled"],
                         "rows": [{k: r[k] for k in ("ID", "Deck says", "Archived pull", "Re-pulled")} for r in differs]}
    res = {"q": Q, "archived_q": AQ, "peers": peers, "peer_median": peer_median, "beta_ci": beta_ci, "beta_ci_block": beta_ci_block,
           "source_gap": src_gap, "followup": fu_, "verdicts": judged, "claims": claims, "figures": figs, "tables": tables,
           "last_buyback": last_buyback.isoformat(), "first_buyback": paid.index.min().isoformat(), "timing_spread_pp": timing_spread,
           "prose": {"n_numbers": len(nums), "n_match": n_match, "n_differ": len(nums) - n_match, "n_match_arch": n_match_arch,
                     "n_differ_arch": len(nums) - n_match_arch,
                     "n_outside": len(tgt["claims"]) - len(nums), "n_hold": int(sum(claims.values())), "n_claims": len(claims),
                     "share_match": n_match / len(nums), "sleeve_usd": D["fund_usd"] * D["sleeve"],
                     "aave_mdd": Q["deck"]["AAVE"]["mdd"], "loss_k": -Q["sleeve_loss"] / 1e3,
                     "both_sharpe_negative": all(Q[w][c]["sharpe"] < 0 for w in ("a5", "deck") for c in ("AAVE", "BTC")),
                     "fu_vs_deck_price": fu_["price"] / Q["price"] - 1, "sup_gap_bn": (Q["sup_prehack"] - fu_["sup"]) / 1e9}}
    for k in ("AAVE", "BTC"):
        res["prose"][f"deck_{k}_total"] = Q["deck"][k]["total"]
    if AQ:
        res["prose"].update(rev_revision=Q["rev_1y"] / AQ["rev_1y"] - 1, fees_revision=Q["fees_1y"] / AQ["fees_1y"] - 1,
                            nov25_revision=Q["fees_nov25"] / AQ["fees_nov25"] - 1,
                            mc_rev_arch=AQ["mc_rev_1y"], price_at_10x_arch=AQ["price_at_10x"])
    res["prose"].update(buyback_weeks_paused=Q["days_without_buyback"] / 7, aave_vol_ratio=Q["deck"]["AAVE"]["vol"] / Q["deck"]["BTC"]["vol"],
                        fu_fees_ok=fu_["fees_30d"] > T_["buy_fees_month"], fu_price_gap=fu_["price"] / fu_["price_at_10x"] - 1,
                        n_peers_rev=len(with_rev), aave_rank=1 + sum(p_["mc_rev"] < Q["mc_rev_1y"] for p_ in with_rev),
                        n_deck_outside=sum(c["kind"] == "outside" for c in tgt["claims"]))
    path("reports/results.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("claims", "prose", "beta_ci", "beta_ci_block", "followup", "peer_median")}, indent=1, default=float))
    print(json.dumps({k: v for k, v in r["source_gap"].items() if k != "archived"}, indent=1))
    for row in r["tables"]["deck_check"]["rows"]:
        if row["Verdict (re-pulled)"] != "matches" or row["Verdict (archived)"] != "matches":
            print(row["ID"], row["Deck says"][:50], "|", row["Archived pull"][:20], row["Verdict (archived)"], "|", row["Re-pulled"], row["Verdict (re-pulled)"])
