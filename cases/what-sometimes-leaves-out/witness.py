"""uv run --no-project -p 3.14 --with wend==0.6.1 cases/what-sometimes-leaves-out/witness.py"""
import contextlib
import io
import json
from pathlib import Path
from runpy import run_path

fixture = Path(__file__).resolve().parents[1] / "wend-catch" / "witness.py"
expected = json.loads(fixture.with_suffix(".json").read_text())
with contextlib.redirect_stdout(io.StringIO()) as capture:
    job = run_path(str(fixture))
out = job["fixed_name"].paths["out"]
result = job["relate_runs"](out, out, *job["two"])
example = next(e for e in result.examples if e.how == "same")
a, b = example.a_bindings, example.b_bindings
# Reduced model, source order fixed. Keep origin as a label outside the CSV.
rows = [(f"{y}-{m:02}", day) for (y, m), days in job["RAW"].items()
        for day in days if day == "2024-01-31"]
assert [source for source, _ in rows] == ["2024-01", "2024-02"]
checks = dict(
    reproduce_fixture=json.loads(capture.getvalue()) == expected,
    same_path=example.a_path == example.b_path,
    same_pickup=(a["year"], a["month"]) == (b["year"], b["month"]),
    different_sources=(a["file_year"], a["file_month"]) != (b["file_year"], b["file_month"]),
    date_ties=rows[0][1] == rows[1][1],
    origin_separates=rows[0][0] != rows[1][0],
)
assert all(checks.values())
print(json.dumps(dict(checks=checks, verdict=result.same, path=example.a_path, left=a, right=b,
                      model=dict(both=rows, early=rows[:1], replacement=rows[1:])), indent=2))
