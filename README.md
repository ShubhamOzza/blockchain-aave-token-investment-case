# Should a crypto fund buy AAVE and hold it for two years?

Two pieces of my Blockchain and Digital Assets coursework at UT Dallas (Fall 2026) ask about the same token: Assignment
5, a one-year lookback of AAVE against Bitcoin, and the final project, an investor-lens deck for a realistic
$40M crypto fund weighing a position of 3% (about $1.2M) for two years. The deck's answer was
"Watch. Not yet." This repository rebuilds both after submission from public data (Yahoo Finance, DefiLlama,
CoinGecko and an Ethereum archive node), checks every number on the deck, and checks the deck's buy triggers a month
later.

All 62 of the 62 deck and Assignment 5 numbers reproduce from my
archived pull of 28 November. On data re-pulled today only 28 match to their printed precision:
DefiLlama has since restated Aave's 12-month revenue (+10.7%), and a one-year return on
AAVE moves by up to 1.9 points with the hour of the end price. The answer stands. AAVE lost
-49.5% over the deck year against Bitcoin's -34.7%, with beta
1.29 (95% interval 1.13 to 1.47). Holders have received
nothing since 2026-04-19, and at 2026-12-30 none of the three buy triggers is met.

## Return and risk

| Measure | AAVE, deck window | Bitcoin, deck window | AAVE, A5 window | Bitcoin, A5 window |
|---|---|---|---|---|
| Total return | -49.5% | -34.7% | -39.5% | -29.0% |
| Annualized return | -49.6% | -34.8% | -39.6% | -29.1% |
| Annualized volatility | 83.6% | 44.4% | 83.9% | 44.6% |
| Maximum drawdown | -69.9% | -39.6% | -69.9% | -39.6% |
| Sharpe ratio (rf 4%) | -0.64 | -0.87 | -0.52 | -0.74 |

Both Sharpe ratios are negative in both windows, so they cannot rank the two assets; total return and drawdown can,
and Bitcoin is better on both.

![$1 in AAVE and in Bitcoin over the deck window](figures/fig1_value_of_1.png)

## The protocol and the token

Borrowers paid 582,148,049 dollars of interest in the 12 months to the deck date; the protocol kept
16.1%, and 16,183,848 went to buying AAVE back before buybacks stopped on
2026-04-19. Total supplied fell -47% over the year, most of it in the week
after the KelpDAO rsETH exploit.

![Aave supplied and borrowed](figures/fig2_supplied_borrowed.png)

![Aave monthly fees and holder payouts](figures/fig3_monthly_fees.png)

| Protocol | Market cap ($bn) | 12-month revenue ($m) | Market cap / revenue |
|---|---|---|---|
| Maple | 0.08 | 15.0 | 5.1x |
| Sky (Maker) | 1.10 | 191.8 | 5.7x |
| Spark | 0.04 | 4.3 | 10.1x |
| Aave | 1.42 | 93.8 | 15.1x |
| Kamino | 0.14 | 8.2 | 16.9x |
| Fluid | 0.12 | 6.0 | 20.5x |
| Compound | 0.18 | 3.2 | 55.3x |
| Morpho | 1.12 | 0.0 | no revenue |

![Market cap over revenue, lending protocols](figures/fig4_peer_multiples.png)

## The deck's triggers a month later

| Trigger in the deck | Value at follow-up | Threshold | Met |
|---|---|---|---|
| Buybacks restart and show on-chain for a full quarter | 0 days with buybacks since the deck | a full quarter | no |
| Supplied back to the pre-hack level, with fees above the monthly bar | $23.6bn supplied; $76.4m fees in 30 days | $44.4bn and $60m | no |
| Price falls to 10x trailing revenue per token | $90.63 | $68.30 | no |
| Avoid: Aave V4 fails to grow past its deck-day deposits | $1.03bn | $0.9bn | no |

## Deck numbers that move on re-pulled data

| ID | Deck says | Archived pull | Re-pulled |
|---|---|---|---|
| D5 | $28.0B supplied, 27 Nov 2026 | 27.97 $bn | 27.92 $bn |
| D7 | $586M paid by borrowers as interest (12 months) | 586.4 $m | 582.1 $m |
| D8 | $84.7M kept by the protocol | 84.69 $m | 93.75 $m |
| D9 | kept by the protocol (14.4%) | 14.44 % | 16.10 % |
| D17 | Market cap / 12-month revenue, Sky (Maker): 5.9x | 5.90 x | 5.75 x |
| D18 | Market cap / 12-month revenue, Spark: 9.8x | 9.76 x | 10.09 x |
| D19 | Market cap / 12-month revenue, Aave: 16.8x | 16.79 x | 15.14 x |
| D22 | Market cap / 12-month revenue, Compound: 55.5x | 55.47 x | 55.35 x |
| D23 | At $92.08 | 92.080 $ | 91.927 $ |
| D25 | 20.5x the last 90 days of revenue annualized | 20.47 x | 18.26 x |
| D33 | -59% monthly fees | -58.6 % | -55.4 % |
| D34 | $96M in Nov 2025 | 96.1 $m | 89.5 $m |
| D37 | Total return, AAVE (deck window) | -50.36 % | -49.55 % |
| D38 | Total return, Bitcoin (deck window) | -34.78 % | -34.71 % |
| D39 | Annualized volatility, AAVE (deck window) | 84.05 % | 83.60 % |
| D40 | Annualized volatility, Bitcoin (deck window) | 44.16 % | 44.43 % |
| D43 | Sharpe ratio, AAVE | -0.648 | -0.642 |
| D44 | Sharpe ratio, Bitcoin | -0.880 | -0.873 |
| D45 | Total return, A5 window, AAVE | -37.94 % | -39.50 % |
| D46 | Total return, A5 window, Bitcoin | -30.87 % | -29.01 % |
| D48 | Beta to BTC | 1.303 | 1.287 |
| D49 | 1-day 95% VaR | 6.46 % | 6.45 % |
| D55 | 17x trailing revenue | 16.8 x | 15.1 x |
| D56 | 20x the current run rate | 20.5 x | 18.3 x |
| D57 | Price falls to about $55, which is 10x trailing revenue | 54.8 $ | 60.7 $ |
| A1 | A5 total return, AAVE | -37.942 % | -39.502 % |
| A2 | A5 total return, BTC | -30.874 % | -29.007 % |
| A3 | A5 annualized volatility, AAVE | 84.424 % | 83.915 % |
| A4 | A5 annualized volatility, BTC | 44.249 % | 44.592 % |
| A6 | A5 maximum drawdown, BTC | -39.560 % | -39.586 % |
| A8 | AAVE largest 7-day gain +64.7% | 64.68 % | 64.88 % |
| A9 | AAVE largest 7-day loss -31.3% | -31.34 % | -31.43 % |
| A10 | BTC largest 7-day gain +24.3% | 24.34 % | 24.39 % |
| A11 | BTC largest 7-day loss -25.8% | -25.82 % | -25.85 % |

The full check of all 62 numbers is in the notebook. A number matches when it is within half a
unit of its last printed digit, a rule committed in [config.yaml](config.yaml) before any data was pulled.

## Claims registered before the data

| Claim | Statement | Holds |
|---|---|---|
| c1 | At least 80% of the deck's numbers reproduce from re-pulled data to their printed precision | no |
| c2 | AAVE lost more than BTC and had the deeper drawdown, in both the A5 and the deck windows | yes |
| c3 | AAVE's beta to BTC is above 1 (95% bootstrap interval above 1) in the deck window | yes |
| c4 | AAVE's market cap to trailing revenue is above the median of the peers that have revenue | yes |
| c5 | None of the deck's three buy triggers is met at the follow-up date | yes |
| c6 | Return metrics from yfinance agree with my archived CoinGecko series within 1 percentage point | yes |

c1 fails because the sources moved, not because the deck's arithmetic was wrong: against the archived pull every
number matches.

## Reproduce

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m aavecase.fetch      # prices, DefiLlama, CoinGecko, on-chain supply (no API keys)
PYTHONPATH=src python -m aavecase.run_all    # writes reports/results.json and the figures
python tools/render.py                       # writes README.md and docs/index.html
python tools/make_notebook.py                # then run it with jupyter nbconvert --execute
python tools/make_card.py
pytest -q
```

The archived-pull column needs my 28 November API responses, which are kept locally with the deck and the
submissions and are not published. Without them the rebuild runs on re-pulled data alone.

## Files

[notebooks/AAVE_Token_Investment_Case.ipynb](notebooks/AAVE_Token_Investment_Case.ipynb) walks through every step.
[HISTORY.md](HISTORY.md) is the log and [docs/proposal.md](docs/proposal.md) the plan written before the data. News
facts on the deck (the exploit's size, the oracle incident, the credit line, the SEC closure) are cited there, not
re-checked here. This is an investment case, not investment advice.
