"""The Topic "How this run ran", which every Workflow's Report shows from its Run summary
(`run_summary.run_summary_artifact`): each step's time and its share of the whole, drawn as a
graph; the step time recorded in each sitting; the Targets, model fits and search stages;
the peak memory; and the Run plan's estimate beside the time taken.

The step totals use each piece's line from the latest sitting that ran it
(`run_summary.now_and_earlier`). The table of sittings counts only completed pieces, even
those a later sitting ran again. Neither total adds the lines inside a piece, which its own
line already counts. The Run summary and this page name nothing of the computer that ran it.
Each section cites the full Run summary, which the Evidence library keeps.

Every Workflow contributes the Topic the same way, `CONTRIBUTION`.
"""

from dataclasses import replace

import pandas as pd

from . import page, report, run_plan
from .report_figures import add_figure, drawn_from
from .charts_distributions import (
    BAR_ROW_HEIGHT, BARS_CSS, FRAME_CSS, WIDTH, Chart, Frame, bar_row, label_width, line_mark,
    nice_range, side_title, source_line_of, svg_start, x_axis, x_of,
)
from .checkpoints import INNER
from .page import escaped_text
from .records import ArtifactData, StepInputs
from .report_pages import Section
from .report_topics import Contribution
from .run_summary import (ARTIFACT_ID, CANT_ESTIMATE, STUDY_RUNS, WHOLE_PIECE,
                          estimate_has_range, estimate_text, is_from_shipped_rates,
                          now_and_earlier)
from .text import duration_text, number_text, percent_text
from .wording import count_of

KEY = "how_this_run_ran"
# The id of the graph of each step's time.
STEP_TIMES_GRAPH_ID = "graph:run-step-times"
# The most lines inside the steps the page lists, the longest; the Run summary lists them all.
MOST_LINES = 30
SECONDS_IN_A_MINUTE = 60


def time_text(seconds: float) -> str:
    """`seconds` as the page writes a time: in seconds below a minute, else in minutes."""
    if seconds >= SECONDS_IN_A_MINUTE:
        return duration_text(seconds / SECONDS_IN_A_MINUTE, "minute")
    return duration_text(seconds)


def how_this_run_ran(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """The Topic's Sections, from the Run summary among `links.artifacts` and, where the run
    made one, the Run plan's estimate. Results read without their run, which hold no Run
    summary, have no Sections."""
    if ARTIFACT_ID not in links.artifacts:
        return []
    # Every line the run wrote, and the lines of the run as it is now; each also without the
    # lines inside a piece, which its piece's line already counts.
    all_lines = links.artifacts[ARTIFACT_ID].data
    all_piece_lines = all_lines[~all_lines["piece"].str.contains(INNER, regex=False)]
    now_lines, _ = now_and_earlier(all_lines)
    now_piece_lines = now_lines[~now_lines["piece"].str.contains(INNER, regex=False)]
    steps = _step_times(now_piece_lines)
    total = float(steps["seconds"].sum())
    cite = report.citation_chips([ARTIFACT_ID], links)
    return [_step_times_section(steps, total, links, cite),
            _sittings_section(all_piece_lines, now_piece_lines, cite),
            _inside_steps_section(now_lines, cite),
            _memory_section(all_lines, cite),
            _estimate_section(inputs, links, total, cite)]


CONTRIBUTION = Contribution(key=KEY, renderer=how_this_run_ran, required=())


def _step_times(now_piece_lines: pd.DataFrame) -> pd.DataFrame:
    """Each step's title and seconds, in the order the steps ran, with its share of the
    whole."""
    grouped = now_piece_lines.groupby("step", sort=False)
    steps = pd.DataFrame({"step": grouped["title"].first().astype(str),
                          "seconds": grouped["seconds"].sum().astype(float)}).reset_index(
        drop=True)
    total = steps["seconds"].sum()
    steps["share"] = steps["seconds"] / total if total > 0 else 0.0
    return steps


def _step_times_section(steps: pd.DataFrame, total: float, links: report.ReportLinks,
                        cite: str) -> Section:
    shown = pd.DataFrame([(step["step"], time_text(step["seconds"]),
                           percent_text(step["share"])) for step in steps.to_dict("records")],
                         columns=["step", "time", "share of the whole time"])
    lead = ""
    if total > 0:
        longest = steps.loc[steps["seconds"].idxmax()]
        lead = (f" The longest was {escaped_text(longest['step'])}, "
                f"{percent_text(longest['share'])} of it.")
    finding = (f"<p>The steps took {time_text(total)} in all, as the run is now.{lead} "
               f"{cite}</p>{page.data_table(shown)}")
    how = ("<p>Each step's time is the sum of its pieces' times, each piece's time from the "
           "latest sitting that ran it. A piece is a Target, a Batch folder, or the whole "
           "data where the step ran once on everything. The time the runner spent between "
           "steps, and writing this Report, is not in it.</p>")
    return Section(key="step_times", label="Each step's time", finding=finding,
                   graph=add_figure(_step_times_chart(steps, links), links,
                                    sources=[links.artifacts[ARTIFACT_ID]]),
                   how_we_know=how)


def _step_times_chart(steps: pd.DataFrame, links: report.ReportLinks) -> Chart:
    """Each step's seconds as a bar, in the order the steps ran: `steps` holds a row per step,
    its `step` title, its `seconds` and its `share` of the whole time."""
    data = steps[["step", "seconds", "share"]].reset_index(drop=True)
    names = [str(name) for name in data["step"]]
    left = 40 + label_width(names)
    _, high, ticks = nice_range(0.0, max(float(data["seconds"].max()), 1.0))
    frame = Frame(left=left, top=16, width=WIDTH - left - 24, height=BAR_ROW_HEIGHT * len(data),
                  x_low=0.0, x_high=high, y_low=0.0, y_high=1.0)
    parts = [line_mark("grid", x_of(frame, tick), frame.top, x_of(frame, tick),
                       frame.top + frame.height) for tick in ticks]
    for place, row in enumerate(data.to_dict("records")):
        # The tooltip ends on the bar's own value, unrounded, as the bar is drawn.
        tip = (f"{row['step']}: {time_text(row['seconds'])}, "
               f"{percent_text(row['share'])} of the whole time; seconds: "
               f"{number_text(row['seconds'], pastable=True)}")
        parts += bar_row(str(row["step"]), row["seconds"], tip,
                         frame.top + BAR_ROW_HEIGHT * place, frame)
    parts.append(line_mark("baseline", frame.left, frame.top, frame.left,
                           frame.top + frame.height))
    parts.append(side_title(16, frame.top + frame.height / 2, "step", max(frame.height, 40.0)))
    x_title = "seconds"
    parts += x_axis(frame, ticks, x_title)
    title = "Seconds by step"
    drawn_for = replace(drawn_from(links, ARTIFACT_ID), rows_noun="steps")
    source = source_line_of(drawn_for, ["step", "seconds"], len(data), 0,
                            STEP_TIMES_GRAPH_ID)
    height = frame.top + frame.height + 48
    caption = ("Each bar is one step's time in seconds, in the order the steps ran, as the "
               "run is now: a piece a later sitting ran again counts only its latest time. "
               "Each step's share of the whole time is in the data table and the tooltip.")
    artifact = ArtifactData(id=STEP_TIMES_GRAPH_ID, kind="graph", title=title, caption=caption,
                            n=len(data), data=data,
                            svg="".join([svg_start("run-chart", WIDTH, height,
                                                   STEP_TIMES_GRAPH_ID, title, source),
                                         *parts, "</svg>"]))
    return Chart(artifact=artifact, method="Each step's seconds, summed over its pieces",
                 data_table=page.data_table(data), css=[FRAME_CSS, BARS_CSS],
                 x_title=x_title, y_title="step", series=["seconds"], legend=[],
                 source_line=source)


def _sittings_section(all_piece_lines: pd.DataFrame, now_piece_lines: pd.DataFrame, cite: str
                      ) -> Section:
    sittings = all_piece_lines.groupby("sitting", sort=True)["seconds"].sum()
    shown = pd.DataFrame({"sitting": [number_text(int(sitting)) for sitting in sittings.index],
                          "time": [time_text(float(seconds)) for seconds in sittings]})
    earlier = float(all_piece_lines["seconds"].sum() - now_piece_lines["seconds"].sum())
    if len(sittings) == 1:
        count = "one sitting"
        recorded = f"The recorded steps took {time_text(float(sittings.iloc[0]))}."
    else:
        count = count_of(len(sittings), "sitting")
        recorded = "The table adds up the recorded step times in each sitting."
    repeated = ""
    if earlier > 0:
        repeated = (f" Earlier sittings spent {time_text(earlier)} on pieces a later sitting "
                    "ran again. The totals above count only the latest time for each piece.")
    finding = (f"<p>A sitting is one call of run.go(). The Run summary has {count} with "
               f"completed pieces. {recorded} The step times leave out work between steps "
               f"and time spent writing the Report.{repeated} {cite}</p>"
               f"{page.data_table(shown)}")
    return Section(key="sittings", label="Each sitting", finding=finding)


def _inside_steps_section(now_lines: pd.DataFrame, cite: str) -> Section:
    inside = now_lines[now_lines["piece"] != WHOLE_PIECE]
    if inside.empty:
        return Section(key="inside_steps", label="Inside the steps",
                       finding="<p>Every step ran once on everything, so no step has Targets, "
                               f"model fits or search stages to list. {cite}</p>")
    longest = inside.nlargest(MOST_LINES, "seconds", keep="first").sort_index()
    shown = pd.DataFrame([(str(line["title"]), str(line["piece"]), time_text(line["seconds"]))
                          for line in longest.to_dict("records")],
                         columns=["step", "piece", "time"])
    count = ""
    if len(longest) < len(inside):
        count = (f" Showing the {number_text(len(longest))} longest of "
                 f"{number_text(len(inside))} lines; the Run summary lists every one.")
    finding = (f"<p>Each Target a step ran for, and each part inside it, such as one model's "
               f"fit or one stage of a search, with its time.{count} {cite}</p>"
               f"{page.data_table(shown)}")
    how = ("<p>A part inside a piece is named \"&lt;Target&gt; · &lt;what&gt; &lt;k&gt;/"
           "&lt;n&gt;\": the kth of n parts of the step's work for that Target. Its piece's "
           "time already counts its time, so the parts' times don't add to the step's.</p>")
    return Section(key="inside_steps", label="Inside the steps", finding=finding,
                   how_we_know=how)


def _memory_section(all_lines: pd.DataFrame, cite: str) -> Section:
    memory = all_lines.dropna(subset=["memory_peak_mib"])
    if memory.empty:
        said, how = "The run recorded no memory peak.", ""
    else:
        peak = memory.loc[memory["memory_peak_mib"].idxmax()]
        said = (f"The most memory Python had allocated at once was "
                f"{number_text(round(float(peak['memory_peak_mib'])))} MiB, while "
                f"{escaped_text(str(peak['title']))} ran {_piece_said(str(peak['piece']))}.")
        how = ("<p>A column read from a Clean dataset's files is mapped from the disk, not "
               "copied into Python's memory, so it isn't counted.</p>")
    return Section(key="memory", label="Python's peak memory", finding=f"<p>{said} {cite}</p>",
                   how_we_know=how)


def _piece_said(piece: str) -> str:
    """The piece a line ran for, as the memory sentence names it."""
    return "on the whole data" if piece == WHOLE_PIECE else f"for {escaped_text(piece)}"


def _estimate_section(inputs: StepInputs, links: report.ReportLinks, total: float,
                      cite: str) -> Section:
    estimate = links.artifacts.get(run_plan.ESTIMATE_ARTIFACT_ID)
    if estimate is not None:
        said = _estimate_said(estimate.data)
        cite = report.citation_chips([ARTIFACT_ID, run_plan.ESTIMATE_ARTIFACT_ID], links)
    elif run_plan.STEP in inputs.earlier:
        said = ("This run's Run plan made no time estimate, as no Clean dataset was named "
                "when it was made.")
    else:
        said = ("This Workflow makes no Run plan, the estimate of a run's time that some "
                "Workflows make before they run, so there is no estimate to set beside the "
                "time taken.")
    return Section(key="estimate", label="The estimate and the time taken",
                   finding=f"<p>{said} The steps took {time_text(total)}. {cite}</p>")


def _estimate_said(estimate: pd.DataFrame) -> str:
    """The Run plan's estimate of counted work and the source of its rates."""
    estimated = estimate_text(estimate)
    if estimated is None:
        return "The Run plan had too little information to estimate the time."
    if estimated == CANT_ESTIMATE:
        return (f"The Run plan said it {CANT_ESTIMATE}. Times per operation in "
                f"{STUDY_RUNS} varied too widely.")
    source = "the Runtime profile" if is_from_shipped_rates(estimate) else STUDY_RUNS
    spread = ""
    if estimate_has_range(estimated):
        spread = (" The range in brackets shows the totals at each step's fastest and "
                  "slowest recorded times per operation.")
    return (f"The Run plan estimated {estimated}. It used rates from {source} for "
            f"the work it could count.{spread}")
