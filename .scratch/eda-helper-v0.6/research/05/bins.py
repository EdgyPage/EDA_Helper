"""scikit-learn 1.9 places boosting's bin edges by another percentile rule than 1.5 did. How far
does that move a refit, and does fitting on the run's recorded bin numbers undo it? Uses 1.5.2
with only the percentile rule replaced, so it stands in for 1.9 and doesn't test it. Also the
size of a forest's weights as JSON and as .npz."""
import io, json, os
for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[v] = "1"
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor as HR, RandomForestRegressor as RF
from sklearn.ensemble._hist_gradient_boosting import binning
r = np.random.RandomState(5)
X = r.normal(size=(9000, 8)); X[r.rand(9000) < .1, 2] = np.nan; X[:, 6] = np.round(X[:, 6], 1)
y = 50 + 8*X[:, 0] + 6*X[:, 3]*X[:, 5] + 5*np.nan_to_num(X[:, 2]) + 5*r.normal(size=9000)
T, V = slice(0, 6000), slice(6000, None)
fit = lambda A: HR(loss="absolute_error", random_state=0).fit(A[T], y[T])
old = fit(X); a = old.predict(X[V]); edges = old._bin_mapper.bin_thresholds_
codes = np.where(np.isnan(X), np.nan, np.column_stack([np.searchsorted(e, X[:, i]) for i, e in enumerate(edges)]))
c_old = fit(codes).predict(codes[V])
keep = binning.percentile
binning.percentile = lambda d, p, method: np.percentile(d, p, method="averaged_inverted_cdf")
new = fit(X).predict(X[V]); c_new = fit(codes).predict(codes[V]); binning.percentile = keep
mae = lambda p: np.abs(y[V] - p).mean()
for name, b in (("refit, new edge rule", new), ("refit on bin numbers, old rule", c_old), ("refit on bin numbers, new rule", c_new)):
    print(f"{name:32} rows changed {np.mean(np.abs(a-b) > 1e-9*np.abs(a)):.3f} largest {np.abs(a-b).max():.1e} MAE {mae(a):.4f} vs {mae(b):.4f}")
m = RF(100, min_samples_leaf=5, random_state=0).fit(np.nan_to_num(X)[T], y[T])
F = ("feature", "threshold", "children_left", "children_right")
got = {f: np.concatenate([getattr(t.tree_, f) for t in m.estimators_]) for f in F}
got["value"] = np.concatenate([t.tree_.value[:, 0, 0] for t in m.estimators_])
for k in ("feature", "children_left", "children_right"): got[k] = got[k].astype(np.int32)
b = io.BytesIO(); np.savez_compressed(b, **got); j = json.dumps({k: v.tolist() for k, v in got.items()})
b.seek(0)
with np.load(b, allow_pickle=False) as z: same = all(np.array_equal(z[k], got[k]) for k in got)
print(f"forest of {len(got['value'])} nodes: JSON {len(j)/1e6:.2f} MB, .npz {b.getbuffer().nbytes/1e6:.2f} MB, reads back exactly without pickle {same}")
