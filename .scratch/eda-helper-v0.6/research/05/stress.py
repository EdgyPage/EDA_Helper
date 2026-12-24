"""The hard cases for a tolerance: a fit whose input numbers moved in their last bit, a
quasi-Newton fit on another CPU path, and text read as numbers two ways. 9,000 synthetic rows."""
import os, subprocess, sys, time, warnings
for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[v] = "1"
import numpy as np
warnings.simplefilter("ignore")
r = np.random.RandomState(5)
X = r.normal(size=(9000, 12)); X[:, 4] = .97 * X[:, 0] + .24 * X[:, 4]; X[:, 6] = 3 * X[:, 0] + 1
y = 50 + 8 * X[:, 0] + 8 * np.round(X[:, 1]) + 6 * X[:, 3] * X[:, 5] + 10 * r.normal(size=9000)
T, V = slice(0, 6000), slice(6000, None)


def ordered():
    from statsmodels.miscmodels.ordinal_model import OrderedModel
    k = np.digitize(y, [45, 60]); A = X[:, :6]
    m = OrderedModel(k[T], A[T], distr="logit").fit(method="bfgs", disp=0, maxiter=500)
    return np.asarray(m.model.predict(m.params, exog=A[V]))


if len(sys.argv) > 1:
    np.save(sys.argv[1], ordered()); sys.exit()
import tempfile, pathlib, io, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HR, RandomForestRegressor as RF
from sklearn.linear_model import LinearRegression
up = np.where(r.rand(*X.shape) < .5, np.nextafter(X, np.inf), X)
Z = [c for c in range(12) if c != 6]                    # column 6 is column 0 rescaled
m = LinearRegression(); a = m.fit(X[T][:, Z], y[T]).predict(X[V][:, Z]); b = m.fit(up[T][:, Z], y[T]).predict(up[V][:, Z])
print(f"OLS without the repeated column, refitted: largest relative {np.max(np.abs(a-b)/np.abs(a)):.1e}")
for name, m in (("OLS, a column repeated", LinearRegression()), ("boosted, absolute error", HR(loss="absolute_error", random_state=0)),
                ("random forest", RF(100, min_samples_leaf=5, random_state=0, n_jobs=1))):
    a = m.fit(X[T], y[T]).predict(X[V]); s = m.predict(up[V]); b = m.fit(up[T], y[T]).predict(up[V])
    mae = lambda p: np.abs(y[V] - p).mean()
    print(f"{name:24} same model, inputs moved one bit: rows changed {np.mean(np.abs(a-s) > 1e-9*np.abs(a)):.4f} largest {np.abs(a-s).max():.1e}; "
          f"refitted: rows changed {np.mean(np.abs(a-b) > 1e-9*np.abs(a)):.4f} largest {np.abs(a-b).max():.1e} MAE {mae(a):.6f} vs {mae(b):.6f}")
with tempfile.TemporaryDirectory() as d:
    got = []
    for core in ("Haswell", "Nehalem", "Sandybridge"):
        o = str(pathlib.Path(d) / core)
        subprocess.run([sys.executable, __file__, o + ".npy"], env={**os.environ, "OPENBLAS_CORETYPE": core}, check=True)
        got.append(np.load(o + ".npy"))
    for g, c in zip(got[1:], ("Nehalem", "Sandybridge")):
        print("ordered logit by BFGS,", c, "against Haswell: largest relative", f"{np.max(np.abs(g-got[0])/got[0]):.1e}", "absolute", f"{np.abs(g-got[0]).max():.1e}")
v = r.normal(size=10000); t = pd.Series([repr(float(x)) for x in v]); m = pd.Series([f"{x:.2f}" for x in v * 1000])
for name, s in (("17-digit text", t), ("2-decimal text", m)):
    true = np.array([float(x) for x in s])
    csv = io.StringIO(s.to_csv(index=False, header=["a"])); d0 = pd.read_csv(csv)["a"].to_numpy(); csv.seek(0)
    d1 = pd.read_csv(csv, float_precision="round_trip")["a"].to_numpy()
    print(name, "share equal to Python's float: read_csv", (d0 == true).mean(), "round_trip", (d1 == true).mean(),
          "to_numeric", (pd.to_numeric(s).to_numpy() == true).mean(), "astype(float)", (s.astype(float).to_numpy() == true).mean())
