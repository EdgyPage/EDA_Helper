"""explore's `distributions` step: each Predictor's whole distribution, the Target's
too: quantiles, each category's levels, the distribution fits before and after its
transform, and box plots per level; the weekly control charts are in
`steps_explore_control_charts` (`steps_explore` describes the Workflow whole).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of
from .cache import exact_quantiles
from .intervals import confidence_of
from .records import ArtifactData, StepInputs, StepResult
from .run_summary import weeks_of
from .steps_explore import (
    BOX_NAMES, BOX_QUANTILES, CATEGORY_TYPES, MEASURE_TYPES, SEED, _analysis_columns,
    _check_suite_names, _for_each_target, _profile_of,
)
from .steps_explore_control_charts import _charts_and_capabilities
from .steps_describe import _fitted_on_text
from .suite_distributions import (
    DistributionFits, fits_of, fits_table_of, levels_table_of, quantiles_table_of,
)
from .suite_transforms import numbers_of
from .text import number_text


def distributions(inputs: StepInputs) -> StepResult:
    """Each Predictor's whole distribution, with fits before and after its transform."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    return _for_each_target(inputs, _distributions_of)


# --- Step 3: distributions --------------------------------------------------------------------


def _distributions_of(inputs: StepInputs, target: str) -> StepResult:
    """One Target's distributions: its and its Predictors' quantiles or levels, the fits of
    each measure and the column its transform pairs it with, box plots per level, and the
    weekly control charts."""
    profile = _profile_of(inputs.earlier, target)
    shown = list(dict.fromkeys([target, *profile["predictors"], *_partners_of(profile)]))
    measures = [name for name in shown if profile["types"][name] in MEASURE_TYPES]
    categories = [name for name in shown if profile["types"][name] in CATEGORY_TYPES]
    names = list(shown)
    if profile["date_column"] is not None:
        names.append(profile["date_column"])
    columns = _analysis_columns(inputs.study_folder, profile, names)
    result = StepResult(sizes={"p_m": len(measures), "W": 0})
    if profile["date_column"] is not None:
        result.sizes["W"] = weeks_of(columns[profile["date_column"]])
    result.artifacts.append(_quantiles_artifact(target, columns, measures))
    if categories:
        result.artifacts.append(_levels_artifact(target, columns, categories))
    for name in measures:
        values = numbers_of(columns[name])
        fits = fits_of(values, profile["types"][name], SEED)
        result.artifacts.append(_fits_artifact(
            target, name, fits, int(np.isnan(values).sum()),
            is_linked=name in profile.get("linked_columns", {}).values()))
        result.samples.append(fits.sample)
    result.artifacts.extend(_box_artifacts(profile, columns))
    charts, sizes = _charts_and_capabilities(inputs.run_file["suite"]["add"], profile, columns,
                                             inputs.study_folder,
                                             confidence_of(inputs.run_file))
    result.artifacts.extend(charts)
    result.sizes.update(sizes)
    return result


def _partners_of(profile: dict[str, object]) -> list[str]:
    """The column each offered column's transform pairs it with, the before or the after."""
    offered = [profile["target"], *profile["predictors"]]
    return [profile["transforms"][name] for name in offered if name in profile["transforms"]]


def _quantiles_artifact(target: str, columns: dict[str, pd.Series],
                        measures: list[str]) -> ArtifactData:
    """Each measure's quantiles, from every Training row."""
    return ArtifactData(
        id=artifact_id_of("table:quantiles", target), kind="table",
        title=f"The quantiles of {target} and its measured Predictors",
        caption=("Each measure's exact median and quantiles use eligible Training rows "
                 "with a value for that measure. For skewed measures, read these "
                 "quantiles alongside the mean."),
        n=len(next(iter(columns.values()))),
        data=quantiles_table_of((name, columns[name]) for name in measures))


def _levels_artifact(target: str, columns: dict[str, pd.Series],
                     categories: list[str]) -> ArtifactData:
    """Each category's levels, with their rows and share."""
    return ArtifactData(
        id=artifact_id_of("table:levels", target), kind="table",
        title=f"The levels of {target}'s category columns",
        caption=("Each level's rows and share of the rows with a value, in the Training part. "
                 "A Predictor read with only its top levels shows them so."),
        n=len(next(iter(columns.values()))),
        data=levels_table_of((name, columns[name]) for name in categories))


def _fits_artifact(target: str, name: str, fits: DistributionFits, missing: int, *,
                   is_linked: bool) -> ArtifactData:
    """One measure's distribution fits, each with its AIC and Anderson-Darling misfit, and
    why each distribution not fitted wasn't. A fit reads no row with no value, and `missing`
    rows have none. `is_linked` is whether it was read from another
    dataset, where a row with no match has no value."""
    without_value = ""
    if is_linked:
        without_value = (" Each fit leaves out the rows that read no value from the linked "
                         "dataset: its own n counts the rows it used.")
    return ArtifactData(
        id=artifact_id_of("table:fits", target, name), kind="table",
        title=f"Distributions fitted to {name}",
        caption=(f"Each distribution fitted to {name} by maximum likelihood, on "
                 f"{_fitted_on_text(fits.sample, missing)}; its skew is "
                 f"{number_text(fits.skew)}. "
                 "The lower a fit's AIC, the better it fits among fits of its kind; a column "
                 "and its transform are fitted on the same rows."
                 f"{without_value}"),
        n=fits.sample.size, data=fits_table_of(fits))


def _box_artifacts(profile: dict[str, object],
                   columns: dict[str, pd.Series]) -> list[ArtifactData]:
    """A box plot's five numbers per level: the Target's by each category Predictor, or each
    measured Predictor's by each level of a category Target; none for a time-to-event Target,
    whose follow-up the grid reads by each Predictor."""
    target = profile["target"]
    if profile["time_to_event"] is not None:
        return []
    target_is_measure = profile["types"][target] in MEASURE_TYPES
    artifacts = []
    for name in profile["predictors"]:
        predictor_is_measure = profile["types"][name] in MEASURE_TYPES
        if target_is_measure == predictor_is_measure:
            continue
        measure, groups = name, target
        if target_is_measure:
            measure, groups = target, name
        artifacts.append(ArtifactData(
            id=artifact_id_of("table:box", target, name), kind="table",
            title=f"{measure} by each level of {groups}",
            caption=(f"A box plot's five numbers of {measure} at each level of {groups}: "
                     "minimum, quartiles, median and maximum, exact, from the Training rows. "
                     "Brown-Forsythe's test of their spreads is in the test "
                     "grid."),
            n=len(columns[measure]), data=_box_table(columns[measure], columns[groups])))
    return artifacts


def _box_table(measure: pd.Series, groups: pd.Series) -> pd.DataFrame:
    """`measure`'s rows and five numbers at each level of the category `groups`."""
    values = numbers_of(measure)
    codes = np.asarray(groups.array.codes)
    rows = []
    for code, level in enumerate(groups.dtype.categories):
        here = values[codes == code]
        rows.append({"level": str(level), "n": int((~np.isnan(here)).sum())}
                    | dict(zip(BOX_NAMES, exact_quantiles(here, BOX_QUANTILES), strict=True)))
    return pd.DataFrame(rows)
