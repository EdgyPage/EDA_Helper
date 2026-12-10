# Changes

What changed in each version of the EDA Helper Toolbox, in plain words. The newest version
comes first. The version is the one `eda_helper/version.txt` names.

## Unreleased

- **Describe.** Profile a Clean dataset without setting a Target. See distributions, missing
  values, associations, groups of similar rows and weekly charts. Describe measures every
  eligible pair and calculates intervals for the strongest associations.
- **Run files and the Dashboard.** Set the confidence level and a declared hypothesis's
  direction. Edit fills, data quality rules, Graph requests, run comparisons, and which models
  to fit. Earlier Run files use defaults for the new fields. Update the renamed model
  names listed below.
- **Run summaries and estimates.** The Run summary shows each step's UTC start and end, observed
  seconds, peak memory, and stated work. The Run plan can estimate time from earlier runs.
  A measured runtime profile can preview a comparable Workflow or sweep as a multiple of a
  baseline and flag when a model reaches a fit sample limit.
- **Prepare.** Check each distinct value once and report when a wide-ranging column was
  checked on a sample of its rows. Set rules for business data, check duplicate rows and
  Unit keys, and see which columns tend to be missing together.
- **Explore data checks.** The Run plan flags Predictors that may leak the answer. The
  missingness checks show how the Target differs where a Predictor is missing. Model fills
  are learned on Training rows, with an indicator for each filled numeric Predictor. An
  indicator that never varies on the Training rows a model reads is left out, and the Report
  warns, naming it.
- **Free text.** Each free-text Predictor gets columns for its characters, its words and
  whether it is empty or missing. A bag of words is proposed: a 0-or-1 column for each common
  term, leaving out terms the other terms nearly predict. TF-IDF runs when named in the Run
  file (`columns.features.tfidf`). For a yes/no Target, Explore shows the terms that set each
  answer's rows apart. When a text column predicts too well, the leakage check names the
  terms behind it. The Report warns of each text column left out because it never varies or
  the bag of words predicts it. Identifier length and prefix are offered for identifiers only.
  The Types form shows each free-text example by its characters, its words and its first 40
  characters, never the whole value.
- **The detectable difference.** Each claim the Report says was not detected gives the
  difference its rows would have found 80% of the time. The Run plan gives, for each number
  or yes/no Target, the shift in its mean the Validation rows would find, on every row and on
  the smallest group of any Grouping column. The Segment table adds each Segment's
  `detectable_difference`, read at the run's confidence level, and marks `few_rows` on a
  Segment whose figure is over twice the overall one or over the Target's
  `smallest_difference`; the Report names each marked Segment and what marked it.
- **Explore models.** The Model library shows the available models and settings, including
  linear and approximate-kernel support vector models. The leaderboard shows the models
  compared, each family's best and the models picked for Confirmation. Model cards describe
  the fitting rows, settings, performance and Predictor importances. Each compared model
  gives a prediction interval for a number Target, or a set of likely classes, set on the
  Validation part; the Confirmation part shows how often they held the outcome, overall and
  by Segment, with a warning where they held it less often than promised. A quantile model
  leaves out a generated feature that repeats the others, as robust regression does, and says
  which it could not estimate separately, so its fit finishes the same way on every computer;
  a fill's indicator that never varies on the quantile fit's sample of Training rows is named
  as such, with that sample's size. The interactions you accept are fitted only for the
  compared models that score best on Validation without them: 3 by default, set by
  `suite.interaction_models`. The Run plan's time estimate names those fits as projected
  work, outside the time it counts. Segments and Confirmation fit interactions again only
  for the models whose fit with interactions beat their fit without them on Validation. The
  Report and the leaderboard name the models tried with interactions and those that were
  not. The interaction screen skips a Validation slope contrast where a level has fewer than
  2 Units whose rows hold more than one Predictor value, and its table says why.
- **Model settings and names.** In a saved Run file, use `gamma_regression` for `gamma` and
  `negative_binomial_regression` for `negative_binomial`. Valid settings outside the suggested
  range stay in the Run file with a warning. The Model library explains incompatible models
  that will be skipped and suggests settings to lower when a fit may use too much memory.
- **Statistical tests.** An odds ratio uses Woolf's log interval when each group has at least
  ten yes and ten no rows and the exact interval otherwise. The Report names the method.
  Games–Howell evaluates its level pairs together.
- **Winner checks and Segments.** Explore can compare models across levels of a named Period
  column. Three packet graphs show how stable the winner is, where its lead comes from and
  what it predicts. The Report can warn when a check finds a fragile lead.
- **Saved models.** Use `run.model(target, model, predictors="full")` to open a model from a
  saved run you trust. Its `card` describes the fit. Its `predict(path)` writes a CSV for a
  Raw data file or Batch folder, with input warnings and reasons for blank predictions.
- **Reports and graphs.** Draw graphs from the Graph menu and see the source of each graph.
  Compare runs of the same Workflow, keep Analyst notes, or open the run's take-away
  Dashboard. Reports use consistent number and p-value formatting. Values intended to be
  copied into code or formulas use the keyboard minus sign.
- **Performance.** Explore reuses the quantile fits during Segments and Confirmation, reuses
  the order of values for rank resampling, and keeps the Models checkpoint when optional
  model and fill Proposals are declined.
- **Copilot files.** The Index points to help with model settings, graphs and notes, opening
  saved models, Describe and comparing runs. The Run file instructions cover confidence
  levels and one-sided hypotheses.
- **Time to event in Explore.** A Target of kind time to event runs through Explore: each
  Predictor is tested with the log-rank test and a Cox model, with its hazard ratio and the
  difference in restricted mean time up to 365 days. Each level gets a Kaplan-Meier curve,
  and the Report says how many Units are censored. The `cox` model is fitted beside a
  Kaplan-Meier baseline, scored by Harrell's C with its interval and checked at 30, 90 and 365
  days. Model cards and predictions for `cox` come in a later version.
- **Locations.** A latitude and a longitude column paired in `columns.locations` give
  location features: the distance between locations, the nearest site, the sites within a
  radius, a grid cell and location clusters. No row's raw coordinates are written to a
  Report, a Data packet or the Dashboard. Explore's Report draws where rows fall, and warns
  when over half of Validation's rows sit within 1 km of a Training row, since its score is
  then of places the model has seen.

## 0.1.0

The first version. Put a table of business data in, decide each change it proposes, and get
back an interactive HTML page whose every claim links to the file that backs it, on a computer
with no network and about 1 GB of memory.

- **The Toolbox**, `eda_helper/`: one folder of Python you paste beside your notebooks and
  import with `import eda_helper as eh`. It is never installed.
- **Studies and runs.** `eh.new_study` makes a Study, the folder for one business problem, and
  `eh.open_study` opens it again. `study.new_run` starts a run of a Workflow, with its Run file,
  the one file that holds everything about the run, and its own Workflow notebook.
- **Four Workflows**, each an ordered list of steps to one end goal:
  - **prepare** reads Raw data (CSV files or zips of them, every value a string), proposes a
    type, a cleaning and a transform for each column, and writes a Clean dataset. A Cleaning
    script, written from the template in each Study, fixes what a Proposal can't.
  - **explore** studies each Target of a Clean dataset: its distribution, what goes with it,
    which models predict it, and the Segments where every model misses, which it reports as
    Leads.
  - **periods** finds spans of time whose data differ from the spans beside them, tests them,
    and writes a Period column for later runs to read.
  - **effects** reads a Causal graph you draw and estimates how much each Node changes the
    Target, each estimate stated as true only "if the drawn graph is right".
- **Nothing changes until you decide.** Each change is a Proposal with its evidence. You
  accept, change or reject it with `run.decide`, or take every one that needs no reason with
  `run.accept_all`. A run that stops carries on after the last step it finished.
- **Reports and Data packets.** Each run writes `report.html`, which opens in a browser with no
  network. Every claim in it says its n, cites the Artifact behind it, and links the
  Statistics guide entry for its method. Beside it, `packet/`, its Data packet, holds every
  Artifact it cites and the data behind each graph. `eh.to_csv` writes a Clean dataset out as
  one CSV file.
- **The Dashboard**, `dashboard.html` in each Study: an offline page to edit a run's Run file
  and draw a Causal graph. It saves an edit that `run.apply_edit` reads; it runs nothing
  itself.
- **The Statistics guide**, `eda_helper/guide.html` (`eh.guide()` prints where it is): each
  test, transform and model a Report can use, in plain words for a reader at Six Sigma Green
  Belt level, each entry checked against its sources.
- **The Copilot files**, `copilot/`: eight instruction files to load into Microsoft Copilot so
  it can help you start a run, write a Run file or a Cleaning script, answer Proposals, read a
  Report, draw a Causal graph and fix a refusal. Start with `copilot/00-start-here.md`.
- **The example Study**, `eh.example_study("practice")`: about 50,000 made-up orders from six
  sites, with each site's staffing, to learn on.
- **The README** sets the Toolbox up on your computer, then walks a first prepare run and
  explore run on the example Study, step by step.
