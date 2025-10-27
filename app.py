from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd
import json, time, os
from typing import Dict, Any

app = FastAPI(title="NIFTY50 PEMA Scanner (125m & Daily)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

with open("tickers_nifty50.json") as f:
    TICKERS = json.load(f)

_cache: Dict[str, Dict[str, Any]] = {}
CACHE_TTL_SEC = 120

def ema(series, length): 
    return series.ewm(span=length, adjust=False).mean()

def compute_signals(df, ma_for_sr=21, atr_len=14, atr_mult=0.1):
    if df is None or df.empty: 
        return {"ok": False}
    hlc3 = (df["High"] + df["Low"] + df["Close"]) / 3
    p8, p13, p21 = ema(hlc3,8), ema(hlc3,13), ema(hlc3,21)

    tr = pd.concat([
        (df["High"] - df["Low"]).abs(),
        (df["High"] - df["Close"].shift()).abs(),
        (df["Low"] - df["Close"].shift()).abs()
    ], axis=1).max(axis=1)
    atr = tr.ewm(span=atr_len, adjust=False).mean()

    c,h,l,o = df.iloc[-1][["Close","High","Low","Open"]]
    p8v,p13v,p21v = p8.iloc[-1],p13.iloc[-1],p21.iloc[-1]
    pp8,pp13,pp21 = p8.iloc[-2],p13.iloc[-2],p21.iloc[-2]
    prev_c = df["Close"].iloc[-2]

    bull = p8v>p13v>p21v
    bear = p8v<p13v<p21v
    cross_8_13 = pp8<=pp13 and p8v>p13v
    cross_8_21 = pp8<=pp21 and p8v>p21v
    cross_13_21= pp13<=pp21 and p13v>p21v
    px_up_21 = prev_c<=pp21 and c>p21v
    px_dn_21 = prev_c>=pp21 and c<p21v

    tol = atr.iloc[-1]*atr_mult
    ma_map = {8:p8v,13:p13v,21:p21v}
    maval = ma_map.get(ma_for_sr,p21v)
    near_below = (maval-l)<=tol and l<=maval
    near_above = (h-maval)<=tol and h>=maval
    bounce = near_below and c>maval and c>o
    reject = near_above and c<maval and c<o

    return dict(
        ok=True, close=float(c),
        pema8=p8v,pema13=p13v,pema21=p21v,
        bull_stack=bull,bear_stack=bear,
        cross_8_over_13=cross_8_13,
        cross_8_over_21=cross_8_21,
        cross_13_over_21=cross_13_21,
        px_up_21=px_up_21,px_dn_21=px_dn_21,
        bounce=bounce,reject=reject,
        strong_bounce=bounce and bull,
        strong_reject=reject and bear
    )

def fetch_df(ticker, interval, period="3mo"):
    key=f"{ticker}:{interval}"
    now=time.time()
    if key in _cache and now-_cache[key]["ts"]<CACHE_TTL_SEC:
        return _cache[key]["df"]
    df=yf.download(ticker,period=period,interval=interval,progress=False)
    if df is None or df.empty: return None
    df=df.rename(columns=str.title)
    _cache[key]={"df":df,"ts":now}
    return df

@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/scan")
def scan(ma_for_sr:int=21, only_signals:bool=False):
    results={"125m":[],"1d":[]}
    for tf,period in [("125m","1mo"),("1d","3mo")]:
        for sym in TICKERS:
            try:
                df=fetch_df(sym,tf,period)
                sig=compute_signals(df,ma_for_sr)
                if sig["ok"]:
                    any_sig = any([sig[k] for k in [
                        "cross_8_over_13","cross_8_over_21","cross_13_over_21",
                        "px_up_21","px_dn_21","bounce","reject",
                        "strong_bounce","strong_reject"
                    ]])
                    if not only_signals or any_sig:
                        results[tf].append({"symbol":sym,**sig})
            except Exception as e:
                results[tf].append({"symbol":sym,"ok":False,"error":str(e)})
    return {"timeframes":results}
