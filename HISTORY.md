# History

A research log for this repository, one entry per commit, mistakes included.

## Pre-register windows, triggers, claims and plan

I committed config.yaml and docs/proposal.md before this rebuild pulled any data. The windows are the two submissions'
own; the buy and avoid triggers are copied from the deck; the half-unit rule and claims c1 to c6 were fixed here. I had
both submissions and the deck's script, so c2 (AAVE lost more than Bitcoin) and c3 (beta above 1) were close to known.
c1 (80% of deck numbers reproduce from re-pulled data), c5 (no trigger met a month later) and c6 (Yahoo agrees with my
CoinGecko pull within a point) were open.

## Rebuild, check the deck, follow up and write up

src/aavecase/fetch.py pulls Yahoo prices, DefiLlama daily series, CoinGecko market caps at the minute of my original
pull, and AAVE supply at block 26,516,336. The on-chain reads came back identical to the deck's.

Things I found:

- On re-pulled data only 28 of 62 numbers matched, so c1 failed. Recomputing the same numbers from my archived
  28 November responses gave 62 of 62. The difference is the data: DefiLlama restated Aave's 12-month revenue up by
  about 11% after my pull, and every revenue multiple moved with it.
- The same-date Yahoo and CoinGecko prices differed by a median of 2.3%. CoinGecko stamps a price with the date at
  00:00 UTC, which is Yahoo's close for the previous day. Shifted by a day, the A5 window matches my CoinGecko series
  almost exactly. The deck window still does not, because its last CoinGecko point was an intraday quote.
- I first switched the primary analysis to the shifted prices. That made the deck-window gap larger, not smaller, and
  the shift was not in the registered plan, so I reverted it. The registered same-date comparison is primary; the
  shift is a labelled sensitivity table.
- The first shifted A5 window dropped its first day because the price download started on the window's first date.
  The download now starts three days earlier.
- A month after the deck, fees cleared the deck's monthly bar but supplied was still about $21bn short of the
  pre-exploit level, buybacks had not restarted and the price was a third above 10x trailing revenue. No buy trigger
  is met.

Added after pre-registration: the archived-pull column, the timing table and the earlier download start. None changes a
registered claim's verdict.

The config key for the AAVE contract address was renamed from aave_token to aave_contract before the first commit of
results, because the secret scanner reads "token: 0x..." as a credential. The address itself is unchanged.

## Dollar amounts no longer read as math

Jupyter and GitHub's notebook viewer read two dollar amounts in the same paragraph as the two ends of a formula,
so the words between them came out in math italics with the spaces gone. `tools/make_notebook.py` now writes each
amount with an escaped sign (`\$`), leaving code and any paragraph with real math alone. Only the markdown text
changed; the code cells and their outputs are the ones already executed, and `--check` still passes.
