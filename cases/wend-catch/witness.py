"""Executable ground truth for the taxi passage, against the release the tutorial names.

    uv run --python 3.14 --with wend==0.6.1 cases/wend-catch/witness.py > cases/wend-catch/witness.json

The first half is the tutorial's own code at lmmx/wend@9fbaece, unchanged apart from layout. The second
half asks what the passage does not: which of its answers are about this data, and which about paths.
"""
import json
import os
import tempfile
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path

from wend import Absent, Differ, Dir, Exists, File, Listable, P, Param, Readable, Same, Step, T, relate_runs
from wend.effects import EffectGraph
from wend.schema import Tree

os.chdir(tempfile.mkdtemp())
RAW = {(2024, 1): ["2024-01-05", "2024-01-20", "2024-01-31"], (2024, 2): ["2024-01-31", "2024-02-03", "2024-02-14"],
       (2024, 3): ["2024-02-29", "2024-03-02", "2024-03-09"]}
MONTH = {"type": int, "choices": range(1, 13)}
file_year, file_month = Param("file_year", type=int), Param("file_month", **MONTH)
year, month = Param("year", type=int), Param("month", **MONTH)


class Lake(Tree):
    raw = File(P("raw") / T(t"{file_year:04d}-{file_month:02d}.csv"), many=True, optional=True)
    month_dir = Dir(P("trips") / T(t"year={year:04d}") / T(t"month={month:02d}"), many=True)
    trips = File(month_dir / T(t"from-{file_year:04d}-{file_month:02d}.csv"), many=True)
    monthly = File(P("monthly") / T(t"{year:04d}-{month:02d}.csv"), many=True)


lake = Lake(Param("lake"))
partition = Step(src=lake.raw.requires(File, Exists, Readable), out=lake.trips.ensures(File, Exists))
compact = Step(src=lake.month_dir.requires(Listable), out=lake.monthly.ensures(File, Exists))
purge = Step(old=lake.raw.ensures(Absent))
fixed_name = Step(src=partition.paths["src"], out=(lake.month_dir / "part-0.csv").ensures(File, Exists))


def plan(root, partition=partition):
    runs = {}
    for y, m in RAW:
        source = {"lake": root, "file_year": y, "file_month": m}
        runs[f"compact {y}-{m:02d}"] = compact.bind(lake=root, year=y, month=m)
        runs[f"purge {y}-{m:02d}"] = purge.bind(source)
        runs[f"partition {y}-{m:02d}"] = partition.bind(source)
    return EffectGraph(runs, shared=False, existing=[root])


def write(path, days, mode="w"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, mode) as f:
        f.write("\n".join(days) + "\n")


def split(src, out, mode="w"):
    months = defaultdict(list)
    for day in src.read_text().split():
        months[int(day[:4]), int(day[5:7])].append(day)
    for (y, m), days in months.items():
        write(out.resolve(year=y, month=m), days, mode)


def execute(root, graph, order, mode="w"):
    for (y, m), days in RAW.items():
        write(lake.raw.resolve(lake=root, file_year=y, file_month=m), days)
    for name in order:
        step = graph.steps[name]
        if name.startswith("partition"):
            split(step.paths["src"].check(), step.paths["out"], mode)
        elif name.startswith("compact"):
            with step() as p:
                write(p["out"], [d for f in sorted(p["src"].iterdir()) for d in f.read_text().split()])
        else:
            with step() as p:
                p["old"].unlink()
    return {m["month"]: len(Path(m.path).read_text().split()) for m in Lake(root).monthly.glob()}


two = Same("lake"), Differ("file_year", "file_month")
rel = lambda s, *q: relate_runs(s.paths["out"], s.paths["out"], *q).same
graph = plan("planned")
needs = graph.dependencies()
loop = [f"{k} {y}-{m:02d}" for y, m in RAW for k in ("partition", "compact", "purge")]
fixed = plan("fixed", fixed_name)

# --- beyond the passage ---
# January joined after only the two files that hold January trips; March's split comes later.
early = ["partition 2024-01", "partition 2024-02", "compact 2024-01", "partition 2024-03", "compact 2024-02", "compact 2024-03"]
# a name that varies, but with the pickup month rather than the published one
pickup_name = Step(src=partition.paths["src"], out=(lake.month_dir / T(t"part-{month:02d}.csv")).ensures(File, Exists))
# the declared path is safe, and the code writes somewhere else
undeclared = Path("undeclared")
for (y, m), days in RAW.items():
    for d in days:
        write(undeclared / d[:7] / "part-0.csv", [d])       # one fixed name, whatever `partition` declares
per_file_month = {f"{y}-{m:02d}": sorted({d[:7] for d in days}) for (y, m), days in RAW.items()}
facts = {
    "wend": version("wend"),
    "fixed_same": rel(fixed_name, *two),
    "published_same": rel(partition, *two),
    "pickup_name_same": rel(pickup_name, *two),
    "fixed_same_when_pickup_months_agree": rel(fixed_name, *two, Same("year", "month")),
    "fixed_same_when_pickup_months_differ": rel(fixed_name, *two, Differ("month"), Same("year")),
    "needs_january": sorted(needs["compact 2024-01"]),
    "too_late_in_loop": [s for s in loop[loop.index("compact 2024-01"):] if s in needs["compact 2024-01"]],
    "too_late_for_march": [s for s in loop[loop.index("compact 2024-03"):] if s in needs["compact 2024-03"]],
    "planned": execute("planned", graph, graph.order()),
    "loop": execute("loop", plan("loop"), loop),
    "fixed": execute("fixed", fixed, fixed.order()),
    "fixed_append": execute("append", plan("append", fixed_name), plan("append", fixed_name).order(), "a"),
    "january_before_march": execute("early", plan("early"), early),
    "months_in_each_file": per_file_month,
    "undeclared_january_trips": len((undeclared / "2024-01/part-0.csv").read_text().split()),
}
checks = {
    "tutorial_outputs_reproduce": facts["planned"] == {1: 4, 2: 3, 3: 2} and facts["loop"] == {1: 3, 2: 2, 3: 2} and facts["fixed"] == {1: 1, 2: 1, 3: 2},
    "fixed_name_sometimes": facts["fixed_same"] == "sometimes",
    "published_name_never": facts["published_same"] == "never",
    "collision_needs_same_pickup_month": facts["fixed_same_when_pickup_months_agree"] == "always" and facts["fixed_same_when_pickup_months_differ"] == "never",
    "varying_by_pickup_month_is_not_enough": facts["pickup_name_same"] == "sometimes",
    "january_needs_all_three": facts["needs_january"] == ["partition 2024-01", "partition 2024-02", "partition 2024-03"],
    "march_file_has_no_january_trip": "2024-01" not in per_file_month["2024-03"],
    "january_is_right_without_waiting_for_march": facts["january_before_march"][1] == 4,
    "march_join_is_safe_in_the_loop": facts["too_late_for_march"] == [] and facts["loop"][3] == facts["planned"][3],
    "same_path_loses_data_only_if_the_write_replaces": facts["fixed_append"] == {1: 4, 2: 3, 3: 2},
    "undeclared_writes_are_not_seen": facts["undeclared_january_trips"] == 1 and facts["published_same"] == "never",
}
print(json.dumps({"facts": facts, "checks": checks}, indent=1))
