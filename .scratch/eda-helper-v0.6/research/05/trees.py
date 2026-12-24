"""Can a boosted model, a forest and a kernel model be written as JSON and predicted with numpy
alone? Compares with scikit-learn's own predictions. 9,000 synthetic rows with a category and
missing values."""
import json, os
for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[v] = "1"
import numpy as np
from sklearn.ensemble import (HistGradientBoostingClassifier as HC,
                              HistGradientBoostingRegressor as HR, RandomForestRegressor as RF)
r = np.random.RandomState(5)
X = r.normal(size=(9000, 8)); X[:, 7] = r.randint(0, 12, 9000)   # column 7: category codes
y = 50 + 8*X[:, 0] + 9*(X[:, 7] % 3) + 6*X[:, 3]*X[:, 5] + 5*r.normal(size=9000)
X[r.rand(9000) < .1, 2] = np.nan; X[r.rand(9000) < .1, 7] = np.nan
k = (y > 55).astype(int) + (y > 65); T, V = slice(0, 6000), slice(6000, None)
cats = [False]*7 + [True]
FIELDS = ("feature_idx", "num_threshold", "missing_go_to_left", "left", "right", "value",
          "is_leaf", "is_categorical", "bitset_idx")


def boosted_json(m):
    pre = m._preprocessor
    enc = pre.named_transformers_["encoder"].categories_ if pre is not None else []
    ncat = sum(cats)
    order = [i for i, x in enumerate(cats) if x] + [i for i, x in enumerate(cats) if not x]
    trees = [[{**{f: p.nodes[f].tolist() for f in FIELDS},
               "left_sets": [[b for b in range(256) if s[b//32] >> (b % 32) & 1]
                             for s in p.raw_left_cat_bitsets.tolist()]} for p in it]
             for it in m._predictors]
    return json.dumps({"order": order, "categories": [c.tolist() for c in enc], "start":
                       np.ravel(m._baseline_prediction).tolist(), "trees": trees}, allow_nan=True)


def boosted_raw(text, X):
    d = json.loads(text)
    Z = X[:, d["order"]].copy()
    for j, c in enumerate(d["categories"]):          # each category value -> its place in the list
        c = np.array([v for v in c if v == v]); a = Z[:, j].copy(); Z[:, j] = np.nan
        for i, v in enumerate(c): Z[a == v, j] = i
    out = np.tile(np.array(d["start"], dtype=float), (len(X), 1))
    for it in d["trees"]:
        for q, t in enumerate(it):
            t = {f: (np.array(v) if f != "left_sets" else v) for f, v in t.items()}
            at = np.zeros(len(X), dtype=int)
            while (go := np.flatnonzero(~t["is_leaf"][at].astype(bool))).size:
                n = at[go]; x = Z[go, t["feature_idx"][n]]
                left = x <= t["num_threshold"][n]
                for i in np.flatnonzero(t["is_categorical"][n]):
                    left[i] = x[i] in t["left_sets"][t["bitset_idx"][n[i]]]
                left = np.where(np.isnan(x), t["missing_go_to_left"][n].astype(bool), left)
                at[go] = np.where(left, t["left"][n], t["right"][n])
            out[:, q] += t["value"][at]
    return out


def show(name, a, b, text):
    print(f"{name:26} same bits {np.array_equal(a,b)} largest difference {np.abs(a-b).max():.1e} JSON {len(text)/1e6:.2f} MB")


for loss in ("absolute_error", "squared_error"):
    m = HR(loss=loss, categorical_features=cats, random_state=0).fit(X[T], y[T])
    j = boosted_json(m); show("boosted " + loss, m.predict(X[V]), boosted_raw(j, X[V])[:, 0], j)
m = HR(loss="poisson", categorical_features=cats, random_state=0).fit(X[T], k[T])
j = boosted_json(m); show("boosted poisson", m.predict(X[V]), np.exp(boosted_raw(j, X[V])[:, 0]), j)
m = HC(categorical_features=cats, random_state=0).fit(X[T], k[T])
j = boosted_json(m); e = boosted_raw(j, X[V]); e = np.exp(e - e.max(1, keepdims=True))
show("boosted, 3 classes", m.predict_proba(X[V]), e / e.sum(1, keepdims=True), j)

W = np.nan_to_num(X)
m = RF(100, min_samples_leaf=5, random_state=0).fit(W[T], y[T])
j = json.dumps([{f: getattr(t.tree_, f).tolist() for f in ("feature", "threshold", "children_left",
                "children_right")} | {"value": t.tree_.value[:, 0, 0].tolist()} for t in m.estimators_])


def forest(text, X, kind):
    X = X.astype(kind); trees = json.loads(text); out = np.zeros(len(X))
    for t in trees:
        t = {f: np.array(v) for f, v in t.items()}; at = np.zeros(len(X), dtype=int)
        while (go := np.flatnonzero(t["children_left"][at] >= 0)).size:
            n = at[go]
            at[go] = np.where(X[go, t["feature"][n]] <= t["threshold"][n], t["children_left"][n], t["children_right"][n])
        out += t["value"][at]
    return out / len(trees)


show("random forest, float32", m.predict(W[V]), forest(j, W[V], np.float32), j)
R = np.round(W, 1); m2 = RF(100, min_samples_leaf=5, random_state=0).fit(R[T], y[T])
j = json.dumps([{f: getattr(t.tree_, f).tolist() for f in ("feature", "threshold", "children_left",
                "children_right")} | {"value": t.tree_.value[:, 0, 0].tolist()} for t in m2.estimators_])
show("forest, values to 0.1, f32", m2.predict(R[V]), forest(j, R[V], np.float32), j)
show("forest, values to 0.1, f64", m2.predict(R[V]), forest(j, R[V], np.float64), j)
