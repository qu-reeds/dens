"""Reproducible equal-length blinded comparison receipt.

Verifies every draft (PR #3, Blinded Ordinary LLM, Blinded Suggestion-Guided) on
both Wend and Banana (mibz2-post9) through Lean `wreplay` (and PR #3 `replay` where
base U tags apply), checks exact plain-text parity against raw blinded outputs, and
scores held-out `Q.json` questions plus reserved transfer probes.
"""

from pathlib import Path

from dens import construct, effects, witness as W
from dens.model import Case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ROOT / "cases"


def _wend_wtheory():
    c = Case(CASES / "wend-catch")
    base = effects.theory(c, assume="all")
    extra_facts = [
        {"id": "p_same_pub_year", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        {"id": "p_same_pub_month", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        {"id": "c_pub_year_collides", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        {"id": "c_pub_month_collides", "status": "verified", "evidence": ["ev_wit"], "scope": []},
    ]
    extra_rules = [
        {
            "cert": {"id": "W_key_inj", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "mechanism",
            "premises": ["p_two", "p_pub"],
            "witnessPremises": [W.make_wreq("hasRule", id="R_never")],
            "conclusion": "c_never",
        },
        {
            "cert": {"id": "R_pub_year_transfer", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "entails",
            "premises": ["p_mix", "p_same_pub_year"],
            "witnessPremises": [W.make_wreq("hasRule", id="W_key_inj")],
            "conclusion": "c_pub_year_collides",
        },
        {
            "cert": {"id": "R_pub_month_transfer", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "entails",
            "premises": ["p_mix", "p_same_pub_month"],
            "witnessPremises": [W.make_wreq("hasRule", id="W_key_inj")],
            "conclusion": "c_pub_month_collides",
        },
    ]
    return c, W.lift_theory(base, extra_facts=extra_facts, extra_rules=extra_rules)


def _banana_wtheory(assume="all"):
    c = Case(CASES / "mibz2-post9/v062")
    base = effects.theory(c, assume=assume)
    extra_facts = [
        {"id": "c_row_table", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        {"id": "c_need_next", "status": "verified", "evidence": ["ev_wit"], "scope": []},
    ]
    extra_rules = [
        {
            "cert": {"id": "W_fd_banana", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "mechanism",
            "premises": ["c_entry", "c_row_table"],
            "witnessPremises": [],
            "conclusion": "c_entry",
        },
        {
            "cert": {"id": "R_layout_from_wit", "status": "verified", "evidence": ["ev_wit", "ev_open"], "scope": []},
            "kind": "entails",
            "premises": [],
            "witnessPremises": [W.make_wreq("explainsAvoid", claim="c_hop", avoid="c_pack")],
            "conclusion": "c_layout",
        },
        {
            "cert": {"id": "R_need_next_from_wit", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "entails",
            "premises": ["c_share"],
            "witnessPremises": [W.make_wreq("hasRule", id="W_fd_banana")],
            "conclusion": "c_need_next",
        },
    ]
    return c, W.lift_theory(base, extra_facts=extra_facts, extra_rules=extra_rules)


WEND_RESERVED = [
    {"id": "q_same", "goal": ["R_same"]},
    {"id": "q_loss", "goal": ["R_over"]},
    {"id": "q_never", "goal": ["R_never"]},
    {"id": "q_pickup", "goal": ["c_pickup"]},
    {"id": "q_declared", "goal": ["c_declared"]},
    {"id": "q_pub_year", "goal": ["c_pub_year_collides"]},
    {"id": "q_pub_month", "goal": ["c_pub_month_collides"]},
]

BANANA_RESERVED = [
    {"id": "q_what", "goal": ["c_word"]},
    {"id": "q_return", "goal": ["c_any"]},
    {"id": "q_origin", "goal": ["c_term"]},
    {"id": "q_hop", "goal": ["R_hop"]},
    {"id": "q_layout", "goal": ["c_layout"]},
    {"id": "q_pack", "goal": [["R_why", "R_why2"]]},
    {"id": "q_dict", "goal": ["R_dict"]},
    {"id": "q_fd_next", "goal": ["c_need_next"]},
]


def _eval_dens_md(case, wtheory, md_path, questions, *, raw_path=None, probe_offers=()):
    text = md_path.read_text()
    plain = construct.plain(text)
    if raw_path is not None:
        raw = raw_path.read_text()
        if plain.strip() != raw.strip():
            raise AssertionError(f"plain text mismatch between {md_path.name} and {raw_path.name}")
    units = construct.parse_prose(text)
    frames = [
        {"unit": "prior", "pos": -1, "ids": [*case.audience.get("claims", []), *case.audience.get("relations", [])]}
    ] + [{"unit": u["id"], "pos": u["line"], "ids": u["u"]} for u in units]
    if probe_offers:
        frames.append({"unit": "probe_transfer", "pos": 9999, "ids": list(probe_offers)})
    report = W.check_witness(W.project_witness(wtheory, frames, budget=4, questions=questions))
    end = report["trace"][-1]
    facts_set = set(end["state"]["facts"])
    excluded_rivals = sorted(
        r["id"]
        for r in case.U.get("rivals", [])
        if r.get("excluded_by") and any(set(cl) <= facts_set for cl in r["excluded_by"])
    )
    words = len(plain.split())
    lines = len([ln for ln in plain.splitlines() if ln.strip()])
    return {
        "words": words,
        "lines": lines,
        "avg_words_per_line": round(words / max(lines, 1), 1),
        "answers": end["answers"],
        "facts": end["state"]["facts"],
        "used": end["state"]["used"],
        "blocked": end["blocked"],
        "excluded_rivals": excluded_rivals,
        "depths": end["depths"],
        "witnesses": end["witnesses"],
    }


def _eval_case_baseline(case, wtheory, questions, *, assume="all", probe_offers=()):
    """Evaluate an existing PR #3 case (e.g. mibz2-post9/v062) lifted into WTheory."""
    rep = effects.evaluate(case, strict=False, assume=assume)
    frames = [{"unit": r["unit"], "pos": r["pos"], "ids": r["ids"]} for r in rep["trace"]]
    if probe_offers:
        frames.append({"unit": "probe_transfer", "pos": 9999, "ids": list(probe_offers)})
    report = W.check_witness(W.project_witness(wtheory, frames, budget=4, questions=questions))
    end = report["trace"][-1]
    facts_set = set(end["state"]["facts"])
    excluded_rivals = sorted(
        r["id"]
        for r in case.U.get("rivals", [])
        if r.get("excluded_by") and any(set(cl) <= facts_set for cl in r["excluded_by"])
    )
    text = (case.path / "edus.txt").read_text()
    words = len(text.split())
    lines = len([ln for ln in text.splitlines() if ln.strip()])
    return {
        "words": words,
        "lines": lines,
        "avg_words_per_line": round(words / max(lines, 1), 1),
        "answers": end["answers"],
        "facts": end["state"]["facts"],
        "used": end["state"]["used"],
        "blocked": end["blocked"],
        "excluded_rivals": excluded_rivals,
    }


def _fmt(xs):
    return ", ".join(f"`{x}`" for x in xs) or "—"


def receipt():
    yield "# Blinded Equal-Length Comparison Receipt"
    yield ""
    yield "Generated by [compare.py](compare.py). Every trace is differentially checked by Lean `wreplay`."
    yield "All blinded drafts were produced by isolated subagents that never saw `Q.json` or any reserved"
    yield "probe questions. Plain text extracted from each `.dens.md` file is verified verbatim against its"
    yield "`.raw.txt` output. These are checked structural coverage results under explicit line-by-line"
    yield "annotations, **not** human reader validation."
    yield ""

    # Task A: Wend (exact 180-word 3-way comparison)
    c_wend, wt_wend = _wend_wtheory()
    wend_probes = ("R_pub_year_transfer", "R_pub_month_transfer")
    wend_arms = [
        ("PR #3 (`wend.dens.md`, saw Q)", ROOT / "experiments/effects/wend.dens.md", None),
        ("Blinded Ordinary LLM (no Q, no suggest)", HERE / "wend_ordinary.dens.md", HERE / "wend_ordinary.raw.txt"),
        ("Blinded Suggestion-Guided (no Q, `suggest`)", HERE / "wend_suggested.dens.md", HERE / "wend_suggested.raw.txt"),
    ]
    yield "## 1. Wend Path-Collision & Naming Transfer (180 words exact)"
    yield ""
    yield "All three drafts are **180 words** exactly. The `probe_transfer` suffix offers only the"
    yield "witness-dependent transfer rules `R_pub_year_transfer` and `R_pub_month_transfer`, testing"
    yield "whether the draft's constructed witnesses unlock the reserved publication-year and"
    yield "cross-year publication-month probes."
    yield ""
    yield "| Arm | Words | Lines (w/line) | Held-out + reserved goals met (of 7) | Excluded rivals | Reserved probes unlocked |"
    yield "|---|---:|---:|---|---|---|"
    wend_details = []
    for label, md, raw in wend_arms:
        res = _eval_dens_md(c_wend, wt_wend, md, WEND_RESERVED, raw_path=raw, probe_offers=wend_probes)
        wend_details.append((label, res))
        unlocked = [q for q in ("q_pub_year", "q_pub_month") if q in res["answers"]]
        yield (
            f"| {label} | {res['words']} | {res['lines']} ({res['avg_words_per_line']}) | "
            f"{len(res['answers'])}/7: {_fmt(res['answers'])} | {_fmt(res['excluded_rivals'])} | {_fmt(unlocked)} |"
        )
    yield ""
    yield "Notes on Wend trade-offs:"
    yield "- PR #3's `wend.dens.md` had direct access to `q_same`, `q_loss`, `q_never`, `q_pickup` and uses a"
    yield "  conversational 14-line reveal cadence (12.9 words/line), but misses `v_order` (`c_when`),"
    yield "  `q_declared`, `q_pub_year`, and `q_pub_month`."
    yield "- Blinded Ordinary LLM covers `q_same`, `q_loss`, `q_never`, `q_declared`, and `c_when`, but misses"
    yield "  all three naming-transfer probes (`q_pickup`, `q_pub_year`, `q_pub_month`)."
    yield "- Blinded Suggestion-Guided covers all 7/7 goals and excludes `v_order` at the exact same 180 words,"
    yield "  at the cost of higher sentence density (7 lines, 25.7 words/line)."
    yield ""

    # Task B: Banana / mibz2-post9 (120-word equal-length pair + PR #3 v053/v062 reference)
    c_film, wt_film = _banana_wtheory(assume="all")
    c_v053 = Case(CASES / "mibz2-post9/v053")
    banana_probes = ("R_layout_from_wit", "R_need_next_from_wit")

    v053_res = _eval_case_baseline(c_v053, wt_film, BANANA_RESERVED, assume="all", probe_offers=banana_probes)
    v062_res = _eval_case_baseline(c_film, wt_film, BANANA_RESERVED, assume="all", probe_offers=banana_probes)
    ord_direct = _eval_dens_md(c_film, wt_film, HERE / "banana_ordinary.dens.md", BANANA_RESERVED, raw_path=HERE / "banana_ordinary.raw.txt")
    ord_probe = _eval_dens_md(c_film, wt_film, HERE / "banana_ordinary.dens.md", BANANA_RESERVED, raw_path=HERE / "banana_ordinary.raw.txt", probe_offers=banana_probes)
    sug_direct = _eval_dens_md(c_film, wt_film, HERE / "banana_suggested.dens.md", BANANA_RESERVED, raw_path=HERE / "banana_suggested.raw.txt")
    sug_probe = _eval_dens_md(c_film, wt_film, HERE / "banana_suggested.dens.md", BANANA_RESERVED, raw_path=HERE / "banana_suggested.raw.txt", probe_offers=banana_probes)

    yield "## 2. Banana-Block First-Return Table & FD Counterexample (120 words equal length)"
    yield ""
    yield "The two blinded arms are **120 words** exactly. PR #3's shorter social drafts (`v053`, `v062`)"
    yield "are included as published references (not equal-length comparators). We report both **direct**"
    yield "coverage (only rules explicitly offered by the draft) and **+transfer probe** (offering"
    yield "`R_layout_from_wit` and `R_need_next_from_wit` at the end to test latent witness capability)."
    yield ""
    yield "| Arm | Words | Lines (w/line) | Goals met (of 8) | Excluded rivals | Banana FD (`q_fd_next`) |"
    yield "|---|---:|---:|---|---|---|"
    rows = [
        ("PR #3 ref: `mibz2-post9/v053` (+probe, all keys)", v053_res),
        ("PR #3 ref: `mibz2-post9/v062` (+probe, all keys)", v062_res),
        ("Blinded Ordinary LLM (120w, direct)", ord_direct),
        ("Blinded Ordinary LLM (120w, +probe)", ord_probe),
        ("Blinded Suggestion-Guided (120w, direct)", sug_direct),
        ("Blinded Suggestion-Guided (120w, +probe)", sug_probe),
    ]
    for label, res in rows:
        fd = "yes (`c_need_next`)" if "q_fd_next" in res["answers"] else "no"
        yield (
            f"| {label} | {res['words']} | {res['lines']} ({res['avg_words_per_line']}) | "
            f"{len(res['answers'])}/8: {_fmt(res['answers'])} | {_fmt(res['excluded_rivals'])} | {fd} |"
        )
    yield ""
    yield "Notes on Banana trade-offs:"
    yield "- Blinded Ordinary LLM avoids the false `X_enable` link and supplies `R_hop` (so offering the"
    yield "  external `R_layout_from_wit` probe *does* derive `c_layout` latently at height 2, whereas direct"
    yield "  coverage lacks `c_layout` and leaves `v_enable` live). Crucially, even though it prints all 6"
    yield "  banana rows (`c_row_table`), it never draws the FD counterexample witness `W_fd_banana`, so"
    yield "  `q_fd_next` (`c_need_next`) fails both directly and under the transfer probe."
    yield "- Blinded Suggestion-Guided derives BOTH `c_layout` (via `R_hop` + `explainsAvoid`) and"
    yield "  `c_need_next` (via `W_fd_banana` + `R_need_next_from_wit`) directly at 120 words, excluding"
    yield "  `v_enable` and meeting 8/8 goals."
    yield "- Neither 120-word draft qualifies the post-hoc status of `R_why`/`R_why2` (the conditional"
    yield "  scope keys must be enabled for `q_pack`), nor covers `c_short` (real Wikidata 1-byte hops)."


if __name__ == "__main__":
    print("\n".join(receipt()))
