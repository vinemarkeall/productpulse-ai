#!/usr/bin/env python3
"""Grid-search and holdout validation for TQQQ/SQQQ; writes strategy.json."""
from __future__ import annotations
import itertools, json, logging
from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf
ROOT = Path(__file__).resolve().parent
SYMBOLS = ("TQQQ", "SQQQ")
COST_BPS_PER_SIDE = 8.0
MAX_HOLD_BARS = 20
REWARD_RISK = 3.0
def download(symbol):
    df = yf.download(symbol, period="60d", interval="5m", auto_adjust=True, progress=False, threads=False)
    if df is None or df.empty: raise RuntimeError(f"No historical data for {symbol}")
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df.columns = [str(c).lower() for c in df.columns]
    return df.dropna(subset=["open", "high", "low", "close", "volume"])
def features(df, p):
    x = df.copy(); c,h,l,v = x.close,x.high,x.low,x.volume
    x["ema_fast"] = c.ewm(span=p["ema_fast"], adjust=False).mean()
    x["ema_slow"] = c.ewm(span=p["ema_slow"], adjust=False).mean()
    typical = (h+l+c)/3; dates = pd.Series(x.index.date,index=x.index)
    x["vwap"] = (typical*v).groupby(dates).cumsum()/v.groupby(dates).cumsum().replace(0,np.nan)
    d=c.diff(); gain=d.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    loss=(-d.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    rs=gain/loss.replace(0,np.nan); x["rsi"]=(100-100/(1+rs)).fillna(50)
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)
    x["atr"]=tr.rolling(14).mean(); x["volume_ratio"]=v/v.rolling(20).mean()
    return x
def simulate(x,p):
    out=[]; i=40; cost=COST_BPS_PER_SIDE/10000
    while i<len(x)-2:
        r=x.iloc[i]
        ok=np.isfinite(r.atr) and r.atr>0 and np.isfinite(r.volume_ratio)
        signal=(ok and r.close>r.vwap and r.ema_fast>r.ema_slow
                and p["rsi_min"]<=r.rsi<=p["rsi_max"] and r.volume_ratio>=p["volume_min"])
        if not signal: i+=1; continue
        entry=float(r.close)*(1+cost); distance=max(p["atr_stop"]*float(r.atr),entry*0.002)
        stop,target=entry-distance,entry+REWARD_RISK*distance
        j=i+1; last=min(len(x),i+MAX_HOLD_BARS+1); exit_price=None
        while j<last:
            bar=x.iloc[j]
            if float(bar.low)<=stop: exit_price=stop*(1-cost); break
            if float(bar.high)>=target: exit_price=target*(1-cost); break
            j+=1
        if exit_price is None: exit_price=float(x.iloc[last-1].close)*(1-cost)
        out.append((exit_price-entry)/distance); i=max(j,i+1)+1
    return out
def metrics(returns):
    a=np.asarray(returns,dtype=float); wins,losses=a[a>0],a[a<0]; gl=-losses.sum()
    curve=np.r_[0,np.cumsum(a)]
    return {"trades":int(len(a)),"win_rate":float((a>0).mean()) if len(a) else 0.0,
            "profit_factor":float(wins.sum()/gl) if gl>0 else 0.0,"net_r":float(a.sum()),
            "avg_r":float(a.mean()) if len(a) else 0.0,
            "max_drawdown_r":float(np.max(np.maximum.accumulate(curve)-curve))}
def main():
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
    raw={sym:download(sym) for sym in SYMBOLS}
    # Expanding-window walk-forward: fit on past data, test on the next unseen block.
    folds=((0.40,0.60),(0.60,0.80),(0.80,1.00))
    grid=list(itertools.product((8,9,12),(20,26,30),(40,45,50),(65,70,75),(0.8,1.0),(1.0,1.2,1.5)))
    all_oos=[]; last_params=None; last_test_metrics=None; completed_folds=0
    for fold_no,(train_end,test_end) in enumerate(folds,1):
        candidates=[]
        for fast,slow,rmin,rmax,vmin,stop in grid:
            if fast>=slow or rmin>=rmax: continue
            p={"ema_fast":fast,"ema_slow":slow,"rsi_min":rmin,"rsi_max":rmax,
               "volume_min":vmin,"atr_stop":stop}
            train=[]
            for df in raw.values():
                a=int(len(df)*train_end)
                train.extend(simulate(features(df.iloc[:a],p),p))
            tm=metrics(train)
            if tm["trades"]>=20: candidates.append((tm["net_r"],p,tm))
        if not candidates:
            logging.warning("Walk-forward fold %s had no viable training candidate",fold_no)
            continue
        candidates.sort(key=lambda z:z[0],reverse=True)
        _,p,tm=candidates[0]
        test=[]
        for df in raw.values():
            a=int(len(df)*train_end); b=int(len(df)*test_end)
            test.extend(simulate(features(df.iloc[a:b],p),p))
        vm=metrics(test)
        all_oos.extend(test)
        last_params,last_test_metrics=p,vm
        completed_folds+=1
        logging.info("Fold %s train=%s test=%s",fold_no,tm,vm)
    oos=metrics(all_oos)
    approved=(completed_folds==len(folds) and last_params is not None and oos["trades"]>=20 and oos["net_r"]>0
              and oos["profit_factor"]>=1.10 and oos["max_drawdown_r"]<=12
              and last_test_metrics["trades"]>=8 and last_test_metrics["net_r"]>0)
    result={**(last_params or {}),"approved":bool(approved),"reward_risk":REWARD_RISK,
            "walk_forward_oos_metrics":oos,"latest_fold_metrics":last_test_metrics,
            "cost_bps_per_side":COST_BPS_PER_SIDE,
            "note":"Expanding-window historical screen. Each fold selects only on prior data; this is not proof of future profitability."}
    (ROOT/"strategy.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    if not approved: print("Strategy NOT approved. Paper agent remains in no-entry mode.")

if __name__=="__main__": main()
