# Changes

What changed in each version of the EDA Helper Toolbox, in plain words. The newest version
comes first. The version is the one `eda_helper/version.txt` names.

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
- **The README** sets the Toolbox up on the work computer, then walks a first prepare run and
  explore run on the example Study, step by step.
