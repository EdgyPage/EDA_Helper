"""What eda_helper/units.py does today with keys and times that disagree. Run from the repo root:
python .scratch/eda-helper-v0.6/research/03/today.py (synthetic, a handful of rows)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from eda_helper import units  # noqa: E402


def t(*texts):
    return pd.Series(pd.to_datetime(list(texts), format="ISO8601")).astype("datetime64[s]")


def run(title, bake, ship, staff=None, **options):
    nodes = [units.NodeEvents(node="bake", events=bake, unit_key="order_id", time_column="baked_at",
                              columns=["temp", "bake: count", "bake: happened"]),
             units.NodeEvents(node="ship", events=ship, unit_key="order_id",
                              time_column="shipped_at", columns=[])]
    edges = [("bake", "ship")]
    if staff is not None:
        nodes.append(units.NodeEvents(node="staff", events=staff, unit_key=None,
                                      time_column="at", columns=["crew"]))
        edges.append(("staff", "bake"))
    built = units.unit_table_of(nodes, edges, target_node="ship", targets=["late"],
                                outcome_time_column="shipped_at", **options)
    print(f"\n== {title}\n{built.table.to_string()}\ndropped out: {built.dropped_out_share:.2f}")
    print(built.artifacts[1].data.drop(columns=["from", "to"]).to_string())
    for warning in built.warnings:
        print("WARN", warning)


ship = pd.DataFrame({"order_id": ["A-01", "A-02"], "late": [0., 1.],
                     "shipped_at": t("2025-01-02 12:00", "2025-01-03 12:00")})
bake = pd.DataFrame({"order_id": ["A-01", "A-02"], "temp": [200., 210.],
                     "baked_at": t("2025-01-01 08:00", "2025-01-02 08:00")})
run("keys agree", bake, ship)
run("1 keys written another way", bake.assign(order_id=["a-1", "a-2"]), ship)
run("2 whole number against text", bake.assign(order_id=[1, 2]), ship.assign(order_id=["1", "2"]))
run("3 a key used again a year later, for another order",
    pd.concat([bake, pd.DataFrame({"order_id": ["A-01"], "temp": [260.],
                                   "baked_at": t("2026-01-01 08:00")})], ignore_index=True),
    pd.concat([ship, pd.DataFrame({"order_id": ["A-01"], "late": [1.],
                                   "shipped_at": t("2026-01-02 12:00")})], ignore_index=True))
run("4 the bake is after the outcome", bake.assign(baked_at=t("2025-01-05", "2025-01-02 08:00")), ship)
run("5 a bake with no time, and an outcome with no time",
    bake.assign(baked_at=t(None, "2025-02-02 08:00")), ship.assign(shipped_at=t("2025-01-02", None)))
run("6 a bake at the very second of the outcome", bake.assign(baked_at=ship.shipped_at), ship)
run("7 a crew row stamped after the outcome, on the bake's day", bake,
    ship.assign(shipped_at=t("2025-01-01 12:00", "2025-01-03 12:00")),
    staff=pd.DataFrame({"at": t("2025-01-01 06:00", "2025-01-01 23:00", "2025-01-02 06:00"),
                        "crew": [5., 99., 6.]}))
run("8 several bakes of one order", pd.DataFrame(
    {"order_id": ["A-01"] * 3 + ["A-02"], "temp": [200., 290., 201., 210.],
     "baked_at": t("2025-01-01 08:00", "2025-01-01 09:00", "2025-01-01 10:00", "2025-01-02 08:00")}), ship)
