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
long=np.c_[D,(D[:,:,None]*X[:,None,:]).reshape(200,-1)];a=long@np.linalg.lstsq(long,y,rcond=None)[0];b=np.concatenate([fit(X[g==j],y[g==j]).predict(X[g==j]) for j in range(4)])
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
