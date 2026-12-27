"""Where does each scout say one break is? (ticket 03: derivatives and boosting as scouts)

    python scouts.py <results folder> <Studies a plan> <first number of the seeds> <processes>
    python scouts.py <results folder>              prints the table

Every scout names one place in the planted column, on what a line leaves over. Right is within 8
percentiles of a planted break. On a line it still names one, so each also gives its size, for the
size that 95% of lines stay under."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import ROOT, study_of  # noqa: E402

sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.signal import savgol_filter  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402

from shapes import Rules, Shape, _OnePredictor, work_at  # noqa: E402
from tools.side_by_side import results_in, run_side_by_side  # noqa: E402

PLANS = ("line", "one bend", "late bend", "one jump", "late jump")


def scouted(job: dict, folder: Path) -> dict:
    study, training, _ = study_of(job)
    name = study.truth.predictors[0]
    numbers = training.drop(columns="value").select_dtypes("number")
    others = np.column_stack([np.ones(len(training)), numbers.drop(columns=name),
                              pd.get_dummies(training["site"], drop_first=True)]).astype(float)
    x, y = training[name].to_numpy(), training["value"].to_numpy(float)
    X = np.column_stack([others, x])
    left = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    percentile = lambda value: float(100 * np.mean(x <= value))
    told, order = {}, np.argsort(x)

    def add(label, find):
        started = time.perf_counter()
        value, size = find()
        told[label] = [percentile(value), float(size), time.perf_counter() - started]

    def one_pass():
        one = _OnePredictor(x, others, work_at(X, y, False), np.arange(len(x)), Rules())
        gain, _, place = one._best_place(Shape())
        return place, gain

    def running_sum():
        total = np.abs(np.cumsum(left[order]))
        return x[order][total.argmax()], total.max()

    def derivative(which):
        def find():
            X50 = np.array([part.mean() for part in np.array_split(x[order], 50)])
            Y50 = np.array([part.mean() for part in np.array_split(left[order], 50)])
            slope = np.abs(savgol_filter(Y50, 11 if which == 1 else 21, 2, deriv=which))
            return X50[slope.argmax()], slope.max()
        return find

    def boosting():
        model = HistGradientBoostingRegressor(random_state=0, max_iter=100, learning_rate=0.05,
                                              min_samples_leaf=20, early_stopping=False)
        model.fit(numbers, y)
        places = np.quantile(x, np.linspace(0.02, 0.98, 49))
        rows = numbers.iloc[np.tile(np.arange(100), 49)].assign(**{name: np.repeat(places, 100)})
        drawn = model.predict(rows).reshape(49, 100).mean(1)
        steps = np.abs(np.diff(drawn))
        return places[steps.argmax()], steps.max()

    add("one pass over every place", one_pass)
    add("running sum of residuals", running_sum)
    add("first derivative, smoothed", derivative(1))
    add("second derivative, smoothed", derivative(2))
    add("boosting's largest step", boosting)
    return {"told": told, "true": [percentile(b.value) for b in study.truth.breaks]}


def main() -> None:
    folder = Path(sys.argv[1])
    if len(sys.argv) > 2:
        count, first, processes = (int(one) for one in sys.argv[2:5])
        jobs = {f"{plan}-{n:03d}".replace(" ", "_"): {"plan": plan, "number": n, "first": first}
                for plan in PLANS for n in range(count)}
        run_side_by_side(jobs, scouted, folder, processes=processes, jobs_a_process=50)
    held = results_in(folder)
    for scout in next(iter(held.values()))["told"]:
        cells, seconds = [], []
        lines = [r["told"][scout][1] for k, r in held.items() if k.startswith("line")]
        limit = np.quantile(lines, 0.95)
        for plan in PLANS[1:]:
            rows = [r for k, r in held.items() if k.startswith(plan.replace(" ", "_") + "-")]
            right = [abs(r["told"][scout][0] - r["true"][0]) <= 8 for r in rows]
            seen = [ok and r["told"][scout][1] > limit for ok, r in zip(right, rows)]
            cells.append(f"{plan} {sum(right)}/{len(rows)}, above lines {sum(seen)}")
            seconds += [r["told"][scout][2] for r in rows]
        print(f"{scout:30s}", "; ".join(cells), f"; {1000 * np.median(seconds):.1f} ms")


if __name__ == "__main__":
    main()
