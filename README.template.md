# Should a crypto fund buy AAVE and hold it for two years?

Two pieces of my Blockchain and Digital Assets coursework at UT Dallas (Fall 2026) ask about the same token: Assignment
5, a one-year lookback of AAVE against Bitcoin, and the final project, an investor-lens deck for a realistic
{{targets.deck.fund}} crypto fund weighing a position of {{targets.deck.sleeve}} for two years. The deck's answer was
"{{targets.deck.answer}}" This repository rebuilds both after submission from public data (Yahoo Finance, DefiLlama,
CoinGecko and an Ethereum archive node), checks every number on the deck, and checks the deck's buy triggers a month
later.

All {{results.prose.n_match_arch}} of the {{results.prose.n_numbers}} deck and Assignment 5 numbers reproduce from my
archived pull of 28 November. On data re-pulled today only {{results.prose.n_match}} match to their printed precision:
DefiLlama has since restated Aave's 12-month revenue ({{results.prose.rev_revision:+.1%}}), and a one-year return on
AAVE moves by up to {{results.timing_spread_pp:.1f}} points with the hour of the end price. The answer stands. AAVE lost
{{results.q.deck.AAVE.total:.1%}} over the deck year against Bitcoin's {{results.q.deck.BTC.total:.1%}}, with beta
{{results.q.beta:.2f}} (95% interval {{results.beta_ci.0:.2f}} to {{results.beta_ci.1:.2f}}). Holders have received
nothing since {{results.last_buyback}}, and at {{results.followup.last_full_day}} none of the three buy triggers is met.

## Return and risk

{{table:risk}}

Both Sharpe ratios are negative in both windows, so they cannot rank the two assets; total return and drawdown can,
and Bitcoin is better on both.

![$1 in AAVE and in Bitcoin over the deck window](figures/fig1_value_of_1.png)

## The protocol and the token

Borrowers paid {{results.q.fees_1y:,.0f}} dollars of interest in the 12 months to the deck date; the protocol kept
{{results.q.take_rate:.1%}}, and {{results.q.hold_1y:,.0f}} went to buying AAVE back before buybacks stopped on
{{results.last_buyback}}. Total supplied fell {{results.q.sup_change_1y:.0%}} over the year, most of it in the week
after the KelpDAO rsETH exploit.

![Aave supplied and borrowed](figures/fig2_supplied_borrowed.png)

![Aave monthly fees and holder payouts](figures/fig3_monthly_fees.png)

{{table:peers}}

![Market cap over revenue, lending protocols](figures/fig4_peer_multiples.png)

## The deck's triggers a month later

{{table:followup}}

## Deck numbers that move on re-pulled data

{{table:differs}}

The full check of all {{results.prose.n_numbers}} numbers is in the notebook. A number matches when it is within half a
unit of its last printed digit, a rule committed in [config.yaml](config.yaml) before any data was pulled.

## Claims registered before the data

{{table:claims}}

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
