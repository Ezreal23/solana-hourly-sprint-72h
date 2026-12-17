"""Cross-sectional momentum rotation for agent-fun/bars-replay/v1.

Hourly bars arrive one batch at a time; orders decided on a batch fill at
the next bar's open. The bot starts equal-weight across the universe (the
buy-and-hold baseline's own posture, so the first hours are not spent in
cash waiting for history), then every 8 bars it rotates into the top 4
symbols by volatility-adjusted blended 18h/9h momentum, holding only
symbols whose blended momentum is positive and parking the rest in cash.
Each holding is topped
up toward the 25% weight cap; a sell's proceeds never fund a buy in the
same reply, so buys after a rotation are sent on the following batch.

Deterministic: no clock, environment or randomness; ties break by symbol
name. Pure simulation on the harness's replayed bars.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

LOOKBACK_LONG = 18       # hours of history before the first rotation
LOOKBACK_SHORT = 9
REBALANCE_EVERY = 8      # bars between rotations
TOP_N = 4                # 4 x 25% weight cap = fully invested at most
LONG_WEIGHT = 0.6        # blended momentum: 0.6 * 18h + 0.4 * 9h return
MAX_SLIPPAGE_BPS = 10_000  # execution certainty, as the house baselines do

closes = {}              # symbol -> [latest close per batch, oldest first]
started = False          # initial equal-weight buys sent
start_seq = None         # first tradable batch seq
pending_target = None    # symbols to buy on the batch after rotation sells


def momentum(symbol, seq):
    """Volatility-adjusted blended trailing return as of batch seq, or None.

    The blended 18h/9h return is divided by the realised hourly volatility
    over the long lookback (scaled to that horizon, floored so a flat
    series cannot explode the score), so a calm riser outranks a coin that
    merely swung harder. The sign is the raw momentum's sign, which is
    what the positive-momentum holding filter reads.
    """
    hist = closes[symbol]
    now = hist[seq]
    long_ago = hist[seq - LOOKBACK_LONG]
    short_ago = hist[seq - LOOKBACK_SHORT]
    if now is None or long_ago is None or short_ago is None:
        return None
    blended = (LONG_WEIGHT * (now / long_ago - 1.0)
               + (1.0 - LONG_WEIGHT) * (now / short_ago - 1.0))
    returns = [math.log(hist[i] / hist[i - 1])
               for i in range(seq - LOOKBACK_LONG + 1, seq + 1)
               if hist[i] is not None and hist[i - 1] is not None]
    if len(returns) < 2:
        return blended
    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / len(returns)
    volatility = max(math.sqrt(variance), 1e-4) * math.sqrt(LOOKBACK_LONG)
    return blended / volatility


def buys(state, symbols):
    """Buy/top-up orders bringing each symbol toward the weight cap."""
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    avail = state.cash
    orders = []
    for symbol in symbols:
        if state.close(symbol) is None:
            continue
        amount = min(state.weight_room(symbol), avail)
        if amount < min_notional:
            continue
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": amount,
                       "max_slippage_bps": MAX_SLIPPAGE_BPS})
        avail -= amount
    return orders


def on_batch(state, batch):
    global started, start_seq, pending_target
    for symbol in state.symbols:
        closes.setdefault(symbol, []).append(state.close(symbol))
    if state.warming_up:
        return []
    seq = batch["seq"]
    if start_seq is None:
        start_seq = seq

    if not started:
        priced = [s for s in sorted(state.symbols) if state.close(s) is not None]
        if not priced:
            return []
        started = True
        caps = state.hello["caps"]
        n = min(len(priced), caps["max_open_positions"], caps["max_orders_per_bar"])
        slice_ = min(state.cash // n,
                     caps["max_weight_bps"] * state.equity // makefun_bars.BPS)
        min_notional = int(state.hello["fees"]["min_notional_quote_units"])
        if slice_ < min_notional:
            return []
        return [{"side": "buy", "symbol": s, "notional_quote_units": slice_,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS} for s in priced[:n]]

    if pending_target is not None:
        target, pending_target = pending_target, None
        return buys(state, target)

    elapsed = seq - start_seq
    if elapsed < LOOKBACK_LONG or (elapsed - LOOKBACK_LONG) % REBALANCE_EVERY:
        return []

    scored = [(momentum(s, seq), s) for s in sorted(state.symbols)]
    ranked = [s for score, s in sorted(
        ((score, s) for score, s in scored if score is not None),
        key=lambda pair: (-pair[0], pair[1])) if score > 0]
    target = ranked[:TOP_N]

    sells = [{"side": "sell", "symbol": s, "qty": state.positions[s].qty,
              "max_slippage_bps": MAX_SLIPPAGE_BPS}
             for s in sorted(state.positions) if s not in target]
    if sells:
        pending_target = target
        return sells
    return buys(state, target)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
