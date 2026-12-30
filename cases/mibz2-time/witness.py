"""The figures of post 14, recomputed from the records in the mibz2 repository.

    python cases/mibz2-time/witness.py path/to/mibz2 > cases/mibz2-time/witness.json

Reads files as they are at the commit below. It runs no decoder and measures nothing new.
"""
import csv
import io
import json
import re
import subprocess
import sys

COMMIT = "8c7a3476f5b373cc31d70acfc487cc373b538bf3"
show = lambda f: subprocess.run(["git", "-C", sys.argv[1], "show", f"{COMMIT}:{f}"], check=True, capture_output=True, text=True).stdout
out = {"commit": COMMIT}

BUILD, FOLLOW, WRITE = ("pass1", "induction", "wiring"), ("chase_or_walk",), ("spelling", "spell_settle")
builds = json.loads(show("research/cost-map/results/i9-stage-counters.json"))["builds"]["default"]
out["cycle_shares"] = {}
for mode, b in builds.items():
    s = {k: v["cycle_share_pct"] for k, v in b["roles"]["all"]["stages"].items()}
    part = lambda ks: round(sum(s.get(k, 0) for k in ks), 1)
    out["cycle_shares"][mode] = {"build": part(BUILD), "follow": part(FOLLOW), "write": part(WRITE),
                                 "rest": round(100 - part(BUILD + FOLLOW + WRITE), 1), "write_includes_settling": "spell_settle" in s}

# If one hop costs no less than one step of the full walk, ten times the hops costs at most ten times "use"
one = out["cycle_shares"]["1t"]
use, build, rest = one["follow"] + one["write"], one["build"], one["rest"]
out["largest_gain_if_a_step_costs_no_more_than_a_hop"] = {
    "build_and_use_only": round(10 * use / (build + use), 1), "use_and_rest_only": round((10 * use + rest) / (use + rest), 1),
    "all": round((10 * use + rest) / (build + use + rest), 1)}

first = json.loads(show("research/explainer-film/fixtures/bench.json"))["first"]
out["first_release_gain"] = dict(zip(map(str, first["threads"]), first["ratio"]))

rows = [[float(x) for x in l.strip("| ").split("|")] for l in show("docs/journal/2026-11-20-working-backwards.md").splitlines()
        if re.match(r"\| \d+ \|", l)]
out["statement_ids"] = {"blocks": [int(r[0]) for r in rows], "text_mean": round(sum(r[4] for r in rows) / len(rows), 1),
                        "one_row_runs_mean": round(sum(r[3] for r in rows) / len(rows), 1), "text_range": [min(r[4] for r in rows), max(r[4] for r in rows)],
                        "one_row_runs_range": [min(r[3] for r in rows), max(r[3] for r in rows)]}

out["blocks"] = {}
census = [r for r in csv.DictReader(io.StringIO(show("research/cost-map/results/all-corpora-blocks.tsv")), delimiter="\t") if int(r["n"]) >= 100000]
for c in ("wikidata", "text"):
    b = [r for r in census if r["corpus"] == c]
    took = [r for r in b if r["is_open_1t"] == "1"]
    thin = [float(r["frac_rows_thin"]) for r in b]
    out["blocks"][c] = {"full_blocks": len(b), "took_shortcuts": len(took), "rows_in_short_runs": [min(thin), max(thin)],
                        "rows_per_hop": round(sum(int(r["n"]) for r in took) / sum(int(r["m"]) for r in took), 1) if took else None}
b = next(r for r in census if r["corpus"] == "wikidata" and r["block"] == "1")
out["block_of_post_13"] = {"rows": int(b["n"]), "hops": int(b["m"])}

rust = show("src/open.rs"), show("src/bwt.rs")
out["code"] = {k: re.search(k + r": [^=]*= ([^;]+);", s)[1] for k, s in (("LIMIT", rust[0]), ("OPEN_OUTRIGHT", rust[0]), ("OPEN_BAND", rust[0]),
                                                                       ("DENSE_M_RATIO", rust[0]), ("FLAGGED_LANES", rust[1]))}
w, t, st = out["blocks"]["wikidata"], out["blocks"]["text"], out["statement_ids"]
out["checks"] = {
    "one_thread_shares_are_29_and_26": (round(build), round(use)) == (29, 26),
    "using_is_half_following_and_half_writing": abs(one["follow"] - one["write"]) < 1,
    "building_costs_more_than_using_only_in_some_modes": build > use and out["cycle_shares"]["10t_direct"]["build"] < sum(
        out["cycle_shares"]["10t_direct"][k] for k in ("follow", "write")),
    "ids_are_5_percent_of_text_and_62_of_one_row_runs": (round(st["text_mean"]), round(st["one_row_runs_mean"])) == (5, 62),
    "every_full_wikidata_block_takes_the_shortcuts": w["took_shortcuts"] == w["full_blocks"],
    "no_full_prose_block_does": t["took_shortcuts"] == 0,
    "about_ten_rows_per_hop_in_post_13s_block": round(out["block_of_post_13"]["rows"] / out["block_of_post_13"]["hops"]) == 10,
    "prose_uses_32_walks": out["code"]["FLAGGED_LANES"] == "32"}
print(json.dumps(out, indent=1))
