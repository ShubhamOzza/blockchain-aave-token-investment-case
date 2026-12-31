"""Write notebooks/AAVE_Token_Investment_Case.ipynb (executed afterwards with nbconvert).

The notebook reloads the cached prices and protocol data, recomputes the measures, and checks each against
reports/results.json. Prose numbers are {{tokens}} rendered by tools/render.py.

    python tools/make_notebook.py           write the notebook
    python tools/make_notebook.py --check   exit 1 if the notebook's text is out of date (used by the tests)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

OUT = ROOT / "notebooks" / "AAVE_Token_Investment_Case.ipynb"

CELLS = [
("md", """# Should a crypto fund buy AAVE and hold it for two years?

Two pieces of my Blockchain and Digital Assets coursework at UT Dallas (Fall 2026) ask about the same token. Assignment
5 was a one-year lookback of AAVE, the token of the Aave lending protocol, against Bitcoin. The final project was an
investor-lens deck for a realistic {{targets.deck.fund}} crypto fund deciding whether to put {{targets.deck.sleeve}}
into AAVE for two years. My answer was "{{targets.deck.answer}}" This notebook rebuilds both after submission from
public data, checks every number on the deck, and looks at the deck's own buy triggers a month later.

Short version. The deck's arithmetic holds: all {{results.prose.n_match_arch}} of its {{results.prose.n_numbers}}
numbers reproduce from my archived pull of 28 November. Re-pulled today, only {{results.prose.n_match}} match to their
printed precision. That is because the sources changed, not because the numbers were wrong: DefiLlama has since raised
Aave's 12-month revenue by {{results.prose.rev_revision:.1%}}, and a one-year return on a token that moves several
percent a day shifts by up to {{results.timing_spread_pp:.1f}} points depending on the hour the end price is taken. The
answer does not change. AAVE lost more than Bitcoin in both windows, with beta above 1. Holders have received nothing
since {{results.last_buyback}}, and a month later none of the three buy triggers is met.

Main results.

* Deck window: AAVE {{results.q.deck.AAVE.total:+.1%}} against Bitcoin {{results.q.deck.BTC.total:+.1%}}; maximum
  drawdown {{results.q.deck.AAVE.mdd:.1%}} against {{results.q.deck.BTC.mdd:.1%}}.
* Beta to Bitcoin {{results.q.beta:.2f}}, 95% bootstrap interval {{results.beta_ci.0:.2f}} to
  {{results.beta_ci.1:.2f}}.
* Market cap {{results.q.mc_rev_1y:.1f}} times trailing revenue on today's data
  ({{results.prose.mc_rev_arch:.1f}} on the deck's), against a peer median of {{results.peer_median:.1f}}.
* {{results.prose.n_hold}} of the {{results.prose.n_claims}} claims I registered before pulling data hold; the one
  that fails is the reproduction claim on re-pulled data."""),

("md", """## 0. Setup

The code is in `src/aavecase/`. `fetch.py` pulls prices, protocol data, market caps and on-chain token supply and
caches them, `measures.py` holds the return and risk formulas and the number check, `archive.py` recomputes the deck's
numbers from my archived pull, and `python -m aavecase.run_all` writes `reports/results.json` and the figures. This
cell loads everything and defines helpers for a stored table, a stored figure and a check against stored results."""),

("code", """import json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from IPython.display import Image, display

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from aavecase import measures as M
from aavecase.config import load_config

cfg = load_config()
PR = cfg["prices"]
res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
px = pd.read_parquet(ROOT / "data" / "prices.parquet")
pd.set_option("display.width", 170)

def tab(name):
    t = res["tables"][name]
    return pd.DataFrame(t["rows"], columns=t["columns"])

def fig(key):
    display(Image(str(ROOT / res["figures"][key])))

def same(a, b, tol=1e-9):
    assert np.isclose(a, b, rtol=tol, atol=tol), (a, b)

print(px.index.min().date(), "to", px.index.max().date(), len(px), "daily closes")"""),

("md", """## 1. The briefs, and where I left off

Assignment 5 asked for one token other than BTC or ETH, a trailing 12-month daily price history, four measures against
Bitcoin (total return, annualized volatility, maximum drawdown, Sharpe ratio at a {{config.prices.risk_free:.1%}}
risk-free rate) and a short memo. It warned that a negative Sharpe ratio cannot rank two assets. The final project
asked for a yes, no or not-yet on a real use case, with an investor lens allowed: how the token captures value, how
much new supply is coming, how its market value compares with revenue and with peers, at least three sourced data
points including on-chain data, return and risk numbers, at least three risks, and what would change my mind.

My deck answered "{{targets.deck.answer}}" for the {{targets.deck.fund}} fund. Its numbers came from a script run on
one day's API pulls. Reading it again:

| | Submission | This version | Why |
|---|---|---|---|
| Prices | CoinGecko, pulled 28 Nov | Yahoo Finance, re-pulled, plus my archived CoinGecko pull | CoinGecko's public API no longer serves a start date over a year back |
| Protocol data | one day's DefiLlama snapshot | re-pulled daily series, pinned to the deck date | lets the deck be checked against the data a reader can get |
| Deck numbers | printed | each one checked against the archived pull and the re-pull | separates arithmetic errors from data changes |
| Beta | point estimate | with a bootstrap interval | a beta estimated from one year of data needs an error bar |
| Buy triggers | stated | checked against data to {{config.decision.followup_date}} | the deck said what would change my mind; a month later is a fair first look |"""),

("md", """## 2. Design choices

| Choice | What I did | Why |
|---|---|---|
| Windows | A5: {{config.prices.a5_window.0}} to {{config.prices.a5_window.1}}; deck: {{config.prices.deck_window.0}} to {{config.prices.deck_window.1}} | the two submissions' own windows |
| Annualizing | {{config.prices.days_per_year}} days | crypto trades every day |
| Sharpe numerator | annualized return minus {{config.prices.risk_free:.0%}} | as the brief requires; and never used to rank when negative |
| Beta interval | {{config.prices.bootstrap:,}} paired bootstrap draws of daily returns; 7-day blocks as a check | daily crypto returns cluster, so blocks guard against too narrow an interval |
| VaR | historical, one day, {{config.prices.var_level:.0%}} | no distribution assumed |
| Supplied | DefiLlama TVL plus borrowed | DefiLlama's lending TVL is supplied minus borrowed |
| 12-month totals | 365 full days before the deck date | matches how DefiLlama's own 1-year total was defined that day |
| Peer multiple | market cap at the deck's snapshot time over 12-month revenue of each parent's lending products | same scope as the deck |
| Number check | half a unit of the last printed digit | fixed in `config.yaml` before the data |

There is no prediction target here, so no model is trained. The life cycle steps that apply are data collection,
validation against an earlier pull, profiling, the measures, valuation and a check of each registered claim."""),

("md", """## 3. Return and risk in both windows

The cell recomputes every measure from the Yahoo closes and checks it against the stored results."""),

("code", """rf, dpy = PR["risk_free"], PR["days_per_year"]
for w in ("a5", "deck"):
    lo, hi = PR[f"{w}_window"]
    for c in ("AAVE", "BTC"):
        m = M.metrics(px.loc[lo:hi, c], rf, dpy)
        for k in ("total", "vol", "mdd", "sharpe"):
            same(m[k], res["q"][w][c][k])
fig("value")
tab("risk")"""),

("md", """Over the deck window AAVE fell {{results.q.deck.AAVE.total:.1%}} and Bitcoin
{{results.q.deck.BTC.total:.1%}}. AAVE's volatility was {{results.prose.aave_vol_ratio:.1f}} times Bitcoin's and its
worst point was {{results.q.deck.AAVE.mdd:.1%}} below its high, on {{results.q.deck.AAVE.mdd_date}}. Both Sharpe ratios
are negative in both windows, so as the brief warns they cannot rank the two: with a negative excess return, more
volatility pulls the ratio toward zero and makes the riskier asset look better. On the two measures that can rank them,
total return and drawdown, Bitcoin was better in both windows. On a {{results.prose.sleeve_usd:,.0f}} dollar position,
the drawdown is a paper loss of about {{results.prose.loss_k:,.0f}} thousand dollars."""),

("code", """lo, hi = PR["deck_window"]
ra, rb = px.loc[lo:hi, "AAVE"].pct_change().dropna(), px.loc[lo:hi, "BTC"].pct_change().dropna()
same(M.beta(ra, rb), res["q"]["beta"])
print(f"beta {M.beta(ra, rb):.3f} | iid interval {res['beta_ci'][0]:.2f}-{res['beta_ci'][1]:.2f}"
      f" | 7-day blocks {res['beta_ci_block'][0]:.2f}-{res['beta_ci_block'][1]:.2f}")
print(f"correlation {ra.corr(rb):.2f} | 1-day 95% VaR {-ra.quantile(0.05):.2%}")"""),

("md", """Beta is {{results.q.beta:.2f}} with an interval of {{results.beta_ci.0:.2f}} to {{results.beta_ci.1:.2f}}
({{results.beta_ci_block.0:.2f}} to {{results.beta_ci_block.1:.2f}} with 7-day blocks), so the deck's reading holds:
AAVE moves more than one for one with Bitcoin. With a correlation of {{results.q.deck_corr:.2f}}, adding it to a
crypto fund adds more of the same exposure, not diversification. On one day in twenty it fell
{{results.q.var95:.1%}} or more."""),

("md", """## 4. Why two price sources disagree

CoinGecko labels each daily price with the date at 00:00 UTC; Yahoo labels its close with the day that ends at that
moment. So CoinGecko's price for a date is Yahoo's close for the day before. I found this after the first run, when
the same-date prices differed by a median of a few percent. The table shows the total return three ways."""),

("code", """tab("timing")"""),

("md", """Shifting Yahoo by a day lines the A5 window up with my CoinGecko pull almost exactly. The deck window does not
line up either way, because its last CoinGecko point was an intraday price taken at the time of my pull, not a midnight
price. The spread across these versions is up to {{results.timing_spread_pp:.1f}} percentage points. Printing a
one-year return to a tenth of a point claims more precision than the timing supports. The registered comparison (c6)
uses same-date prices and holds: the measures differ by at most {{results.source_gap.max_pp:.2f}} points. The ranking
of AAVE against Bitcoin is the same in every version."""),

("md", """## 5. Where the interest goes

Aave charges borrowers interest. Most of it goes to lenders; the protocol keeps a share as revenue; and from {{results.first_buyback}}
part of that revenue bought AAVE back, which is how holders were paid. The cell recomputes the 12-month totals."""),

("code", """q = res["q"]
print(f"fees {q['fees_1y']/1e6:,.1f}m | revenue {q['rev_1y']/1e6:,.1f}m ({q['take_rate']:.1%}) | "
      f"to holders {q['hold_1y']/1e6:,.1f}m | last buyback {res['last_buyback']} ({q['days_without_buyback']} days before the deck)")
fig("fees")"""),

("md", """Borrowers paid {{results.q.fees_1y:,.0f}} dollars of interest in the 12 months to the deck date, the protocol
kept {{results.q.rev_1y:,.0f}} ({{results.q.take_rate:.1%}}), and {{results.q.hold_1y:,.0f}} went to buying AAVE back.
The last buyback was on {{results.last_buyback}}, the day after the KelpDAO exploit; by the deck date holders had
received nothing for {{results.q.days_without_buyback}} days, about {{results.prose.buyback_weeks_paused:.0f}} weeks.
Fees roughly halved over the year, from {{results.q.fees_nov25:,.0f}} dollars in November 2025 to
{{results.q.fees_oct26:,.0f}} in October 2026 on today's data."""),

("md", """## 6. Deposits and borrows

The cell checks the supplied and borrowed figures around the exploit and a year apart."""),

("code", """print(f"supplied {q['sup_1y']/1e9:.1f}bn a year before -> {q['sup_now']/1e9:.1f}bn ({q['sup_change_1y']:+.1%}); "
      f"around the exploit {q['sup_prehack']/1e9:.1f}bn -> {q['sup_post_week']/1e9:.1f}bn ({q['sup_hack_change']:+.1%}); "
      f"borrowed now {q['bor_now']/1e9:.1f}bn")
fig("supplied")"""),

("md", """Total supplied fell from {{results.q.sup_1y:,.0f}} to {{results.q.sup_now:,.0f}} dollars over the year
({{results.q.sup_change_1y:+.1%}}). Most of the fall came in one week: {{results.q.sup_hack_change:+.1%}} in the week
after the KelpDAO exploit, when attackers minted unbacked rsETH, posted it on Aave as collateral and borrowed real ETH.
Borrowing fell with deposits, which is why fees halved."""),

("md", """## 7. The token: supply and value

Supply is read on-chain at block {{config.chain.block:,}}, the block the deck cites. The market cap is CoinGecko's at
the minute of my 28 November pull."""),

("code", """print(f"circulating {q['circ_share']:.1%} | ecosystem reserve {q['eco_reserve']:,.0f} AAVE ({q['eco_share']:.1%}) | "
      f"staked {q['staked_share']:.1%} | price {q['price']:.2f} | market cap {q['mcap']/1e9:.2f}bn")
fig("multiples")
tab("peers")"""),

("md", """Dilution is not the problem: {{results.q.circ_share:.1%}} of the supply already circulates and
{{results.q.eco_share:.1%}} sits in the ecosystem reserve. Value capture is. On today's data the market cap is
{{results.q.mc_rev_1y:.1f}} times trailing revenue and {{results.q.mc_hold_1y:.0f}} times what holders actually
received. Among the {{results.prose.n_peers_rev}} peers with revenue the median multiple is
{{results.peer_median:.1f}}; Aave ranks {{results.prose.aave_rank}} from the cheapest of the seven. Sky and Maple are
far cheaper per dollar of revenue."""),

("md", """## 8. Checking every number on the deck

Each of the {{results.prose.n_numbers}} numbers on the deck and in Assignment 5 is recomputed twice: from my archived
pull of 28 November, and from today's re-pull. {{results.prose.n_deck_outside}} more are news or vendor facts; they are
listed with their source and not re-checked."""),

("code", """t = tab("deck_check")
print((t["Verdict (archived)"]).value_counts().to_dict(), "|", (t["Verdict (re-pulled)"]).value_counts().to_dict())
tab("differs")"""),

("md", """From the archived pull all {{results.prose.n_match_arch}} numbers match, so the deck computed what it said
from the data it had. From the re-pull {{results.prose.n_differ}} differ, for two reasons. DefiLlama revised its
series: 12-month revenue is now {{results.prose.rev_revision:+.1%}} on what it showed on 28 November, fees
{{results.prose.fees_revision:+.1%}}, and November 2025 fees {{results.prose.nov25_revision:+.1%}}. Every multiple
built on revenue moved with it, and the "buy at 10x revenue" price rose from
{{results.prose.price_at_10x_arch:.2f}} to {{results.q.price_at_10x:.2f}} dollars. The price measures differ for the
timing reason in section 4."""),

("md", """## 9. The deck's triggers, a month later

The deck said what would make me buy: buybacks back on-chain for a full quarter; total supplied back to the pre-exploit
level with fees above ${{config.triggers.buy_fees_month:,.0f}} a month; or the price down to 10 times trailing
revenue per token. It also named an avoid signal: Aave V4 failing to grow past its deck-day deposits."""),

("code", """tab("followup")"""),

("md", """None of the three buy triggers is met at {{results.followup.last_full_day}}. There were
{{results.followup.buyback_days}} days with buybacks after the deck. Fees did clear the bar
(${{results.followup.fees_30d:,.0f}} in the last 30 days), but supplied is
{{results.prose.sup_gap_bn:.1f}} billion dollars short of the pre-exploit level. The price,
{{results.followup.price:.2f}} dollars, is {{results.prose.fu_price_gap:.0%}} above 10 times trailing revenue. The avoid
signal is not triggered either: V4 holds {{results.followup.v4_tvl:,.0f}} dollars. A quarter-long buyback trigger could
not have been met in one month, so for that trigger this check is only a first look."""),

("md", """## 10. The claims I registered before pulling data

I wrote these in `config.yaml` and committed them before this rebuild pulled anything. I had both submissions, so c2
and c3 were close to known. c1, c5 and c6 were open."""),

("code", """tab("claims")"""),

("md", """{{results.prose.n_hold}} of {{results.prose.n_claims}} hold. c1 fails: {{results.prose.n_match}} of
{{results.prose.n_numbers}} numbers ({{results.prose.share_match:.0%}}) match on re-pulled data, below the 80% I
registered. Against the archived pull every number matches, so the failure measures how much the sources moved in a
month, not an error in the deck."""),

("md", """## 11. Re-evaluation

What holds up. Every deck and Assignment 5 number reproduces from the data I pulled at the time. The investment reading
holds on re-pulled data: AAVE lost more than Bitcoin, swung {{results.prose.aave_vol_ratio:.1f}} times as hard, has a beta above 1 with an interval
that excludes 1, trades above the peer median per dollar of revenue, and has paid holders nothing since April.

What does not. The printed precision. On re-pulled data most numbers move in their last digit or more, because
DefiLlama revised Aave's revenue and because a one-year return depends on the hour of the end price.

Why, in order. First, DefiLlama's series are not frozen: revenue for past days was restated after my pull. Second,
the two price sources stamp the same price with different dates, and AAVE moves enough in a day for that to show.
Third, the deck's last price was an intraday quote, so its window is not quite a year of daily closes.

What I got wrong in the plan. I expected 80% of the numbers to reproduce from re-pulled data (c1) and did not
anticipate source revisions. After pre-registration I added the archived-pull column, the timing table and a
three-day margin on the price download; none changes a registered claim's verdict.

Limits. News facts on the deck (the exploit's size, the oracle incident, the credit line, the SEC closure, the margin
rate, Celsius) are cited, not re-checked. DefiLlama's figures are its own estimates of on-chain activity. The fund is
realistic, not real."""),

("md", """## 12. Wrap up

No, not yet. On re-pulled data AAVE lost {{results.q.deck.AAVE.total:.1%}} over the deck year against Bitcoin's
{{results.q.deck.BTC.total:.1%}}, with a {{results.q.deck.AAVE.mdd:.0%}} drawdown and a beta of {{results.q.beta:.2f}}.
Holders have been paid nothing since {{results.last_buyback}}, and the token costs {{results.q.mc_rev_1y:.1f}} times
trailing revenue against a peer median of {{results.peer_median:.1f}}. A month after the deck none of its buy triggers
is met, so "watch" still stands."""),
]


CURRENCY = re.compile(r"(?<![\\$])\$(?=\d[\d,]*(?:\.\d+)?(?![\d\\^_{}]))")


def escape_dollars(md: str) -> str:
    """Write "$5" as "\\$5" so Jupyter and GitHub do not read two amounts as one formula.

    Code and any paragraph with real math (a backslash, ^, _ or braces between dollar signs)
    are left as they are.
    """
    chunks = re.split(r"(```.*?```)", md, flags=re.S)
    for i, chunk in enumerate(chunks):
        if chunk.startswith("```"):
            continue
        paras = re.split(r"(\n\s*\n)", chunk)
        for j, para in enumerate(paras):
            if re.search(r"\$[^$\n]*[\\^_{}][^$\n]*\$", re.sub(r"`[^`\n]*`", "", para)):
                continue
            bits = re.split(r"(`[^`\n]*`)", para)
            paras[j] = "".join(b if b.startswith("`") else CURRENCY.sub(r"\\$", b) for b in bits)
        chunks[i] = "".join(paras)
    return "".join(chunks)


def build(ctx: dict) -> nbf.NotebookNode:
    cells = []
    for kind, text in CELLS:
        if kind == "md":
            cells.append(nbf.v4.new_markdown_cell(escape_dollars(render_text(text, ctx))))
        else:
            cells.append(nbf.v4.new_code_cell(text))
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return nb


def markdown_of(nb) -> list[str]:
    return [c["source"] for c in nb["cells"] if c["cell_type"] == "markdown"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    nb = build(load_context(ROOT))
    if args.check:
        current = nbf.read(OUT, as_version=4) if OUT.exists() else None
        if current is None or markdown_of(current) != markdown_of(nb):
            print("out of date:", OUT.relative_to(ROOT))
            sys.exit(1)
        print("up to date")
    else:
        OUT.parent.mkdir(exist_ok=True)
        nbf.write(nb, OUT)
        print(OUT.relative_to(ROOT))
