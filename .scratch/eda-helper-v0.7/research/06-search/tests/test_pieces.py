"""What each piece of the search promises, on small made tables with an answer key."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import cells
import fits
import made
import scan
import score
from columns import Column, joined, raw, relearned, turned
from forms import Form
from model import Base, Model, Term
from search import Rules, searched


def _numbers(n=2000, seed=5601):
    rng = np.random.default_rng(seed)
    table = pd.DataFrame(
        {
            "a": np.exp(rng.normal(size=n) * 0.4),
            "b": np.exp(rng.normal(size=n) * 0.4),
            "c": np.exp(rng.normal(size=n) * 0.4),
        }
    )
    return table, rng


def test_a_score_is_the_loss_a_column_removes():
    table, rng = _numbers()
    X = np.column_stack([np.ones(len(table)), table[["a", "b"]]])
    z = table["c"].to_numpy()
    y = X @ np.array([1.0, 0.5, -0.5]) + 0.3 * z + rng.normal(size=len(table))
    beta = fits.fitted(X, y, False)
    left = fits.Left(X, y, beta, False)
    wide = np.column_stack([X, z])
    removed = (
        fits.lost(X @ beta, y, False).sum()
        - fits.lost(wide @ fits.fitted(wide, y, False), y, False).sum()
    )
    assert left.scores(z[:, None])[0] * left.noise == pytest.approx(removed, rel=1e-3)


def test_a_yes_no_fit_settles_and_its_score_is_near_what_a_fit_gains():
    table, rng = _numbers(4000)
    X = np.column_stack([np.ones(len(table)), np.log(table[["a", "b"]])])
    z = np.log(table["c"].to_numpy())
    y = (
        rng.random(len(table)) < 1 / (1 + np.exp(-(X @ np.array([-1.0, 1.0, 0.5]) + 0.4 * z)))
    ).astype(float)
    beta = fits.fitted(X, y, True)
    assert np.abs(X.T @ (y - 1 / (1 + np.exp(-X @ beta)))).max() < 1e-3 * len(y)
    wide = np.column_stack([X, z])
    gained = (
        fits.lost(X @ beta, y, True).sum()
        - fits.lost(wide @ fits.fitted(wide, y, True), y, True).sum()
    )
    assert fits.Left(X, y, beta, True).scores(z[:, None])[0] == pytest.approx(gained, rel=0.1)


def test_a_recipe_gives_new_rows_the_same_column():
    table, _ = _numbers()
    first, later = table.iloc[:1000], table.iloc[1000:]
    for column in joined(raw("a"), raw("b"), first):
        assert np.allclose(column.values(table)[1000:], column.values(later))
        assert relearned(column, first) == column


def test_a_direction_at_45_degrees_is_the_sum_on_their_own_scales():
    table, _ = _numbers()
    column = turned(next(c for c in joined(raw("a"), raw("b"), table) if c.step == "along"), 45)
    scaled = lambda n: (table[n] - table[n].mean()) / table[n].std(ddof=0)
    assert np.allclose(column.values(table), (scaled("a") + scaled("b")) / np.sqrt(2))


@pytest.mark.parametrize("kind", ["past", "root past", "above", "short"])
@pytest.mark.parametrize("share", [23, 48, 71])
def test_a_place_is_put_where_it_was_planted(kind, share):
    table, rng = _numbers(4000, 5602 + share)
    column = Column("over", (raw("a"), raw("b")), learned=(1e-12,))
    values = column.values(table)
    planted = Form(kind, float(np.percentile(values, share)))
    drawn = planted.drawn(values)
    y = (drawn - drawn.mean()) / drawn.std() * 0.6 + rng.normal(size=len(table))
    plain = Model(Base(table), False).fit(table, y)
    found = scan.placed(plain.left(table, y), values, Term(column)).term.form
    # A bend and the root of a bend a little further on are nearly one curve, and a low place is hard to tell from the
    # one beside it. So the side must be right, and the drawn form the planted one to within a hundredth and a half.
    assert found.kind.split()[-1] == kind.split()[-1]
    assert abs(np.corrcoef(found.drawn(values), drawn)[0, 1]) > 0.985


def test_three_flags_that_turn_a_slope_are_found_by_three_at_once_and_not_by_two():
    t = made.table_of(5, "three flags turn it", 3000)
    plain = Model(Base(t.training), False).fit(t.training, t.y[0])
    asking = cells.Cells(plain, t.training, t.y[0], 40)
    parters = cells.parters_of(plain.base, t.training)
    by_size = {
        size: (find, asked) for find, asked, size in asking.best(plain, parters, 2.0, most=3)
    }
    (two, _), (three, asked) = by_size[2], by_size[3]
    # The flags aren't even, so two of them show a part of it: three at once must show far more.
    assert three.score > 3 * two.score
    assert three.chance * asked < 1e-6
    segments = {term.segment for term in three.terms if term.segment is not None}
    assert len(segments) == 1 and len(next(iter(segments)).cells) == 4


def test_cells_of_like_slope_are_put_together():
    groups = cells.grouped(np.array([1.0, -1.0, -1.02, 0.98]), np.full(4, 400.0), 2.0)
    assert sorted(sorted(g.tolist()) for g in groups) == [[0, 3], [1, 2]]


def test_the_search_finds_a_planted_ratio_and_finds_nothing_in_noise():
    t = made.table_of(1, "ratio", 3000)
    found = searched(t.training, t.y[0], t.validation, t.y[1], False).model
    assert score.caught(
        found.mean(t.fresh), t.y[2], t.mean, t.y[0], False
    ) > 0.93 * score.possible(t)
    t = made.table_of(2, "nothing", 3000)
    assert not searched(t.training, t.y[0], t.validation, t.y[1], False).model.terms


def test_a_made_table_is_the_same_for_the_same_seed_and_names_no_place_twice():
    first, again = made.table_of(7, "two effects", 500), made.table_of(7, "two effects", 500)
    assert first.says == again.says and np.array_equal(first.y[0], again.y[0])
    assert first.says != made.table_of(8, "two effects", 500).says


@pytest.mark.parametrize("plan, size", [("two flags turn it", 2), ("three flags turn it", 3)])
def test_the_map_of_segments_gives_what_one_parting_at_a_time_gives(plan, size):
    import cells_loop

    t = made.table_of(6, plan, 2000)
    start = Model(Base(t.training), False).fit(t.training, t.y[0])
    parters = cells.parters_of(start.base, t.training)
    new = {
        k: find
        for find, _, k in cells.Cells(start, t.training, t.y[0], 40).best(
            start, parters, 2.0, most=3
        )
    }
    old = {
        k: find
        for find, _, k in cells_loop.Cells(start, t.training, t.y[0], 40).best(
            start, parters, 2.0, most=3
        )
    }
    # Flags alone: the same parting and the same score. (With a number in the set the two differ by design: its cut
    # is now put at any row, and no longer on a grid.)
    assert new[size].score == pytest.approx(old[size].score, rel=1e-6)
    assert new[size].terms[-1].segment == old[size].terms[-1].segment


def test_a_cut_is_put_at_the_row_where_it_was_planted():
    t = made.table_of(9, "two numbers turn it", 4000)
    start = Model(Base(t.training), False).fit(t.training, t.y[0])
    finds = {
        size: find
        for find, _, size in cells.Cells(start, t.training, t.y[0], 40).best(
            start, cells.parters_of(start.base, t.training), 2.0
        )
    }
    segment = finds[2].terms[-1].segment
    planted = (
        t.signal[0] * (t.training[segment.parters[0].column.parts[0]] * 0 + 1)
    ).to_numpy()  # the planted signal's sign turns with the Segment
    inside = segment.rows(t.training)
    slope = lambda rows: np.polyfit(
        t.training.loc[rows, finds[2].terms[0].column.parts[0]], planted[rows], 1
    )[0]
    assert slope(inside) * slope(~inside) < 0


def test_four_flags_that_turn_a_slope_together_are_found_among_seven_in_one_transform():
    rng = np.random.default_rng(5604)
    n = 4000
    table = pd.DataFrame({"x": rng.normal(size=n), "w": rng.normal(size=n)})
    for k in range(7):
        table[f"flag{k}"] = rng.random(n) < (0.5 if k % 2 else 0.4)
    turned = table[["flag1", "flag2", "flag4", "flag6"]].sum(axis=1) % 2 == 1
    y = np.where(turned, -1, 1) * table["x"] * 0.5 + rng.normal(size=n)
    start = Model(Base(table), False).fit(table, y.to_numpy())
    asking = cells.Cells(start, table, y.to_numpy(), 40)
    find, asked = asking.together(start, cells.parters_of(start.base, table))
    segment = find.terms[-1].segment
    assert {p.column.parts[0] for p in segment.parters} == {"flag1", "flag2", "flag4", "flag6"}
    assert np.array_equal(segment.rows(table), turned.to_numpy())
    assert find.chance * asked < 1e-6
    assert (
        asked >= (2**7 - 1 - 7) * 3
    )  # every set of two or more of the seven, for the level and the two numbers at least


def test_a_set_grows_past_three_columns_for_as_long_as_the_rows_allow():
    rng = np.random.default_rng(5605)
    n = 6000
    table = pd.DataFrame(
        {"x": rng.normal(size=n), "u": rng.normal(size=n), "v": rng.normal(size=n)}
    )
    for k in range(3):
        table[f"flag{k}"] = (
            rng.random(n) < 0.35
        )  # uneven, so that three of the four show a part of it
    # The slope of x turns with an odd number of: two flags, u above a place, v above a place.
    turned = (
        table["flag0"].astype(int) + table["flag1"] + (table["u"] > 0.3) + (table["v"] > -0.2)
    ) % 2 == 1
    y = (np.where(turned, -1, 1) * table["x"] + rng.normal(size=n)).to_numpy()
    start = Model(Base(table), False).fit(table, y)
    finds = {
        size: find
        for find, _, size in cells.Cells(start, table, y, 40).best(
            start, cells.parters_of(start.base, table), 2.0
        )
    }
    assert 4 in finds
    read = {p.column.parts[0] for p in finds[4].terms[-1].segment.parters}
    assert read == {"flag0", "flag1", "u", "v"}
    assert finds[4].score > 2 * finds[3].score
