"""Construct matched Wend callback conditions and held-out transfer questions.

Produces two valid `dens` case directories under `experiments/focus/cases/`:
- `wend-relevant`: `cases/wend-catch` + 5 concise, grounded callbacks to already-known
  distant premises (`p_fixed`, `p_replace`, `p_two`+`p_pub`, `p_descr`, `c_needs`+`p_stray`).
- `wend-irrelevant`: `cases/wend-catch` + 5 exact word-count-matched grounded callbacks
  at the exact same 5 insertion points recalling true, already-known facts that are
  irrelevant to the local derivation (`p_loop`, `p_dir`, `p_loop`+`p_stray`, `p_replace`,
  `p_fixed`+`p_pub`).

Neither condition adds any new claims or rules to `U`, and neither states the answers
to the 5 held-out transfer questions in `experiments/focus/heldout_transfer.json`.
"""

from __future__ import annotations

import copy
import shutil
from pathlib import Path

from dens import disclose, erst, ground
from dens.model import Case, read, sha, write

ROOT = Path(__file__).resolve().parents[2]
ORIG = ROOT / "cases/wend-catch"
OUT = ROOT / "experiments/focus/cases"

# Five insertion slots: insert right BEFORE `before_edu` (original EDU id).
# Word counts are matched slot-by-slot (15, 11, 16, 11, 15 = 68 words total).
SLOTS = [
    {
        "slot": 1,
        "before_edu": "e12",
        "relevant": {
            "text": "Recall that the fixed name carries only the pickup month, nothing about the input file.",
            "u": ["p_fixed"],
            "rel": "context-background",
        },
        "irrelevant": {
            "text": "Recall that the monthly loop splits one file, joins that month, then takes the next.",
            "u": ["p_loop"],
            "rel": "context-background",
        },
    },
    {
        "slot": 2,
        "before_edu": "e13",
        "relevant": {
            "text": "Recall that writing a file to an existing path replaces it.",
            "u": ["p_replace"],
            "rel": "context-background",
        },
        "irrelevant": {
            "text": "Recall that joining a month reads whatever sits in its directory.",
            "u": ["p_dir"],
            "rel": "context-background",
        },
    },
    {
        "slot": 3,
        "before_edu": "e14",
        "relevant": {
            "text": "Recall that the good path includes the published month, which always differs between two input files.",
            "u": ["p_pub", "p_two"],
            "rel": "context-background",
        },
        "irrelevant": {
            "text": "Recall that February's file holds a January trip, while the loop joins each month in turn.",
            "u": ["p_stray", "p_loop"],
            "rel": "context-background",
        },
    },
    {
        "slot": 4,
        "before_edu": "e15",
        "relevant": {
            "text": "Recall that wend compares path descriptions before reading any actual data.",
            "u": ["p_descr"],
            "rel": "context-background",
        },
        "irrelevant": {
            "text": "Recall that writing a file to an existing path replaces it.",
            "u": ["p_replace"],
            "rel": "context-background",
        },
    },
    {
        "slot": 5,
        "before_edu": "e46",
        "relevant": {
            "text": "Recall that joining January must wait for all three splits, and February holds January's trip.",
            "u": ["c_needs", "p_stray"],
            "rel": "context-background",
        },
        "irrelevant": {
            "text": "Recall that the fixed name drops the source file, whereas the good name includes it.",
            "u": ["p_fixed", "p_pub"],
            "rel": "context-background",
        },
    },
]

HELDOUT_TRANSFER = {
    "description": (
        "Held-out transfer questions for the Wend taxi domain. None of these five questions "
        "were used to choose callback placements, and none of their answers are stated directly "
        "in original, wend-relevant, or wend-irrelevant. Ground-truth outcomes are checked against "
        "cases/wend-catch/witness.json."
    ),
    "questions": [
        {
            "id": "ht_append_mode",
            "text": (
                "If writing to an existing path appended rows instead of replacing them, would "
                "`relate_runs` still report `'sometimes'` for the fixed name, and would January's "
                "trips still be lost? Why?"
            ),
            "kind": "transfer",
            "goal": ["R_same", "R_over"],
            "witness_check": "fixed_same == 'sometimes' and fixed_append == {1: 4, 2: 3, 3: 2}",
            "answer": (
                "Yes, relate_runs still reports 'sometimes' (collision depends on p_fixed, p_mix, c_free, "
                "not replacement); no trips would be lost because replacement (p_replace / R_over) is what "
                "causes data loss."
            ),
        },
        {
            "id": "ht_year_only",
            "text": (
                "Suppose each part were named `from-2024.csv` using only the published year and not "
                "the published month. Could January's and February's 2024 files still collide? Why?"
            ),
            "kind": "transfer",
            "goal": ["R_same", "R_never"],
            "witness_check": "published_same == 'never' requires Differ(file_year, file_month)",
            "answer": (
                "Yes: January and February 2024 share the same published year, so the path would again "
                "vary only by pickup month and lack a field guaranteed to differ between the two files."
            ),
        },
        {
            "id": "ht_april_file",
            "text": (
                "Suppose a fourth raw file for April 2024 (holding only April trips) is added to `RAW`. "
                "Would joining January now have to wait for April's split too? Why?"
            ),
            "kind": "transfer",
            "goal": ["R_needs", "R_march", "R_all"],
            "witness_check": "EffectGraph checks path descriptions with blank pickup months for any month",
            "answer": (
                "Yes: wend checks path descriptions with blank pickup months for every possible month "
                "without reading files, so April's split may write into January's directory."
            ),
        },
        {
            "id": "ht_pub_in_loop",
            "text": (
                "If you already switched to the safe `partition` path (with published month in the name), "
                "does running the month-by-month loop still produce the wrong January count? Why?"
            ),
            "kind": "transfer",
            "goal": ["R_never", "R_early", "R_miss"],
            "witness_check": "loop == {1: 3, 2: 2, 3: 2} even using safe partition paths",
            "answer": (
                "Yes: the published month prevents overwriting (R_never), not joining too early (R_early); "
                "February's file is still split after January is joined, so its January trip is missed (R_miss)."
            ),
        },
        {
            "id": "ht_jan_before_march",
            "text": (
                "If you split January and February first and then join January before splitting March, "
                "would January's actual output miss a trip, and would `wend` still say January must wait "
                "for March? Why?"
            ),
            "kind": "transfer",
            "goal": ["R_march", "R_needs", "R_miss"],
            "witness_check": "january_before_march == {1: 4, 2: 3, 3: 2} while needs_january includes partition 2024-03",
            "answer": (
                "No trip is missed in the actual run (only February has a stray January trip), but wend "
                "still requires waiting for March because it checks descriptions and does not inspect March's data."
            ),
        },
    ],
}


def _build_condition(kind: str) -> Path:
    assert kind in ("relevant", "irrelevant")
    orig_case = read(ORIG / "case.json")
    orig_D = read(ORIG / "D.json")
    orig_M = read(ORIG / "M.json")

    slot_by_before = {s["before_edu"]: s for s in SLOTS}

    # 1. Build new units list and mapping from old EDU id/ordinal -> new EDU id/ordinal.
    new_units = []
    old_edu_to_new_id: dict[str, str] = {}
    old_ord_to_new_ord: dict[int, int] = {}
    inserted_ord_for_old_ord: dict[int, tuple[int, dict]] = {}

    old_edu_ord = 0
    new_edu_ord = 0
    for u in orig_case["units"]:
        if u.get("kind", "edu") == "edu":
            old_edu_ord += 1
            if u["id"] in slot_by_before:
                slot = slot_by_before[u["id"]]
                spec = slot[kind]
                new_edu_ord += 1
                cb_id = f"e{new_edu_ord}"
                text = spec["text"]
                new_units.append(
                    {
                        "id": cb_id,
                        "kind": "edu",
                        "n": len(text.split()),
                        "sha256": sha(text),
                        "text": text,
                    }
                )
                inserted_ord_for_old_ord[old_edu_ord] = (new_edu_ord, slot)
            new_edu_ord += 1
            new_id = f"e{new_edu_ord}"
            old_edu_to_new_id[u["id"]] = new_id
            old_ord_to_new_ord[old_edu_ord] = new_edu_ord
            nu = copy.deepcopy(u)
            nu["id"] = new_id
            new_units.append(nu)
        else:
            new_units.append(copy.deepcopy(u))

    # 2. Shift spans in D.json and attach each inserted callback as a pre-nuclear satellite
    #    of the immediately following EDU (preserving a valid projective eRST tree).
    def shift_span(span: list[int]) -> list[int]:
        a, b = span
        # If an inserted callback precedes `a`, include it in the span that starts at `a`
        # so the composite [cb, a] replaces leaf [a, a] seamlessly!
        new_a = inserted_ord_for_old_ord[a][0] if a in inserted_ord_for_old_ord else old_ord_to_new_ord[a]
        new_b = old_ord_to_new_ord[b]
        return [new_a, new_b]

    new_rels = []
    # Add wrapper relations for each inserted callback + its following EDU.
    for old_k, (cb_ord, slot) in sorted(inserted_ord_for_old_ord.items()):
        target_ord = old_ord_to_new_ord[old_k]
        assert target_ord == cb_ord + 1
        new_rels.append(
            {
                "id": f"rcb{slot['slot']}",
                "rel": slot[kind]["rel"],
                "nucleus": [target_ord, target_ord],
                "satellite": [cb_ord, cb_ord],
            }
        )

    for r in orig_D["relations"]:
        nr = copy.deepcopy(r)
        if "parts" in nr:
            nr["parts"] = [shift_span(p) for p in nr["parts"]]
        else:
            nr["nucleus"] = shift_span(nr["nucleus"])
            nr["satellite"] = shift_span(nr["satellite"])
        new_rels.append(nr)

    new_signals = []
    for s in orig_D.get("signals", []):
        ns = copy.deepcopy(s)
        if ns.get("edu") in old_edu_to_new_id:
            ns["edu"] = old_edu_to_new_id[ns["edu"]]
        new_signals.append(ns)
    for old_k, (cb_ord, slot) in sorted(inserted_ord_for_old_ord.items()):
        new_signals.append(
            {
                "id": f"gcb{slot['slot']}",
                "on": f"rcb{slot['slot']}",
                "type": "lexical",
                "subtype": "indicative_word",
                "edu": f"e{cb_ord}",
                "text": "Recall",
            }
        )

    new_D = {"relations": new_rels, "secondary": [], "signals": new_signals}

    # 3. Remap M.json and add explicit `states` entries for each callback EDU.
    new_map = []
    for m in orig_M["map"]:
        nm = copy.deepcopy(m)
        if "at" in nm:
            nm["at"] = [old_edu_to_new_id.get(u, u) for u in nm["at"]]
        new_map.append(nm)
    for old_k, (cb_ord, slot) in sorted(inserted_ord_for_old_ord.items()):
        new_map.append(
            {
                "id": f"mcb{slot['slot']}",
                "at": [f"e{cb_ord}"],
                "act": "states",
                "u": list(slot[kind]["u"]),
                "note": f"callback slot {slot['slot']} ({kind})",
            }
        )
    new_M = {"annotator": "a", "map": new_map}

    # 4. Write out the case directory.
    dest = OUT / f"wend-{kind}"
    dest.mkdir(parents=True, exist_ok=True)
    case_obj = copy.deepcopy(orig_case)
    case_obj["id"] = f"wend-{kind}"
    case_obj["title"] = f"Wend taxi tutorial ({kind} callbacks)"
    case_obj["situation"] = (
        f"Controlled variant of wend-catch with 5 {kind} callbacks (68 words) recalling "
        "already-disclosed facts without adding any new claims or rules to U."
    )
    case_obj["units"] = new_units
    write(dest / "case.json", case_obj)
    write(dest / "D.a.json", new_D)
    write(dest / "D.json", new_D)
    write(dest / "M.a.json", new_M)
    write(dest / "M.json", new_M)
    for shared in ("U.json", "Q.json", "audience.json", "witness.json"):
        shutil.copy2(ORIG / shared, dest / shared)

    # Also write plain edus.txt for human inspection and blinded annotation.
    lines = []
    for u in new_units:
        if u.get("kind", "edu") == "edu":
            lines.append(u["text"])
        else:
            lines.append("```")
            lines.append(u["text"])
            lines.append("```")
    (dest / "edus.txt").write_text("\n".join(lines) + "\n", encoding="utf8")

    # 5. Validate with dens validators!
    c = Case(dest)
    errs = ground.validate(c.U) + erst.check(c.D, len(c.edus)) + disclose.validate(c)
    erst.locate_signals(c.D, c.edus)
    if errs:
        raise RuntimeError(f"Validation failed for wend-{kind}: {errs}")
    return dest


def main():
    # Verify exact slot-by-slot and total word-count parity first!
    for s in SLOTS:
        rw = len(s["relevant"]["text"].split())
        iw = len(s["irrelevant"]["text"].split())
        assert rw == iw, f"Slot {s['slot']} word mismatch: {rw} vs {iw}"

    rel_dir = _build_condition("relevant")
    irr_dir = _build_condition("irrelevant")

    # Verify witness.json backs the held-out transfer questions.
    wit = read(ORIG / "witness.json")["facts"]
    assert wit["fixed_same"] == "sometimes"
    assert wit["published_same"] == "never"
    assert wit["fixed_append"] == {"1": 4, "2": 3, "3": 2}
    assert wit["loop"] == {"1": 3, "2": 2, "3": 2}
    assert wit["january_before_march"] == {"1": 4, "2": 3, "3": 2}
    assert "partition 2024-03" in wit["needs_january"]

    write(ROOT / "experiments/focus/heldout_transfer.json", HELDOUT_TRANSFER)

    c_orig = Case(ORIG)
    c_rel = Case(rel_dir)
    c_irr = Case(irr_dir)
    assert c_rel.words() == c_irr.words(), f"Total word mismatch: {c_rel.words()} vs {c_irr.words()}"
    assert len(c_rel.edus) == len(c_irr.edus), "EDU count mismatch"
    print(
        f"OK: original={c_orig.words()}w/{len(c_orig.edus)} EDUs, "
        f"relevant={c_rel.words()}w/{len(c_rel.edus)} EDUs, "
        f"irrelevant={c_irr.words()}w/{len(c_irr.edus)} EDUs"
    )


if __name__ == "__main__":
    main()
