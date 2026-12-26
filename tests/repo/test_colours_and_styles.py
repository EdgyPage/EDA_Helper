"""Colours and styles only through the colour table (docs/agents/standards.md, the HTML part).

A page's colours are written once, in the colour table `text.COLOURS` (which pages read as
`page.COLOURS`), and its CSS names each as `var(--name)`. This test reads the source of every
Toolbox file and of `tools/build_guide.py`, which builds the Statistics guide, and refuses, in
any text the code holds (its string literals, docstrings left out):

- a colour: a hex colour (`#d55e00`), a colour function (`rgb(...)`, `hsl(...)` and the like),
  or a colour name (`red`) given to a colour property, attribute or keyword;
- a `style=` attribute: a look is a class and a CSS rule;
- a script writing `element.style` for anything but `.left` and `.top`, the position a
  script works out in px.

The colour table itself is the one place left out. `page.problems_in_page` holds the same
rules on each built page; this test holds them on the code, before any page is built.
`tools/claude_usage.py` is left out by name: it keeps its own palette for the dev-only usage
report, which never ships, so the test reads `tools/build_guide.py` alone of `tools/`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# The one tool that builds a page that ships; tools/claude_usage.py is left out by name.
TOOLS_READ = ("tools/build_guide.py",)
LEFT_OUT = ("tools/claude_usage.py",)
# The name of the colour table: the one place a colour is written.
COLOUR_TABLE = "COLOURS"

# The CSS colour names, as a colour property, attribute or keyword may take them.
COLOUR_NAMES = frozenset({
    "aliceblue", "antiquewhite", "aqua", "aquamarine", "azure", "beige", "bisque", "black",
    "blanchedalmond", "blue", "blueviolet", "brown", "burlywood", "cadetblue", "chartreuse",
    "chocolate", "coral", "cornflowerblue", "cornsilk", "crimson", "cyan", "darkblue",
    "darkcyan", "darkgoldenrod", "darkgray", "darkgreen", "darkgrey", "darkkhaki",
    "darkmagenta", "darkolivegreen", "darkorange", "darkorchid", "darkred", "darksalmon",
    "darkseagreen", "darkslateblue", "darkslategray", "darkslategrey", "darkturquoise",
    "darkviolet", "deeppink", "deepskyblue", "dimgray", "dimgrey", "dodgerblue", "firebrick",
    "floralwhite", "forestgreen", "fuchsia", "gainsboro", "ghostwhite", "gold", "goldenrod",
    "gray", "green", "greenyellow", "grey", "honeydew", "hotpink", "indianred", "indigo",
    "ivory", "khaki", "lavender", "lavenderblush", "lawngreen", "lemonchiffon", "lightblue",
    "lightcoral", "lightcyan", "lightgoldenrodyellow", "lightgray", "lightgreen", "lightgrey",
    "lightpink", "lightsalmon", "lightseagreen", "lightskyblue", "lightslategray",
    "lightslategrey", "lightsteelblue", "lightyellow", "lime", "limegreen", "linen", "magenta",
    "maroon", "mediumaquamarine", "mediumblue", "mediumorchid", "mediumpurple",
    "mediumseagreen", "mediumslateblue", "mediumspringgreen", "mediumturquoise",
    "mediumvioletred", "midnightblue", "mintcream", "mistyrose", "moccasin", "navajowhite",
    "navy", "oldlace", "olive", "olivedrab", "orange", "orangered", "orchid", "palegoldenrod",
    "palegreen", "paleturquoise", "palevioletred", "papayawhip", "peachpuff", "peru", "pink",
    "plum", "powderblue", "purple", "rebeccapurple", "red", "rosybrown", "royalblue",
    "saddlebrown", "salmon", "sandybrown", "seagreen", "seashell", "sienna", "silver",
    "skyblue", "slateblue", "slategray", "slategrey", "snow", "springgreen", "steelblue", "tan",
    "teal", "thistle", "tomato", "turquoise", "violet", "wheat", "white", "whitesmoke",
    "yellow", "yellowgreen"
})

HEX_COLOUR = re.compile(r"(?<![&\w])#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b")
COLOUR_FUNCTION = re.compile(r"\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(",
                             re.IGNORECASE)
# What may be given a colour: a CSS property (`fill: red`), a markup attribute
# (`fill="red"`) or a keyword (`color='red'`), and the words of the value it is given.
COLOUR_SETTING = re.compile(
    r"\b(?:color|colour|fill|stroke|background(?:-color)?|border(?:-\w+)*|outline(?:-color)?"
    r"|box-shadow|text-shadow|stop-color|flood-color|lighting-color|caret-color"
    r"|accent-color|text-decoration-color|column-rule(?:-color)?|bgcolor|facecolor"
    r"|edgecolor)\s*[:=]\s*[\"']?([^;\"'>}]*)",
    re.IGNORECASE)
WORD = re.compile(r"[a-zA-Z]+")
# A style= attribute as markup writes it: followed by its value, quoted or not, or ending a
# literal part of an f-string whose value follows; and a script setting it as an attribute.
# Prose naming the rule ("a style= attribute", as page.problems_in_page's own message says)
# is not one.
STYLE_ATTRIBUTE = re.compile(
    r"\bstyle\s*=(?=\s*[\"']|\s*$)|\bstyle=(?=\w)|setAttribute\(\s*[\"']style", re.IGNORECASE)
# A script reaching element.style for anything but its position: .style.color = ...,
# .style = ..., .style.cssText, .style.setProperty(...), .style['color']. A regular
# expression that looks for one (`\.style\.`, in page.py's own check) is not one.
STYLE_WRITE = re.compile(r"\.style\s*(?:\.(?!(?:left|top)\b)\w+|\[|=(?!=))")


def docstring_nodes(tree: ast.Module) -> set[int]:
    """The ids of every docstring's node in `tree`: a module's, a class's and a function's."""
    nodes = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
            continue
        if ast.get_docstring(node, clean=False) is not None:
            nodes.add(id(node.body[0].value))
    return nodes


def colour_table_nodes(tree: ast.Module) -> set[int]:
    """The ids of every node inside a top-level assignment to the colour table."""
    nodes = set()
    for statement in tree.body:
        if isinstance(statement, ast.Assign):
            targets = statement.targets
        elif isinstance(statement, ast.AnnAssign):
            targets = [statement.target]
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == COLOUR_TABLE
               for target in targets):
            nodes |= {id(node) for node in ast.walk(statement)}
    return nodes


def texts_in(source: str) -> list[tuple[int, str]]:
    """Each string literal in `source`, with its line: an f-string's literal parts each count
    as one, and docstrings and the colour table are left out."""
    tree = ast.parse(source)
    left_out = docstring_nodes(tree) | colour_table_nodes(tree)
    texts = []
    for node in ast.walk(tree):
        is_text = isinstance(node, ast.Constant) and isinstance(node.value, str)
        if is_text and id(node) not in left_out:
            texts.append((node.lineno, node.value))
    return texts


def problems_in_text(text: str) -> list[str]:
    """Each colour, `style=` attribute or `element.style` write in one string literal."""
    problems = []
    for match in HEX_COLOUR.finditer(text):
        problems.append(f"a hex colour, {match.group()}")
    for match in COLOUR_FUNCTION.finditer(text):
        problems.append(f"a colour function, {match.group()}")
    for match in COLOUR_SETTING.finditer(text):
        for word in WORD.findall(match.group(1)):
            if word.lower() in COLOUR_NAMES:
                problems.append(f"a colour name, {match.group().strip()}")
    for match in STYLE_ATTRIBUTE.finditer(text):
        problems.append(f"a style= attribute, {match.group()}")
    for match in STYLE_WRITE.finditer(text):
        problems.append(f"a script writing element.style, {match.group()}")
    return problems


def problems_in_source(source: str, name: str) -> list[str]:
    """Each colour or style the Python `source` of the file `name` writes outside the colour
    table, as a sentence naming the file, the line and what was found."""
    problems = []
    for line, text in texts_in(source):
        for problem in problems_in_text(text):
            problems.append(f"{name}:{line}: {problem}; name a colour token from page.COLOURS "
                            f"as var(--name) in CSS, and give a look by a class")
    return problems


def files_read() -> list[str]:
    """The files the test reads, as paths from the repo's top: every Toolbox file and the
    guide's builder."""
    toolbox = sorted(path.relative_to(ROOT).as_posix()
                     for path in (ROOT / "eda_helper").rglob("*.py"))
    return [*toolbox, *TOOLS_READ]


def test_no_colour_or_style_outside_the_colour_table() -> None:
    problems = []
    for name in files_read():
        problems += problems_in_source((ROOT / name).read_text(encoding="utf-8"), name)
    assert problems == []


def test_one_toolbox_file_holds_the_colour_table() -> None:
    holders = [name for name in files_read()
               if colour_table_nodes(ast.parse((ROOT / name).read_text(encoding="utf-8")))]
    assert holders == ["eda_helper/text.py"]


def test_the_usage_report_is_left_out_by_name() -> None:
    # Its palette is a colour table of its own, a second one the test would refuse.
    usage = (ROOT / LEFT_OUT[0]).read_text(encoding="utf-8")
    assert colour_table_nodes(ast.parse(usage))
    assert not set(LEFT_OUT) & set(files_read())


PLANTED = {
    "a hex colour": 'PLANTED = "<rect class=\\"bar\\" fill=\\"#ff0000\\"/>"',
    "a short hex colour in CSS": 'PLANTED = ".bar{fill:#f00}"',
    "rgb()": 'PLANTED = ".bar{fill:rgb(255, 0, 0)}"',
    "a colour name in CSS": 'PLANTED = ".bar{stroke: red}"',
    "a colour name as an attribute": "PLANTED = '<line class=\"edge\" stroke=\"navy\"/>'",
    "style=": "PLANTED = '<p style=\"margin:0\">A note</p>'",
    "style= in an f-string": "PLANTED = f'<p style={1}>A note</p>'",
    "style= unquoted": "PLANTED = '<p style=margin:0>A note</p>'",
    "a script setting style as an attribute": "PLANTED = \"box.setAttribute('style', s);\"",
    "a script setting a colour": 'PLANTED = "box.style.color = \'#333\';"',
    "a script setting a width": 'PLANTED = "box.style.width = width + \'px\';"',
    "a colour in an f-string": 'PLANTED = f"<circle r=\\"{3}\\" fill=\\"teal\\"/>"',
}


@pytest.mark.parametrize("name", ["eda_helper/page.py", "eda_helper/charts_findings.py",
                                  "tools/build_guide.py"])
@pytest.mark.parametrize("kind", list(PLANTED))
def test_a_planted_colour_or_style_is_found(name: str, kind: str) -> None:
    source = (ROOT / name).read_text(encoding="utf-8")
    planted = f"{source}\n{PLANTED[kind]}\n"
    assert problems_in_source(source, name) == []
    assert len(problems_in_source(planted, name)) >= 1


def test_a_second_colour_table_is_found() -> None:
    source = (ROOT / "eda_helper/charts_findings.py").read_text(encoding="utf-8")
    planted = source + '\nCOLOURS = {"text": "#000000"}\n'
    assert colour_table_nodes(ast.parse(planted))


def test_a_scripts_position_comments_and_docstrings_are_allowed() -> None:
    source = '''
def f() -> str:
    """A docstring may say style= and name #f00 or rgb(1, 2, 3) as an example."""
    # A comment may too: fill="#f00".
    return "box.style.left = left + 'px'; box.style.top = top + 'px';"
'''
    assert problems_in_source(source, "eda_helper/planted.py") == []


def test_words_that_are_not_colours_are_allowed() -> None:
    source = ('A = ".edge{fill:none;stroke:var(--edge);stroke-width:1.5}"\n'
              'B = "<a href=\\"#decisions\\">The Decisions</a>; see #1 and &#8722;"\n'
              'C = "border-bottom:1px solid var(--rule)"\n'
              'D = f"A style= attribute, where a class should be: {D}"\n'
              'E = r"\\.style\\.(?:color|fill)\\w*\\s*="\n')
    assert problems_in_source(source, "eda_helper/planted.py") == []
