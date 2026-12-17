[![make.fun · u-tidy-panda-57-1115-free-solana-e325f39e](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/Ezreal23/solana-hourly-sprint-72h/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/Ezreal23/solana-hourly-sprint-72h/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)

# Solana Hourly Sprint 72h

Cross-sectional momentum rotation over hourly Solana bars (FARTCOIN,
JITOSOL, POPCAT, RAY, SOL, WETH, WIF) for a 72-hour net-PnL window,
scored against an equal-weight buy-and-hold baseline.

The bot opens equal-weight across the universe, then every 8 bars rotates
into the top 4 symbols by volatility-adjusted blended 18h/9h momentum
(0.6/0.4, divided by realised hourly volatility), holding only
positive-momentum symbols at up to the 25% weight cap each and parking the
rest in cash. Rotation sells fill at the next open; the replacement buys
go out on the following batch, since a sell's proceeds never fund a buy in
the same reply. Fully deterministic: no clock, environment or randomness,
and symbol-name tie-breaking.

Run: `python3 -P -s main.py` speaking agent-fun/bars-replay/v1 on
stdin/stdout via the vendored `vendor/makefun_bars.py` shim. Pure
simulation on replayed bars; no real trading.
