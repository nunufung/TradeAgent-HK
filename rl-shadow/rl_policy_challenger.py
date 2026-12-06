"""Offline Q-learning challenger for stock ranking and abstention. No broker or report hooks."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

def panel(raw):
    need = {'date','tic','open','close'}
    if not need.issubset(raw):
        raise ValueError('require date,tic,open,close')
    frame = raw[list(need)].copy()
    frame['date'] = pd.to_datetime(frame.date, format='%Y-%m-%d', errors='raise')
    if frame.date.isna().any() or frame.tic.isna().any():
        raise ValueError('invalid session or ticker')
    for col in ('open','close'):
        frame[col] = pd.to_numeric(frame[col], errors='raise')
        if not np.isfinite(frame[col]).all() or (frame[col] <= 0).any():
            raise ValueError('prices must be finite and positive')
    wide = frame.pivot(index='date', columns='tic', values=['open','close']).sort_index()
    if wide.isna().any().any():
        raise ValueError('require aligned history; no forward filling')
    return wide

def observations(wide):
    """At open t, features only read closes through t-1; rewards mark to open t+1."""
    op = wide['open']
    cl = wide['close']
    fast = cl.pct_change(5, fill_method=None).shift()
    slow = cl.pct_change(20, fill_method=None).shift()
    volatility = cl.pct_change(fill_method=None).rolling(20).std().shift()
    out = []
    for i in range(21, len(wide)-1):
        f, s, v = [x.iloc[i].to_numpy() for x in (fast,slow,volatility)]
        market = (int(s.mean() > 0), int(v.mean() > 0.025))
        # Symbols have a consistent offset by sorted ticker. Action zero is cash.
        features = tuple(int(2*(a>0)+(b>0)) for a,b in zip(f,s))
        r = op.iloc[i+1].to_numpy() / op.iloc[i].to_numpy() - 1
        out.append((wide.index[i], (market,features), s, r))
    return out

def outcome(row, held, action, cost):
    n = (int(held != 0)+int(action != 0)) if held != action else 0
    gross = 1 + row[3][action-1] if action else 1
    return gross*(1-cost)**n, n

def fit(rows, n, cost, alpha=.04, gamma=.8, epochs=12):
    # Market history is counterfactual only for simple simulated fills.
    # Replay all permitted (holding, action) pairs so cash is never underexplored.
    q={}
    def scores(key,h):
        return q.setdefault((key,h),np.zeros(n+1))
    for _ in range(epochs):
        for i,row in enumerate(rows):
            future = rows[i+1][1] if i+1 < len(rows) else None
            # Snapshot the bootstrap values before updating a self-transition.
            next_values = [max(scores(future,a)) if future is not None else 0 for a in range(n+1)]
            for h in range(n+1):
                dst = scores(row[1],h)
                for a in range(n+1):
                    ratio,_ = outcome(row,h,a,cost)
                    dst[a] += alpha*(np.log(ratio)+gamma*next_values[a]-dst[a])
    return q

def choose(q, row, h):
    values=q.get((row[1],h))
    if values is None or max(values[1:]) <= values[0]:
        return 0
    return int(np.argmax(values))

def score(rows, factors, sides, cash_days):
    values=np.r_[1,np.cumprod(factors)]
    dd=values/np.maximum.accumulate(values)-1
    return {'net_return':float(values[-1]-1),'max_drawdown':float(-min(dd)),
            'traded_sides':int(sides),'cash_fraction':cash_days/len(rows),'sessions':len(rows)}

def test(wide, train=252, fold=63, bps=20):
    if min(train,fold)<1 or not 0<=bps<10000:
        raise ValueError('bad fold or transaction cost')
    rows=observations(wide)
    if len(rows)<train+fold+1:
        raise ValueError('not enough history for one full evaluation fold')
    cost=bps/10000
    n=len(wide['open'].columns)
    names=('q_learning','momentum','cash')
    held={k:0 for k in names}
    series={k:[] for k in names}
    sides={k:0 for k in names}
    cash={k:0 for k in names}
    folds=[]
    evaluated=[]
    for i in range(train+1,len(rows)-fold+1,fold):
        # Exclude transition i-1: its next-open price was not available pre-open i.
        training=rows[i-1-train:i-1]
        unseen=rows[i:i+fold]
        q=fit(training,n,cost)
        fold_values={k:1. for k in names}
        for row in unseen:
            actions={'q_learning':choose(q,row,held['q_learning']),
                     'momentum':int(np.argmax(row[2]))+1 if max(row[2])>0 else 0,'cash':0}
            for k,a in actions.items():
                factor, side=outcome(row,held[k],a,cost)
                series[k].append(factor)
                fold_values[k]*=factor
                sides[k]+=side
                cash[k]+=a==0
                held[k]=a
        folds.append({'first':unseen[0][0].date().isoformat(),'last':unseen[-1][0].date().isoformat(),
                      'net_returns':{k:x-1 for k,x in fold_values.items()}})
        evaluated.extend(unseen)
    return {'cost_bps_per_side':bps,'train_sessions':train,'fold_sessions':fold,
            'tickers':list(wide['open'].columns), 'folds':folds,
            'metrics':{k:score(evaluated,series[k],sides[k],cash[k]) for k in names},
            'scope':'Fixed-universe stock simulation with idealized next opens; not 10:00 trading, option P/L, or a live signal.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True,help='date,tic,open,close CSV; same corporate-action adjustment')
    parser.add_argument('--source',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--train',type=int,default=252)
    parser.add_argument('--fold',type=int,default=63)
    args=parser.parse_args()
    if args.data.resolve()==args.output.resolve():
        parser.error('output must not overwrite the input data')
    wide=panel(pd.read_csv(args.data,dtype={'tic':str}))
    result={'source':args.source,'runs':[test(wide,args.train,args.fold,bps) for bps in (20,40)]}
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')

if __name__=='__main__':
    main()
