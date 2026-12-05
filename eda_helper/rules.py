"""The one reader of the shared rule data, `rules.json` beside this file, which the Dashboard's
script reads too, so Python and the page hold the same field lists, limits and sentences.

The Dashboard checks a Run file, a Causal graph and a Run plan's shape in the browser, by the
same rules the Toolbox's Python holds. The rules' logic is written twice, once in Python and
once in the page's script, and tests hold the two to the same answers; the data the rules
read is written once, here. `rules.json` is one JSON object of sections, each named for the
module whose rules it holds: `run_file` (the Run file's sections and keys in their order, the
values each option may take, the least whole number each option takes, the patterns of a
version's name, a Cleaning script's name and a date, the examples its sentences give, and its
check's sentences), `graph` (a Causal graph's keys, its version name and the sentences of its
check and its file's reader) and `run_plan` (the Workflows that make a Run plan, what each
kind of section makes, its table's counts, and the sentences of the checks a Run file alone
allows). A later section is added under its own name.

A sentence is written with a placeholder in braces for each value it names, such as
`{label}: needs a list, even of one`, and a brace written twice where the sentence shows one;
`sentence_of` fills it, and the page's script fills it the same way.
"""

from __future__ import annotations

import json

from .paths import TOOLBOX_FOLDER

# The shared rule data's file, in the Toolbox's folder.
RULES_FILE = "rules.json"
# The shared rule data, by section, read once.
RULES: dict[str, dict[str, object]] = json.loads(
    (TOOLBOX_FOLDER / RULES_FILE).read_text(encoding="utf-8"))


def sentence_of(section: str, name: str, /, **values: object) -> str:
    """The sentence `name` of the shared rule data's `section`, such as "run_file", each
    placeholder in it filled from `values`: `sentence_of("run_file", "listed_twice",
    label="suite.add", name="lasso")` is 'suite.add: "lasso" is listed more than once.'.
    `section` and `name` are given by place, so a sentence may name a value `name` too. A
    sentence the section doesn't hold, or a value it names that isn't given, is a ValueError:
    the calling code is wrong, not the person's input."""
    sentences = RULES[section]["sentences"]
    if name not in sentences:
        raise ValueError(f'The rule data\'s {section} section holds no sentence "{name}".')
    try:
        return sentences[name].format(**values)
    except KeyError as missing:
        raise ValueError(f'The sentence "{name}" of {section} needs the value {missing}, '
                         "which wasn't given.") from None
