# Proposal: should a crypto fund buy AAVE and hold it for two years?

Written before this rebuild pulled any data. The original work is two pieces from the Blockchain and Digital Assets
course (Fall 2026): Assignment 5, a one-year return and risk lookback of AAVE against Bitcoin, and the final project,
an investor-lens deck that answered "watch, not yet". This repository rebuilds both after submission.

## Question

Should a $40M crypto fund put 3% into AAVE and hold it for two years? The deck said watch. This rebuild asks whether
that answer follows from data a reader can re-pull, and whether it still held a month later.

## What changes

The deck's numbers came from a script, but from API snapshots taken on one day. Here every number is re-pulled and
pinned to the deck date: DefiLlama daily series for fees, revenue, holder revenue, deposits and borrows; CoinGecko
market caps on that date; on-chain token supply at the block the deck cites; and daily prices from Yahoo Finance,
because CoinGecko's public API no longer serves a start date more than a year back. Each deck number is then checked
against the rebuild with a half-unit-of-the-last-digit rule fixed in config.yaml.

Two things are new. Beta to Bitcoin gets a bootstrap interval instead of a point estimate. And the deck's own buy and
avoid triggers are checked against data to 30 December 2026, a month after the presentation.

## Method and life cycle

There is no prediction target, so no model is trained. The steps that apply are data collection from public sources,
validation against my archived pulls, profiling, return and risk measures (total return, annualized volatility,
maximum drawdown, Sharpe ratio with the negative-Sharpe caveat, beta, correlation, one-day historical VaR), valuation
multiples against peers, and a pre-registered check of each claim.

## Risks

DefiLlama revises its series, so a deck number can differ because the source changed; the rebuild reports that as
"differs" and says why where it can. Yahoo and CoinGecko close at different times of day, so prices differ slightly;
claim c6 measures how much that matters.
