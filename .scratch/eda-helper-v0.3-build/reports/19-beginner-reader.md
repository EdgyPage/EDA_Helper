## Beginner reader

I read the public docstrings, warnings, and both Guide entries. I checked the shared table and empty-result cases with synthetic data.

- **Stuck** — `docs/guide/robust-mahalanobis-distance.md:18`, “Add `mahalanobis` to the Run file’s `suite.add`.” I expected a Workflow result. The step is still a placeholder (`eda_helper/workflows.py:104`), while the callable takes `method="mahalanobis"`.
- **Reread** — `eda_helper/outliers.py:41–44`, “Original zero-based row positions” and “Fit samples count and index the eligible Training rows.” These are two coordinate systems. In my example, selected table position `2` corresponded to sample position `1`. I also looked up Training in `CONTEXT.md:147`. The callable could state up front that the Boolean mask controls fitting, scoring, and comparison.
- **Reread** — `eda_helper/outliers.py:89`, “could not separate the number Predictors.” I expected an actionable reason. Duplicate numeric columns reproduced this outcome. Both this case and too few complete rows produced zero scored rows and an empty result. `note` distinguishes inability to rank from the findings of a successful run.
- **Reread** — `docs/guide/isolation-forest.md:17`, “a separate seeded draw.” I stopped to check whether each draw could repeat a row. Each tree draws without replacement, and different trees can share rows. The category-code caveat explains that code order affects splits. Mahalanobis uses numeric columns only.
- **Moment** — `tests/toolbox/test_segments.py:1000`, “price above about 0.0005.” I read this as a strict `>` comparison at an approximately displayed cutoff. The two percentages use the selected group and its comparison rows as separate denominators. Describe retains both median columns and adds `description`, although its docstring (`steps_describe.py:252–253`) mentions medians alone. The shared table leaves category medians blank.

## Overclaims

The Run-file instruction promises an unavailable Workflow action. I found no causal overclaim. The forest Guide explains that the top share is a cutoff even in error-free data, and both Guides describe the shares as observations from the same data.

Biggest stops, in order: Run-file action, sample positions versus table positions, and the empty-result warning.
