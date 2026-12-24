# 05: How others make a model reproducible outside the tool that made it

Findings for [ticket 05](../issues/05-replayable-exports.md), 2026-12-23. The code read is dev at
`8b59d26`. Each claim is marked **read** (in this repo's code), **measured** (here, by the scripts in
[05/](05/)), **source** (numbered, at the end) or **inferred**. The measurements used Windows, Python
3.13, the oldest supported libraries (numpy 2.1.3, scikit-learn 1.5.2, statsmodels 0.14.6) and 9,000
or 10,000 synthetic rows.

## In short

No format looked at does what D04 to D08 ask: hold the cleaning, make the model again and check the
result. Borrow a part from each.

1. **Script: generated Python, one per model, as TPOT does, but with the check TPOT lacks.** It reads
   Raw data, cleans, makes the features, fits, predicts, scores, and stops on any mismatch.
2. **Weights: plain arrays in `.npz`, opened with `allow_pickle=False`, and a small JSON file for
   names, settings and category levels.** No pickle, skops, ONNX or PMML. Boosted trees and a forest
   written this way gave scikit-learn's exact bits with numpy alone (measured).
3. **Hashes: SHA-256 of each Raw data file's bytes first, then of each cleaned column's values.** The
   first says "this is another file". The second says which column the replay made differently.
4. **Tolerance: 1 part in 1,000,000 of each prediction and score, and exact for counts, classes, rows
   and Split parts.** PMML's own check uses the same default [6]. Most fits here came within 2 in 10
   trillion; the loosest, an ordered Logit, came within 1.4 in 100 million.
5. **Tracing: one `trace.json` a run.** It names every packet file, its hash, the step and code that
   made it, and what that step read. A published number is then a file, a row and a column.

**The finding that matters most: the same seed isn't enough.** scikit-learn 1.9 chooses boosting's
bin edges by a new rule [3, 4]. Putting that rule into 1.5.2 changed every prediction, by up to 7.9 on
a Target with noise of 5, and moved the mean absolute error from 4.387 to 4.438 (measured). No honest
tolerance covers that. Fitting on the run's **recorded bin numbers** instead gave the same bits under
both rules (measured). So a run must record what a library or a random draw chose, not only the seed.

**What it costs**

- Weights: a forest of 100 trees and 121,816 nodes takes 1.5 MB as `.npz`, 5.5 MB as JSON (measured).
  A boosted model takes about 0.4 MB as JSON. A forest on 200,000 rows will be larger (inferred).
- Hashing bytes: about 1.3 GB a second. A hash of values written in Python: 8 MB a second (measured).
- Proof: at least one more fit for each published model (inferred). Ticket 13 decides when it runs.
- Upkeep: a numpy prediction function for each kind of model, and a check at both library ends.

## The formats compared

| Format | Holds cleaning and features | Can retrain | Opens without its maker | Safe to open | Offline with allowed libraries | Readable |
|---|---|---|---|---|---|---|
| **TPOT's generated script** [1] | Its pipeline's steps, and a median fill if used. Not the user's cleaning | Yes | Mostly: seeded pipelines and stacked ones import `tpot` | Yes, it is code to read | Only where it needs no `tpot` | Yes |
| **H2O POJO / MOJO** [2] | POJO: no, do it first. MOJO: not stated | Not described | No, needs Java and `h2o-genmodel.jar` | Not stated | No | POJO: Java source. MOJO: binary, with a viewer |
| **ONNX** [5, 7] | What the converter supports | No, the Python object is lost [5] | Needs a runtime | Safest of its list, but sandbox it [5] | No, `onnxruntime` isn't allowed | No |
| **PMML** [6, 8] | Derived fields, yes. Free Python cleaning, no | No. An optional block may describe training | Needs a PMML reader | Data, not code (inferred) | No reader among the allowed libraries | XML, long |
| **skops** [9] | Pipeline objects. Not custom functions | It returns the Python object, to refit yourself | No, needs skops and the same scikit-learn | Safer: lists unknown types first | No, skops isn't allowed | Partly: a zip with `schema.json` |
| **pickle / joblib** [5] | Whatever the objects hold | As skops | No, needs the same classes and versions | No, it can run code | Yes | No |
| **JSON and `.npz` arrays** | Only what we write | No | Yes, numpy [10] | Yes, without pickle | Yes | JSON yes, `.npz` through numpy |
| **Script and arrays** (recommended) | Yes | Yes | Yes | Yes | Yes | Yes |

What to borrow:

- **TPOT:** code that reads top to bottom. **Not** its gaps: it writes the score only as a comment, and
  compares nothing.
- **PMML:** `ModelVerification`, records of inputs with known outputs that travel with the model, a
  relative precision and a separate rule near zero. Results that are classes must match exactly.
- **ONNX's warning:** it computes trees in 32-bit numbers. In its own example a scaler run in 32-bit
  before a tree gave differences up to about 150 [7]. We met the reverse: a scikit-learn forest reads
  inputs as 32-bit numbers, so a numpy copy must too. Left at 64-bit, on values rounded to 0.1, it
  missed by up to 1.1 (measured).
- **scikit-learn's advice** [5]: keep the data snapshot, the code, the versions and the score. It
  supports loading a saved model only in the version that saved it, so our pickle is no replay route.

## What makes a refit differ

**Computer and thread count.** Largest relative difference in Validation predictions, against one
thread on this computer. Every setting ran in its own process. "Another processor" means OpenBLAS told
to use an older processor's code (Nehalem, Sandybridge), a stand-in for another computer.

| Model | Same setting again | 4 or 24 threads | Another processor's code |
|---|---|---|---|
| OLS by QR | same bits | same bits | 7e-15 |
| Logit | same bits | 1e-15 | 2e-15 |
| Elastic net | same bits | same bits | 9e-16 |
| Boosted trees, three kinds | same bits | same bits | same bits |
| Random forest | same bits | same bits | same bits |
| Kernel columns and linear SVR | same bits | 6e-14 | 2e-13 |
| Ordered Logit by BFGS | not run | not run | **1.4e-08** |

All measured. Switching off numpy's own AVX2 code changed nothing. Mean absolute errors, where
measured, moved by at most 3e-15 of themselves.

- Intel says the same of its library: the thread count and the processor's code path must both stay
  the same for the same bits, unless a special mode is on [11].
- scikit-learn 1.5.2 shares boosting's histograms out by column, so threads don't change the order of
  any sum [12]. That explains the same bits above.
- The Toolbox sets every thread variable to 1 before numpy loads (read, `eda_helper/__init__.py`). A
  Replay script must do the same in its first lines. The run doesn't record it.

**Two Predictors that say the same thing.** With one column an exact rescaling of another, moving
inputs by one bit moved OLS predictions by up to 0.11. Without it, 2.5e-15 (measured). The tolerance
holds only because the Toolbox's own OLS checks for such columns (read, `streamed_fits.COLLINEAR_SHARE`).
Ticket 07 should check every other linear fit, the Toolbox's own included.

**Library version.** This is the large one.

- scikit-learn 1.9: boosting's bin edges [3, 4]. Columns with no more distinct values than bins keep
  the old midpoints, which is why bin numbers work. Above 200,000 rows it also draws its bin sample
  another way; the Toolbox's default sample stops at 200,000 (read).
- scikit-learn 1.8: trees and forests split differently on nearly constant columns with missing values,
  and elastic net's stopping rule moved [13].
- scikit-learn 1.9: LDA and QDA scaling changed for one solver, and PowerTransformer may differ in the
  last digits [3]. The forest's row draw is the same call when there are no weights [14].
- These are release notes and code, **not a run on 1.9**.

**Random draws.** numpy doesn't promise that `default_rng`'s methods give the same draws in another
version. It promises that only for the raw integers of `PCG64`, and it has frozen `RandomState` [15, 16].
The Toolbox uses `default_rng` for the Split, its row samples, SMOTE and the interval resamples (read,
`split.py`, `cache.stated_sample`, `augmentation.py`, `intervals.py`). So:

- **Record the Split part and each model's sampled rows**, and never draw them again in a script.
- **Intervals need a rule.** Their resamples are too many to store. Either draw them from `PCG64`'s raw
  integers by a few lines of our own, or from `RandomState`. Either changes published intervals once.
- Rows made for class balance need the same rule, or their recorded parents and mixing shares.

**Reading text as numbers.** pandas 2.2's default `read_csv` got the last digit wrong for 32% of
17-digit numbers; Python's `float` and `astype(float)` were exact. Two-decimal text was exact either way
(measured). pandas 3.1 uses one converter for every mode [17]. The Toolbox already reads each number
exactly (read, `cache.measure_values`). A script must read strings, then use `astype(float)`.

## The tolerance

Recommended: `|replayed - published| <= 1e-6 x |published| + 1e-9 x scale`. `scale` is the Target's
spread on Training, or 1 for a chance. The second part covers values near zero, where numpy warns that
a fixed default misleads [18] and PMML switches rule [6].

- **Exact, no tolerance:** row counts, Split parts, sampled rows, category levels, classes, and hashes.
- **Why not tighter?** The repo's tests use 1e-9 (read), and the ordered Logit misses that by 14 times
  between processor paths. **Why not looser?** Nothing measured needs it, and a tolerance that let the
  new bin edges through would let a wrong model through.
- **Print the largest difference every time.** A jump from 1e-14 to 1e-7 passes but is worth reading.
- **One risk: ties.** Accuracy, AUC and a median can jump if two equal predictions differ in the last
  bit. Not measured. Ticket 07 should test it. Rounding predictions to 12 digits before ranking them,
  in both the Toolbox and the script, would remove it (inferred).
- The National Academies' and ACM's texts couldn't be opened, so neither supports this number here.

## Hashing Raw data: bytes or values

Measured on one 10,000-row file:

| Change to the file | Hash of bytes | Hash of values as text |
|---|---|---|
| Copied untouched | same | same |
| Windows line ends, a byte-order mark, or every cell quoted | **changed** | same |
| Opened and saved, so `00012` became `12` | **changed** | **changed** |
| Two rows swapped, columns reordered, or one price altered | **changed** | **changed** |

- **Bytes** catch everything, are fast, and anyone can check them with a standard tool. They also stop
  on harmless changes. That is right for D08: the script names the file and says it isn't the one read.
- **Values** say whether a change matters, but need a stated rule for order, missing values and types.
- **So use both, at different places.** Bytes for each Raw data file, zip or batch file, with its name
  and size. Values for each column after cleaning, as stored (`float64` numbers, or codes with their
  levels). Don't hash a column made with matrix algebra, such as a component: compare it by tolerance.
- MLflow's dataset digest isn't enough: 8 characters, from the first 10,000 rows [19]. DVC keeps each
  input's and output's hash, and an output's size, beside the command [20], which is the shape to copy.
- A hash isn't secret. One of a short, guessable column could be matched by trying values, so the
  packet should hold file hashes and keep column hashes in the Study (inferred).

## Where a number came from

| Format | What it records | For a packet |
|---|---|---|
| W3C PROV [21] | Things, the activities that used and made them, and who is responsible | Borrow the three ideas. The full model is far more than needed |
| RO-Crate [22, 23] | JSON-LD: each action's inputs, software, version and results | Readable, but needs its vocabulary and linked context |
| DVC's lock file [20] | Command, inputs, settings and outputs, with hashes | Closest fit, and small |
| MLflow [19] | A dataset's name, digest, source and schema | Partial digest |

Recommended: plain JSON with DVC's content and PROV's "used" and "made by". The glossary tells us not to
call a Lineage "provenance", so this is a **trace**. One entry a file, not one a number, keeps it small.

```json
{
  "run": "explore-first-look",
  "made_with": {"toolbox": "0.6.0", "python": "3.13.1", "numpy": "2.5.5", "scikit-learn": "1.9.1",
                "system": "Linux x86_64", "threads": 1},
  "inputs": [{"id": "raw:orders.csv", "bytes": 48211904, "sha256": "9f2c..."},
             {"id": "script:orders-1.py", "sha256": "41aa..."},
             {"id": "rows:order_value", "sha256": "c07d...", "holds": "Split part, sampled rows"}],
  "steps": [{"id": "fit:order_value-gradient_boosting-full", "code": "suite_models.fit_gradient_boosting",
             "used": ["raw:orders.csv", "script:orders-1.py", "rows:order_value"], "seed": 7,
             "made": ["weights:order_value-gradient_boosting-full"]},
            {"id": "score:order_value-validation", "code": "suite_models.validation_scores_of",
             "used": ["weights:order_value-gradient_boosting-full", "rows:order_value"],
             "made": ["table:order_value-validation-scores"]}],
  "files": [{"id": "table:order_value-validation-scores", "sha256": "77b0...",
             "replayed_by": "replay/order_value-gradient_boosting-full.py"}]
}
```

A Report's number then carries its address: the Artifact, the row, the column and the unrounded value.
From there `made`, `used` and `inputs` lead back to the Raw data. Much exists already: Artifact ids, seeds,
Lineage, Cleaning script hashes and saved-model hashes (read). Missing: Raw data hashes, thread count,
versions on every card, each step's inputs and outputs, and the packet files' own hashes.

## Where each file goes

| File | Packet | Study only |
|---|---|---|
| Both scripts, Cleaning scripts, `trace.json`, Model card | yes | |
| Row number in the source, Split part, sampled rows | yes (D05) | |
| Weights (`.npz`, JSON) | only their hash | yes |
| Published prediction for each scored row | only its hash | yes |

**Why every model's weights stay.** D06 keeps those that hold Training values. A tree's thresholds can
be exact Training values: scikit-learn 1.9's edge rule can return them unchanged [4], and a small leaf's
value can be one row's. The approximate kernel holds whole Training rows. One rule is safer than a
judgment for each model, and the Model card still publishes the coefficients it does today.

## A Replay script's outline

```python
"""Makes gradient boosting for order_value again and checks it. Run: python <this file> <Study folder>"""
import os
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"          # before numpy, as the run did
import hashlib, json, sys            # then numpy, pandas and what this model needs

# 1. What the run published: file hashes, settings, scores, tolerance. Written out here.
# 2. Check: library versions, each Raw data file's hash, each Study file's hash. Stop on a difference.
# 3. Clean: read every value as text, run the Cleaning script's own code, set each column's type.
#    Check each column's hash.
# 4. Features: only this model's, each with a line saying why (from its Lineage).
# 5. Rows: Split parts and sampled rows, read from the packet. Never drawn again.
# 6. Fit: on the recorded bin numbers, with every library setting written out, defaults too.
# 7. Compare the fit with the saved weights, then each prediction with the published one.
# 8. Score Validation and Confirmation, then compare each score and interval.
# 9. Print each check, its largest difference and the tolerance. Any miss raises an error.
```

- The predicting script holds steps 3 and 4 and the numpy prediction. It never fits, so it doesn't
  need the run's scikit-learn version.
- Check both routes. Weights that match but a refit that doesn't points at the library. The reverse
  points at the export.
- Write out library defaults, since a release can change one. For example, boosting stops early by
  itself above 10,000 rows, and the Toolbox leaves that to the default (read).
- Cleaning scripts import only pandas, numpy and Python's own modules (read, `cleaning_template.py`), so
  their text can be copied in. **One trap:** they run a chunk at a time, and the chunk's size depends on
  the memory free that day (read, `read.rows_per_chunk`). A script that fills with a chunk's mean, say,
  can give another result on the same file. The run must record its chunk edges, or fix their size.
- The generator holds `read_csv` and file reads as template text. If a template ships as a `.py` file in
  the Toolbox, the offline policy may need a new `ALLOWED` entry, which is the user's.

## What I couldn't determine

- **Any other library version.** No environment was made. The bin-edge test swaps one rule inside 1.5.2.
  Ticket 07 must run the oldest and newest pairs for real, both ways.
- **Linux, real other processors, MKL, and more than 9,000 rows.** Rounding grows with rows. Above
  10,000 rows boosting's early stopping also draws rows by the seed.
- **Models not fitted here:** the Toolbox's own Huber fit, the streamed fits, Cox, Bayesian network,
  kNN, quantile regression, class balance and calibration. They are ticket 07's.
- **Whether bin numbers survive early stopping,** where the edges come from a part of the rows.
- **The National Academies report and ACM's badging policy.** Both sites refused automated reading. Search
  results suggest that both accept a stated tolerance, but I haven't read either, so nothing rests on it.

## Decisions for the user

1. **What must a refit under other library versions do?** Recommended: the saved weights reproduce every
   prediction and score under any supported version; the refit must match under the run's versions, and
   under others wherever recording the library's choices allows. Where a library really changed its
   method, the script stops before fitting and names the version needed. A strict reading of D08 may
   not accept that last part.
2. **Do all weights stay in the Study?** Recommended: yes, with their hash in the packet.
3. **Is 1 part in 1,000,000 the tolerance?** Recommended: yes, with the largest difference printed.
4. **May published intervals change once,** so that their random draws hold in later numpy versions?

## Sources

Opened on 2026-12-23. Those marked * were read as source files; the rest through a page reader that
summarizes, so check exact wording before quoting.

1. TPOT, `export_utils.py`, master: raw.githubusercontent.com/EpistasisLab/tpot/master/tpot/export_utils.py
2. H2O, "Productionizing H2O": docs.h2o.ai/h2o/latest-stable/h2o-docs/productionizing.html
3. scikit-learn, "What's new", 1.9*: scikit-learn.org/stable/whats_new/v1.9.html
4. scikit-learn, `binning.py` at 1.5.2* and 1.9.1*: github.com/scikit-learn/scikit-learn,
   `sklearn/ensemble/_hist_gradient_boosting/`
5. scikit-learn, "Model persistence": scikit-learn.org/stable/model_persistence.html
6. PMML 4.4.1, "Model Verification": dmg.org/pmml/v4-4-1/ModelVerification.html
7. sklearn-onnx, "Issues when switching to float": onnx.ai/sklearn-onnx/auto_tutorial/plot_ebegin_float_double.html,
   and its introduction: onnx.ai/sklearn-onnx/introduction.html
8. PMML 4.4.1, "General Structure": dmg.org/pmml/v4-4-1/GeneralStructure.html
9. skops, "Persistence": skops.readthedocs.io/en/stable/persistence.html, and `skops/io/_persist.py`*
10. numpy, `numpy.lib.format`: numpy.org/doc/stable/reference/generated/numpy.lib.format.html
11. Intel oneMKL, "Obtaining Numerically Reproducible Results" (developer guide, 2024.1), intel.com
12. scikit-learn 1.5.2, `histogram.pyx`, same folder as 4
13. scikit-learn, "What's new", 1.8: scikit-learn.org/stable/whats_new/v1.8.html
14. scikit-learn, `ensemble/_forest.py` at 1.5.2* and 1.9.1*
15. numpy, "Compatibility policy": numpy.org/doc/stable/reference/random/compatibility.html
16. numpy, "PCG64": numpy.org/doc/stable/reference/random/bit_generators/pcg64.html
17. pandas, `read_csv`: pandas.pydata.org/docs/reference/api/pandas.read_csv.html
18. numpy, `isclose`: numpy.org/doc/stable/reference/generated/numpy.isclose.html
19. MLflow, "Dataset tracking": mlflow.org/docs/latest/ml/dataset/, and `mlflow/data/digest_utils.py`, master
20. DVC, "dvc.yaml files" (the `dvc.lock` section): doc.dvc.org/user-guide/project-structure/dvcyaml-files
21. W3C, "PROV-DM": w3.org/TR/prov-dm/ (its first two thirds)
22. RO-Crate 1.1, "Provenance": researchobject.org/ro-crate/specification/1.1/provenance.html
23. RO-Crate 1.1, "Root Data Entity": researchobject.org/ro-crate/specification/1.1/root-data-entity.html

## The scripts

[repeat.py](05/repeat.py): threads and processors. [stress.py](05/stress.py): moved inputs, BFGS and text
to numbers. [trees.py](05/trees.py): trees in numpy. [bins.py](05/bins.py): bin edges and weight size.
[hashes.py](05/hashes.py): bytes and values. Together they take about three minutes.
