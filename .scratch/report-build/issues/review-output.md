# Review the Toolbox on synthetic data

Type: task
Status: resolved
Blocked by: 15

## What to build

Follow the [map Notes](../map.md#notes) for this follow-up. Standardize the
earlier local comment overlay as a reusable dev tool. Apply it to a separate
review copy of the actual Toolbox output. Keep analytical pages, evidence,
Analyst notes and original publications intact. Provide one offline starting
page, navigation among marked Reports, links to the Data packet and a way
to compile comments across pages into Markdown for the next version.

## Files

- Dev tools under tools/ and corresponding repo tests
- Local generated material only under the ignored Prototype/ folder

## Done when

After 32, run all seven Workflows on one synthetic example Study using real
steps and normal settings. Verify the marked overview, Topics and library,
cross-page links and packet files. Exercise adding, revising, saving and
compiling comments with an offline browser. Keep page, run and evidence
references unambiguous. Never overwrite previous Studies or feedback.

## Comments

- [Beginner reader](../reports/review-output-beginner-reader.md) reviewed the overlay.
- tools/review_study.py uses the full tutorial and example settings for eight runs
  across seven Workflows. The resume option skips completed runs. Help and Ruff passed.

- Tests use the dev interface `tools.review_output.mark(study, destination)` returning
  the starting page Path in a new directory with Study-relative Report paths.
  `collect(exports, output)` takes a list of saved JSON Paths and a new Markdown
  Path. Both refuse existing destinations with FileExistsError. Each export has
  a Study-relative `report` and `comments` with page-local id, section, artifact,
  text and time. Later saves of a page replace earlier comments for that page.
- Red evidence at e2c7ee4. Both tests in `tests/repo/test_review_output.py` fail
  with ModuleNotFoundError for `tools.review_output`. Use the export's ISO
  `saved` timestamp even when files arrive in reverse order. The small fixture
  covers two runs, links, notes and packet bytes. Browser actions and the real
  seven-Workflow sweep remain for validation after 32.
- Use `.venv/Scripts/python -m tools.review_output mark STUDY NEW_FOLDER`.
  Open `NEW_FOLDER/index.html` and download comments on each reviewed page.
  Run `.venv/Scripts/python -m tools.review_output collect NEW.md FIRST.json SECOND.json` to combine
  snapshots. Each new copy has its own browser storage and export identity.
  Source hints match literals in the current checkout and may be incomplete.
  Focused Ruff, review output, standard, offline policy and code audit checks
  passed. Integrated Report navigation and browser actions still need the sweep.
- Spec review. Markdown now retains each target key and the first selected
  row's anchor. Unanchored tables use the nearest preceding heading and
  an occurrence number. The collection test failed on the missing key before
  the fix and now checks both key and row.
- Standards review. Reused published_folder and refused its run-folder
  fallback. The fixture links a valid generation. Reused page escaping,
  script JSON and the element builder inside the overlay's own function.
  Typed the mappings and tests, shared reference formatting and expanded
  the command examples.
- Reader review. The starting page identifies the heading, table, figure
  and citation buttons and explains which downloads to keep. Missing
  Python source hints now identify the code location explicitly.
- Both focused tests, Ruff without its cache and the assembled script syntax
  check passed. Keep open for the browser and Study checks after 32.
- The review index now uses the Toolbox page and contents rail, readable run
  labels, direct links using published titles, searchable Data packets with
  file counts and the feedback collection command. The mark test failed on
  the missing run label before the change. Review output and offline policy
  tests passed together (113 tests), as did focused Ruff.

## Answer

The full synthetic tutorial used 50,183 order rows and staffing data. All
seven Workflows completed across eight runs with the example decisions
applied automatically and no steps shortened. Toolbox code stayed unchanged
from 93004a7 through 1d7fbb2. `problems_in_report` found no issues in the
eight Reports or the four standalone shared Topics.

The review copy contains 60 annotated pages and one starting page. Every
local link target exists. All 763 non-HTML files match the originals byte
for byte. The generated Study, review copy and feedback remain local.

In isolated headless Chrome, selecting text, saving, editing and exporting
comments on two Prepare pages and collecting both exports into Markdown
passed after excluding button labels from quoted text. The Spec, Standards
and beginner reader findings and their fixes are recorded above. Replacing
two assignment expressions cleared the tree checks in the 519 passing
near tests.

The isolated rerun could not write the pytest cache. Standard on the integrated
tree with the cache disabled passed 9,255 tests with five skips. Chrome also
verified comments on the final EDA and Feature engineering pages. The review
archive passed its integrity check across all 824 files.
