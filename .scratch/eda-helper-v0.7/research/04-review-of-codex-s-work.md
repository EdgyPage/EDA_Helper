# 04: Codex's research and its 0.7 map, reviewed

By the maintainer, 2026-12-29. Read: `research/v07-joint-search` (51 studies, the handoff, the proposed patch), `research/v07-transfer` (the code meant to be
carried over, D36 to D44, its map of 38 tickets) and `research/v07-explore-log` (a logging patch). Nothing of it was changed, merged or applied to a live branch.

## In short

1. **The results are real.** 60 of 60 stored Studies of the recursive freight search, picked at random over its six panels, came out identical in every value.
2. **The graph search is a real gain on fresh seeds,** also against plain models it wasn't compared with. The gain is large with few rows and small with many.
3. **It breaks where its graph is wrong.** Where a late dispatch makes a delay likelier, the delay step made it worse, by 8 points at 320 rows and 4 at 1,280.
4. **The general recursive search in `tools/model_paths` finds Segments less well than ticket 04's procedure,** by 18 points, and splits where one model is right in 23 of 80 tables.
   Its record, routing and Replay are the parts worth taking.
5. **The map is a sound base.** It keeps every ticket of ours, adds nine, and has no cycle. Five things need changing first, below.

## What the recursive graph search is

The graph is written by hand: a booking's dispatch and its truck's delay each feed the delivery. The search doesn't find it. It tries the four ways of using or leaving out those two steps, with 16
equations a step, assembles 18 forecasts, and averages the delivery chance over the states that aren't known yet. Its new information is history: whether past packages were sent on time and past trucks
were late. A plain model isn't told these.

## Tried on seeds of ours

Percent caught of the true chance, on four fresh batches a Study. Every model reads the same booking columns.

| | 320 rows, 48 Studies | 1,280 rows, 24 | 320, slopes reversed by carrier, 24 | 1,280, reversed, 12 |
|---|---|---|---|---|
| Codex's earlier search (43) | 74.8 | 94.7 | 44.5 | 59.0 |
| Best plain model, picked on Validation | 71.7 | 92.0 | 79.0 | 93.2 |
| Graph search without the delay step | 86.7 | 97.2 | 89.7 | 97.1 |
| **Full graph search** | **90.5** | **97.7** | **90.2** | **97.2** |
| Full less the best plain | +18.9 (15.0 to 23.1) | +5.7 (4.3 to 7.2) | +11.2 (6.9 to 16.0) | +4.1 (3.5 to 4.8) |

The plain models: a ridge logistic with logs and carrier offsets, the same with carrier slopes, and boosting. Codex published 91.2 and 98.1 on its own fresh seeds.

**With the assumption broken** (the two steps are taken as independent): 16 Studies at 320 rows and 8 at 1,280.

| | Without the delay step | Full | Plain |
|---|---|---|---|
| Independent, 320 and 1,280 | 83.1, 97.6 | 88.2, 97.6 | 72.0, 93.2 |
| A late dispatch causes delays | **92.6, 98.4** | **84.6, 94.5** | 86.1, 93.9 |

Validation didn't save it: the default path is picked by Training's score, and a rival has to win by 1.96 standard errors. Codex named this limit itself. The mend it names is a delay chance conditional on dispatch.

## The general recursive search beside ticket 04

144 new tables from ticket 04's generator, 5,000 rows. Codex's search was *told* the columns to split on and their order. Ours finds them.

| | Codex | Ticket 04 |
|---|---|---|
| Rows follow different rules, 64 tables: caught | 80.5 | **98.8** (+18.3, 14.9 to 21.7) |
| One model is right, 80 tables: split anyway | 23 | **0** |
| Fits, CPU seconds | 255, 1.3 | 162, 1.3 |

- **Why:** it stops where a first split doesn't win, so a difference hidden under it is lost (53.8 against 98.7 on a crossed weekend); it makes a group of every level; and any gain on Validation wins.
- **To be fair to it:** Codex calls it a demonstration. Ticket 04 was built on plans like these, 10 of the 16 its own. Codex's first model isn't given the store.

## What to take, and what not

| Piece | Verdict |
|---|---|
| D36 to D44 | Take. They extend D01 to D35. D41 changes D14: a supported child that loses keeps its parent's model, not the all-rows one |
| Tickets 30 to 38 | Take, with the changes below |
| `tools/model_paths`: `equations`, `routing`, `evidence`, `packet`, `replay` | A pattern for 05, 17, 18, 30, 31 and 33. Its 68 tests pass, and both examples verify here |
| `tools/model_paths/search.py`, `nominations.py` | Don't take. 03, 04 and 28 do this better |
| The logging patch | A start for 30. It still applies to `dev` at `aeb4fc4b`. Hold it until 0.6 is done |
| The research archive | Keep on its branch. It is 1.5 GB, with 25 files over 20 MB |
| The healthcare test (51), the only real data | Heed. A plain model with every column beat Codex's search in 10 of 10 and 9 of 10 repeats. Ours was never run on real data |

## One map: Codex's 38 tickets, with five changes

1. **A first ticket that joins the finished 0.6 with this plan,** as the user asks: merge, run the generator's and `side_by_side`'s tests, and run a part of 01's baseline again, since `dev` has moved from `6647edf2`.
2. **14 grows first and prunes after.** The patch opens a child only where its parent won, which loses hidden splits (above, and ticket 04).
3. **32 weighs both findings on the bar.** D39 prefers the simpler model where the gain is unsure. Ticket 04 found that a strict bar on Validation loses 1.3 points at 5,000 rows and 10.1 at 1,200, and spares under 1 false split in 100.
4. **10 compares three policies past Training's range.** 03 holds a curved scale at that range and it mended an explosion. Codex's 32 found that clipping the forecast at Training's extremes loses real growth, 12 points at 320 rows. A warning alone is the third.
5. **34 moves up, as research.** It waits for 20 today. It needs nothing of 0.6 or of the build, and its first job is the broken assumption.

**What can start before 0.6 is done,** since it touches no product code: 34, and 32's measuring.

## What weakens this

- The rivals and the broken graph are mine, on Codex's generator, with few Studies. No strong model with the same history was tried, such as one stacked on a dispatch forecast.
- 51 studies were read by their summaries, but for 50, 51 and the parts named here. Only 50 was run again.

## The scripts

Run from the folders of the branches they import, with `<repo>` in the place of the path. `cx_low.low()` sets the lowest priority.

`cx_rivals.py`, from `research/v07-joint-search`'s `guided-search-research/research`:

```python
"""Codex's 50 on seeds of ours, beside plain models given the same booking columns and no graph."""
import sys,json,os,warnings,time
warnings.filterwarnings("ignore")
sys.path[:0]=[os.getcwd(),os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from cx_low import low
import freight_cases as fc, freight_graph as graph, freight_panel as fp, forward_panel, sensor_search
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
def cols(x,slopes):
    L=np.log(x[:,:6]);r=x[:,6];c=x[:,13:15];A=[L,(r==1)[:,None],(r==2)[:,None],c]
    if slopes:
        for j in (4,5): A+=[(L[:,[j]]-np.log(250 if j==5 else 9000))*c]
    return np.column_stack(A).astype(float)
def ridge(x,y,g,slopes):
    A=cols(x,slopes);s=StandardScaler().fit(A);Z=s.transform(A);best=None
    for C in (.01,.03,.1,.3,1,3,10):
        l=0
        for a,b in GroupKFold(5).split(Z,y,g):
            if y[a].min()==y[a].max(): continue
            p=LogisticRegression(C=C,max_iter=500).fit(Z[a],y[a]).predict_proba(Z[b])[:,1];l+=((p-y[b])**2).sum()
        if best is None or l<best[0]: best=(l,C)
    m=LogisticRegression(C=best[1],max_iter=500).fit(Z,y);return lambda q:m.predict_proba(s.transform(cols(q,slopes)))[:,1]
def study(case,n,seed):
    s=fc.make(case,n,seed);st=s.study;tr,va=st.view("train"),st.view("validation")
    hist=s.warehouse.loc[st.part=="train"];arr=s.downstream.loc[s.downstream.ship_id.isin(hist.ship_id)];late=fc.transit(hist,arr)
    scr=sensor_search.screen(tr);orig=sorted({6}|{i for i in scr["keep"] if i<13})+[13,14];ref=forward_panel.path(tr,va,orig)
    t=time.process_time();g=graph.search(tr,va,hist.truck.to_numpy(),late,sorted(set(orig)|set(range(6))));tg=time.process_time()-t
    x,y=tr.x[:,:-1],tr.y.astype(int);P={"43":lambda v:ref.search.predict(sensor_search.mask(v,orig).x[:,:-1])["booking"]}
    for k,p in g.choices.items(): P["graph: "+k]=(lambda p:lambda v:p.predict(v.x[:,:-1]))(p)
    t=time.process_time();a=ridge(x,y,tr.unit,False);b=ridge(x,y,tr.unit,True);tp=time.process_time()-t
    hb=H(max_depth=3,learning_rate=.05,max_iter=80,min_samples_leaf=15,random_state=0).fit(x[:,:15],y)
    P["plain, carrier offsets"]=lambda v:a(v.x[:,:-1]);P["plain, carrier slopes"]=lambda v:b(v.x[:,:-1]);P["boosting"]=lambda v:hb.predict_proba(v.x[:,:15])[:,1]
    names=["plain, carrier offsets","plain, carrier slopes","boosting"];w=min(names,key=lambda k:((P[k](va)-va.y)**2).mean());P["best plain on Validation"]=P[w]
    out={k:[] for k in P}
    for i in range(4):
        d=fc.make(case,n,seed+500_000_000+i);v=d.study.view("fresh");z=d.booking[d.study.part=="fresh"]
        for k,p in P.items(): out[k].append(100*(1-np.mean((p(v)-z)**2)/np.var(z)))
    return {"case":case,"n":n,"seed":seed,"r":{k:float(np.mean(v)) for k,v in out.items()},"cpu":[tg,tp]}
if __name__=="__main__":
    low();part=sys.argv[1];J=[]
    for n,k in ((320,12),(1280,6)):
        for c,case in enumerate(("linked","crossed","common","placebo","heterogeneous")):
            for i in range(k*(2 if case=="heterogeneous" else 1)): J.append((case,n,990_000_000+n*1000+c*100+i))
    J=J[int(part)::2]
    with open(sys.argv[2],"w") as f:
        for j in J: f.write(json.dumps(study(*j))+"\n");f.flush()
```

`cx_broken.py`, from the same folder:

```python
"""A late dispatch makes a delay far likelier, which the graph's independence rules out."""
import sys,json,os,warnings
warnings.filterwarnings("ignore")
sys.path[:0]=[os.getcwd(),os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from dataclasses import replace
from scipy.special import expit
from cx_low import low
import freight_cases as fc, freight_graph as graph, sensor_search
from cx_rivals import ridge
def draw(n,seed,dep):
    s=fc.make("linked",n,seed);w=s.warehouse;rng=np.random.default_rng([seed,777]);sent=w.sent.to_numpy().astype(bool)
    q1,q0=(.05,.9) if dep else (.45,.45)
    late=rng.random(len(w))<np.where(sent,q1,q0);z=np.log(w.slack_min.to_numpy()/180)/.55
    b=-.6+np.array([.5,0,-.7])[w.route.to_numpy()]+.6*z
    f=lambda s_,l:expit(b+1.2*s_-2.6*l);y=(rng.random(len(w))<f(sent,late)).astype(s.study.y.dtype);p=s.dispatch
    truth=p*(q1*f(1,1)+(1-q1)*f(1,0))+(1-p)*(q0*f(0,1)+(1-q0)*f(0,0))
    return s,replace(s.study,y=y),late,truth
def study(n,seed,dep):
    s,st,late,_=draw(n,seed,dep);tr,va=st.view("train"),st.view("validation");m=st.part=="train"
    scr=sensor_search.screen(tr);keep=sorted({6,13,14}|{i for i in scr["keep"] if i<13}|set(range(6)))
    g=graph.search(tr,va,np.arange(m.sum()),late[m],keep);a=ridge(tr.x[:,:-1],tr.y.astype(int),tr.unit,False)
    P={k:(lambda p:lambda x:p.predict(x))(p) for k,p in g.choices.items()};P["plain"]=a
    both=[p for p in [g.choices["joint"]] if p.dispatch and p.travel]
    out={k:[] for k in P}
    for i in range(4):
        _,s2,_,t=draw(n,seed+400_000_000+i,dep);v=s2.view("fresh");t=t[s2.part=="fresh"]
        for k,p in P.items(): out[k].append(100*(1-np.mean((p(v.x[:,:-1])-t)**2)/np.var(t)))
    return {"n":n,"dep":dep,"r":{k:float(np.mean(v)) for k,v in out.items()},"both":bool(both)}
if __name__=="__main__":
    low();R=[study(n,991_000_000+n*10+i,d) for n,k in ((320,16),(1280,8)) for d in (False,True) for i in range(k)]
    for n in (320,1280):
        for d in (False,True):
            g=[r for r in R if r["n"]==n and r["dep"]==d];print(n,"dependent  " if d else "independent",{k:round(float(np.mean([r["r"][k] for r in g])),1) for k in g[0]["r"]},"used both",sum(r["both"] for r in g),"of",len(g))
```

`cx_find.py`, from `research/v07-04-segments`:

```python
"""Codex's transferable recursive search on ticket 04's tables, told which columns to split on."""
import sys,json,os,warnings,time
warnings.filterwarnings("ignore")
W="<repo>/.claude/worktrees"
sys.path[:0]=[W+"/v07-04/.scratch/eda-helper-v0.7/research/04-scripts",os.path.dirname(os.path.abspath(__file__))]
import numpy as np,pandas as pd
from cx_low import low
import tables,segments,score,cells
sys.path.append(W+"/v07-transfer/tools")
from model_paths.search import find_models
from model_paths.routing import predict
SPLIT={"takeover at 85":["units"],"takeover at 50":["units"]}
def one(job):
    d=tables.drawn(job);tr,va,fr=[t.reset_index(drop=True).copy() for t in (d.training,d.validation,d.fresh)]
    va.index+=10**6;fr.index+=2*10**6
    binary=job["target_type"]=="boolean"
    for t in (tr,va,fr):
        for c in t.columns:
            if t[c].dtype==bool: t[c]=t[c].astype(float) if c!="weekend" else t[c]
        t["value"]=pd.to_numeric(t["value"].astype(float))
        t["weekend_"]=np.where(t["weekend"].astype(bool),"yes","no") if "weekend" in t else "no"
        t["store"]=t["store"].astype(str) if "store" in t else "one"
    nums=[c for c in tr.columns if c not in("value","weekend","weekend_") and pd.api.types.is_numeric_dtype(tr[c]) and tr[c].nunique()>1]
    plan=job["plan"];sp=["store","weekend_"]
    if "takeover" in plan or plan=="weak takeover":
        load=d.load if hasattr(d,"load") else next(c for c in nums if c in("busy_share","units_in_work","load","hours","amount"))
        for t in (tr,va,fr): t["split_"]=t[load]
        sp=["split_"] if "one kind" not in plan else ["store","split_"]
    elif "weekend" in plan and "store" not in plan and plan=="another weekend": sp=["weekend_","store"]
    t0=time.process_time();run=find_models(tr,va,"value",nums,binary=binary,splits=tuple(sp),minimum=16);p=predict(run,fr)["prediction"].to_numpy();c1=time.process_time()-t0
    p0=predict(run,fr,routing=False)["prediction"].to_numpy()
    t0=time.process_time();r=segments.segments_of(d.training,d.validation,d.units,segments.Rules());c2=time.process_time()-t0
    q=r.predict(d.fresh.drop(columns="value"));from_=score.caught
    return {"plan":plan,"type":job["target_type"],"rows":len(tr),"split":sp,"codex":from_(p,d.truth),"codex one":from_(p0,d.truth),"ours":from_(q,d.truth),"codex routed":len({x["number"] for x in run["routes"]})>1,"ours routed":r.choice=="routed","fits":[len(run["models"]),r.cost["fits"]],"cpu":[c1,c2],"harm":[float(np.mean((p-d.truth)**2)),float(np.mean((q-d.truth)**2))],"segments":d.segment.max() if hasattr(d.segment,"max") else None and None}
if __name__=="__main__":
    low();J=[]
    for name,(c,g,job) in cells.cells().items():
        b=name.split("=")[0];n={"marked":2,"none":4}.get(b,0)
        for i in range(n if len(sys.argv)<3 or sys.argv[2]!="test" else (1 if b=="marked" and "takeover" in name else 0)): J.append(job|{"first":929,"number":i,"rules":{"chosen":{}}})
    J=J[int(sys.argv[3])::2] if len(sys.argv)>3 else J
    with open(sys.argv[1],"w") as f:
        for j in J:
            try: o=one(j)
            except Exception as e: o={"plan":j["plan"],"type":j["target_type"],"error":f"{type(e).__name__}: {e}"}
            f.write(json.dumps(o,default=int)+"\n");f.flush()
```
