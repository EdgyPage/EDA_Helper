"""A run's fitted models after the run: each one opened again from what the run kept, and used
to predict on new data.

`Run.model` returns a `FittedModel`: its `card` is its Model card, and its `predict(path)`
predicts on new Raw data. Neither is built yet in this version of the Toolbox, so each refuses
for now, saying so.
"""

from __future__ import annotations

from pathlib import Path

from .refusals import refuse


class FittedModel:
    """One of a run's fitted models, as a run's `model(target, model, predictors)` loads it:
    its `card` is its Model card, and `predict(path)` predicts on new data. Print it to
    read its card in plain words."""

    def predict(self, path: str | Path) -> Path:
        """Predict on new data: the Raw data file, or the Batch folder, at `path`, read the way
        the run read its own, through the Study's Cleaning scripts, a chunk at a time.

        Each chunk's columns get the types, transforms, pooled levels and fills the run gave
        its own, and are then predicted. The predictions are written as they are made, never
        all held at once, to a CSV file in the run's `predictions/` folder, named for the model
        and the day, one row for each row read:

        - its row number, and its Unit key where there is one;
        - the prediction, or each class's predicted probability;
        - `interval_low` and `interval_high`, where the model gives an interval;
        - `uncertain_because`, saying why the prediction is less sure, such as
          "level 'X' of site not seen in Training", "price 9,400 above the Training range"
          or "price missing, filled with 12.4"; empty when nothing applies.

        It prints how many rows each reason marks, and returns the CSV file's path.

        It takes a path only. To predict on a DataFrame, write it to a CSV file first, such as
        `frame.to_csv("new_orders.csv", index=False)`, and pass that file's path, so its rows
        go through the same Cleaning scripts and type reading as the run's own.
        """
        refuse("Predicting with a run's model on new data isn't built yet in this version of "
               "the Toolbox. Until it is, the run's Report shows each model's scores, and its "
               "Data packet the tables behind them.")

    @property
    def card(self) -> dict[str, object]:
        """This model's Model card, as a dict: the same as its JSON copy in the run's Data
        packet, and holding no data rows.

        It holds the Predictors in order, with each transform's setting (such as a Box–Cox
        λ, which the Statistics guide explains) and each pooled level. For a model with a
        formula (such as OLS or Logit), it holds the formula written out, its link function
        (how the formula's result is turned into the Target's scale) and every coefficient with
        its interval, so the model can be rebuilt by hand. For the shallow tree, it holds its
        rules; for any other model, its settings, seed, sample, the libraries' versions and how
        much each Predictor matters to it. It also holds a hash of the model's saved file, a
        fingerprint that shows the file is unchanged since the run.
        """
        refuse("A run's Model card isn't built yet in this version of the Toolbox. Until it "
               "is, the run's Report shows each model's scores, and its Data packet the tables "
               "behind them.")
