# The Model library on screen

Type: prototype
Status: open
Release: 0.2
Blocked by: 10, 11

## Question

What does the Model library look like in the Dashboard's suite panel, and in its generated guide page? A rough panel to react to: the table (name, what it's for, Target types, tier, stated cost, guide entry), ticking models, the settings, and what a ticked model the data can't fit shows.

## Comments

- Round 4 (`.scratch/eda-helper-v0.2/round-4.md`), 2026-12-05: the user took every recommendation ("all else as you said"), except Q3.

  **The user changed Q3** (2026-12-05, "q3: don't refuse ever"): the panel never refuses. A model that fits no Target can be ticked, with a warning that it will be skipped and why; a setting outside its range is kept, with a warning naming the range and what the value trades; memory over 600 MB, and over 1 GB, is a warning with the setting to lower, never a refusal. Ticket 11's Answer changes to match (see its Comments). The design below is settled; the ticket resolves once the user has reacted to its throwaway prototype.

### Q1 - What the packet embeds for the table

The shared JSON file holds the Model library's rows: name, title, what it's for (one line),
Target types, tier, its settings with default and range, the reason it is out (out rows only),
and its guide entry's anchor. When `go()` writes the packet, Python adds each model's units and
memory at default settings for each Target at this run's sizes. Where the Study has earlier
runs, it also adds the seconds per unit for the models step. The page shows "about 4 minutes"
or a share of the work, as the Run plan does, and never computes a cost itself.

### Q2 - Ticking: how the panel writes `suite.add`, `suite.only` and `"best"`

(a). They mean different things:
- **"The defaults"**: the always-run models, plus any you tick, which writes `suite.add`.
- **"Only the ticked models"**: writes `suite.only` as a list.
- **"The best 3 per Target from the latest run"**: writes `suite.only: "best"`.

The page refuses ticking a model under "only" that `add` already names, so one model can't be
chosen twice. Ticking a proposed model fits it without waiting for its check, and the panel
says so beside the tick.

### Q3 - A ticked model the data can't fit, and settings beside it

Each row shows, for each Target, "fits" or "doesn't fit: Target is a count". The packet
knows each Target's type.
- A model that fits no Target can't be ticked; the line says why.
- A model that fits some Targets says "fits 2 of 3 Targets" and runs on those it fits.
- Out rows sit in a closed "Not offered" list, each with its reason and what to run instead.
- A ticked model opens its settings beside it, each with its default, range and stated effect
  ("cost × 3"). A value outside the range is refused as it is typed. The memory refusal over
  1 GB stays with the Run plan in Python (11), and the page warns over 600 MB.

### Q4 - The guide page

It is a generated "Model library" page at the top of the Statistics guide, built by
`tools/build_guide.py` from `MODELS`:
- one table of all 26 rows (name, what it's for, Target types, tier, stated cost in big O,
  settings, link to the model's entry);
- the out rows with their reasons.

The existing sources test holds it to `MODELS`, so the guide and the Dashboard can't drift
apart. It has no script, so it reads in place on the work computer.

- 2026-12-05, the prototype: branch `prototype/12-16-dashboard-panels` (commit `32ff25f`, never
  merged), file `prototypes/dashboard-panels.prototype.html`, one offline page with both panels
  and the Run file shown live. Waiting on the user's reaction. Points the build surfaced, for
  that check-in:
  - `MODELS` has 25 rows, not 26.
  - Gradient boosting always runs, so it is never ticked; the prototype adds a Settings button
    so its settings can open.
  - Q1 says the page never works out a cost, but changed settings change the cost and Q3 warns
    over 600 MB, so the page must work one out (from the shared cost functions' data).
  - Refusals left on screen, against "don't refuse ever": ticking under "only" a model `add`
    already names, a duplicate Graph request (ticket 15 refuses it at the check), and Add
    turning off at 50 requests.
  - `gamma` and `negative_binomial` name both a model and a distribution, so writing one into
    `suite.add` fits both.
  - `sample_rows` is set per model, but every model shares one stated sample.
  - Ticket 15 has no id rule for a graph drawn from a run table.
