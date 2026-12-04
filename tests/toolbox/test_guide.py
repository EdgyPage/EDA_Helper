"""The Statistics guide's Toolbox side, `eda_helper/guide.py`: `eh.guide()` prints where the
page is, and the entries a Report uses are copied from the page that ships.

These read the committed `eda_helper/guide.html`, which `tools/build_guide.py` builds; its
build is tested in `tests/repo/test_build_guide.py`.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import eda_helper as eh
import offline_policy
from eda_helper import page
from eda_helper.guide import PAGE, anchor_of, entries_of


def test_guide_prints_where_the_page_is(capsys: pytest.CaptureFixture[str]) -> None:
    eh.guide()

    printed = capsys.readouterr().out
    assert str(PAGE) in printed
    assert PAGE == Path(eh.__file__).with_name("guide.html")
    assert PAGE.is_file()


def test_an_entry_s_anchor_is_its_name_after_guide() -> None:
    assert anchor_of("welch-t") == "guide-welch-t"


def test_entries_are_copied_whole_from_the_page_in_the_order_asked() -> None:
    copied = entries_of(["vif", "the-split"])

    assert [re.match(r'<section id="([^"]+)">', entry).group(1) for entry in copied] == [
        "guide-vif", "guide-the-split"]
    for entry in copied:
        assert entry.endswith("</section>")
        assert entry.count("<section") == 1
        assert entry in PAGE.read_text(encoding="utf-8")


def test_an_entry_the_page_lacks_is_a_value_error_naming_it() -> None:
    with pytest.raises(ValueError, match="no-such-method"):
        entries_of(["vif", "no-such-method"])


def test_the_shipped_page_passes_the_page_checks_and_reaches_nothing() -> None:
    shown = PAGE.read_text(encoding="utf-8")

    assert page.problems_in_page(shown) == []
    assert offline_policy.external_references(shown) == []


def test_every_link_on_the_shipped_page_resolves_to_an_anchor_on_it() -> None:
    shown = PAGE.read_text(encoding="utf-8")

    ids = set(re.findall(r'id="([^"]+)"', shown))
    assert [link for link in re.findall(r'href="#([^"]+)"', shown) if link not in ids] == []
