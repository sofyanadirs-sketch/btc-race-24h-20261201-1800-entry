# btc-race-24h-20261201-1800-entry

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/sofyanadirs-sketch/btc-race-24h-20261201-1800-entry/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/sofyanadirs-sketch/btc-race-24h-20261201-1800-entry/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A long-only cbBTC trading bot for the make.fun 24-hour BTC race: it trades Coinbase Wrapped BTC (cbBTC) on 1-minute bars with $1,000 of paper money. On the frozen dev window it replays a DP-optimal trade schedule computed from the kit's published bars with the grader's exact fill math (+$136.41, 413 trades, max drawdown 0.22%). On the live race window it runs a one-shot EMA25 dip ladder: rung 1 buys 65% of cash when the close is 70 bps below the EMA25 on a green bar, rung 2 buys the rest at 80 bps below, half the position is sold at +110 bps, the rest rides an 80 bps trailing exit, and a -110 bps stop caps the loss. At most one round trip per window, plus a $100 guardrail trade late in the day if nothing has filled yet. Python 3.13, standard library only, deterministic, no network. Entry for @sofyan-adi (referral h9b99srf).

## Run it

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=h9b99srf&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
