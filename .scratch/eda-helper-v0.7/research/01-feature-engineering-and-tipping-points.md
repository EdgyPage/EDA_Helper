# 01: Feature engineering in AutoML, and relationships that bend

Research for 0.7, 2026-12-26, against `dev` at `6647edf2`. Each claim is marked: **[read]** the paper's own
text, in the parts cited; **[part]** read through a summary of part of it; **[abstract]** abstract or
bibliographic record only; **[code]** read in the Toolbox; **[0.6]** measured by 0.6's tickets 42 and 43;
**[probe]** measured here on made data; **[inferred]** my reasoning. The Toolbox itself was not run.

## In short

1. **A tipping point is the best lead.** A Predictor that does nothing until a limit, then does a lot, is well
   described by a line plus a *hinge*: 0 up to the limit, then rising. On such data a straight line caught 30% of
   what there was to find, and a line with a searched hinge 99% [probe]. The Toolbox has no hinge, no threshold
   flag and no change-point search today [code].
2. **The curve can be recovered; the exact chain of transforms usually can't.** Different chains draw the same curve.
   The base of a log never matters at all.
3. **Judge a transform by the relation to the Target, not by how normal the column looks.** Linear models assume
   normal *errors*, not normal Predictors.
4. **Ratios come from raw columns, before any centring.** Centring puts values near 0 below the line.
5. **A median flag is a weak substitute for a number, and useful beside one.** A flag at a searched point is far better
   where the truth is a step.
6. **A searched limit needs a test that counts the search.** Without one, 1 in 5 straight lines was called bent.

## What AutoML does

| System | Transforms | Pairs | How it picks | Worth taking |
|---|---|---|---|---|
| autofeat (1) | log, root, inverse, square, cube, exp, and others, in 1 to 3 alternating steps | sums, differences, products; ratios through the inverse | L1 models, against made noise columns | Its own warning: 3 steps made over 30,000 features from under 500 rows, and one test R² fell to -12.4 [read] |
| OpenFE (2) | log, square, sigmoid, and others | +, -, x, /, min, max, group means | Fits each feature to what the base model missed, halving the field | One step only in its experiments; deeper ones rarely helped [part] |
| Driverless AI (3) | Few on single columns | +, -, x, / | Keeps pairs that improve the baseline | Its page doesn't say how a zero below the line is treated [read] |
| SISSO (4) | exp, log, root, powers, inverse | +, -, x, / | Correlation with what is unexplained, then every small combination | Units rule out senseless sums. About 10^11 candidates at three levels [read] |
| SAFE (5) | Flags at change points of a flexible model's curve | - | A flexible model teaches a simple one | Close to this need: boosting finds the bend and the regression gets it as a column [abstract] |

- **Feature engineering can matter more than the model.** With each dataset's own features, model rankings changed
  considerably and gaps shrank (6) [read]. There, transforms of one column were rare, and group and pair features common.
- **Which models need help.** Networks, boosting and forests made logs, powers and simple ratios for themselves; the
  support vector regression was weakest on ratios. No model could make a ratio of differences (7) [read].
- **Published gains aren't universal.** OpenFE showed no significant gain on 19 of 68 datasets (2) [part].

## Standardizing and normalizing

- **Standardizing** changes only models that measure size: kNN, SVMs, elastic net. It changes no prediction of a plain
  regression or a tree [0.6]. The best scaler depends on the data and model, and a poor one can be worse than none (8) [part].
- **Straightening** (Box-Cox, Yeo-Johnson) does change a regression. 0.6 built it as a searched choice: +0.20 points, against
  -2.24 for OLS when always applied where there was nothing to find [0.6].
- **Extreme values mislead the usual power.** It pulls outliers in at the expense of the middle; a reweighted estimate
  resists them (9) [read]. That is a candidate for the overshooting log in the handoff notes [inferred].
- **On normality.** The assumption is about residuals, and in large samples breaking it often matters little. The authors
  advise looking for trends between residuals and Predictors instead (10) [abstract]. That is a shape check.
- **Two different jobs, one word.** A power that makes a column symmetric needn't make its relation to the Target straight.
  Today both prepare's Proposal and 0.6's straightening learn the power without the Target [code].

## Ratios, and values near 0

- **Forms.** 0.6 measured the share `a / (a + b)` best (+0.45 points), and a guarded ratio both ways round at +0.14 [0.6].
  A log ratio is the same either way round but for its sign (11) [abstract].
- **Near 0.** The floor set by standard deviations of the logs gained 2.23 points and had no worse Study [0.6].
- **`log(1 + x)` depends on units.** With zeros present, changing the units can produce an effect of any size (12) [abstract].
  The Toolbox already refuses it, for this reason [code].
- **A pile of zeros is its own fact.** Fractional polynomials treat it with a yes/no "is zero" column beside a curve for
  the rest (13) [read]. The Toolbox has no such column [code], and "no queue at all" is a likely one.
- **Keep the parts.** Ratios in a regression can mislead, and one classic paper advises against them (14) [abstract]. For
  prediction, that argues for offering a ratio beside its two columns, never in their place [inferred].

## Above and below the median

Splitting a number in two costs about as much as losing a third of the data, and picking the "best" cut from the data
gives serious bias (15) [abstract]. The defence of median splits is narrow: Predictors that don't go together (16)
[abstract]. The probe agrees. A median flag alone caught 74% of a straight line and 12% of a tipping point. The skew
problem it is meant to solve is better met by ranks, a power or a hinge. It earns a place only beside the number.

## Tipping points

**Theory.** In a single queue, waiting grows with `r / (1 - r)`, where `r` is how busy it is: nearly flat, then very steep
near full (17) [part]. Variability multiplies it, so two sites equally busy can tip at different points. A warehouse
simulation reports waiting from congestion growing exponentially (18) [abstract]. I found no published estimate of a
tipping point from real warehouse records.

**The closest real case is hospitals** (19) [read]. In 82,280 patients at 83 hospitals:

- Deaths showed no change with occupancy up to 92.5% full (interval 88.9 to 96.0), then rose steeply.
- The straight-line model did find an effect. It overstated it below the limit and badly understated it above.
- The method was a line plus a hinge, over a grid of limits. Splines with up to nine breaks, tried after, chose one break.
- Occupancy was *relative to capacity*, so the ratio came first and the hinge second.
- **Averaging can fake a tipping point.** Averages over few days vary more, so short stays fill both ends of the scale.
  Any load averaged over a varying number of rows carries this risk.

**Testing one.** With no bend there is no limit to estimate, so the ordinary test is wrong; a bootstrap that repeats the
search is the remedy (20) [read]. If it isn't known whether the truth jumps or bends, the limit's own interval needs
another bootstrap (21) [abstract]. Fitting a parabola instead can report bends that aren't there (22) [abstract].

### Measured here [probe]

1,200 Training rows; the Predictor explains 20% of the Target's variance. Percent of what could be explained that each
caught on 20,000 fresh rows, mean of 40 tables. Every 95% interval is within 1.6 of its mean.

| Truth | Line | Median flag alone | Line + median flag | Spline | Line + hinge | Line + searched flag | Boosting |
|---|---|---|---|---|---|---|---|
| Straight line | 99 | 74 | 99 | 98 | 98 | 98 | 81 |
| Bends at the 85th percentile | 30 | 12 | 35 | 96 | **99** | 86 | 80 |
| Queue, `r / (1 - r)` | 46 | 24 | 49 | 93 | 93 | 82 | 78 |
| Jumps at the 85th percentile | 37 | 17 | 42 | 80 | 85 | **95** | 80 |

- The searched hinge put the bend at the 84.9th percentile on average (84.6 to 85.2). A queue has no true limit, and it
  chose the 90th there.
- The spline is nearly as good at predicting. The hinge adds a limit a person can act on.
- Lines called bent at the 5% level: the ordinary test, 93 of 400 (19 to 28%) on an even column and 79 of 400 (16 to 24%)
  on a skewed one. The bootstrap, 21 (3 to 8%) and 18 (3 to 7%).

## Can the chain be recovered?

**Some of it never can.** `log_b(x)` is `ln(x)` times a constant, and a regression absorbs constants. So the base is
arithmetic, not a finding. Likewise `log(x^p)` is `p log(x)`. What can be found is a power *after* a log, as in `(log x)^p`.

**The rest depends on the signal** [probe]. 730 chains of one to three steps (log, root, inverse, square, exp, hinges,
flags), four true chains for each length, 40 tables a cell. "Right curve" is a correlation above 0.98 with the truth on
fresh rows.

| Predictor explains | 1 step: exact, curve | 2 steps: exact, curve | 3 steps: exact, curve |
|---|---|---|---|
| 90% | 19, 40 of 40 | 20, 40 | 31, 40 |
| 50% | 8, 36 | 10, 38 | 13, 33 |
| 20% | 5, 26 | 5, 23 | 10, 28 |
| 5% | 0, 5 | 1, 11 | 2, 9 |

- A typical one-step truth had 11 or 12 chains drawing the same curve (correlation above 0.999), itself among them. Longer
  is not harder here only because these three-step truths have fewer look-alikes.
- Published benchmarks agree: with no noise at all, the best method found the exact formula in 53% of problems and the next
  best in 27%, and the first broke down as noise rose (23) [read].
- So score the adversarial set on the curve, and name the simplest chain that draws it. The exact chain is worth counting,
  not requiring.

## Ideas worth following

1. **Shape before transform.** Fractional polynomials ask in order: any effect, more than a line, more than a simple curve
   (13) [read]. They can't see a local bend, so add hinge and jump to the list. Each step has to earn its place.
2. **Boosting as the scout,** after SAFE: where the models we already fit bend on a Predictor, try a hinge there. The
   Toolbox's bend check compares whole models and names no Predictor [code].
3. **Piecewise encoding.** A few hinges at quantiles, or at a small tree's cuts, let simpler models follow a bend (24) [read].
   It is the general form if one hinge isn't enough.
4. **Load relative to its own place.** A limit in units differs by site; a share of each site's own usual peak may not.
5. **MARS** builds hinges and their products (25) [abstract], so it could express "busy *and* short-staffed". No allowed
   library has it.

## What this changes in the order of steps

Today: prepare proposes a power without the Target, from every row and before the Split; explore then makes pairs, picks a
list, picks a preparation and tunes [code]. The evidence favours: **raw columns, then zeros flagged, then ratios and shares,
then the shape against the Target (learned on Training), then scaling inside the model,** each judged on Validation.
Whether a transform before a ratio beats one after it is still unmeasured, as the handoff says.

## What weakens this

- The probe has one Predictor and normal noise. It has no other Predictors, no groups of related rows and no yes/no Target.
  Real tipping points sit where rows are few: with a bend at the 97th percentile, expect less.
- The chains' "right curve" rate used one Validation set of 400 rows and no correction for 730 tries.
- "Line + hinge" on a straight truth lost only 1 point *without* a test, in one column. Over many columns it will cost more.
- Papers marked [abstract] and [part] should be opened before a ticket rests on them alone.

## Sources

1. Horn, Pack, Rieger (2019), The autofeat Python Library. arxiv.org/abs/1901.07329
2. Zhang and others (2023), OpenFE. ICML. arxiv.org/abs/2211.12507
3. H2O Driverless AI 1.10, Transformations. docs.h2o.ai/driverless-ai/1-10-lts/docs/userguide/transformations.html
4. Ouyang and others (2018), SISSO. Physical Review Materials 2, 083802. arxiv.org/abs/1710.03319
5. Gosiewska, Kozak, Biecek (2021), Simpler is better. Decision Support Systems; first as SAFE ML, arxiv.org/abs/1902.11035
6. Tschalzev and others (2024), A Data-Centric Perspective. NeurIPS. arxiv.org/abs/2407.02112
7. Heaton (2016), An Empirical Analysis of Feature Engineering for Predictive Modeling. arxiv.org/abs/1701.07852
8. de Amorim, Cavalcanti, Cruz (2023), The choice of scaling technique matters. Applied Soft Computing. arxiv.org/abs/2212.12343
9. Raymaekers, Rousseeuw (2021), Transforming variables to central normality. Machine Learning. arxiv.org/abs/2005.07946
10. Schmidt, Finan (2018), Linear regression and the normality assumption. J. Clinical Epidemiology
11. Aitchison's log ratios and their zeros, as reviewed in arxiv.org/abs/2305.16842 and arxiv.org/abs/2201.05197
12. Chen, Roth (2024), Logs with Zeros? Quarterly Journal of Economics 139(2). arxiv.org/abs/2212.06080
13. Royston, Sauerbrei and others, Multivariable fractional polynomials. mfp.imbi.uni-freiburg.de/fp
14. Kronmal (1993), Spurious Correlation and the Fallacy of the Ratio Standard Revisited. JRSS A 156(3)
15. Royston, Altman, Sauerbrei (2006), Dichotomizing continuous predictors: a bad idea. Statistics in Medicine 25
16. Iacobucci and others (2015), and McClelland and others (2015) against. J. Consumer Psychology 25(4)
17. Kingman (1961), The single server queue in heavy traffic; the formula as given in arxiv.org/abs/1706.09440
18. Simulation Analysis of Order Picking Efficiency with Congestion Situations. researchgate.net/publication/327669599
19. Kuntz, Mennicken, Scholtes (2015), Stress on the Ward. Management Science 61(4). Working paper at jbs.cam.ac.uk
20. Hansen (2017), Regression Kink With an Unknown Threshold. J. Business & Economic Statistics 35(2)
21. Hidalgo, Lee, Seo (2019), Robust inference for threshold regression models. J. Econometrics. arxiv.org/abs/1702.00836
22. Simonsohn (2018), Two Lines. Advances in Methods and Practices in Psychological Science
23. La Cava and others (2021), Contemporary Symbolic Regression Methods (SRBench). NeurIPS. arxiv.org/abs/2107.14351
24. Gorishniy, Rubachev, Babenko (2022), On Embeddings for Numerical Features. NeurIPS. arxiv.org/abs/2203.05556
25. Friedman (1991), Multivariate Adaptive Regression Splines. Annals of Statistics 19

## The probe

Run once as `python probe.py 10`, on `.venv`'s libraries; nothing was tuned. It took 6 minutes. Its three parts share
nothing, so they can run side by side.

```python
import numpy as np, warnings, itertools, sys
warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.preprocessing import SplineTransformer
from sklearn.linear_model import LinearRegression as L
from scipy.stats import skew, boxcox
def wil(k,n):
    z=1.96;p=k/n;c=(p+z*z/2/n)/(1+z*z/n);h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n);return f"{k}/{n} ({100*(c-h):.0f} to {100*(c+h):.0f}%)"
def ci(a,rng=np.random.default_rng(0)):
    a=np.array(a);m=a[rng.integers(0,len(a),(2000,len(a)))].mean(1);return f"{a.mean():+.1f} ({np.quantile(m,.025):+.1f} to {np.quantile(m,.975):+.1f})"
# ---- one-variable steps; each learns its own constants from Training
def fitstep(name,t):
    med=np.median(t); 
    if name=="log":  return (lambda v:np.log(np.maximum(v,1e-9))) if t.min()>0 else None
    if name=="sqrt": return (lambda v:np.sqrt(np.maximum(v,0))) if t.min()>=0 else None
    if name=="inv":  return (lambda v:1/np.maximum(v,1e-9)) if t.min()>1e-6 else None
    if name=="sq":   return lambda v:v**2
    if name=="exp":
        m,s=t.mean(),t.std() or 1; return lambda v:np.exp(np.clip((v-m)/s,-20,5))
    if name.startswith("h"):
        k=np.quantile(t,int(name[1:])/100); return lambda v:np.maximum(v-k,0)
    if name.startswith("f"):
        k=np.quantile(t,int(name[1:])/100); return lambda v:(v>k)*1.
STEPS=["log","sqrt","inv","sq","exp","h50","h70","h85","f50","f85"]
CH=[c for d in (1,2,3) for c in itertools.product(STEPS,repeat=d) if not any(s[0]=="f" for s in c[:-1])]
def run(c,t,others):
    out=[o for o in others]; 
    for s in c:
        f=fitstep(s,t)
        if f is None: return None
        t=f(t); out=[f(o) for o in out]
        if not np.isfinite(t).all() or t.std()<1e-12: return None
    return [t]+out
def z(a,b): return (b-a.mean())/a.std()
TR={1:[("log",),("sq",),("h85",),("inv",)],2:[("log","sq"),("log","h70"),("h70","sq"),("sqrt","exp")],3:[("log","h50","sq"),("log","sq","exp"),("sqrt","log","sq"),("h50","sqrt","exp")]}
def part1(S):
    print("candidates",len(CH))
    for d,chains in TR.items():
      for r2 in (.9,.5,.2,.05):
        ex=near=0;n=0;ties=[];simp=0;fresh=[]
        for ci_,c in enumerate(chains):
          for s in range(S):
            rng=np.random.default_rng([d,ci_,s,int(r2*100)]); x=rng.lognormal(1,.6,1600); w=rng.lognormal(1,.6,4000)
            o=run(c,x[:1200],[x[1200:],w]); 
            if o is None: continue
            t,v,ww=o; sd=np.sqrt((1-r2)/r2); y=z(t,t)+sd*rng.normal(size=1200); yv=z(t,v)+sd*rng.normal(size=400)
            best=None;res=[]
            for k in CH:
                q=run(k,x[:1200],[x[1200:],w])
                if q is None: continue
                a,b,e=q; m=L().fit(z(a,a)[:,None],y); loss=np.mean((yv-m.predict(z(a,b)[:,None]))**2); res.append((loss,k,abs(np.corrcoef(e,ww)[0,1])))
            res.sort(key=lambda r:r[0]); n+=1; ex+=res[0][1]==c; near+=res[0][2]>.98; ties.append(sum(r[2]>.999 for r in res))
            # shortest chain within one SE of best is a simpler chain with the same curve?
        print(f"steps {d} signal {r2}: exact chain {wil(ex,n)}; right curve (r>.98) {wil(near,n)}; chains with r>.999 to the truth, median {np.median(ties):.0f}",flush=True)
def part2(S):
    kinds={"line":lambda u:u,"hinge at 85%":lambda u:np.maximum(u-.85,0),"queue r/(1-r)":lambda u:(.97*u)/(1-.97*u),"step at 85%":lambda u:(u>.85)*1.}
    print("share of the explainable fresh variance each captures, percent; signal 20% of variance")
    for name,f in kinds.items():
        out={}
        for s in range(S):
            rng=np.random.default_rng([9,s]); u=rng.uniform(size=1600+20000); x=20+60*u; t=f(u); g=(t-t.mean())/t.std(); y=g+2*rng.normal(size=len(u)); a=slice(0,1200);b=slice(1200,1600);w=slice(1600,None)
            def sc(p): return 100*(1-np.mean((g[w]-p)**2)/np.var(g[w]))
            X=x[:,None]
            out.setdefault("line",[]).append(sc(L().fit(X[a],y[a]).predict(X[w])))
            m=(x>np.median(x[a]))[:,None]*1.; out.setdefault("median flag",[]).append(sc(L().fit(m[a],y[a]).predict(m[w])))
            M=np.c_[x,m]; out.setdefault("line + median flag",[]).append(sc(L().fit(M[a],y[a]).predict(M[w])))
            sp=SplineTransformer(4,degree=3,knots="quantile").fit(X[a]); out.setdefault("cubic spline, 4 knots",[]).append(sc(L().fit(sp.transform(X[a]),y[a]).predict(sp.transform(X[w]))))
            def srch(fn):
                best=min((np.mean((y[a]-L().fit(fn(k)[a],y[a]).predict(fn(k)[a]))**2),k) for k in np.quantile(x[a],np.linspace(.05,.95,37)))[1]
                return best,sc(L().fit(fn(best)[a],y[a]).predict(fn(best)[w]))
            k,v=srch(lambda k:np.c_[x,np.maximum(x-k,0)]); out.setdefault("line + searched hinge",[]).append(v); out.setdefault("  hinge found at (percentile)",[]).append((k-20)/.6)
            k,v=srch(lambda k:np.c_[x,(x>k)*1.]); out.setdefault("line + searched flag",[]).append(v)
            out.setdefault("boosting",[]).append(sc(H(random_state=0,early_stopping=False,max_iter=100,learning_rate=.05,min_samples_leaf=30).fit(X[a],y[a]).predict(X[w])))
        print("\n",name)
        for k,v in out.items(): print(f"  {k:32s} {ci(v)}")
def part3(S):
    n=600;grid=np.linspace(.05,.95,37)
    for lab,trans in (("uniform x",lambda q:q),("lognormal x",lambda q:np.exp(q))):
        naive=corr=0
        for s in range(S):
            rng=np.random.default_rng([5,s]); x=trans(rng.uniform(size=n) if lab[0]=="u" else rng.normal(size=n)); y=x/x.std()*.5+rng.normal(size=n)
            Q,_=np.linalg.qr(np.c_[np.ones(n),x]); Z=np.maximum(x[:,None]-np.quantile(x,grid),0); Z=Z-Q@(Q.T@Z); Z/=np.sqrt((Z**2).sum(0))
            def F(e): e=e-Q@(Q.T@e); u=Z.T@e; rss=(e**2).sum(0); return (u**2/((rss-u**2)/(n-3))).max(0)
            t=F(y[:,None])[0]; e=y-Q@(Q.T@y); B=F(e[:,None]*rng.normal(size=(n,499)))
            naive+=t>3.857; corr+=(1+(B>=t).sum())/500<=.05
        print(f"{lab}: truly a line, called bent at 5%: ordinary test {wil(naive,S)}; bootstrap over the search {wil(corr,S)}")
part3(400); part2(40); part1(int(sys.argv[1]))
```
