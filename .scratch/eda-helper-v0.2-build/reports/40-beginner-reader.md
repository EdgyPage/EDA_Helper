# Beginner reader: ticket 40, Graphs you asked for

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Saved as the
reader wrote it, except that the worktree's absolute path is written relative to the repo.

Beginner reader on ticket 40, "Graphs you asked for"

Scope: `git diff c724d92` in the worktree `.claude/worktrees/b40`. The user-facing changes are all in `.claude/worktrees/b40/eda_helper/dashboard.py`: its module docstring, the panel's data and sentences, the panel script and the `graph_requests_data` docstring. `dashboard.html` is regenerated from it. The diff touches no Report, Workflow notebook, Statistics guide entry or Copilot file. The panel also shows two existing pieces of text: each Graph menu kind's title and purpose, and the rule sentence `no_kind_fits` (both from `eda_helper/rules.json`). So I read those as they appear on the page. I did not render the page. I read the script to work out what shows on screen. Line numbers below are in the worktree's `dashboard.py`.

## Stops

1. Line 3544, `pickLabelled('Vertical axis (y)', ...`, read together with the kind radios.
   - I expected the histogram's and the Q–Q plot's measure to sit on the horizontal axis, because that is how a histogram is drawn. `charts_distributions.histogram_chart_of` does draw it that way: `x_title` is the column and `y_title="rows"`.
   - The picker makes me put the measure in "Vertical axis (y)" to get a Histogram at all. I also had to work out by trial that the kinds only appear after a correct y/x placement. For example, Box plot needs the measure in y and the category in x. Choosing a date (or a category with a number) as y gives "No kind of the Graph menu draws from what this request names; the Statistics guide's Graph menu page lists what each kind draws." That sentence sends me to another file instead of saying "put the date in x".
   - "this request" is also odd here: nothing has been added yet.
   - Held me: stuck.

2. Lines 3646–3647, `make('div', {className: 'field'}, kindRadios), make('div', {className: 'field'}, partRadios)`.
   - Two groups of radios have no heading. The first is the kinds, each with a sketch. The second reads "Training and Validation / Training / Validation".
   - The old rows editor labelled them "Kind of graph" and "Parts drawn". It also explained "The Confirmation part is opened only to confirm, so no graph draws it."
   - Now I had to guess that the second group is the Split's parts and why Confirmation is missing. I looked up **Split** in CONTEXT.md (a stop).
   - For "From a run table", I couldn't tell what "Training" means for a calibration or effects table.
   - Held me: a reread, then a lookup.

3. Lines 3631–3632, the note `'A run table, such as a calibration table, can be picked in the Dashboard a run writes into its folder, once the run has made one a graph draws from.'`
   - This is the Take-away Dashboard, but the sentence never names it.
   - Run tables only reach the page through `inputs.run_tables`, and `run.py` doesn't carry them yet (the ticket's open item). So inside a take-away the note tells me to go to the Dashboard I am already in.
   - Meanwhile the source radios show "From columns" alone, already checked.
   - Held me: stuck.

4. Line 404, `"Pick what a graph draws from, then the kind of graph: ... Add writes it into the Run file with its id, the name its graph and any note on it go by in the Report."`
   - I read "the name its graph and any note on it go by" as a garden path and parsed it twice.
   - "writes it into the Run file" also surprised me. CONTEXT.md says the Dashboard only exports an edit that the notebook reads.
   - Held me: a reread.

5. Line 403 against line 457.
   - The panel's heading is "Graphs you asked for", but the fieldset legend inside it is "Graph requests" (`field.label`).
   - Two names for one list in one box. I wondered whether they were two different things.
   - Held me: a moment.

6. Lines 3604 and 137, `` `${path} item ${index + 1}` `` fed into `note_stays`.
   - Removing a request the check refuses prints "Removed graphs item 2. Any Analyst note under that id stays in notes.md...". "graphs item 2" is not an id, so "that id" points at nothing.
   - The list line at 3611, "graphs item 1: its id shows once the check passes it.", doesn't say which check. I took it to be the problems list at the top.
   - Held me: a reread.

7. Line 137, "stays in notes.md".
   - I didn't know where notes.md lives or that notes are kept by id. I looked up **Analyst note** in CONTEXT.md (a stop). It doesn't say where the file is.
   - Held me: a moment.

8. Line 3530, `'The columns show once a Clean dataset\'s columns.json is read above.'`
   - "above" means the Clean datasets panel elsewhere on the page. "columns.json" is a file name I had never been told to find.
   - Held me: a moment.

9. The default pick on the example, from `graphColumns` and `keepKindAmong`.
   - y defaults to the first column. On the example that is `order_id` (`example.py` line 202), so the panel opens offering "Bar chart" of order ids, already selected.
   - I wondered whether the Toolbox meant this as a suggestion.
   - Held me: a moment.

10. The kind purpose shown beside "Binned scatter": "How a measure spreads across another: the second cut into bins of about equal rows, and the first's median and 5th to 95th percentile in each."
    - I had to map "first/second" onto y/x myself.
    - "Weekly line ... one line for each level of a group" made me think a group was required. It is optional: the select defaults to None.
    - Held me: a reread.

11. The ids shown in the list.
    - Examples from the tests: `graph:weekly_line-order_value-by-order_date-by-channel-validation` and `graph:calibration-calibration-late-logit`.
    - In the first, two "by"s don't tell me which is the x and which is the group. The second repeats a word.
    - Held me: a reread.

12. Line 3519, `'Run table'` select by title.
    - Fine as a label. But nothing says why only two tables can appear (calibration and node effects), while the ticket names five kinds.
    - Held me: a moment.

13. Module docstring, lines 34–41.
    - "a request picked from the Clean datasets' columns read": "read" trails at the end, so I reread it.
    - "lists it by its Artifact id, computed from the rule data's `request_id` as `graph_menu.request_of` computes it": an internal detail for a user.
    - "one past the most a Report draws is added": "the most" as a noun with no number given.
    - Held me: a reread.

14. Line 5473, the `graph_requests_data` docstring, which is public.
    - "What the "Graphs you asked for" panel embeds beyond the Graph menu `rules.json` holds" is a garden path.
    - "the Graph menu type the check reads each type of a column index as": I don't know what a column index is.
    - Held me: stuck, though a user rarely needs this function.

15. Lines 31–32, `warns of. The models` / `not offered are in a closed list`.
    - The reflow left a short line in mid-sentence. `help()` shows it as a break.
    - Held me: a moment.

16. Warnings stay on screen after I change the pick.
    - Ticket comment: "the panel's warnings stay until the next Add or Remove".
    - An "is asked for already" line stayed under a different pick, so I thought the new pick was a duplicate too.
    - Held me: a moment.

## Sentences that claim more than they show

- Line 404: "Add writes it into the Run file with its id". This claims an action the page doesn't take. It edits the page's copy of the Run file and exports an edit, which the notebook reads.
- The Effects dot plot purpose, now shown beside its radio: "Each Node's estimated change in the Target under each Causal graph, from the run's table of effects." This is causal wording. "Under each Causal graph" is the only hedge, and the guide's "If the drawn graph is right" caveat isn't nearby. Borderline.

Nothing in this diff says "significant" or claims a cause from data beyond that.

## The three costliest stops

1. Stop 1: the y/x placement. The histogram's measure is labelled "Vertical axis (y)", kinds only appear after the right y/x pick, and the no-kind-fits sentence points away to the guide.
2. Stop 3: the run-table note sends you to the take-away while you are in it. It can't do otherwise until `run.py` carries `run_tables`.
3. Stop 2: the parts radios and kind radios have no headings, and the Confirmation explanation is gone.
