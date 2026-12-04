# <Name of the method or idea>

<!--
The template every Statistics guide entry copies (v1-29 Q118, Q120). One Markdown file per
entry in docs/guide/, named for its anchor: `welch-t.md` is shown at `#guide-welch-t`.
tools/build_guide.py (build ticket 25) builds eda_helper/guide.html from these files, and
supports only the Markdown this template uses: headings, paragraphs, lists, `code` and
**bold**. Write for a reader at Six Sigma Green Belt level, in the glossary's words
(CONTEXT.md), and never in the banned wording (eda_helper/wording.py). Explain more the further
an idea lies past Green Belt. Replace every <...>; delete this comment.
-->

Level: <Green Belt | Black Belt | Beyond>
Kind: <Method | Idea>
Runs as: <for a Method, its suite-table row, such as `suite_tests: welch_t`, or, with no row,
its function, such as `collinearity.vif` (gap G5); for an Idea, "an Idea">
Source checked: <yes | no>

## What it is

<One paragraph, in Green Belt words: what it measures or does, and the question it answers.>

## When the Toolbox runs or proposes it

<Which Workflow and step runs it, for which Target and Predictor types; whether it always
runs, is proposed for a Decision, or runs only when named in the Run file.>

## What it assumes, and how the Toolbox checks

<Each assumption, how the Toolbox checks it, and what it does when the assumption fails:
which test runs instead, or why the claim is shown greyed.>

## Its effect size, and how to read it

<The effect size the Report gives, in business units first and standardized second, never
labelled small, medium or large. A worked example in business units, such as: "Revenue at
the south site is $18 higher a day (95% interval $9.50 to $26.50, n = 1,200)".>

## What it can't tell you

<What a reader must not conclude from it: cause where it shows association, a model's quality
from the data it was chosen on, and the like.>

## Going further

<Only for an entry past Green Belt, growing with the distance: the idea behind it, its
formula where it helps, and how it relates to what a Green Belt knows.>

## Sources

<Each source the entry relies on, with what it supports. "Source checked: yes" above only
when every source here was read first-hand; a second-hand source keeps it at "no", and the
export refuses a main whose guide holds a "no".>
