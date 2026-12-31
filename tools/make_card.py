"""Write reports/card.json, the portfolio card, from results.json. The thumbnail draws the value of $1 in AAVE and in
Bitcoin over the deck window, so the card carries no typed number.

    python tools/make_card.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

DESC = ("An investor-lens case on the AAVE token rebuilt from public data. AAVE lost {{results.q.deck.AAVE.total:.0%}} "
        "against Bitcoin's {{results.q.deck.BTC.total:.0%}} with beta {{results.q.beta:.2f}}, holders have been paid nothing "
        "since {{results.last_buyback}}, and all {{results.prose.n_numbers}} deck numbers reproduce from the original pull.")


def thumb(ctx: dict) -> str:
    lo, hi = ctx["config"]["prices"]["deck_window"]
    px = pd.read_parquet(ROOT / "data" / "prices.parquet").loc[lo:hi]
    px = px / px.iloc[0]
    top, bot = float(px.max().max()), float(px.min().min())
    parts = ['<svg viewBox="0 0 320 160" preserveAspectRatio="none">',
             '<text x="160" y="16" font-family="IBM Plex Mono,monospace" font-size="8.5" fill="rgba(20,30,20,.45)" '
             'text-anchor="middle">VALUE OF $1: AAVE AND BITCOIN</text>']
    for col, colr in (("BTC", "#f47230"), ("AAVE", "#257de0")):
        s = px[col].to_numpy()
        pts = " ".join(f"{14 + 292 * i / (len(s) - 1):.1f},{150 - 120 * (v - bot) / (top - bot):.1f}" for i, v in enumerate(s))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{colr}" stroke-width="2"/>')
    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    ctx = load_context(ROOT)
    card = {"tag": "Course project",
            "title": "Should a Crypto Fund Buy AAVE? An Investor Case, Rebuilt",
            "desc": render_text(DESC, ctx),
            "stack": ["Python", "DefiLlama", "On-chain data", "Risk metrics", "Valuation"],
            "page": "projects/blockchain-aave-token-investment-case.html",
            "thumb": thumb(ctx)}
    out = ROOT / "reports" / "card.json"
    out.write_text(json.dumps(card, indent=1, ensure_ascii=False), encoding="utf-8")
    print(out.relative_to(ROOT))
