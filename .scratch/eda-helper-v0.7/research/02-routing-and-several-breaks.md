# 02: Several breaks, and different models for different places

Research for 0.7, 2026-12-26, after the user's [D04 and D05](../decisions.md). Marks are those of
[01](01-feature-engineering-and-tipping-points.md). Papers here were read as abstracts or summaries only, so open them before a
ticket rests on them. Made data; the Toolbox was not run.

## In short

1. **Group places by how the Target responds, not by what their columns look like.** That found 95% of what there was to
   find, against 51% for grouping by the columns alone and 43% for one regression [probe].
2. **Splitting has a price.** Where all stores were alike, a model for each store found 79% where one model found 94%, and at
   30 rows a store 21% against 79%. So a split must prove itself.
3. **Several breaks can be counted,** if all of them are placed together. Adding them one at a time over-counts.

## Exponential peeling

Known in pharmacology as curve stripping, feathering or the method of residuals (1). On a log scale the tail of a decay is
straight. Fit it, subtract it, and the next piece shows in what is left. Its lesson carries over: change the scale until a
stretch is straight, then work on what is left. Its known weakness does too: the rates must differ, by about three times or
more, or the pieces blur. It is also greedy, and the probe shows what that costs.

## Several breaks

Bai and Perron (2) test one more break against the current number, from zero up, placing the breaks for each number together.
In simulations a later survey reports, that beat information criteria. Another study found the reverse for number Targets, and any
fixed 5% level over-counts by design: see [03](03-methods-for-breaks-and-segments.md).

**Measured** [probe]: 60 tables a cell, breaks found by a bootstrap that repeats the search. "Right" is the right number, each
within 8 percentiles of the truth.

| Predictor explains, rows | 0 breaks | 1 break | 2 breaks: one at a time, together | 3 breaks: one at a time, together |
|---|---|---|---|---|
| 20%, 1,200 | 59 | 59 | 21, **51** | 0, **59** |
| 20%, 5,000 | 56 | 58 | 0, **59** | 0, **55** |
| 50%, 1,200 | 59 | 57 | 0, **54** | 0, **56** |
| 50%, 5,000 | 56 | 51 | 0, **37** | 0, **15** |

The last row still over-counts. Places were tried 3 percentiles apart, so with much data the small misfit left over looks like
another break [inferred]. Placing them exactly, after the grid, is the likely remedy, and is not tested.

## Different models for different places

| Way | Idea | For this need |
|---|---|---|
| Model-based partitioning (3) | Fit one model, test whether its slopes hold across each column, split where they don't, repeat | Closest: each split can be read. It splits only on evidence where rows are independent. Where rows share a store it invents splits, in 33% of tables in one study ([03](03-methods-for-breaks-and-segments.md)) |
| Model trees, M5 (4) | A tree with a regression in each leaf, blended towards the root | The blending guards small leaves |
| Mixture of experts (5) | A gate learns how much each model counts for a row | Flexible, but a row has no single model to explain it |
| One model for all, or one each (6) | Which is better depends on how alike the places are and how much data each has | A third way is one model for each cluster |

**Measured** [probe]: 8 stores, 4 Predictors, 30 tables a cell. In "two kinds", half the stores follow back orders and half follow
volume. Percent of what could be explained on fresh rows.

| | Two kinds: 30, 100, 400 rows a store | All alike: 30, 100, 400 |
|---|---|---|
| One regression | 25, 43, 48 | 79, 94, 99 |
| A regression for each store | 21, 79, 95 | 21, 79, 95 |
| One regression, its slopes free by store but held back | 56, 80, 95 | **86**, 93, 97 |
| **Stores grouped by their slopes, a model a group** | **71, 95, 99** | 65, 91, 98 |
| Stores grouped by their columns alone | 36, 51, 55 | 81, 95, 99 |
| Boosting, store as a column | 0, 31, 76 | 27, 39, 79 |

- The Toolbox has "slope by level" for one Predictor and one category at a time, and no model made of several [code].
- **A new store has no outcomes yet,** so its kind can't be read from its slopes [inferred].

## What weakens this

- The number of kinds was given as two here. Finding it is measured in "How many kinds of store", below.
- The columns were drawn alike in every store, so grouping by columns had nothing true to find. Where a store's kind shows in
  its columns, it would do better.
- Breaks and kinds weren't tried together. A limit that differs by store could look like several breaks when stores are pooled.
- Boosting used small, fixed settings.

## Sources

1. Method of residuals: boomer.org/c/p4/c09/c0902.php and other course notes. No primary paper was read.
2. Bai, Perron (1995), the working paper of their 1998 article on multiple structural changes: bookserver.archive.org/acquire/estimatingtestin00baij.pdf
3. Zeileis, Hothorn, Hornik (2008), Model-based recursive partitioning. Vignette of R's partykit
4. Quinlan (1992), Learning with continuous classes. sci2s.ugr.es/keel/pdf/algorithm/congreso/1992-Quinlan-AI.pdf
5. Jacobs, Jordan, Nowlan, Hinton (1991), Adaptive mixtures of local experts. cs.toronto.edu/~hinton/absps/jjnh91.html
6. Montero-Manso, Hyndman (2021), Principles and algorithms for forecasting groups of time series. arxiv.org/abs/2008.00444

## The probes

Run once each. `route.py`:

```python
import numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.linear_model import LinearRegression as L, RidgeCV
def ci(a):
    a=np.array(a);m=a[np.random.default_rng(0).integers(0,len(a),(2000,len(a)))].mean(1);return f"{a.mean():6.1f} ({np.quantile(m,.025):.1f} to {np.quantile(m,.975):.1f})"
hgb=lambda:H(random_state=0,early_stopping=False,max_iter=100,learning_rate=.05,min_samples_leaf=20)
R=np.array([1,10,100,1000.])
# 8 stores, 4 columns; half the stores follow column 0 (back orders), half column 1 (volume); or all alike
for truth in ("two kinds of store","all stores alike"):
  for per in (30,100,400):
    out={}
    for s in range(30):
        rng=np.random.default_rng([3,s,per]); G=8;n=per*G;N=n+8000; g=rng.integers(0,G,N); g[:n]=np.repeat(np.arange(G),per); X=rng.normal(size=(N,4)); kind=(g%2==0) if truth[0]=="t" else np.ones(N,bool)
        t=np.where(kind,X[:,0],X[:,1]); y=t+2*rng.normal(size=N); D=np.eye(G)[g]; a=slice(0,n);w=slice(n,None)
        sc=lambda p:100*(1-np.mean((t[w]-p)**2)/np.var(t[w]))
        add=lambda k,p:out.setdefault(k,[]).append(sc(p))
        add("one regression",L().fit(np.c_[X,D][a],y[a]).predict(np.c_[X,D][w]))
        P=np.zeros(N-n)
        for j in range(G): i=np.flatnonzero(g[:n]==j);q=g[w]==j;P[q]=L().fit(X[i],y[i]).predict(X[w][q])
        add("a regression for each store",P)
        Z=np.c_[X,D,(D[:,:,None]*X[:,None,:]).reshape(N,-1)]; add("one, slopes by store, shrunk",RidgeCV(R).fit(Z[a],y[a]).predict(Z[w]))
        # group stores by their fitted slopes (2-means), one regression a group, kept if cross-validated loss falls
        B=np.array([L().fit(X[:n][g[:n]==j],y[:n][g[:n]==j]).coef_ for j in range(G)])
        from sklearn.cluster import KMeans
        c=KMeans(2,n_init=10,random_state=0).fit_predict(B)[g]; P=np.zeros(N-n)
        for j in (0,1): i=np.flatnonzero(c[:n]==j);q=c[w]==j;P[q]=L().fit(X[i],y[i]).predict(X[w][q])
        add("stores grouped by slopes, 2 models",P)
        # grouped by the columns' own distribution alone (no Target): means of each store
        M=np.array([X[:n][g[:n]==j].mean(0) for j in range(G)]); c=KMeans(2,n_init=10,random_state=0).fit_predict(M)[g]; P=np.zeros(N-n)
        for j in (0,1): i=np.flatnonzero(c[:n]==j);q=c[w]==j;P[q]=L().fit(X[i],y[i]).predict(X[w][q])
        add("stores grouped by columns alone",P)
        add("one boosting, store a column",H(random_state=0,early_stopping=False,max_iter=100,learning_rate=.05,min_samples_leaf=20,categorical_features=[4]).fit(np.c_[X,g][a],y[a]).predict(np.c_[X,g][w]))
    print(f"\n{truth}, {per} rows a store"); [print(f"  {k:36s}{ci(v)}") for k,v in out.items()]
```

`breaks2.py <share explained> <rows>`, all breaks placed together. One at a time is the same without the loop that moves them:

```python
import numpy as np, sys
rng0=np.random.default_rng(0); grid=np.linspace(.05,.95,31)
def basis(x,q): return np.maximum(x[:,None]-q,0)
def pick(x,y,B=199,rng=None,most=5):
    # add one hinge at a time; each must pass a bootstrap that repeats the search
    n=len(x);k=np.quantile(x,grid);A=np.c_[np.ones(n),x];on=[]
    while len(on)<most:
        Q,_=np.linalg.qr(np.c_[A,basis(x,k[on])] if on else A); off=[i for i in range(len(k)) if all(abs(i-j)>1 for j in on)]
        Z=basis(x,k[off]);Z=Z-Q@(Q.T@Z);Z/=np.sqrt((Z**2).sum(0)); p=Q.shape[1]+1
        def F(e): e=e-Q@(Q.T@e);u=(Z.T@e)**2;r=(e**2).sum(0);return u/((r-u)/(n-p))
        e=y-Q@(Q.T@y);f=F(e[:,None])[:,0]; b=F(e[:,None]*rng.normal(size=(n,B))).max(0)
        if (1+(b>=f.max()).sum())/(B+1)>.05: break
        on.append(off[int(f.argmax())])
        # move every break in turn to its best place given the others, until none moves
        for _ in range(20):
            before=sorted(on)
            for j in list(on):
                rest=[i for i in on if i!=j];Q,_=np.linalg.qr(np.c_[A,basis(x,k[rest])] if rest else A)
                can=[i for i in range(len(k)) if all(abs(i-m)>1 for m in rest)];Z=basis(x,k[can]);Z=Z-Q@(Q.T@Z);Z/=np.sqrt((Z**2).sum(0))
                e=y-Q@(Q.T@y);on=rest+[can[int(((Z.T@e)**2).argmax())]]
            if sorted(on)==before: break
    return sorted(grid[on])
T={0:(lambda u:u,[]),1:(lambda u:np.maximum(u-.7,0),[.7]),2:(lambda u:np.maximum(u-.4,0)*1-2.5*np.maximum(u-.75,0),[.4,.75]),3:(lambda u:u-2*np.maximum(u-.25,0)+2.5*np.maximum(u-.5,0)-3*np.maximum(u-.75,0),[.25,.5,.75])}
for r2 in (float(sys.argv[1]),):
  for n in (int(sys.argv[2]),):
    for m,(f,loc) in T.items():
        cnt=[];hit=[]
        for s in range(60):
            rng=np.random.default_rng([m,s,n]);u=rng.uniform(size=n);t=f(u);y=(t-t.mean())/t.std()+np.sqrt((1-r2)/r2)*rng.normal(size=n)
            o=pick(u,y,rng=rng);cnt.append(len(o));hit.append(len(o)==m and all(abs(a-b)<=.08 for a,b in zip(o,loc)))
        c=np.bincount(cnt,minlength=6); print(f"signal {r2} rows {n} true breaks {m}: found 0..5 = {c.tolist()} ; right number, each within 8 percentiles {sum(hit)}/60",flush=True)
```

## Added after round 2

### Where the residuals point

The user's idea: find where a line's errors stop being normal, and offer that point as a split. **Measured** [probe]: 200 tables
of 1,200 rows. An alarm is at the 5% level, with the search counted.

| Truth | Q-Q test of all residuals | Q-Q test past each point | Running sum of residuals | Searched bend |
|---|---|---|---|---|
| A line | 12 | 2 | 9 | 6 |
| A line, skewed errors | 200 | 200 | 12 | 8 |
| A line, errors spread past 70% | 200 | 200 | 7 | 7 |
| Bends at 70% | 7 | 0 | **200**, placed at 82% | **200**, placed at 70% |
| Jumps at 70% | 7 | 3 | **200**, placed at 70% | **200**, placed at 55% |

- **Normality looks at the wrong thing.** Past a bend the errors are still bell-shaped, but no longer centred on 0. A normality
  test misses that at this noise, and alarms on every skewed Target with no bend at all.
- **The instinct is right with another measure.** Add the residuals up in the Predictor's order: a good line's sum wanders near 0,
  a wrong one's drifts away. It is an established check of a Predictor's form (Lin, Wei and Ying 2002, *Biometrics*) [abstract].
- It places a jump exactly and a bend late. The searched bend is the other way round. So use both: one to notice, and hinge and
  step fits to place.
- A normality or spread check still has a use: it says that intervals and p-values need care.

### How many kinds of store

**Measured** [probe]: 12 stores, 5 Predictors, 40 tables a cell. Stores grouped by their slopes on Training. The next number of
kinds replaces the last only where Validation shows it better.

| Rows a store | 1 true kind: picked 1, 2, 3, 4 | 2 true kinds | 3 true kinds | Caught with 3 kinds: one model, one each, kinds |
|---|---|---|---|---|
| 30 | 40, 0, 0, 0 | 35, 4, 1, 0 | 33, 4, 3, 0 | 25, -4, 31 |
| 100 | 40, 0, 0, 0 | 15, 25, 0, 0 | 6, 9, 25, 0 | 31, 74, 77 |
| 400 | 40, 0, 0, 0 | 0, 40, 0, 0 | 0, 0, 40, 0 | 33, 94, 98 |

It never invented a kind in 120 tables. It is short of power at 100 rows a store and nearly blind at 30, where the shared model
with held-back slopes is the safer rival. The kinds here were as different as they can be.

### The scripts

`resid.py`, then `kinds.py <rows a store>`:

```python
import numpy as np
from scipy import stats
# Where does a line stop fitting? Three ways to answer, on 1,200 rows; 200 tables a truth.
n=1200;S=200;B=199;grid=np.linspace(.1,.9,33);cut=(grid*n).astype(int)
def shape(kind,u,rng):
    e=rng.normal(size=n)
    if kind=="line": return u*1.7+e
    if kind=="line, skewed errors": return u*1.7+(rng.lognormal(0,.8,n)-np.exp(.32))/1.3
    if kind=="line, errors spread past 70%": return u*1.7+e*np.where(u>.7,2,1)
    if kind=="bend at 70%": return np.maximum(u-.7,0)*6*.87+e
    if kind=="step at 70%": return (u>.7)*1.09+e
def ad(r):  # normal-shape misfit of the residuals (Q-Q correlation), small is worse
    return stats.probplot(r,fit=True)[1][2]
for kind in ("line","line, skewed errors","line, errors spread past 70%","bend at 70%","step at 70%"):
    hit={k:[0,[]] for k in ("Q-Q of all residuals","Q-Q past each point","running sum of residuals","searched bend")}
    for s in range(S):
        rng=np.random.default_rng([11,s]);u=np.sort(rng.uniform(size=n));y=shape(kind,u,rng);A=np.c_[np.ones(n),u];Q,_=np.linalg.qr(A);e=y-Q@(Q.T@y)
        p=stats.shapiro(e).pvalue; hit["Q-Q of all residuals"][0]+=p<.05
        ps=np.array([stats.shapiro(e[c:]).pvalue for c in cut]);k=ps.argmin();f=ps[k]*len(cut)<.05;hit["Q-Q past each point"][0]+=f
        if f: hit["Q-Q past each point"][1].append(grid[k])
        W=rng.choice([-1.,1.],size=(n,B));E=e[:,None]*W;E=E-Q@(Q.T@E)
        c0=abs(np.cumsum(e));cb=abs(np.cumsum(E,0)).max(0);f=(1+(cb>=c0.max()).sum())/(B+1)<=.05;hit["running sum of residuals"][0]+=f
        if f: hit["running sum of residuals"][1].append(u[c0.argmax()])
        Z=np.maximum(u[:,None]-grid,0);Z=Z-Q@(Q.T@Z);Z/=np.sqrt((Z**2).sum(0));F=lambda r:(lambda q,t:q/(t-q))((Z.T@r)**2,(r**2).sum(0))
        a=F(e[:,None])[:,0];b=F(E).max(0);f=(1+(b>=a.max()).sum())/(B+1)<=.05;hit["searched bend"][0]+=f
        if f: hit["searched bend"][1].append(grid[a.argmax()])
    print("\n"+kind)
    for k,(c,w) in hit.items(): print(f"  {k:26s} alarms {c}/{S}"+(f", place: median {np.median(w):.2f}, middle 80% {np.quantile(w,.1):.2f} to {np.quantile(w,.9):.2f}" if len(w)>9 else ""))
```

```python
import numpy as np,sys
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression as L
per=int(sys.argv[1]);G=12;S=40
def fit(X,y): return L().fit(X,y)
# separate models against one regression with every switch
rng=np.random.default_rng(0);g=np.repeat(np.arange(4),50);X=rng.normal(size=(200,3));y=X[:,0]*g+rng.normal(size=200);D=np.eye(4)[g]
long=np.c_[D,(D[:,:,None]*X[:,None,:]).reshape(200,-1)];a=long @ np.linalg.lstsq(long,y,rcond=None)[0];b=np.concatenate([fit(X[g==j],y[g==j]).predict(X[g==j]) for j in range(4)])
if per==100: print("one regression with every switch, against separate ones: largest difference in a prediction",f"{abs(a-b).max():.1e}")
for true in (1,2,3):
    pick=[];cap={"one model":[],"each store its own":[],"kinds found, kept if proven":[]};same=0
    for s in range(S):
        rng=np.random.default_rng([true,s,per]);n=per*G;v=n//3;N=n+v+8000;g=rng.integers(0,G,N);g[:n]=np.repeat(np.arange(G),per);k=g%true;X=rng.normal(size=(N,5));t=X[np.arange(N),k];y=t+2*rng.normal(size=N)
        a,b,w=slice(0,n),slice(n,n+v),slice(n+v,N);C=np.array([fit(X[a][g[a]==j],y[a][g[a]==j]).coef_ for j in range(G)])
        def pred(lab):
            c=lab[g];P=np.zeros(N)
            for j in np.unique(lab): i=np.flatnonzero(c[:n]==j);q=c==j;P[q]=fit(X[i],y[i]).predict(X[q])
            return P
        labs={1:np.zeros(G,int)}
        for K in (2,3,4): labs[K]=KMeans(K,n_init=5,random_state=0).fit_predict(C)
        P={K:pred(l) for K,l in labs.items()};E={K:abs(y[b]-p[b]) for K,p in P.items()}
        now=1
        for K in (2,3,4):   # the next number replaces the last kept one if its paired interval on Validation lies above 0
            d=E[now]-E[K];
            if d.mean()-2.4*d.std()/np.sqrt(v)>0: now=K
        pick.append(now);sc=lambda p:100*(1-np.mean((t[w]-p[w])**2)/np.var(t[w]))
        cap["one model"].append(sc(P[1]));cap["each store its own"].append(sc(pred(np.arange(G))));cap["kinds found, kept if proven"].append(sc(P[now]))
    print(f"{per} rows a store, {true} true kinds: picked 1..4 = {np.bincount(pick,minlength=5)[1:].tolist()}; caught "+", ".join(f"{k} {np.mean(z):.0f}" for k,z in cap.items()),flush=True)
```

## Breaks or transforms first?

The user's idea: find the breaks, then sweep transforms between them. A log or a root stretches the scale but moves no break to
another row, so a break can be found before its transform is known [inferred]. **Measured** [probe]: one Predictor, a 20% signal, 1,200
rows, 40 tables a truth. Breaks are placed together and counted by BIC. The transforms are the 28 different curves that chains of up to
three steps draw. Each cell: percent caught on fresh rows, then tables with the right number of breaks.

| Truth | Best transform, then breaks | Every transform with its own breaks | Breaks, then transforms between | The same, with one whole curve as rival |
|---|---|---|---|---|
| A line | 99.5, 40 | 99.5, 40 | 99.5, 40 | 99.5, 40 |
| Log-like curve | 98.9, 40 | 98.8, 39 | 96.8, **0** | 98.8, 39 |
| Queue | 96.6, 40 | 96.5, 33 | 94.1, **0** | 96.3, 38 |
| One bend | 94.8, **0** | 98.5, 38 | 98.6, 40 | 98.5, 38 |
| Two bends | 97.7, 40 | 97.4, 13 | 98.0, 40 | 98.0, 40 |
| Log rise, then steep | 93.5, **6** | 97.3, 37 | 97.2, 38 | 97.0, 36 |
| Fits a table | 90 to 376 | 4,694 to 9,008 | 89 to 430 | 118 to 459 |
| Milliseconds a table | 6 to 20 | 177 to 395 | 8 to 40 | 11 to 44 |

- **Breaks first, with the rival, is as good as trying everything,** at about a twentieth of the fits or less and a ninth of the time or less.
- **The rival is needed.** Without it every smooth curve was given breaks it doesn't have.
- **Taking the best transform first hides breaks:** a curve soaks up most of a single bend.
- Not covered: jumps, skewed columns, other Predictors and yes/no Targets. Ticket 03 covers them.

**At 5,000 rows** the saving is larger (235 to 457 fits against 5,373 to 9,728, but for the line), and predictions stay within 1.1 points of trying
everything. The *count* of breaks gets worse where a curve and a break sit in one relation:

| Truth, 5,000 rows | Every transform with its own breaks | Breaks first, with the rival | And each break rechecked |
|---|---|---|---|
| A line, a log-like curve | 40, 39 | 40, 39 | 40, 39 |
| Queue | 8 | 29 | 29 |
| One bend, two bends | 40, 34 | 40, 40 | 40, 40 |
| Log rise, then steep | **39** | **14** | **24** |

With more rows, straight stretches fit a curve less well, so an extra break looks real. Rechecking drops a break where one curve over
the joined stretch does as well. It mends part of this, and at 1,200 rows it cost two bends 7 of their 40. So the order is settled for
speed and prediction, and the count beside a curve is not.

The script, `order.py <rows>`:

```python
import numpy as np, sys, time, itertools, warnings; warnings.filterwarnings("ignore")
# Which comes first, breaks or transforms? One Predictor, 20% signal, counted by BIC; 40 tables a truth.
n=int(sys.argv[1]);S=40;G=np.linspace(.06,.94,30);FITS=[0]
ST={"log":np.log,"sqrt":np.sqrt,"inv":lambda v:1/v,"sq":np.square,"exp":lambda v:np.exp(v)}
def chains(x):   # every chain of 1 to 3 steps on x scaled to 1..2; those drawing one curve (r>.999) count once
    lo,hi=np.quantile(x,[0,1]);keep=[("line",)];Z=[(x-x.mean())/x.std()]
    for d in (1,2,3):
        for c in itertools.product(ST,repeat=d):
            v=x
            for s in c: v=ST[s](v); v=v if s!="exp" else v
            if not np.isfinite(v).all() or v.std()<1e-12: continue
            z=(v-v.mean())/v.std()
            if max(abs(np.mean(z*k)) for k in Z)<.999: keep.append(c);Z.append(z)
    return keep
def go(c,v):
    for s in c:
        if s!="line": v=ST[s](v)
    return v
def rss(A,y): FITS[0]+=1;b=np.linalg.lstsq(A,y,rcond=None)[0];return ((y-A@b)**2).sum(),b
bic=lambda r,p:n*np.log(r/n)+p*np.log(n)
def breaks(x,y,most=6):   # all bends moved together, one more kept while BIC falls (2 a bend: its place and slope)
    k=np.quantile(x,G);B=np.maximum(x[:,None]-k,0);A=np.c_[np.ones(n),x];on=[];best=bic(rss(A,y)[0],2)
    def add(rest):
        Q=np.linalg.qr(np.c_[A,B[:,rest]])[0];can=[i for i in range(len(k)) if all(abs(i-m)>1 for m in rest)];Z=B[:,can]-Q@(Q.T@B[:,can]);e=y-Q@(Q.T@y);g=(Z.T@e)**2/(Z**2).sum(0);FITS[0]+=len(can);return can[int(g.argmax())],(e@e)-g.max()
    while len(on)<most:
        i,r=add(on);new=on+[i]
        for _ in range(10):
            old=sorted(new)
            for j in list(new): rest=[m for m in new if m!=j];i,r=add(rest);new=rest+[i]
            if sorted(new)==old: break
        if bic(r,2+2*len(new))>=best: break
        on=new;best=bic(r,2+2*len(new))
    return k[sorted(on)],best
hin=lambda v,k:np.c_[np.ones(len(v)),v,np.maximum(v[:,None]-k,0)] if len(k) else np.c_[np.ones(len(v)),v]
def none_first(x,y,C):   # one curve over the whole range
    r=[(bic(rss(np.c_[np.ones(n),go(c,x)],y)[0],2+(c!=("line",))),c) for c in C];b,c=min(r,key=lambda t:t[0]);f=rss(np.c_[np.ones(n),go(c,x)],y)[1];return b,(lambda v:np.c_[np.ones(len(v)),go(c,v)]@f),0,2+(c!=("line",))
def breaks_on(x,y,c):
    k,b=breaks(go(c,x),y);q=0 if c==("line",) else 1;f=rss(hin(go(c,x),k),y)[1];return b+q*np.log(n),(lambda v:hin(go(c,v),k)@f),len(k),2+2*len(k)+q
def transforms_first(x,y,C):
    r=[(bic(rss(np.c_[np.ones(n),go(c,x)],y)[0],2+(c!=("line",))),c) for c in C];return breaks_on(x,y,min(r,key=lambda t:t[0])[1])
def every_pair(x,y,C): return min((breaks_on(x,y,c) for c in C),key=lambda t:t[0])
def breaks_first(x,y,C):   # breaks on straight lines, then each stretch may bend by its best transform, kept if BIC falls
    k,b=breaks(x,y);A=[hin(x,k)];use=[];cur=b
    for i in range(len(k)+1):
        lo=k[i-1] if i else x.min();hi=k[i] if i<len(k) else x.max();cl=lambda v,lo=lo,hi=hi:np.clip(v,lo,hi)
        t=[]
        for c in C[1:]:
            D=np.c_[A[0],*[go(d,g(x)) for d,g in use],go(c,cl(x))];t.append((bic(rss(D,y)[0],2+2*len(k)+2*(len(use)+1)),c))
        m,c=min(t,key=lambda z:z[0])
        if m<cur: use.append((c,cl));cur=m
    D=lambda v:np.c_[hin(v,k),*[go(d,g(v)) for d,g in use]];f=rss(D(x),y)[1];return cur,(lambda v:D(np.clip(v,x.min(),x.max()))@f),len(k),2+2*len(k)+2*len(use)
def with_rival(x,y,C): return min(breaks_first(x,y,C),none_first(x,y,C),key=lambda t:t[0])
W={"transforms, then breaks":transforms_first,"every transform with its own breaks":every_pair,"breaks, then transforms between":breaks_first,"the same, one whole curve as rival":with_rival}
T={"line (0 breaks)":(0,lambda q:q),"log-like curve (0)":(0,lambda q:np.log(.03+q)),"queue (0)":(0,lambda q:q/(1.03-q)),"one bend (1)":(1,lambda q:np.maximum(q-.7,0)),"two bends (2)":(2,lambda q:np.maximum(q-.4,0)-2.4*np.maximum(q-.75,0)),"log rise, then steep (1)":(1,lambda q:.25*np.log(.03+q)+5*np.maximum(q-.75,0))}
print(f"\n{n} rows: caught %, breaks found (right number of {S}), size, fits, seconds a table")
for name,(m,f) in T.items():
    print(name);R={w:[] for w in W}
    for s in range(S):
        rng=np.random.default_rng([21,s,n]);x=1+rng.uniform(size=n);v=1+rng.uniform(size=5000);t=f(x-1);g=lambda a:(f(a-1)-t.mean())/t.std();y=g(x)+2*rng.normal(size=n);C=chains(x)
        for w,h in W.items():
            FITS[0]=0;c0=time.perf_counter();_,p,k,size=h(x,y,C);dt=time.perf_counter()-c0;R[w].append((100*(1-np.mean((g(v)-p(v))**2)/np.var(g(v))),k,size,FITS[0],dt,k==m))
    for w,r in R.items(): a=np.array(r,float);print(f"  {w:36s} {a[:,0].mean():5.1f}  {a[:,1].mean():.1f} ({int(a[:,5].sum())})  {a[:,2].mean():.1f}  {a[:,3].mean():5.0f}  {a[:,4].mean():.3f}",flush=True)
print("different curves among the chains:",len(C))
```

## The takeoff point

The user's aim for a break: where the relation starts to grow fast. A smooth curve has such a point and no break, so it is read from
the fit, whichever kind won. **The rule:** draw a straight line between the fit's two ends, and take the place where the fit is furthest
below it. From there on the relation is steeper than its own average. It counts only where that gap is over a tenth of the fit's
whole range. The same idea finds "knees" in computer systems (Satopää and others 2011, "Finding a Kneedle in a Haystack")
[abstract], whose authors say that no definition of a knee is agreed.

**Measured** [probe], with breaks first and one whole curve as rival, a 20% signal, 40 tables a cell. Places are percentiles.

| Truth | True takeoff | Found, 1,200 and 5,000 rows | Within 10 percentiles | Right number of breaks |
|---|---|---|---|---|
| Line | none | 0, 0 | - | 40, 40 |
| Levels off | none | 0, 0 | - | 39, 40 |
| Square | 50 | 39, 40 | 38, 40 | 40, 39 |
| Queue | 81 | 40, 40 | 39, 38 | 39, 31 |
| One bend | 70 | 40, 40 | 40, 40 | 33, 40 |
| Log rise, then steep | 75 | 40, 40 | 39, **40** | 37, **12** |

- **It survives a wrong count.** In the last row the count was right in 12 tables of 40, and the takeoff point in all 40.
- **It depends on the range seen.** A queue watched only up to 80% busy has an earlier takeoff than one watched up to 97%. So the
  Report gives the range it was read over.
- On a gentle curve such as a square it is a soft middle, not a limit. Its interval should be wide there, and isn't measured yet.
- Not covered: falling relations, two takeoffs, uneven columns, yes/no Targets, other Predictors.

### By derivatives

The user's point: comparing slopes point to point takes n² time, and derivatives should do better. They do. The rule above is already
one: the place furthest below the line between the ends is where the fit's first derivative crosses the average slope. The fit's
derivative is known exactly, so finding it costs the same at any number of rows once the fit is made.

**Measured** [probe], 5,000 rows, 40 tables a cell: takeoffs within 10 percentiles of the truth, and the middle 80% of those found.

| Way | One bend (70) | Queue (81) | Log rise, then steep (75) |
|---|---|---|---|
| Slopes between neighbouring points | 0 | 0 | 0 |
| First derivative of a smoothed line | 40, 64 to 68 | 40, 78 to 80 | 40, 70 to 75 |
| Second derivative of a smoothed line, its largest | 40, 66 to 73 | 40, 80 to 82 | 40, 73 to 79 |
| First derivative of the fit | 40, **69 to 71** | 38, 76 to 80 | 40, 73 to 78 |

- **The raw points can't be differentiated:** noise over a tiny gap swamps the slope. Smooth or fit first.
- The smoothed line is 50 equal-count bins with a local quadratic through 21 of them. It costs one sort.
- **The second derivative's place on the queue is partly luck.** Its window can't centre past about the 80th percentile, and a queue
  speeds up all the way to its end. It also always names a place, even on a line.
- Slopes between every pair took 0.6, 1.8 and 6.4 seconds at 5,000, 10,000 and 20,000 rows, by timing 1 in 20. The search and fit
  took 0.07, 0.29 and 0.77.

`takeoff.py <rows> <part>` is `order.py` with its last part replaced by this:

```python
# The takeoff point: where the fitted relation turns steeper than its own average slope, so furthest below the straight line between its ends.
def takeoff(p,lo=1.02,hi=1.98):
    v=np.linspace(lo,hi,961);h=p(v);d=h-(h[0]+(h[-1]-h[0])*(v-lo)/(hi-lo));i=int(d.argmin());return (100*(v[i]-1),-d[i]) if -d[i]>.1*np.ptp(h) else (None,0)
T={"line":(lambda q:q),"levels off (log-like)":(lambda q:np.log(.03+q)),"queue":(lambda q:q/(1.03-q)),"square":(lambda q:q**2),"one bend at 70":(lambda q:np.maximum(q-.7,0)),"log rise, then steep at 75":(lambda q:.25*np.log(.03+q)+5*np.maximum(q-.75,0))}
for i,(name,f) in enumerate(T.items()):
    if i%3!=int(sys.argv[2]): continue
    true=takeoff(lambda v:f(v-1))[0];got=[];ks=[]
    for s in range(S):
        rng=np.random.default_rng([31,s,n]);x=1+rng.uniform(size=n);t=f(x-1);y=(t-t.mean())/t.std()+2*rng.normal(size=n)
        _,p,k,_=with_rival(x,y,chains(x));got.append(takeoff(p)[0]);ks.append(k)
    g=np.array([z for z in got if z is not None]);e=abs(g-true) if true is not None else None
    print(f"{n} rows, {name}: true takeoff {'none' if true is None else round(true)}; found in {len(g)}/{S}"+(f"; middle 80% {np.quantile(g,.1):.0f} to {np.quantile(g,.9):.0f}; within 5: {(e<=5).sum()}, within 10: {(e<=10).sum()}" if len(g) and e is not None else "")+f"; breaks reported {np.bincount(ks).tolist()}",flush=True)
```

`deriv.py <rows> <part>` replaces the loop at the end of `takeoff.py` with this:

```python
from scipy.signal import savgol_filter
def raw(x,y):      # slope between neighbours: last place it is below the average slope
    o=np.argsort(x);d=np.diff(y[o])/np.diff(x[o]);m=(x[o]+x[o])[:-1]/2;w=np.flatnonzero(d<(y[o][-1]-y[o][0])/(x.max()-x.min()));return 100*(m[w[-1]]-1)
def smooth(x,y,d):  # 50 equal-count bins, a local quadratic through 21 of them, its first or second derivative
    o=np.argsort(x);X=np.array([q.mean() for q in np.array_split(x[o],50)]);Y=np.array([q.mean() for q in np.array_split(y[o],50)])
    f=savgol_filter(Y,21,2);g=savgol_filter(Y,21,2,deriv=d)
    if d==2: return 100*(X[g.argmax()]-1)
    h=f-(f[0]+(f[-1]-f[0])*(X-X[0])/(X[-1]-X[0]));return 100*(X[h.argmin()]-1)
i=int(sys.argv[2])
if i<3:
    name=["one bend at 70","queue","log rise, then steep at 75"][i];f=T[name];true=takeoff(lambda v:f(v-1))[0];E={}
    for s in range(S):
        rng=np.random.default_rng([41,s,n]);x=1+rng.uniform(size=n);t=f(x-1);y=(t-t.mean())/t.std()+2*rng.normal(size=n)
        for k,z in {"slopes between neighbours":raw(x,y),"1st derivative of a smoothed line":smooth(x,y,1),"2nd derivative of a smoothed line":smooth(x,y,2),"1st derivative of the fit":takeoff(with_rival(x,y,chains(x))[1])[0]}.items(): E.setdefault(k,[]).append(z)
    for k,z in E.items():
        z=np.array([np.nan if q is None else q for q in z],float);print(f"{n} {name} (true {true:.0f}): {k:34s} within 10: {(abs(z-true)<=10).sum()}/{S}, middle 80% {np.nanquantile(z,.1):.0f} to {np.nanquantile(z,.9):.0f}")
else:
    for n in (2500,5000,10000,20000):
        rng=np.random.default_rng(n);x=1+rng.uniform(size=n);t=T["queue"](x-1);y=(t-t.mean())/t.std()+2*rng.normal(size=n);C=chains(x)
        c=time.perf_counter();with_rival(x,y,C);b=time.perf_counter()-c;c=time.perf_counter();tot=0
        for j in range(0,n-1): tot+=np.median((y[j+1:]-y[j])/(x[j+1:]-x[j])) if j%20==0 else 0
        print(f"rows {n}: every pair of points {20*(time.perf_counter()-c):.1f} s (timed on 1 in 20), search and fit {b:.2f} s")
```

## The residual trigger

[D33](../decisions.md#d33---a-model-splits-when-its-residuals-say-so-at-places-its-breaks-suggest)'s figures: 100 tables a row, 5,000 rows, one model with a searched bend, then three readings of its residuals on each side.

```python
import sys,collections,numpy as np
from scipy import stats
one=lambda n:np.ones(n);n=5000;S=100
def fit(A,y): return np.linalg.lstsq(A,y,rcond=None)[0]
def run(name,f,noise="normal",need=False):
    o=collections.Counter()
    for s in range(S):
        rng=np.random.default_rng([88,s]);u=rng.uniform(size=n);Z=rng.normal(size=(n,4));t=f(u,Z);t=(t-t.mean())/(t.std() or 1)
        e=rng.normal(size=n) if noise!="skewed" else (rng.lognormal(0,.8,n)-np.exp(.32))/1.3
        if noise=="spreading": e=e*np.where(u>.85,2,1)
        y=t+2*e;X=np.c_[one(n),u,Z];H=lambda k:np.c_[X,np.maximum(u-k,0)]
        k=min(np.quantile(u,np.linspace(.05,.95,31)),key=lambda k:((y-H(k)@fit(H(k),y))**2).sum())
        r=y-H(k)@fit(H(k),y);a=b=c=False
        for m in (u<=k,u>k):
            q=r[m];a|=stats.ttest_1samp(q,0).pvalue<.025;b|=stats.shapiro(q[:2000]).pvalue<.025
            A=X[m];g=q-A@fit(A,q);df=(A.shape[1],len(q)-A.shape[1]);F=((q**2).sum()-(g**2).sum())/df[0]/((g**2).sum()/df[1]);c|=stats.f.sf(F,*df)<.025
        o["average is 0 on each side"]+=a;o["normal on each side"]+=b;o["0 on each side, all along every column"]+=c
    print(f"{name:52s} needs two: {'yes' if need else 'no '} | "+" | ".join(f"{k}: split {o[k]:3d}" for k in ("average is 0 on each side","normal on each side","0 on each side, all along every column")))
bend=lambda u,Z:8*np.maximum(u-.85,0)+.35*Z[:,0]
run("bend, same drivers",bend);run("bend, same drivers, skewed errors",bend,"skewed");run("bend, same drivers, errors spread past it",bend,"spreading")
run("another column takes over past 85%",lambda u,Z:np.where(u>.85,3*Z[:,1]+2,Z[:,0]),need=True)
run("another column takes over, skewed errors",lambda u,Z:np.where(u>.85,3*Z[:,1]+2,Z[:,0]),"skewed",need=True)
run("a weaker takeover",lambda u,Z:np.where(u>.85,.6*Z[:,1]+.4*Z[:,0],Z[:,0]),need=True)
```
