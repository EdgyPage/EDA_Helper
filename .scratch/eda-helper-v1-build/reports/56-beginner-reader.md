# Beginner reader: ticket 56, the Run file and runner fixes

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read the user-facing text ticket
56 changed (its working tree before commit): the `batch_folders` rename, a Target's `units`
(the Dashboard field, its refusal, Copilot file 02's R3, explore's Report), `accept_all`'s
printout, the Split's balance-rule warning, the deleted-caches line, the Study overview's
introduction, the Primary legend, the explore Run plan and the Lineage's "transformed". Advisory
only. "Fixed" or "Answered" after each stop is ticket 56's reply.

## Stops

1. **Stuck: the Primary legend doesn't match which claims are primary** (`report.py`, the
   Summary's legend; `records.py`, Claim). The legend now says what the glossary says: a Primary
   claim is about a declared hypothesis, or the Confirmation part's check of one. But
   `steps_explore.py` still marks each chosen model's Confirmation score primary, whether or not
   any hypothesis exists, and its module docstring says those scores "answer the Objective".
   **Answered:** the legend follows the glossary (Q27); the model-score claim is in
   `steps_explore.py`, which this ticket holds for units only. Left for the user to decide.
2. **Stuck: units are promised for "the Report" in every Workflow** (the Dashboard's help,
   `run_file.py`'s docstring). Only explore writes them; effects and periods keep their own
   fallback wording. **Fixed:** both now say explore's Report; effects and periods are hand-ons
   to tickets 58 and 59.
3. **Reread: "units" beside the glossary's Unit** (the Dashboard label "Units", R3 near the
   floors' `"units": 5`). **Fixed:** the Dashboard's label is now "Measured in"; the key stays
   `units`, as the ticket names it.
4. **Stuck: the deleted-caches line** (`run.py`): "which no Clean dataset needs: each is copied
   whole" left "each" unclear, and overclaimed. **Fixed:** "the columns read before under other
   Decisions. A Clean dataset keeps its own copy of its columns, and a run that needs these
   reads them again."
5. **Reread: "fails its own check"** (`accept_all`'s printout): a warning isn't a failure.
   **Fixed:** "Skipped, since each carries a warning or a refusal, and left open for your
   Decision."
6. **A moment: what is a "draw"?** (the Split's warning). **Fixed:** "None of the Split's N
   draws (each a try at dividing the rows) met the balance rule".
7. **Reread: the explore Run plan drops Period sections silently** (`run_plan.py`'s docstring
   cites the ticket). **Answered:** the explore Run plan simply offers no such section, as the
   ticket decides; its Period columns are still checked.
8. **A moment: R3's "and `units` if named"** (Copilot file 02) shows no example. **Answered:**
   the file is 8,987 of its 9,000 characters; the Copilot evaluation round due before export
   will show whether Copilot needs one.
9. **A moment: why use Batch folders?** (the Dashboard's help). **Answered:** the help says what
   they are; why is the prepare Workflow's to say, unchanged here.
10. **A moment: "left as it was" and "used as it was read"** (`report.py`, the Lineage labels)
    read as the same thing until the reason. **Answered:** unchanged by this ticket; left for
    the user.

## Costliest three

1. Stop 1, the Primary legend against explore's model-score claim.
2. Stop 2, units promised beyond explore.
3. Stop 4, the deleted-caches line.
