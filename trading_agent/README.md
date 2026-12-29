# TQQQ / SQQQ Adaptive Paper-Trading Agent

Standalone Python process (not a website) for experimental TQQQ and SQQQ paper trading.

## Safety defaults

- **Paper trading only:** no broker connection, no Robinhood access, and no live-order code.
- Instruments: TQQQ and SQQQ, long positions only. It buys simulated shares of one ETF; it does not short either ETF.
- $1 planned risk per trade, $4 realized daily loss guard, $35 max position notional, one open position, no overnight positions.
- Every entry targets 3R (three times the planned stop distance).
- Entries are disabled until backtest.py writes a strategy that passes the historical holdout checks.
- Stops are simulated from 1-minute candles; stop-first if stop and target are both touched in one candle.
- Yahoo Finance via yfinance is unofficial and may be delayed, incomplete, revised, or rate-limited.

TQQQ and SQQQ are daily-reset leveraged ETFs. Their returns can diverge substantially from three times or the inverse of the Nasdaq-100's return over periods longer than one day, and they can move sharply. A 3:1 target does not guarantee that actual losses are capped at $1: gaps and fills can exceed the planned stop.

## Windows setup

Install Python 3.11+ and check Add Python to PATH during setup. In Command Prompt:

~~~bat
git clone --branch agent/tqqq-sqqq-backtest-3r https://github.com/vinemarkeall/productpulse-ai.git
cd productpulse-ai\trading_agent
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
~~~

## Run the backtest first

~~~bat
python backtest.py
~~~

It searches combinations of EMA, RSI, volume and ATR-stop settings using three expanding-window folds. Each fold chooses parameters only from earlier data and tests them on the next unseen block. The latest fold's parameters are used by the paper agent; aggregate out-of-sample metrics and the latest fold must pass minimum trade-count, positive net result, profit-factor and drawdown gates. The selected strategy is written to strategy.json. If any fold fails to run or the gates fail, the agent will not open paper trades.

## Run the paper agent

~~~bat
python agent.py --once
python agent.py
~~~

Stop continuous mode with Ctrl+C. Keep the computer awake and connected. SQLite journal, model, and strategy output are local under agent_state/ and strategy.json; do not commit private state files.

## What is tested and what is not

Backtest estimates include an 8-basis-point cost allowance per side and a conservative stop-first assumption when both barriers are touched. This is still a simplified bar-based simulation: it cannot reproduce queue position, intrabar price path, market impact, halts, gaps, or broker fills. Historical 1-minute availability is limited by the data provider, and the expanding-window folds are still limited by the very short 7-day 1-minute data history and may not represent all market regimes. Passing the screen is not proof of an edge.

The online classifier remains experimental and learns a three-bar direction label; it does not yet learn the full stop/target outcome. Strategy selection is separate from that classifier. Review paper results across multiple market regimes and a large sample before considering any live trading. No profit is promised.
