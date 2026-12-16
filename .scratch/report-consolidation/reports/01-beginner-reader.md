Beginner-reader report: build ticket 01 (shared Topics), worktree `.claude/worktrees/rc01`, diff against 1960bc2

## What a user sees: no change (checked)

None of the 14 public names or their docstrings change. No printout or refusal a user can reach changes. To check the Reports, I took the cached full walks (example-prepare/describe/explore/periods/effects/experiment/forecast at fingerprint `9b4e751241ee2548`, under `%TEMP%/eda-helper-walked-runs`) and copied each twice into my scratchpad. I rebuilt every run's Report there with `run.go()`, once with the base code and once with the ticket's code. Every go printed "Report rebuilt; no step ran."

- Every `overview.html` and every Topic page in the `report-*` folders is the same apart from the random folder name.
- Prepare's `packet/` is the same in both, including the staffing prepare.
- The only differences are the timing lines in `library.html` / `publication.json` ("Assembly seconds …", "Verification seconds …") and their hash and padding.

So the Implement comment's claim that "wording is unchanged" holds on the example data. The copies are in `<scratchpad>/rc01read/` (base/new, b_*/n_*).

What is left to read is the internal docstrings and messages the diff adds. A contributor or Copilot reads these; a Toolbox user does not.

## Stops

1. `eda_helper/report_shared_topics.py`, `eda` docstring: "Describe's and Explore's distributions, relationships and overlap, read from the same steps."
   - The same file's module docstring says "the Workflows read different steps, so what a section says is theirs". The ticket's own Review comment says "Describe's and Explore's sections draw on different step outputs and on `report_prepare`".
   - I expected one account of whether Describe and Explore share steps. I got two that contradict each other, three lines apart, and could not tell which one the code follows.
   - The phrase is the ticket's "What to build" wording, copied into code that the build then decided against.
   - Cost: stuck. I had to read the ticket's comments to settle it.

2. `eda_helper/report_shared_topics.py`, module docstring: "Each Workflow calls a shared Topic's renderer with its own evidence, as `Part`s: … and the Topic's pages are built here."
   - I expected a "renderer" that "builds the Topic's pages" to lay out, order or word something.
   - Every renderer is `return _sections(parts)`, a one-to-one Part-to-Section copy. Nothing about pages, such as pagination or the overview, happens in this module.
   - I reread the nine functions looking for the difference between them; there is none.
   - Cost: a reread. "Pages are built here" claims more than the code does.

3. `report_shared_topics.py`, the nine renderers' first lines, for example "Can I trust the source data?", "What held up on independent data?" and "Is the process stable and capable?".
   - I expected a cheat-sheet first line to say what the function does. These are questions.
   - They are shortened copies of the `question=` strings in `report_topics.TOPICS` (for example, TOPICS has "What held up when checked on independent data?"). I had to open `report_topics.py` to see that they are the Topic's question and not a check the function runs.
   - This puts a second copy of the same text in a second place, where it can drift apart from the first.
   - Cost: a reread.

4. `report_shared_topics.py`, `shared_sections`: "Keep each distinct saved Claim once in contribution order, cited and numbered at the run's `links`."
   - "Numbered at the run's links" stopped me. It turns out to mean that the CI is shown at `links.level`, the run's confidence level.
   - I first read "numbered" as section numbering.
   - Cost: a reread.

5. `report_shared_topics.py`: the class is now `SavedClaim` and the loop variable is `saved`, but `_status` still returns "Exploratory finding" and the refusal still says "A finding needs a population."
   - After the rename I expected one word. "Finding" (the word that stays as `report_overview.Finding`) and "saved Claim" now name the same thing inside one function.
   - No Workflow calls `shared_sections` (grep finds no caller in `eda_helper/`), so no user meets this today. They will once one does.
   - Cost: a moment.

6. `eda_helper/report_topics.py`, `Contribution` docstring: "The renderer takes the step inputs and the Report's links; the Workflow owns its inputs. A question can be more specific when the same Topic answers a different application of the shared question."
   - The first sentence is new and clear. The second is unchanged, but placed after it I had to reread it to see that it is about `question=`, not the renderer.
   - Cost: a reread.

7. `report_shared_topics.py`, `confirmation`: "Each Workflow's check on its Confirmation part."
   - "Confirmation part" is a defined word, and I looked it up in `CONTEXT.md`: the part of the Split kept back for independent checks.
   - Cost: a moment (one CONTEXT.md stop).

8. Outside the diff, found while running: `study.open_run("orders-1")` was refused because two runs are named `orders` (prepare and describe). The refusal lists `run-describe-orders-1, run-prepare-orders-1` and I used those folder names instead.
   - Cost: a moment. It is not this ticket's.

## Sentences claiming more than their numbers show

None in a Report or the Statistics guide; neither changed. Two internal docstrings, one of which overclaims:
- `report_shared_topics.py` `confirmation`: "What held up on independent data?" "Held up" implies the finding was shown to be true. The Confirmation part is a held-back part of the same Clean dataset, so "checked on" says it better than "held up". TOPICS' wording has the same issue but is not new.
- `report_shared_topics.py` module: "the Topic's pages are built here" (stop 2). This is a claim about the code, not about statistics.

## The three costliest stops

1. Stop 1: the `eda` docstring says "read from the same steps" while the module docstring and the ticket's Review say the Workflows read different steps (stuck).
2. Stop 2: "renderer" and "the Topic's pages are built here" describe nine identical pass-through functions (reread).
3. Stop 3: the renderers' first lines are questions copied in shortened form from `report_topics.TOPICS`, which forced a lookup in a second file (reread).
