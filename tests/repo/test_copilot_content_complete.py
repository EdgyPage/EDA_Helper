"""The Copilot files hold all their teaching: what was cut to fit 9,000 characters is back, and
a file that overflows splits into another file that 00 routes to (0.4 build ticket 39).

The 9,000-character limit keeps a file small enough to edit and take in at once; it is never a
budget to cut teaching against. Each item below was cut, or left out after a reader asked for
it, to fit the limit; the test finds it in whichever Copilot file now teaches it, so a split
may move it. Files are counted from the folder, never from a number written down.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COPILOT = ROOT / "copilot"
FILES = sorted(COPILOT.glob("*.md"))
# The files the folder held before this ticket; any other is a file a split made.
BEFORE_THE_SPLITS = ("00-start-here.md", "01-studies-and-runs.md", "02-writing-a-run-file.md",
                     "03-a-cleaning-script.md", "04-answering-proposals.md",
                     "05-reading-a-report.md", "06-the-causal-graph.md",
                     "07-fixing-a-refusal.md", "08-choosing-models.md",
                     "09-graphs-and-notes.md", "10-a-run-s-models-afterwards.md",
                     "11-describe-and-comparing-runs.md", "12-an-experiment-run.md",
                     "13-a-forecast-run.md")
# A Copilot file's name: its id, two digits, then its topic. A split adds numbers after 13,
# the scheme `tools/copilot_eval.py` reads, never lettered parts (`05a`).
FILE_NAME = re.compile(r"^(\d\d)-[a-z0-9-]+\.md$")
BLOCK = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
# An Index row of 00: `| P8 | "words", ... | 08 |`, its id and the files it loads.
INDEX_ROW = re.compile(r"^\| (P\d+) \|.*\|([^|]*)\|[ \t]*$", re.MULTILINE)
# The files 00's Rules split into (R1 to R7, R10 on): loaded beside 00, never by an Index line,
# and named in 00's Steps. The second lists every file too.
THE_FILES = COPILOT / "40-the-files-and-more-rules.md"
ROUTING_RULES = (COPILOT / "24-when-two-index-lines-fit.md", THE_FILES)
RULE = re.compile(r"^- \*\*(R\d+)\*\*(.*?)(?=^- \*\*|^#|\Z)", re.MULTILINE | re.DOTALL)


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def file_id(path: Path) -> str:
    found = FILE_NAME.match(path.name)
    assert found, path.name
    return found.group(1)


def start_here_text() -> str:
    return text_of(COPILOT / "00-start-here.md")


def rules_text() -> str:
    """00's text and that of its Rules, which a person loads beside 00."""
    return "\n".join([start_here_text(), *map(text_of, ROUTING_RULES)])


def sections_of(text: str, heading: str) -> list[str]:
    """The text under each `## heading...` of `text`, up to the next heading of its level."""
    return [piece.split("\n## ", 1)[0] for piece in text.split(f"\n## {heading}")[1:]]


def passages() -> list[str]:
    """Every Copilot file's paragraphs and bullets, each with its wrapped lines joined."""
    found = []
    for path in FILES:
        pieces = re.split(r"\n\s*\n|\n(?=- |\d+\. )", text_of(path))
        found += [" ".join(piece.split()) for piece in pieces]
    return found


def has_passage(*words: str, any_of: tuple[str, ...] = ()) -> bool:
    """Whether one passage holds every word of `words`, and one of `any_of` if given."""
    for passage in passages():
        lowered = passage.lower()
        if all(word.lower() in lowered for word in words) and (
                not any_of or any(word.lower() in lowered for word in any_of)):
            return True
    return False


def json_blocks() -> list[str]:
    return [code for path in FILES for found, code in BLOCK.findall(text_of(path))
            if found == "json"]


def worked_patterns() -> list[tuple[str, str]]:
    """Each `### ` subsection of every file: its heading and its body."""
    found = []
    for path in FILES:
        for piece in text_of(path).split("\n### ")[1:]:
            heading, _, body = piece.partition("\n")
            found.append((heading, body.split("\n## ", 1)[0]))
    return found


# --- The folder: one numbering scheme, each file within the limit ---------------------------


def test_each_file_is_named_by_its_id_and_topic() -> None:
    assert [path.name for path in FILES if not FILE_NAME.match(path.name)] == []
    ids = [file_id(path) for path in FILES]
    assert len(ids) == len(set(ids)), ids


def test_the_files_are_numbered_from_00_with_no_gap() -> None:
    # A split takes the next number after the last file's.
    assert [file_id(path) for path in FILES] == [f"{n:02d}" for n in range(len(FILES))]


def test_each_file_after_00_is_loaded_by_an_index_line() -> None:
    loaded = set()
    for row_id, files in INDEX_ROW.findall(start_here_text()):
        loaded |= set(re.findall(r"\b\d\d\b", files))
    for path in FILES[1:]:
        if path not in ROUTING_RULES:
            assert file_id(path) in loaded, path.name


def test_start_here_s_steps_load_its_rules_to_break_a_tie() -> None:
    # 00's Rules are no request's own file: 00's Steps send a person to them when two Index
    # lines fit, and no Index line loads them.
    steps = " ".join(" ".join(sections_of(start_here_text(), "Steps")).split())
    for rules in ROUTING_RULES:
        assert f"`{rules.name}`" in steps
        for row_id, files in INDEX_ROW.findall(start_here_text()):
            assert file_id(rules) not in re.findall(r"\b\d\d\b", files), row_id


def test_each_index_line_loads_a_file_the_folder_holds() -> None:
    ids = {file_id(path) for path in FILES}
    for row_id, files in INDEX_ROW.findall(start_here_text()):
        for named in re.findall(r"\b\d\d\b", files):
            assert named in ids, (row_id, named)


def test_each_index_line_has_its_own_id_numbered_from_one() -> None:
    rows = [row_id for row_id, _ in INDEX_ROW.findall(start_here_text())]
    assert sorted(rows, key=lambda row_id: int(row_id[1:])) == [
        f"P{n}" for n in range(1, len(rows) + 1)]


@pytest.mark.parametrize("path", [path for path in FILES if path.name not in BEFORE_THE_SPLITS],
                         ids=lambda path: path.name)
def test_each_file_a_split_made_has_a_routing_rule_and_is_listed(path: Path) -> None:
    text = text_of(THE_FILES)
    if path not in ROUTING_RULES:
        # The Rules themselves are reached by 00's Steps, not by a rule.
        rules = [" ".join(body.split()) for _, body in RULE.findall(rules_text())]
        assert any(re.search(rf"\b{file_id(path)}\b", rule) for rule in rules), path.name
    assert any(f"`{path.name}`" in files for files in sections_of(text, "The files")), path.name


def test_start_here_counts_the_files_the_folder_holds() -> None:
    words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
             "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
             "seventeen", "eighteen", "nineteen", "twenty", "twenty-one", "twenty-two",
             "twenty-three", "twenty-four", "twenty-five", "twenty-six", "twenty-seven",
             "twenty-eight", "twenty-nine", "thirty", "thirty-one", "thirty-two",
             "thirty-three", "thirty-four", "thirty-five", "thirty-six", "thirty-seven",
             "thirty-eight", "thirty-nine", "forty", "forty-one",
             "forty-two"]
    text = " ".join(start_here_text().split())
    assert f"{words[len(FILES)]} files" in text, len(FILES)


# --- 00: its purpose, its Terms, R9 among the Rules -----------------------------------------


def test_start_here_opens_by_saying_how_to_use_it() -> None:
    # The purpose sentence: find your words in the Index, load the file it names in a new chat,
    # and send your request.
    opening = " ".join(text_of(COPILOT / "00-start-here.md").split("\n## ", 1)[0].split())
    assert "Index" in opening, opening
    assert "new chat" in opening, opening
    assert "request" in opening, opening


@pytest.mark.parametrize("word", ["time-to-event", "detectable difference"])
def test_start_here_s_terms_define_the_words_its_index_uses(word: str) -> None:
    terms = " ".join(" ".join(sections_of(start_here_text(), "Terms")).split())
    assert re.search(rf"\*\*[^*]*{word}[^*]*\*\*", terms, re.IGNORECASE), word


def test_start_here_gives_r9_among_the_rules() -> None:
    rules = [section for section in sections_of(start_here_text(), "Rules")
             if "**R8**" in section]
    assert rules, "no Rules section holds R8"
    assert "- **R9**" in rules[0]


# --- 02: the split and combination examples -------------------------------------------------


def test_a_worked_example_shows_the_split_with_its_method() -> None:
    assert any('"split"' in block and '"method"' in block and '"auto"' in block
               for block in json_blocks())


def test_a_worked_example_shows_a_combination() -> None:
    assert any('"combinations"' in block and '"operation"' in block
               and '"ratio"' in block for block in json_blocks())


# --- 02: what smallest_difference and spread_by hold ----------------------------------------


def test_smallest_difference_says_its_units_for_a_yes_no_target() -> None:
    assert has_passage("`smallest_difference`", "yes/no",
                       any_of=("share", "rate", "percentage point"))


def test_spread_by_says_which_column_it_names() -> None:
    assert has_passage("`spread_by`", "column", any_of=("batch", "shift", "date part"))


# --- 05: the Lead example, AUC's pairs, capability's cases ----------------------------------


def test_a_worked_example_reads_a_lead() -> None:
    assert any("lead" in heading.lower() and "table:leads-" in body
               for heading, body in worked_patterns())


def test_auc_says_which_pairs_it_counts() -> None:
    assert any("AUC" in passage and "pair" in passage and re.search(r"\byes\b", passage)
               and re.search(r"\bno\b", passage) for passage in passages())


def test_capability_teaches_the_percentile_method_for_a_shape_not_normal() -> None:
    assert has_passage("percentile", "normal", any_of=("Cpk", "Ppk", "capability"))


def test_capability_teaches_the_one_sided_case() -> None:
    assert has_passage("one-sided", "Ppk")


# --- 08: the Model library's rows, the time-to-event defaults -------------------------------


def test_the_model_library_s_rows_are_described() -> None:
    # Each row of the Model library page: a model's name, Target types, tier, family, stated
    # cost and settings.
    assert has_passage("row", "tier", "family", "cost", "Target type")


def test_which_default_models_fit_a_time_to_event_target_is_said() -> None:
    assert has_passage("time-to-event", "Kaplan-Meier", "cox", any_of=("always", "default"))


# --- 01 and 02: the Terms 0.4 tightened, 02's Section column, a periods objective ----------


@pytest.mark.parametrize("words", [
    ("**Raw data**", "the Study's `raw/` folder"),
    ("**Workflow notebook**", "that the run is run from"),
    ("**Dashboard**", "a page, opened in a browser,")], ids=lambda words: words[0])
def test_studies_and_runs_gives_the_fuller_terms(words: tuple[str, ...]) -> None:
    terms = " ".join(" ".join(sections_of(text_of(COPILOT / "01-studies-and-runs.md"),
                                          "Terms")).split())
    assert all(word in terms for word in words), words


def test_writing_a_run_file_s_patterns_name_each_row_s_section() -> None:
    patterns = sections_of(text_of(COPILOT / "02-writing-a-run-file.md"), "Patterns")[0]
    assert "| ID | The person says | Section | Copy |" in patterns
    for row in re.findall(r"^\| P\d+ \|.*$", patterns, re.MULTILINE):
        assert re.search(r"\| `[a-z_]+`[^|]*\|[^|]*\|$", row.strip()), row


def test_a_worked_periods_run_gives_its_own_objective() -> None:
    assert any('"periods"' in block and '"objective"' in block and '"question"' in block
               and '"period_columns"' in block for block in json_blocks())
