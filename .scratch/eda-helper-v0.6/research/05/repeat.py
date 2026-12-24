"""Does a refit repeat bit for bit across processes, thread counts and CPU code paths?
Run with no argument: it starts each setting in turn as a child process, one at a time, and
compares every fit with the first. 9,000 synthetic rows, 6,000 of them fitted on."""
import hashlib, json, os, subprocess, sys, tempfile, time, warnings
from pathlib import Path

SETTINGS = [
    ("1 thread", {"T": "1"}), ("1 thread again", {"T": "1"}), ("4 threads", {"T": "4"}),
    ("24 threads", {"T": "24"}),
    ("1 thread, OpenBLAS for an older CPU (Nehalem)", {"T": "1", "OPENBLAS_CORETYPE": "Nehalem"}),
    ("1 thread, OpenBLAS Sandybridge", {"T": "1", "OPENBLAS_CORETYPE": "Sandybridge"}),
    ("1 thread, numpy without AVX2/FMA3", {"T": "1", "NPY_DISABLE_CPU_FEATURES":
                                           "AVX2 FMA3"}),
]


def child(out):
    import numpy as np
    import scipy.linalg
    import statsmodels.api as sm
    import threadpoolctl
    from sklearn.ensemble import (HistGradientBoostingClassifier as HC,
                                  HistGradientBoostingRegressor as HR, RandomForestRegressor as RF)
    from sklearn.kernel_approximation import Nystroem
    from sklearn.linear_model import ElasticNetCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import LinearSVR
    warnings.simplefilter("ignore")
    r = np.random.RandomState(5)
    X = r.normal(size=(9000, 12))
    X[:, 4] = .97 * X[:, 0] + .24 * X[:, 4]
    y = 50 + 8 * X[:, 0] + 8 * np.round(X[:, 1]) + 6 * X[:, 3] * X[:, 5] + 10 * r.normal(size=9000)
    c = (y > 55).astype(int)
    T, V = slice(0, 6000), slice(6000, None)
    D = np.column_stack([np.ones(9000), X])
    got = {}
    q, R = np.linalg.qr(D[T])
    got["OLS by QR"] = D[V] @ scipy.linalg.solve_triangular(R, q.T @ y[T])
    got["Logit (statsmodels)"] = sm.Logit(c[T], D[T]).fit(disp=0).predict(D[V])
    got["elastic net CV"] = make_pipeline(StandardScaler(), ElasticNetCV(cv=5)).fit(X[T], y[T]).predict(X[V])
    for name, m, t in (("boosted, absolute error", HR(loss="absolute_error", random_state=0), y),
                       ("boosted, squared error", HR(random_state=0), y),
                       ("random forest", RF(100, min_samples_leaf=5, random_state=0), y)):
        got[name] = m.fit(X[T], t[T]).predict(X[V])
    got["boosted classifier"] = HC(random_state=0).fit(X[T], c[T]).predict_proba(X[V])[:, 1]
    s = StandardScaler().fit(X[T])
    k = Nystroem(gamma=1 / 12, n_components=200, random_state=0).fit(s.transform(X[T]))
    z = StandardScaler().fit(k.transform(s.transform(X[T])))
    f = lambda A: z.transform(k.transform(s.transform(A)))
    m = LinearSVR(C=1., epsilon=.1, random_state=0, max_iter=10000).fit(f(X[T]), y[T])
    got["kernel (Nystroem + LinearSVR)"] = m.predict(f(X[V]))
    np.savez(out, y=y[V], c=c[V], **got)
    print(json.dumps([[p.get("architecture"), p["num_threads"]] for p in threadpoolctl.threadpool_info()]))


def main():
    import numpy as np
    first = None
    with tempfile.TemporaryDirectory() as d:
        for name, extra in SETTINGS:
            env = {**os.environ, **{k: v for k, v in extra.items() if k != "T"}}
            for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
                env[v] = extra["T"]
            out = Path(d) / "o.npz"
            start = time.time()
            p = subprocess.run([sys.executable, __file__, str(out)], env=env, capture_output=True, text=True)
            print(f"\n## {name} ({time.time()-start:.0f} s) {p.stdout.strip()} {p.stderr.strip()[-300:]}")
            if p.returncode: continue
            with np.load(out) as z: got = {k: z[k] for k in z.files}
            first = first or got
            for k, v in got.items():
                if k in "yc": continue
                a, b = first[k], v
                t = got["c"] if k in ("Logit (statsmodels)", "boosted classifier") else got["y"]
                mae = [np.abs(t - x).mean() for x in (a, b)]
                print(f"{k:32} same bits {str(np.array_equal(a, b)):5} largest relative "
                      f"{np.max(np.abs(a-b)/np.maximum(np.abs(a),1e-300)):.1e} largest absolute "
                      f"{np.max(np.abs(a-b)):.1e} MAE relative {abs(mae[0]-mae[1])/mae[0]:.1e}")


child(sys.argv[1]) if len(sys.argv) > 1 else main()
