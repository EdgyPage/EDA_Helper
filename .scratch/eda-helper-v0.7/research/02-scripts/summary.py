"""Ticket 02's tables: `python summary.py <part> <results folder>`, for one part of run.py.

Counts have 95% Wilson intervals; gains are means over Studies with 95% bootstrap intervals over
Studies. `choose` is the written criterion for the rule, read on the even-numbered Studies."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable
from functools import partial
from pathlib import Path

import ratios as r

import numpy as np
import pandas as pd

import stage

# The most Studies with nothing planted in which a rule may keep a ratio, for each Target type,
# and the most lines and one-column curves in which it may.
MOST_INVENTED = 0.05
# Two rules whose gains are this close, in points, are told apart by their fits instead.
AS_GOOD = 0.05


def entries_in(folder: Path) -> list[tuple[dict, dict]]:
    """Each finished job and its result."""
    found = []
    for path in sorted(folder.glob("*.json")):
        saved = json.loads(path.read_text(encoding="utf-8"))
        found.append((saved["job"], saved["result"]))
    return found


def rate(flags: Iterable[bool]) -> str:
    flags = list(flags)
    if not flags:
        return "-"
    count, size, z = sum(flags), len(flags), 1.96
    share = count / size
    middle = (share + z * z / (2 * size)) / (1 + z * z / size)
    half = z * np.sqrt(share * (1 - share) / size + z * z / (4 * size ** 2)) / (1 + z * z / size)
    return f"{count}/{size}, {100 * share:.0f}% ({100 * (middle - half):.0f} to " \
           f"{100 * (middle + half):.0f})"


def mean(values: Iterable[float]) -> str:
    values = np.asarray(list(values), dtype=float)
    if not len(values):
        return "-"
    draws = np.random.default_rng(0).integers(len(values), size=(2000, len(values)))
    low, high = np.percentile(values[draws].mean(axis=1), [2.5, 97.5])
    return f"{values.mean():+.2f} ({low:+.2f} to {high:+.2f})"


# --- Questions 2 and 4 ----------------------------------------------------------------------


def with_rules(entries: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    """Each Study with what every rule keeps, and whether that holds the planted pair."""
    for _, result in entries:
        found = pd.DataFrame(result["evidence"]).astype(
            {name: float for name in result["evidence"] if name not in ("first", "second", "form")})
        pair = result["pair"]
        planted = np.zeros(len(found), dtype=bool)
        if pair:
            planted = ((found["first"] == pair[0]) & (found["second"] == pair[1])).to_numpy()
        kept = stage.rules_of(found) | {stage.TODAY: result["kept"][stage.TODAY]}
        result["any"] = {rule: len(at) > 0 for rule, at in kept.items()}
        result["planted"] = {rule: bool(planted[at].any()) for rule, at in kept.items()}
        result["others"] = {rule: int((~planted[at]).sum()) for rule, at in kept.items()}
        result["rank"] = float(found["rank"][planted].min()) if pair else None
        result["fits"] = {rule: fits_of(rule, found) for rule in kept if rule != stage.TODAY}
        result["fits"][stage.TODAY] = result["today"]["fits"]
    return entries


def fits_of(rule: str, found: pd.DataFrame) -> int:
    """The fits a rule spends on ratios: two for each form sent to a proof by loss (the pair's
    lines, and with the form), one for each pair's lines in "slope", and two in all, one a
    part, where every column bends."""
    forms, places, proof = rule.split(" | ")
    additive = 1 if places in ("gate", "ten by slope") or proof == "twice" \
        or forms == "best form" else 0
    if proof in ("bent slope", "twice"):
        return 2
    ranks = found["rank"].to_numpy()
    offered = found["form"].isin(stage.FORM_SETS.get(forms, r.FORMS)).to_numpy()
    if places in ("ten", "twenty-five"):
        offered &= ranks <= (10 if places == "ten" else 25)
    pairs = int(offered.sum()) // len(stage.FORM_SETS.get(forms, r.FORMS))
    if proof == "slope":
        return additive + pairs
    # A gate's sent pairs aren't counted apart: this is its most.
    return additive + 2 * (pairs if forms == "best form" else int(offered.sum()))


def gain_over(result: dict, rule: str, other: str, score: str = "best gain") -> float:
    return result["worth"][rule][score] - result["worth"][other][score]


def of(entries: list[tuple[dict, dict]], *groups: str, **wanted: object
       ) -> list[tuple[dict, dict]]:
    return [(job, result) for job, result in entries if job["group"] in groups
            and all(job.get(key) == value for key, value in wanted.items())]


def planted_in(entries: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    return [(job, result) for job, result in entries if result["pair"]]


def choose(entries: list[tuple[dict, dict]]) -> str:
    """The rule of `WORTH_RULES` with the highest mean gain where a ratio is planted, of those
    that keep a ratio in at most `MOST_INVENTED` of Studies with nothing planted, for each Target
    type, and of lines and one-column curves; the fewest fits where gains are `AS_GOOD`."""
    nothing = [item for item in entries if item[0]["plan"] == "nothing"]
    single = of(entries, "one column", "line")
    allowed = {}
    for rule in stage.WORTH_RULES[1:]:
        harm = [np.mean([result["any"][rule] for job, result in nothing
                         if job["yes_no"] is yes_no]) for yes_no in (False, True)]
        harm.append(np.mean([result["any"][rule] for _, result in single]))
        gain = np.mean([gain_over(result, rule, "none") for _, result in planted_in(entries)])
        fits = np.mean([result["fits"][rule] for _, result in entries])
        print(f"  {rule}: gain {gain:.3f}, kept nothing/yes-no/one column "
              f"{[round(float(100 * item), 1) for item in harm]}, fits {fits:.0f}")
        if max(harm) <= MOST_INVENTED:
            allowed[rule] = (gain, fits)
    best = max(gain for gain, _ in allowed.values())
    near = {rule: fits for rule, (gain, fits) in allowed.items() if gain > best - AS_GOOD}
    return min(near, key=lambda rule: (near[rule], -allowed[rule][0]))


def stage_tables(entries: list[tuple[dict, dict]]) -> None:
    entries = with_rules(entries)
    even = [item for item in entries if item[0]["number"] % 2 == 0]
    odd = [item for item in entries if item[0]["number"] % 2]
    print("CHOICE, even Studies")
    chosen = choose(even)
    print("chosen:", chosen)
    for name, half in (("ODD STUDIES, not read by the choice", odd), ("ALL STUDIES", entries)):
        print(f"\n{name}: rule | planted pair kept | also kept, others a Study | nothing, number |"
              " nothing, yes/no | lines | one column | gain over none | over today | fits")
        nothing = [item for item in half if item[0]["plan"] == "nothing"]
        planted = planted_in(half)
        for rule in stage.WORTH_RULES:
            cells = [rate(result["planted"][rule] for _, result in planted),
                     f"{np.mean([result['others'][rule] for _, result in planted]):.2f}"]
            cells += [rate(result["any"][rule] for job, result in nothing
                           if job["yes_no"] is yes_no) for yes_no in (False, True)]
            cells += [rate(result["any"][rule] for _, result in of(half, group))
                      for group in ("line", "one column")]
            cells += [mean(gain_over(result, rule, other) for _, result in planted)
                      for other in ("none", stage.TODAY)]
            cells.append(f"{np.mean([result['fits'][rule] for _, result in planted]):.0f}")
            print(f"| {rule} | {' | '.join(cells)} |")
    print("\nPLACES: planted pairs past ten:", rate(
        result["rank"] > 10 for _, result in planted_in(entries)), "wide:", rate(
        result["rank"] > 10 for _, result in planted_in(of(entries, "wide"))))
    print("\nEVERY RULE: planted kept %, nothing kept %, one column kept %")
    rows = defaultdict(dict)
    for rule in entries[0][1]["any"]:
        if rule == stage.TODAY:
            continue
        forms, places, proof = rule.split(" | ")
        rows[places, proof][forms] = "{:.0f}/{:.0f}/{:.0f}".format(*(
            100 * np.mean(flags) for flags in (
                [result["planted"][rule] for _, result in planted_in(entries)],
                [result["any"][rule] for job, result in entries if job["plan"] == "nothing"],
                [result["any"][rule] for _, result in of(entries, "one column")])))
    print(pd.DataFrame(rows).T.to_string())
    shown = (stage.TODAY, stage.READY, "share | ten | loss", chosen)
    print("\nBY PLAN: planted kept, and gain over today:", shown)
    groups = defaultdict(list)
    for job, result in planted_in(entries):
        name = job["plan"] + (" with zeros" if job.get("zeros") else "")
        groups[job["group"], name].append(result)
        groups["all", f"{job['rows']} rows, {'yes/no' if job['yes_no'] else 'number'}"].append(
            result)
    for key, results in sorted(groups.items()):
        print(f"| {key} | " + " | ".join(
            rate(result["planted"][rule] for result in results) for rule in shown) + " | "
            + mean(gain_over(result, chosen, stage.TODAY) for result in results) + " |")
    print("\nTOLD THE PLANTED PAIR, untested, gain over none, by what was planted")
    kinds = {"a ratio": stage_plans("ratio"), "rate": ("rate",), "reverse rate": ("reverse rate",),
             "log rate": ("log rate",), "share": ("share",)}
    for score in ("best gain", "line gain", "boosted gain"):
        for name, plans in kinds.items():
            results = [result for job, result in planted_in(entries) if job["plan"] in plans]
            told = [f"{form} {mean(gain_over(x, f'told {form}', 'none', score) for x in results)}"
                    for form in r.FORMS]
            print(f"| {score} | {name} | {' | '.join(told)} | chosen "
                  f"{mean(gain_over(x, chosen, 'none', score) for x in results)} |")
    print("\nHARM: gain over none where no ratio is planted, chosen:")
    for group in ("nothing", "line", "one column"):
        results = [result for job, result in of(entries, group) if not result["pair"]]
        print(group, mean(gain_over(result, chosen, "none") for result in results), "worst",
              round(min(gain_over(result, chosen, "none") for result in results), 2))
    for yes_no in (False, True):
        results = [result for job, result in planted_in(entries) if job["yes_no"] is yes_no]
        print("planted,", "yes/no" if yes_no else "number", "chosen over today, gain",
              mean(gain_over(x, chosen, stage.TODAY) for x in results), "caught",
              mean(gain_over(x, chosen, stage.TODAY, "best caught") for x in results),
              "worse by over 0.5:", rate(gain_over(x, chosen, stage.TODAY) < -0.5
                                         for x in results))


def stage_plans(start: str) -> tuple[str, ...]:
    return tuple(name for name in ("ratio", "ratio with zeros", "ratio with tiny values",
                                   "ratio with negatives", "ratio with a bend")
                 if name.startswith(start))


# --- Questions 1, 3 and 5 -------------------------------------------------------------------


def floor_tables(entries: list[tuple[dict, dict]]) -> None:
    names = list(entries[0][1]["gains"])

    def table_of(title: str, key: Callable[[dict], object]) -> None:
        rows = defaultdict(lambda: defaultdict(list))
        for job, result in entries:
            for name in names:
                rows[name][key(job)].append(np.mean(result["gains"][name]))
        print(f"\n{title}")
        print(pd.DataFrame({name: {at: np.mean(values) for at, values in held.items()}
                            for name, held in rows.items()}).T.round(2).to_string())

    def gains_of(name: str, job_is: Callable[[dict], bool] = lambda job: True) -> np.ndarray:
        return np.array([np.mean(result["gains"][name]) for job, result in entries
                         if job_is(job)])

    print("floor | gain | over 2 robust SD | worst Study")
    for name in names:
        gains = gains_of(name)
        print(f"| {name} | {mean(gains)} | {mean(gains - gains_of('2.0 robust SD'))} | "
              f"{gains.min():.2f} |")
    table_of("by kind of column", lambda job: job["kind"])
    table_of("by strays and Target", lambda job: (job["strays"], job["yes_no"]))
    table_of("by truth", lambda job: job["truth"])
    print("\nThe higher of the two over 2 SD, by kind")
    for kind in dict.fromkeys(job["kind"] for job, _ in entries):
        held = {name: gains_of(name, lambda job, kind=kind: job["kind"] == kind)
                for name in ("2.0 robust SD", "higher of 2 SD and lowest 1%", "lowest 1%",
                             "1.5 robust SD", "a quarter of the median")}
        base = held.pop("2.0 robust SD")
        print(f"| {kind} | {mean(base)} | " + " | ".join(
            f"{name} {mean(gains - base)}" for name, gains in held.items()) + " |")


def order_tables(entries: list[tuple[dict, dict]]) -> None:
    arms = list(entries[0][1]["worth"])
    for score in ("line gain", "best gain", "line caught"):
        print(f"\n{score}, over the raw columns alone: by what was planted")
        for start in ("plain", "after", "before", "break: bend on", "break: jump on",
                      "break: bend above", "break: bend below", ""):
            results = [result["worth"] for job, result in entries
                       if job["truth"].startswith(start)]
            print(f"[{start or 'all'}] n={len(results)}")
            for arm in arms[1:]:
                print(f"  | {arm} | " + mean(worth[arm][score] - worth["nothing"][score]
                                             for worth in results) + " | over the ratio "
                      + mean(worth[arm][score] - worth["ratio"][score] for worth in results)
                      + " |")


def peak_tables(entries: list[tuple[dict, dict]]) -> None:
    arms = list(entries[0][1]["worth"])
    for truths in (peaks_planted(), ("a line in the load",), ("nothing",)):
        for strays in (False, True):
            for busy in ("alike", "different"):
                held = [(job, result) for job, result in entries if job["truth"] in truths
                        and job["strays"] is strays and job["busy"] == busy]
                print(f"\n{truths} strays={strays} busy={busy} n={len(held)}: over the load alone")
                for arm in arms[1:]:
                    cells = []
                    for score in ("line seen", "line small", "line unseen", "boosted seen",
                                  "boosted unseen"):
                        cells.append(f"{score} " + mean(
                            result["worth"][arm][score] - result["worth"]["load alone"][score]
                            for _, result in held if score in result["worth"][arm]))
                    print(f"  | {arm} | {' | '.join(cells)} |")
    print("\nALL PLANTED, over the load alone")
    held = [result["worth"] for job, result in entries if job["truth"] in peaks_planted()]
    for arm in arms[1:]:
        print(f"  | {arm} | " + " | ".join(mean(
            worth[arm][score] - worth["load alone"][score] for worth in held
            if score in worth[arm]) for score in ("line seen", "line small", "line unseen",
                                                  "boosted seen")) + " |")
    print("\nThe relative load passes Training's slope at 1% and Validation's at 5%")
    for truth in dict.fromkeys(job["truth"] for job, _ in entries):
        for name in ("max", "95th", "median"):
            print(truth, name, rate(
                abs(result["slopes"][name][0]) > 2.576 and np.sign(result["slopes"][name][0])
                * result["slopes"][name][1] > 1.645 for job, result in entries
                if job["truth"] == truth))


def peaks_planted() -> tuple[str, str]:
    return ("share of capacity", "share of own usual peak")


# --- Whole searches -------------------------------------------------------------------------


def whole_tables(entries: list[tuple[dict, dict]]) -> None:
    studies = defaultdict(dict)
    arms = {"today": "today", "told": "told"}
    for job, result in entries:
        studies[job["cell"], job["number"]][arms.get(job["arm"], "chosen")] = (job, result)
    whole = [arms for arms in studies.values() if "today" in arms and "chosen" in arms]
    for yes_no in (False, True, None):
        held = [arms for arms in whole if arms["today"][1]["pair"]
                and yes_no in (None, arms["today"][0]["yes_no"])]
        print("\nplanted, yes/no:", yes_no, "n", len(held))
        for score in ("gain", "caught"):
            for arm in ("chosen", "told"):
                print(score, arm, "over today", mean(
                    arms[arm][1][score] - arms["today"][1][score] for arms in held
                    if arm in arms))
            print(score, "today", mean(arms["today"][1][score] for arms in held))
        for arm in ("today", "chosen"):
            print(arm, "keeps the planted pair", rate(any(
                item[0] == "ratio" and set(item[1:]) == set(arms[arm][1]["pair"])
                for item in arms[arm][1]["searched"].values()) for arms in held),
                "the pick reads it", rate(any(
                    item[0] == "ratio" and set(item[1:]) == set(arms[arm][1]["pair"])
                    for item in arms[arm][1]["reads"]) for arms in held))
        print("chosen worse than today by over 0.5:", rate(
            arms["chosen"][1]["gain"] < arms["today"][1]["gain"] - 0.5 for arms in held))
    nothing = [arms for arms in whole if not arms["today"][1]["pair"]]
    for arm in ("today", "chosen"):
        print("nothing planted,", arm, "picks a model", rate(
            not arms[arm][1]["baseline"] for arms in nothing), "keeps a ratio", rate(
            any(item[0] == "ratio" for item in arms[arm][1]["searched"].values())
            for arms in nothing))


# --- Beside the naive grid ------------------------------------------------------------------


def grid_tables(entries: list[tuple[dict, dict]]) -> None:
    """Forms, places and proof: the rule less the grid, paired, and what each spends."""
    planted = [(job, result) for job, result in entries if result["pair"]]
    nothing = [(job, result) for job, result in entries if not result["pair"]]
    cells = {"all": planted}
    for rows in (1200, 5000):
        for yes_no in (False, True):
            cells[f"{rows}, {'yes/no' if yes_no else 'number'}"] = [
                item for item in planted
                if item[0]["rows"] == rows and item[0]["yes_no"] is yes_no]
    for name, held in cells.items():
        print(f"\n[{name}] n={len(held)}")
        for score in ("best caught", "best gain", "ceiling gain"):
            print(" ", score, {arm: round(float(np.mean([
                result[arm][score] for _, result in held])), 2)
                for arm in ("none", "chosen", "grid", "proved")})
            for arm in ("grid", "proved"):
                print(f"    chosen less {arm}:", mean(
                    result["chosen"][score] - result[arm][score] for _, result in held))
    for arm in ("chosen", "grid", "proved"):
        flags = [not result["grid_is_none"] if arm == "grid" else result[f"{arm}_kept"] > 0
                 for _, result in nothing]
        print("nothing planted, a ratio in", arm, rate(flags), "gain over none", mean(
            result[arm]["best gain"] - result["none"]["best gain"] for _, result in nothing))
    for arm in ("chosen", "grid"):
        print(arm, "seconds", mean(result[f"{arm}_seconds"] for _, result in entries), "fits",
              np.mean([result[f"{arm}_fits"] for _, result in entries]))


def again_tables(kind: str, entries: list[tuple[dict, dict]]) -> None:
    """Each arm less the grid, which takes the arm with the lowest Validation loss a Study."""
    rows = defaultdict(lambda: defaultdict(list))
    for job, result in entries:
        if kind == "floors":
            arms = [name for name in result["validation"] if name != "none"]
            validated = np.array([result["validation"][name] for name in arms])
            caught = np.array([result["caught"][name] for name in arms])
            picked = caught[validated.argmin(axis=0), np.arange(3)].mean()
            by_arm = dict(zip(arms, caught.mean(axis=1), strict=True))
        else:
            if kind == "peaks" and job["truth"] not in peaks_planted():
                continue
            start = "line" if kind == "peaks" else "best"
            check = "line validation" if kind == "peaks" else "validation"
            worth = {name: held for name, held in result["worth"].items() if name != "told"}
            by_arm = {name: held[f"{start} caught"] for name, held in worth.items()}
            picked = by_arm[min(worth, key=lambda name: worth[name][check])]
            by_arm["told"] = result["worth"]["told"][f"{start} caught"]
        groups = ["all"]
        if kind == "order":
            groups.append("breaks" if job["truth"].startswith("break") else "transforms")
        for group in groups:
            for name, value in by_arm.items():
                rows[group][name].append(value - picked)
            rows[group]["the grid's own percent caught"].append(picked)
    for group, held in rows.items():
        print(f"\n[{group}] percent caught, less the grid over {len(held) - 1} arms")
        for name, values in held.items():
            values = np.asarray(values)
            print(f"  | {name} | {mean(values)} | median {np.median(values):+.2f} |")


def short_tables(entries: list[tuple[dict, dict]]) -> None:
    """The short list's two arms less the grid, and what each lists where no ratio is planted."""
    arms = ("short", "short, floors")
    planted = of(entries, "planted")
    cells = {"all": planted, "number": [item for item in planted if not item[0]["yes_no"]],
             "yes/no": [item for item in planted if item[0]["yes_no"]]}
    for rows in (1200, 5000):
        for name, yes_no in (("number", False), ("yes/no", True)):
            cells[f"{rows}, {name}"] = [item for item in planted if item[0]["rows"] == rows
                                        and item[0]["yes_no"] is yes_no]
    for plan in dict.fromkeys(job["plan"] for job, _ in planted):
        cells[plan] = [item for item in planted if item[0]["plan"] == plan]
    print("| cell | none | grid | " + " | ".join(f"{arm}, less the grid" for arm in arms)
          + " | short less none | ceiling, points | none, grid, short, points | short less grid,"
          " points |")
    for name, held in cells.items():
        def average(arm: str, score: str, held: list = held) -> float:
            return float(np.mean([result[arm][score] for _, result in held]))
        print(f"| {name}, {len(held)} | {average('none', 'best caught'):.1f} | "
              f"{average('grid', 'best caught'):.1f} | " + " | ".join(mean(
                  result[arm]["best caught"] - result["grid"]["best caught"]
                  for _, result in held) for arm in arms) + " | "
              + mean(result["short"]["best caught"] - result["none"]["best caught"]
                     for _, result in held)
              + f" | {average('none', 'ceiling gain'):.2f} | "
              + ", ".join(f"{average(arm, 'best gain'):.2f}" for arm in ("none", "grid", "short"))
              + " | " + mean(result["short"]["best gain"] - result["grid"]["best gain"]
                             for _, result in held) + " |")
    for group in ("nothing", "line", "one column"):
        for yes_no in (False, True):
            held = [item for item in of(entries, group) if item[0]["yes_no"] is yes_no]
            print(f"\n[{group}, {'yes/no' if yes_no else 'number'}]")
            for arm in (*arms, "grid"):
                found = [result for _, result in held if arm in result]
                print(f"  {arm}: listed", rate(result[arm]["kept"] > 0 for result in found),
                      "read", rate(result[arm]["reads"] for result in found), "gain over none",
                      mean(result[arm]["best gain"] - result["none"]["best gain"]
                           for result in found))
    print("\nplanted: listed", {arm: rate(result[arm]["kept"] > 0 for _, result in planted)
                               for arm in arms})
    for arm in (*arms, "grid"):
        print(arm, "fits", round(float(np.mean([result[arm]["fits"] for _, result in planted])),
                                1), "seconds", mean(result[arm]["seconds"]
                                                    for _, result in planted))


def new_floor_tables(entries: list[tuple[dict, dict]]) -> None:
    """The floor with the strongest Training slope less the grid, over all 12 floors as the rules
    say, then with 1e-9 left out of both, since the grid once took it and one Study then decides
    the mean; and the slope's choice from the four floors the short list tries."""
    four = ("1.0 robust SD", "2.0 robust SD", "3.0 robust SD", "lowest 5%")
    every = list(entries[0][1]["slopes"])
    for left_out in ((), ("1e-9",)):
        kinds = defaultdict(lambda: defaultdict(list))
        names = [name for name in every if name not in left_out]
        for job, result in entries:
            caught = np.array([result["caught"][name] for name in names])
            validated = np.array([result["validation"][name] for name in names])
            grid = caught[validated.argmin(axis=0), np.arange(3)].mean()
            arms = {"by slope": max(names, key=lambda name: abs(result["slopes"][name])),
                    "by slope, of four": max(four, key=lambda name: abs(
                        result["slopes"][name])),
                    "2 SD": "2.0 robust SD", "lowest 5%": "lowest 5%", "no ratio": "none"}
            for kind in ("all", job["kind"]):
                for arm, name in arms.items():
                    kinds[kind][arm].append(np.mean(result["caught"][name]) - grid)
                kinds[kind]["grid itself"].append(grid)
        print("\nleft out:", left_out)
        for kind, held in kinds.items():
            print(f"| {kind} | " + " | ".join(
                f"{arm} {mean(values)}, median {np.median(values):+.2f}"
                for arm, values in held.items()) + " |")


def new_arm_tables(kind: str, entries: list[tuple[dict, dict]]) -> None:
    """The arms with the lowest cost on Training, of which Validation picks, less the grid over
    every arm; and for a site never seen, the gain over the load alone."""
    start = "line" if kind == "peaks" else "best"
    check = "line validation" if kind == "peaks" else "validation"
    fixed = {"order": ("ratio", "ratio, and it straightened", "ratio, a bend and a jump on it",
                       "ratio, and ratios of bent parts"),
             "peaks": ("95th", "95th, held, no answer", "99th, held, no answer")}[kind]
    groups = defaultdict(lambda: defaultdict(list))
    for job, result in entries:
        worth, costs = result["worth"], result["costs"]
        listed = sorted(costs, key=costs.get)

        def picked(names: list[str], worth: dict = worth) -> dict[str, float]:
            return worth[min(names, key=lambda name: worth[name][check])]

        grid = picked(list(costs))
        arms = {f"lowest {count} on Training": picked(listed[:count]) for count in (1, 3)}
        arms |= {name: worth[name] for name in fixed} | {"told": worth["told"]}
        names = ["all", "yes/no" if job["yes_no"] else "number"]
        if kind == "order":
            names.append("breaks" if job["truth"].startswith("break") else "transforms")
        for name in names:
            held = groups[name]
            for arm, scores in arms.items():
                held[arm].append(scores[f"{start} caught"] - grid[f"{start} caught"])
            held["the grid's own percent caught"].append(grid[f"{start} caught"])
            if kind == "peaks":
                for arm, scores in arms.items():
                    held[f"new sites, points over the load alone: {arm}"].append(
                        scores["line unseen"] - worth["load alone"]["line unseen"])
    for name, held in groups.items():
        print(f"\n[{name}] percent caught less the grid over {len(entries[0][1]['costs'])} arms,"
              f" n={len(held['told'])}")
        for arm, values in held.items():
            print(f"  | {arm} | {mean(values)} | median {np.median(values):+.2f} |")


def empty_tables(entries: list[tuple[dict, dict]]) -> None:
    """How often Training's cost takes an arm where nothing is planted, and what Validation then
    keeps of the best 3; the grid, by Validation alone, beside it."""
    for part in ("order", "peaks"):
        for yes_no in (False, True):
            taken, kept, grid = [], [], []
            for job, result in entries:
                if job["part"] != part or job["yes_no"] is not yes_no:
                    continue
                costs, worth = dict(result["costs"]), result["worth"]
                check, plain = "validation", "nothing"
                if part == "peaks":
                    check, plain = "line validation", "load alone"
                    costs[plain] = result["cost_alone"]
                better = [name for name in sorted(costs, key=costs.get)
                          if costs[name] < costs[plain]][:3]
                taken.append(bool(better))
                kept.append(min([plain, *better], key=lambda name, worth=worth, check=check:
                                worth[name][check]) != plain)
                grid.append(min(costs, key=lambda name, worth=worth, check=check:
                                worth[name][check]) != plain)
            print(f"| {part}, {'yes/no' if yes_no else 'number'} | taken on Training "
                  f"{rate(taken)} | kept by Validation {rate(kept)} | grid {rate(grid)} |")


def scaling_tables(path: Path) -> None:
    """The growth of each method's CPU time, fits and slopes for a doubling of rows, or of number
    columns: the mean of the tables' own ratios, and their range."""
    found = pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))
    print(found.groupby(["method", "columns", "rows"])[
        ["cpu", "before the fits", "fits", "slopes"]].mean().round(2).to_string())
    for method, held in found.groupby("method"):
        for by, fixed in (("rows", held["columns"] == 5), ("columns", held["rows"] == 1250)):
            wide = held[fixed].pivot(index="number", columns=by)
            sizes = sorted(held[fixed][by].unique())
            for score in ("cpu", "before the fits", "fits", "slopes"):
                told = []
                for low, high in zip(sizes, sizes[1:], strict=False):
                    ratio = (wide[score][high] / wide[score][low].replace(0, np.nan)).dropna()
                    if len(ratio):
                        told.append(f"{low} to {high}: {ratio.mean():.2f} ({ratio.min():.2f} to "
                                    f"{ratio.max():.2f})")
                logs = np.log2(np.maximum(wide[score][sizes].to_numpy(dtype=float), 1e-9))
                powers = np.polyfit(np.log2(np.array(sizes, dtype=float)),
                                    logs[np.isfinite(logs).all(axis=1)].T, 1)[0]
                print(f"| {method} | {by} | {score} | {'; '.join(told)} | power "
                      f"{powers.mean():.2f} ({powers.min():.2f} to {powers.max():.2f}) |")


TABLES = {"stage": stage_tables, "floors": floor_tables, "order": order_tables,
          "peaks": peak_tables, "whole": whole_tables, "grid": grid_tables,
          "short": short_tables, "empty": empty_tables,
          "floors-new": new_floor_tables,
          "order-new": partial(new_arm_tables, "order"),
          "peaks-new": partial(new_arm_tables, "peaks"),
          "floors-again": partial(again_tables, "floors"),
          "order-again": partial(again_tables, "order"),
          "peaks-again": partial(again_tables, "peaks")}


if __name__ == "__main__":
    if sys.argv[1] == "scaling":
        scaling_tables(Path(sys.argv[2]) / "scaling.json")
    else:
        TABLES[sys.argv[1]](entries_in(Path(sys.argv[2]) / sys.argv[1]))
