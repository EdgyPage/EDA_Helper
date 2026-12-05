# Beginner reader: build ticket 57

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read what ticket 57 changed that
a user sees: the README template's Steps 4, 16 and 20 and its periods and effects paragraphs,
each Workflow notebook's step 2 rules and self-check (`eda_helper/notebooks.py`), and the
example Study's docstrings (`eda_helper/example.py`). Advisory only. "Fixed" after a point is
ticket 57's reply; the rest is answered in the ticket's Comments.

## What matched

- The README's Step 16 rules and the notebook's step 2 rules match `apply_edit`: the same edit
  applied a second time hits the `base_hash` refusal ("run.json has changed since the Dashboard
  opened it"); "changes nothing" prints only when the edit equals the current Run file.
- Step 4, `example_study`'s docstring and the module docstring all describe the staffing alike:
  one row per order, `order_id`, `date`, `site`, `staff_scheduled`, `staff_absent`.
- "Unit key" is defined before the effects paragraph uses it; the Dashboard's graph panel has a
  Unit key field.
- Step 20's Partial sentence matches the walk: every example Lead begins "Partial Lead".
- In effects the new self-check line holds: its graph search step is not marked ◆ and makes a
  Proposal the run doesn't wait on.

## Plain errors

1. README Steps 20 and 21 and its self-check say three model Proposals stay open, from a step
   that doesn't wait; with ticket 59's uncommitted Q8 in the working tree, explore's models step
   is marked ◆, so the run waits for them. Whichever lands second rewrites Steps 19 to 21, the
   self-check line and `MODELS_LEFT_OPEN` in `tests/repo/test_readme.py`. (Hand-on in the
   ticket.)
2. With Q8, no explore step that makes Proposals is unmarked, so the self-check's "a step not
   marked ◆" clause has no case in explore, and a test comment named explore's models as its
   example. Fixed: the comment no longer does; the clause stays for effects and is true either
   way.

## Stops

1. Step 16 and notebook step 2, "and this cell printed `Applied.` before": stuck. A re-run
   replaces a cell's output, so the earlier `Applied.` is gone, and the refusal itself says to
   redo the edit. Fixed: the rule now says to open `run.json` and look whether it already holds
   the edit's values.
2. The periods paragraph, "only when it keeps a Period": "keeps" undefined; the module docstring
   says the staffing's busy weeks are "for the periods Workflow to find". A reread. Fixed:
   "a Period it keeps, one that passes its test". The docstring's phrase is the example's
   intent, kept as the user's decision leaves the Periods as they are.
3. `example.py`, "would give an order any site's staff": a random site or all mixed? A reread.
   Fixed: "another site's staff".
4. Step 4, "named by its `order_id`": unusual; and why staff per day repeats on each order row.
   A moment. Fixed: "each row naming its order by `order_id`". The repeat is what keying by
   the Unit key costs (ticket's Comments).
5. The effects notebook's step 1 didn't say to attach a Node's Unit key, which the README now
   does. A moment. Fixed: "and its Unit key where the dataset has one".
6. Step 20, "a Lead's gap": "gap" unused elsewhere in the README. A moment. Fixed: "extra
   miss".

No sentence in the changed text claims more than its numbers show.
