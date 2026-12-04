# Beginner reader: ticket 41, explore's steps

2026-12-04, `.claude/agents/beginner-reader.md` on Opus, reading `eda_helper/steps_explore.py`
as first written (uncommitted): the module docstring, every refusal, every Artifact title and
caption, every claim and Lineage reason, the week-chart constants, and the Lead sentences as
`wording.py` fills them with explore's misses. It advises only; what changed is in the
ticket's Comments. (The agent can't write files; this is its report as it returned it,
shortened.)

## Stops, most costly first

1. **Stuck.** Which step shows the Leads depends on the years of history (step 7 under three
   years, step 8 with three or more), and nothing said why three years.
2. **A reread.** The Lead sentence as explore filled it: "90th-percentile error 41.2
   (order_value) here, against 18.5 (order_value) overall)": parentheses inside parentheses,
   a column's name standing for a unit, `{:,.3g}` writing 1234.5 as "1.23e+03", and a yes/no
   Target's miss as "0.312 (late)".
3. **A reread.** `VIF_CAPTION`'s "one of the group is proposed for dropping" (which group?)
   and `CONDITION_CAPTION`'s "nearly cancels out".

Other stops, each a moment or a reread: the module docstring's "the runner's pieces",
`split_left_out` and "buffers", "the suite's tables", whether `one_proportion:<Target>:<share>`
takes 0.3 or 30, `<row>` in `model:<target>:<row>`, where a hypothesis is declared; the
comment's "the build's lead", which clashes with the glossary's Lead; "fits of its kind" in the
distribution fits' caption; "each measured as its two types call for"; "HC3 standard errors";
"a candidate for a combination in the Run file's combinations"; "skill against the baseline
0.123" with no scale; "opened once for late (1 opening)"; the date refusal reading "Offer the
Predictors prepare made from it instead: none was made; propose them in prepare"; "The
Objective has no Target named 'x'." with no next step; "names a, b, which isn't offered"; and
"Decide again with a list of them" without saying how.

## Sentences read as claiming more than their numbers show

- The Lead sentence's "No column we have explains the gap", "every model misses by more" and
  "the data checks are clean" (`wording.py`'s fixed wording, v1-25 Q77).
- `CONDITION_CAPTION`: "their coefficients can't be told apart".
- "parts drawn alike hold it alike", read as saying they do before the table is read.
- "a found Segment's gap shrinks on fresh rows", stated as always true.
- The Confirmation claim's "skill against the baseline 0.123", a size with no scale.
- The named tests' claim, which gave the effect with no interval.
