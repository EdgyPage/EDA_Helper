"""explore's quantile models on the example Study at its full size and suite (`explored_full`,
`explore_walks.walked_example`): each fitted once by the models step and only predicted after.
A file of its own, as its test runs the models step again on the full example, so
pytest-xdist runs it beside the other files' walks.
"""

from __future__ import annotations

import dataclasses
import json

import pandas as pd
import pytest
from statsmodels.regression.quantile_regression import QuantReg

from eda_helper import (steps_explore, steps_explore_confirmation,
                        steps_explore_model_intervals, steps_explore_models,
                        steps_explore_segments)
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.records import (
    ArtifactData,
    StepInputs,
)

from explore_walks import (Explored, explored_example, fewer_resamples, read_content)


@pytest.fixture(scope="module")
def explored_full(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The example Study's explore run, at its full size and suite, as
    `test_steps_explore_full.explored_full` reads it."""
    return explored_example(tmp_path_factory, tmp_path_factory.mktemp("example"))


# --- The leaderboard: every model ranked per Target, and what Confirmation checks -------------


def test_each_quantile_model_is_fitted_once_by_the_models_step_and_only_predicted_after(
        explored_full: Explored) -> None:
    # The Segments and the Confirmation part's steps rebuild each quantile model from the
    # coefficients the models step fitted: its fits took most of explore's model time at a
    # million rows, three times over.
    inputs = StepInputs(run_file=read_content(explored_full.run_folder),
                        earlier=explored_full.results, study_folder=explored_full.study_folder)
    quantiles = []
    real_fit = QuantReg.fit

    def counted_fit(model: QuantReg, *args: object, **kwargs: object) -> object:
        quantiles.append(kwargs["q"])
        return real_fit(model, *args, **kwargs)

    plain = json.loads(json.dumps(inputs.run_file))
    plain["suite"]["search"] = "off"
    with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(QuantReg, "fit", counted_fit)
        result = steps_explore_models.models(dataclasses.replace(inputs, run_file=plain))
        # order_value is the one number Target, each quantile model fitted on the full and
        # pruned Predictors; the median's is compared, so it is fitted once more where it
        # ranks among the `suite.interaction_models` best tried with interactions, as the
        # step's setup records (the 90th percentile's is never compared, so never tried).
        # The skewed Target's CQR ends at 90% coverage, the low end (0.05) first and the high
        # end (0.95) only where the low one converged. Whether it converges within its
        # iteration limit differs from one platform's maths libraries to another's, so the
        # high end is fitted once where the intervals use the ends, at most once where they
        # don't, and never twice.
        setup = artifact_of(result, artifact_id_of(
            steps_explore.MODELS_PROFILE, "order_value")).data
        medians = [0.5] * (2 + ("quantile_median" in setup.get("tried_with_interactions", [])))
        intervals = artifact_of(result, artifact_id_of(
            steps_explore_model_intervals.PREDICTION_INTERVALS, "order_value")).data
        high_ends = (1,) if intervals["quantile_ends"].any() else (0, 1)
        assert quantiles.count(0.95) in high_ends
        assert sorted(q for q in quantiles if q != 0.95) == [0.05, *medians, 0.9, 0.9]
        quantiles.clear()
        later = {step.__name__: step(inputs)
                 for step in (steps_explore_segments.segments_and_leads,
                              steps_explore_confirmation.confirmation)}
    assert quantiles == []
    for step, result in later.items():
        check_same_artifacts(result.artifacts, explored_full.results[step].artifacts)


def check_same_artifacts(made: list[ArtifactData], kept: list[ArtifactData]) -> None:
    """Fail unless the Artifacts `made` again are those `kept` from the run, each table and
    value the same."""
    assert [item.id for item in made] == [item.id for item in kept]
    for again, before in zip(made, kept, strict=True):
        if isinstance(before.data, pd.DataFrame):
            pd.testing.assert_frame_equal(again.data, before.data, check_exact=True)
        else:
            assert again.data == before.data, before.id
        assert (again.caption, again.n) == (before.caption, before.n), before.id
