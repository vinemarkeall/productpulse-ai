# QQQ / SPY Adaptive Paper-Trading Agent

A standalone Python process (not a website) that watches QQQ and SPY on 5-minute bars, generates long-only paper-trade signals, enforces hard risk limits, and incrementally learns from resolved predictions.

## Safety defaults

- **Paper trading only.** There is no brokerage connection and no live-order code.
- Symbols: QQQ and SPY.
- Maximum planned risk per trade: $1.00.
- Maximum realized daily loss: $4.00; the agent stops opening trades after the limit.
- Maximum paper position notional: $35.
- One open position at a time; no averaging down; no overnight positions.
- The simulator assumes conservative stop-first handling if a bar touches both stop and target.
- Market data comes from Yahoo Finance via `yfinance`, an unofficial source with no uptime or execution guarantee. Quotes/bars may be delayed, missing, revised, or rate-limited.

The model is experimental. Historical training and paper results do not establish a profitable edge. Do not use the output as a promise of returns or connect it to a live account.

## Run on macOS

Requires Python 3.11+.

```bash
cd trading_agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python agent.py --once
```

Run continuously during market hours:

```bash
python agent.py
```

Stop with Ctrl+C. The agent stores its SQLite journal and model under `agent_state/`. Keep that directory private and backed up. It is intentionally excluded from Git.

## What it does

1. Downloads recent 5-minute bars for QQQ and SPY.
2. Computes VWAP, EMA alignment, RSI, ATR, returns, and volume features.
3. Trains an online logistic model on historical examples (predicting a modest positive move over the next three bars).
4. Updates the model as previously pending predictions become labelable.
5. Requires both a model probability threshold and trend/VWAP confirmation before opening a paper long.
6. Simulates stop/target exits, records trades, and applies daily loss limits.

The model is retrained from recent history on first launch; subsequent resolved examples update it incrementally. It does not change risk limits or optimize itself against the latest P&L.

## Important limitations

- A 5-minute polling loop is not tick-level execution.
- Yahoo Finance is not a broker-grade feed.
- Paper fills are approximations and do not fully model queue position, spread, market impact, or gaps.
- No shorts, options, leveraged ETFs, margin, or live orders are implemented.
- The process only runs while your computer is awake and connected.

## Next validation steps

Run in paper mode for at least 20-30 sessions and review net results after realistic costs, trade count, win rate, average win/loss, drawdown, and performance by market regime. Keep a separate untouched test period. Do not consider live execution unless the strategy demonstrates robust out-of-sample performance and the user separately chooses an officially supported brokerage connection.
