#!/usr/bin/env python3
"""TQQQ/SQQQ adaptive paper trader. No brokerage or live-order functionality."""

from __future__ import annotations

import argparse
import json
import logging
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import SGDClassifier

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "agent_state"
DB_PATH = STATE / "paper_trades.sqlite3"
MODEL_PATH = STATE / "online_model.joblib"
NY = ZoneInfo("America/New_York")
SYMBOLS = ("TQQQ", "SQQQ")

RISK_PER_TRADE = 1.00
DAILY_STOP = 4.00
MAX_NOTIONAL = 35.00
REWARD_RISK = 3.0
PROBABILITY_THRESHOLD = 0.62
SLIPPAGE_BPS = 5
POLL_SECONDS = 60
LABEL_HORIZON = 3
LABEL_RETURN = 0.0015

STRATEGY_PATH = ROOT / "strategy.json"
DEFAULT_STRATEGY = {"approved": False, "ema_fast": 9, "ema_slow": 20,
                    "rsi_min": 45, "rsi_max": 70, "volume_min": 0.8,
                    "atr_stop": 1.2, "reward_risk": 3.0}
try:
    STRATEGY = {**DEFAULT_STRATEGY, **json.loads(STRATEGY_PATH.read_text())}
except (OSError, ValueError):
    STRATEGY = DEFAULT_STRATEGY.copy()
REWARD_RISK = float(STRATEGY["reward_risk"])

FEATURES = [
    "ret_1", "ret_3", "ema_gap", "vwap_gap", "rsi",
    "atr_pct", "volume_ratio", "range_pct",
]


def now_ny() -> datetime:
    return datetime.now(NY)


def init_db() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS bars (
            symbol TEXT NOT NULL, ts TEXT NOT NULL, close REAL NOT NULL,
            high REAL NOT NULL, low REAL NOT NULL, PRIMARY KEY(symbol, ts)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS pending (
            symbol TEXT NOT NULL, ts TEXT NOT NULL, close REAL NOT NULL,
            features TEXT NOT NULL, PRIMARY KEY(symbol, ts)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT NOT NULL,
            entry_ts TEXT NOT NULL, exit_ts TEXT, entry REAL NOT NULL,
            stop REAL NOT NULL, target REAL NOT NULL, qty REAL NOT NULL,
            exit REAL, pnl REAL, status TEXT NOT NULL, reason TEXT
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS state (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        )""")


def fetch_bars(symbol: str) -> pd.DataFrame:
    data = yf.download(
        symbol, period="30d", interval="5m", auto_adjust=True,
        progress=False, threads=False
    )
    if data is None or data.empty:
        raise RuntimeError(f"No market data returned for {symbol}")
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    data = data.rename(columns=str.lower)
    required = {"open", "high", "low", "close", "volume"}
    if not required.issubset(data.columns):
        raise RuntimeError(f"Unexpected data columns for {symbol}: {list(data.columns)}")
    data = data.dropna(subset=list(required)).copy()
    idx = pd.to_datetime(data.index)
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    data.index = idx.tz_convert(NY)
    # Ignore the still-forming candle.
    if len(data) > 1:
        data = data.iloc[:-1]
    return data


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    close, high, low, volume = x.close, x.high, x.low, x.volume
    ema9 = close.ewm(span=int(STRATEGY["ema_fast"]), adjust=False).mean()
    ema20 = close.ewm(span=int(STRATEGY["ema_slow"]), adjust=False).mean()
    typical = (high + low + close) / 3
    session = pd.Series(x.index.date, index=x.index)
    pv = typical * volume
    x["vwap"] = pv.groupby(session).cumsum() / volume.groupby(session).cumsum().replace(0, np.nan)
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    x["rsi"] = (100 - 100 / (1 + rs)).fillna(50)
    tr = pd.concat([high-low, (high-close.shift()).abs(), (low-close.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    x["atr"] = atr
    x["ret_1"] = close.pct_change(1)
    x["ret_3"] = close.pct_change(3)
    x["ema_gap"] = (ema9 / ema20) - 1
    x["vwap_gap"] = (close / x.vwap) - 1
    x["atr_pct"] = atr / close
    x["volume_ratio"] = volume / volume.rolling(20).mean()
    x["range_pct"] = (high - low) / close
    x["ema9"] = ema9
    x["ema20"] = ema20
    return x.replace([np.inf, -np.inf], np.nan)


def model_new() -> SGDClassifier:
    return SGDClassifier(loss="log_loss", alpha=0.0005, max_iter=1000,
                         tol=1e-3, random_state=42)


def train_initial(history: dict[str, pd.DataFrame]) -> SGDClassifier:
    rows = []
    labels = []
    for _, raw in history.items():
        f = add_features(raw)
        future = f.close.shift(-LABEL_HORIZON) / f.close - 1
        valid = f[FEATURES].notna().all(axis=1) & future.notna()
        rows.extend(f.loc[valid, FEATURES].to_numpy().tolist())
        labels.extend((future.loc[valid] > LABEL_RETURN).astype(int).tolist())
    if len(rows) < 100 or len(set(labels)) < 2:
        raise RuntimeError("Not enough varied historical examples to train safely yet.")
    model = model_new()
    model.fit(np.asarray(rows), np.asarray(labels))
    joblib.dump(model, MODEL_PATH)
    logging.info("Trained initial model on %s historical examples", len(rows))
    return model


def load_model(history: dict[str, pd.DataFrame]) -> SGDClassifier:
    if MODEL_PATH.exists():
        try:
            return joblib.load(MODEL_PATH)
        except Exception:
            logging.exception("Could not load saved model; rebuilding from history")
    return train_initial(history)


def get_last_seen(symbol: str) -> str | None:
    with sqlite3.connect(DB_PATH) as con:
        row = con.execute("SELECT ts FROM bars WHERE symbol=? ORDER BY ts DESC LIMIT 1",
                          (symbol,)).fetchone()
    return row[0] if row else None


def record_bar(symbol: str, ts: str, row: pd.Series) -> None:
    with sqlite3.connect(DB_PATH) as con:
        con.execute("INSERT OR IGNORE INTO bars VALUES (?, ?, ?, ?, ?)",
                    (symbol, ts, float(row.close), float(row.high), float(row.low)))


def learn_resolved(model: SGDClassifier, symbol: str, current_ts: str, current_close: float) -> int:
    """Label pending predictions after the specified horizon has elapsed."""
    trained = 0
    with sqlite3.connect(DB_PATH) as con:
        pending = con.execute(
            "SELECT ts, close, features FROM pending WHERE symbol=? ORDER BY ts",
            (symbol,)
        ).fetchall()
        for ts, entry_close, raw_features in pending:
            count = con.execute(
                "SELECT COUNT(*) FROM bars WHERE symbol=? AND ts>? AND ts<=?",
                (symbol, ts, current_ts)
            ).fetchone()[0]
            if count < LABEL_HORIZON:
                continue
            label = int(current_close / entry_close - 1 > LABEL_RETURN)
            vector = np.asarray(json.loads(raw_features), dtype=float).reshape(1, -1)
            model.partial_fit(vector, np.asarray([label]), classes=np.asarray([0, 1]))
            con.execute("DELETE FROM pending WHERE symbol=? AND ts=?", (symbol, ts))
            trained += 1
    if trained:
        joblib.dump(model, MODEL_PATH)
    return trained


def daily_pnl() -> float:
    today = now_ny().date().isoformat()
    with sqlite3.connect(DB_PATH) as con:
        row = con.execute(
            "SELECT COALESCE(SUM(pnl),0) FROM trades WHERE status='CLOSED' AND substr(exit_ts,1,10)=?",
            (today,)
        ).fetchone()
    return float(row[0] or 0)


def open_position():
    with sqlite3.connect(DB_PATH) as con:
        return con.execute(
            "SELECT id,symbol,entry,stop,target,qty,entry_ts FROM trades WHERE status='OPEN' LIMIT 1"
        ).fetchone()


def close_position(position, exit_price: float, reason: str, ts: str) -> None:
    trade_id, symbol, entry, stop, target, qty, _ = position
    exit_fill = exit_price * (1 - SLIPPAGE_BPS / 10000)
    entry_fill = entry * (1 + SLIPPAGE_BPS / 10000)
    pnl = (exit_fill - entry_fill) * qty
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "UPDATE trades SET exit_ts=?, exit=?, pnl=?, status='CLOSED', reason=? WHERE id=?",
            (ts, exit_fill, pnl, reason, trade_id)
        )
    logging.info("PAPER EXIT %s %s qty=%.4f price=%.4f P&L=%+.2f (%s)",
                 symbol, qty, exit_fill, pnl, reason)


def manage_position(symbol: str, row: pd.Series, ts: str) -> None:
    pos = open_position()
    if not pos or pos[1] != symbol:
        return
    _, _, entry, stop, target, _, _ = pos
    # Conservative assumption: if both barriers occur in one candle, stop is hit first.
    if float(row.low) <= stop:
        close_position(pos, stop, "stop", ts)
    elif float(row.high) >= target:
        close_position(pos, target, "target", ts)
    elif now_ny().time() >= dtime(15, 50):
        close_position(pos, float(row.close), "end_of_day", ts)


def maybe_open(model: SGDClassifier, symbol: str, row: pd.Series, ts: str) -> None:
    if open_position() is not None:
        return
    if not bool(STRATEGY.get("approved", False)):
        logging.info("%s NO TRADE: no strategy has passed the backtest holdout", symbol)
        return
    if now_ny().time() < dtime(9, 45) or now_ny().time() >= dtime(15, 30):
        return
    # Reserve one full trade-risk unit so a new trade cannot knowingly push
    # realized P&L past the daily loss cap if its stop is hit.
    if daily_pnl() <= -(DAILY_STOP - RISK_PER_TRADE):
        logging.warning("Daily loss buffer reached; no more entries today")
        return
    vector = row[FEATURES]
    if vector.isna().any():
        return
    probability = float(model.predict_proba(vector.to_numpy(dtype=float).reshape(1, -1))[0][1])
    # Keep the original trend/VWAP confirmation in addition to the learned score.
    if probability < PROBABILITY_THRESHOLD:
        logging.info("%s NO TRADE: model probability %.3f", symbol, probability)
        return
    if not (row.close > row.vwap and row.ema9 > row.ema20
            and float(STRATEGY["rsi_min"]) <= row.rsi <= float(STRATEGY["rsi_max"])
            and row.volume_ratio >= float(STRATEGY["volume_min"])):
        logging.info("%s NO TRADE: trend/VWAP confirmation failed", symbol)
        return
    entry = float(row.close)
    atr = float(row.atr)
    if not np.isfinite(atr) or atr <= 0:
        return
    stop_distance = max(float(STRATEGY["atr_stop"]) * atr, entry * 0.002)
    stop = entry - stop_distance
    qty = min(RISK_PER_TRADE / stop_distance, MAX_NOTIONAL / entry)
    if qty <= 0 or qty * entry < 1:
        return
    target = entry + REWARD_RISK * stop_distance
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            """INSERT INTO trades(symbol,entry_ts,entry,stop,target,qty,status,reason)
               VALUES(?,?,?,?,?,?,?,?)""",
            (symbol, ts, entry, stop, target, qty, "OPEN", f"model_probability={probability:.4f}")
        )
    logging.info("PAPER ENTRY %s qty=%.4f entry=%.4f stop=%.4f target=%.4f risk~$%.2f p=%.3f",
                 symbol, qty, entry, stop, target, qty * stop_distance, probability)


def process_symbol(model: SGDClassifier, symbol: str, raw: pd.DataFrame) -> None:
    features = add_features(raw)
    if len(features) < 40:
        return
    row = features.iloc[-1]
    ts = features.index[-1].isoformat()
    if get_last_seen(symbol) == ts:
        return
    # Resolve earlier predictions only after three later completed bars exist.
    record_bar(symbol, ts, row)
    trained = learn_resolved(model, symbol, ts, float(row.close))
    if trained:
        logging.info("Model learned %s newly resolved %s examples", trained, symbol)
    clean = row[FEATURES]
    if clean.notna().all():
        with sqlite3.connect(DB_PATH) as con:
            con.execute("INSERT OR IGNORE INTO pending VALUES(?,?,?,?)",
                        (symbol, ts, float(row.close), json.dumps(clean.astype(float).tolist())))
    manage_position(symbol, row, ts)
    maybe_open(model, symbol, row, ts)


def market_open() -> bool:
    t = now_ny()
    return t.weekday() < 5 and dtime(9, 30) <= t.time() <= dtime(16, 0)


def run_once(model=None):
    init_db()
    history = {s: fetch_bars(s) for s in SYMBOLS}
    if model is None:
        model = load_model(history)
    for symbol in SYMBOLS:
        try:
            process_symbol(model, symbol, history[symbol])
        except Exception:
            logging.exception("Error processing %s", symbol)
    return model


def main():
    parser = argparse.ArgumentParser(description="TQQQ/SQQQ adaptive paper-trading agent")
    parser.add_argument("--once", action="store_true", help="Run one market-data cycle and exit")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    init_db()
    history = {s: fetch_bars(s) for s in SYMBOLS}
    model = load_model(history)
    logging.info("Agent started in PAPER-ONLY mode. Symbols=%s RR=%.1f risk/trade=$%.2f daily stop=$%.2f strategy_approved=%s",
                 SYMBOLS, REWARD_RISK, RISK_PER_TRADE, DAILY_STOP, STRATEGY.get("approved", False))
    if args.once:
        for symbol in SYMBOLS:
            process_symbol(model, symbol, history[symbol])
        return
    while True:
        try:
            if market_open():
                model = run_once(model)
            else:
                logging.info("Outside regular market hours; sleeping")
        except KeyboardInterrupt:
            logging.info("Agent stopped by user")
            break
        except Exception:
            logging.exception("Agent cycle failed; will retry")
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
