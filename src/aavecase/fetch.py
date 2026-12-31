"""Pull every input from public sources and cache it in data/.

    PYTHONPATH=src python -m aavecase.fetch

Prices come from Yahoo Finance, protocol data from DefiLlama, market caps from CoinGecko and token supply from an
Ethereum archive node at the block the deck cites. Nothing here needs an API key.
"""
from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timezone

import pandas as pd
import yfinance as yf
from web3 import Web3

from aavecase.config import load_config, path

CFG = load_config()
H = {"User-Agent": "python-research-client"}
SNAPSHOT = "2026-11-28T21:07:54Z"   # time of the deck's CoinGecko pull (from my archived response's last_updated)


def get(url: str, name: str, pause: float = 1.5) -> dict:
    f = path(f"data/raw/{name}.json")
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    last = None
    for attempt in range(6):
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=180).read()
            f.write_bytes(body)
            time.sleep(pause)
            return json.loads(body)
        except Exception as err:  # noqa: BLE001 - rate limits: back off and retry
            last = err
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"{name}: {last}")


def prices() -> None:
    first = min(CFG["prices"]["a5_window"][0], CFG["prices"]["deck_window"][0])
    lo = (pd.Timestamp(first) - pd.Timedelta(days=3)).date().isoformat()   # room for the one-day timing check
    end = (pd.Timestamp(CFG["decision"]["followup_date"]) + pd.Timedelta(days=1)).date().isoformat()
    out = {}
    for name, tic in CFG["prices"]["tickers"].items():
        d = yf.download(tic, start=lo, end=end, progress=False, auto_adjust=False)["Close"]
        out[name] = d.iloc[:, 0] if isinstance(d, pd.DataFrame) else d
    df = pd.DataFrame(out).dropna()
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    df.index.name = "date"
    df.to_parquet(path("data/prices.parquet"))
    print("prices", len(df), df.index.min().date(), df.index.max().date())


def defillama() -> None:
    base, slug = CFG["protocol"]["defillama"], CFG["protocol"]["slug"]
    for kind in ("dailyFees", "dailyRevenue", "dailyHoldersRevenue"):
        get(f"{base}/summary/fees/{slug}?dataType={kind}", f"aave_{kind}")
    get(f"{base}/protocol/{slug}", "aave_protocol")
    get(f"{base}/protocol/{CFG['protocol']['v4_slug']}", "aave_v4")
    ov = get(f"{base}/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true&dataType=dailyRevenue",
             "overview_revenue")
    parents = {v[1] for v in CFG["protocol"]["peers"].values()}
    children = sorted({r["slug"] for r in ov["protocols"] if r.get("parentProtocol") in parents
                       and r.get("category") in ("Lending", "CDP")})
    for c in children:
        get(f"{base}/summary/fees/{c}?dataType=dailyRevenue", f"peer_rev_{c}")
    json.dump({r["slug"]: r.get("parentProtocol") for r in ov["protocols"] if r["slug"] in children},
              open(path("data/raw/peer_children.json"), "w"), indent=1)
    print("defillama ok,", len(children), "peer lending products")


def coingecko() -> None:
    t = int(datetime.fromisoformat(SNAPSHOT.replace("Z", "+00:00")).timestamp())
    for name, (cid, _) in CFG["protocol"]["peers"].items():
        get(f"https://api.coingecko.com/api/v3/coins/{cid}/market_chart/range?vs_currency=usd&from={t - 3600}&to={t + 3600}",
            f"cg_snapshot_{cid}", pause=8)
    f = datetime.fromisoformat(CFG["decision"]["followup_date"]).replace(tzinfo=timezone.utc)
    get(f"https://api.coingecko.com/api/v3/coins/aave/history?date={f:%d-%m-%Y}&localization=false", "cg_followup_aave", pause=8)
    print("coingecko ok")


def onchain() -> None:
    c = CFG["chain"]
    f = path("data/raw/onchain.json")
    if f.exists():
        return
    w3 = Web3(Web3.HTTPProvider(c["rpc_url"], request_kwargs={"timeout": 60}))
    erc20 = [{"name": "totalSupply", "inputs": [], "outputs": [{"type": "uint256"}], "stateMutability": "view", "type": "function"},
             {"name": "balanceOf", "inputs": [{"type": "address"}], "outputs": [{"type": "uint256"}], "stateMutability": "view", "type": "function"}]
    aave = w3.eth.contract(address=Web3.to_checksum_address(c["aave_contract"]), abi=erc20)
    stk = w3.eth.contract(address=Web3.to_checksum_address(c["stk_aave"]), abi=erc20)
    b = c["block"]
    res = {"block": b, "timestamp": w3.eth.get_block(b)["timestamp"],
           "aave_total_supply": aave.functions.totalSupply().call(block_identifier=b) / 1e18,
           "eco_reserve_balance": aave.functions.balanceOf(Web3.to_checksum_address(c["ecosystem_reserve"])).call(block_identifier=b) / 1e18,
           "stk_aave_holds": aave.functions.balanceOf(Web3.to_checksum_address(c["stk_aave"])).call(block_identifier=b) / 1e18,
           "stk_total_supply": stk.functions.totalSupply().call(block_identifier=b) / 1e18}
    data = "0x35ea6a75" + c["usdc"][2:].lower().rjust(64, "0")      # getReserveData(USDC) on the V3 pool
    raw = w3.eth.call({"to": Web3.to_checksum_address(c["pool_v3"]), "data": data}, block_identifier=b).hex()
    raw = raw[2:] if raw.startswith("0x") else raw
    words = [int(raw[i:i + 64], 16) for i in range(0, len(raw), 64)]
    res["usdc_supply_apr"], res["usdc_borrow_apr"] = words[2] / 1e27, words[4] / 1e27   # ray (1e27) APRs
    f.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("onchain", res)


if __name__ == "__main__":
    prices()
    defillama()
    coingecko()
    onchain()
