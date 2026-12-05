# The tests that hold the standards

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 02, 03

## Question

Which standards does a test hold, and how does each test tell? Settle: the colour test (what counts as a colour, where the one table lives, the stray ones 02 found); the `style=` test; the layer rule in `tools/toolbox_registry.py` (the layers, and what each may import); the row-loop rule (which forms a test can see, such as `iterrows`, `itertuples`, `apply(axis=1)` and loops over a column's values, and which stay the reviewer's); the graph-completeness test of Q15 (a title, axis titles with units, a legend at two series, a Source line). Each rule not a test stays in `standards.md` for the reviewer, marked so.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good").

### Q1 - Colours and `style=`: what the test reads

(b), and keep (a). A source test reads `eda_helper/*.py` and `tools/build_guide.py` and
refuses a colour or `style=` anywhere but the `COLOURS` table. The one allowed `element.style`
write stays a position in px (`page.py:191-192`); the test allows `.style.left` and `.style.top`
only. `tools/claude_usage.py` is dev-only and never ships, so the test leaves it out by name.

### Q2 - Layers and the cycle

Yes. Add a `LAYERS` table to `tools/toolbox_registry.py`: L0 foundation, L1 storage and
reading, L2 statistics, L3 pages and graphs, L4 steps, L5 Workflow Reports, L6 running and the
Study. A module may import its own layer or any lower one, never a higher one. A second test
refuses any import cycle. Fixes:
- move `number_text`, `MINUS` and `tokens_css` from `page` down into a new L0 `text` module,
  which `page` re-exports;
- move `artifact_of` and `CHECK_METHOD` out of `run_plan` into `artifacts`;
- move the Study's folder names and `next_version_name` into ticket 03's `paths.py` (L1), which
  closes the cycle.

No list of known breaks.

### Q3 - The row-loop test

The test refuses these everywhere in the Toolbox: `.iterrows()`, `apply(axis=1)`,
`applymap`/`DataFrame.map`, `np.vectorize`, `np.frompyfunc`, `Series.map(callable)`, and a
comprehension directly over a Series or a column. `.itertuples()` is allowed only in `page.py`
and the two chart modules, which step over summary tables. Fix the four `iterrows` and
`read.py:299`. These stay with the reviewer, written in `standards.md` as the reviewer's:
`.str` on every value (`column_types.py`), a loop over distinct values that could be rows, and
`.tolist()` feeding a loop.

### Q4 - Graph completeness: how the test tells

(b). `Chart` becomes `@dataclass(frozen=True)`, with fields a chart can't be built without.
`report.add_figure` refuses a Chart whose `source_line` is empty, or which has two or more
series and no legend. The test then builds every chart kind of the Graph menu and every fixed
graph of the four Workflows' Reports, and checks that each SVG has a `<title>`, both axis
titles, a `<desc>` equal to the Source line, and a legend at two or more series.
