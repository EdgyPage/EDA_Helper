# Instruction rules: how every doc a person or Copilot follows is written

Ported from SQL-Composer, which took them from Microsoft Learn, "Write effective instructions
for declarative agents" (Microsoft 365 Copilot extensibility), as that repo applied it. They
bind each Copilot file in `copilot/`, the README template, the text cells of each Workflow
notebook, and the Cleaning script template. The code reviewer and the beginner reader read docs
against them.

## The shape of a doc

- **Sections, then steps.** Group what is reference under `##` headings, as bullets, in no
  order. Number only what must be done in order: a workflow. Use one list type per list.
- **A step is atomic and has three parts:** its goal, the action, and the transition, the
  check that says it is done and which step comes next. One action per step: "read the Raw
  data" and "answer the Proposals" are two steps, never one.
- **Decision rules are explicit if/then lines**, one branch per line, covering every case the
  doc's task meets, so no reader blends two branches or picks one by guess: "If a column's
  values all parse as dates, accept the date Proposal. If some don't, open its parse failures
  first."
- **An output contract** fixes what the reply or result holds and in what order: its parts,
  each part's format, and what it leaves out.
- **Examples:** more than one where the task is not simple, each showing a different case or
  edge, such as a Predictor transformed beside one left as it was.
- **Terms defined where they are used:** each word of this repo's own, such as Run file or
  Lead, is defined in the doc, as `CONTEXT.md` defines it, the first time it appears.
- **A final self-check** closes every doc with steps: a short list of checks, each observable
  in the answer ("each Proposal in the Run file has a Decision"), not a wish ("be thorough").

## The wording

- **Say what to do**, in the positive: "keep the column and mark it", not "don't drop the
  column". A prohibition stays only as a hard guardrail, paired with the positive target.
- **Precise verbs:** read, write, name, list, check, ask, save, run; not "handle", "process" or
  "deal with".
- **Literal:** a doc that a model follows starts with a short header saying to follow its
  steps in order, as written, with nothing added.
- **Names in backticks**, such as `eda_helper` and `<study folder>`; the one or two rules
  that matter most in bold.
- **Markdown structure:** `#`, `##` and `###` headings; `-` for bullets, `1.` for steps; no
  list nested more than two levels.
- **What ships names no planning record and no "work computer":** a doc cites no ticket,
  question id (Q57), `v1-<n>` id or other planning record, since its reader has none of them,
  and says "your computer" or "the computer you run the Toolbox on" for the work computer, or,
  for memory, "the 1 GB (2 GB at peak) the Toolbox is built to stay within".

## For Copilot files alone

- Each file is at most 9,000 characters, and stands alone, since a person loads only the files
  the task needs.
- A file a person loads beside others says which others, and once, what each is for.
- A Copilot file may bold each rule's id (**R1**, **A2**) beyond the one or two bold rules, and
  may give its index as a table, since Copilot names the ids it used and a test reads them.
