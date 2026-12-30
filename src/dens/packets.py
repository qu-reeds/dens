"""Self-contained prompts for the stages an annotator does, built from the runbook and a case."""
import random
from pathlib import Path

from .disclose import edges
from .model import dumps

_CLONE = Path(__file__).resolve().parents[2] / "runbook"
RUNBOOK = _CLONE if (_CLONE / "discourse.md").exists() else Path(__file__).resolve().parent / "runbook"    # the wheel carries a copy


def guide(name):
    return (RUNBOOK / f"{name}.md").read_text(encoding="utf8").strip()


def text_block(case, numbered=True):
    if not case.has_text:
        raise ValueError(f"{case.id}: this case's text is private. Set DENS_CORPUS to the corpus checkout.")
    out = []
    for u in case.units:
        if u["kind"] == "exhibit":
            out.append(f"\n({u['id']}, exhibit)\n```\n{u['text']}\n```\n" if numbered else f"\n```\n{u['text']}\n```\n")
        else:
            out.append(f"[{case.edu_no[u['id']]}] {u['id']}: {u['text']}" if numbered else u["text"])
    return "\n".join(out)


def discourse(case):
    head = f"\n\n---\n\n## The text\n\n{case.meta.get('situation', '')}\n\n"
    return guide("discourse") + head + text_block(case) + "\n"


def mapping(case, stage="map"):
    if not case.D:
        raise ValueError(f"{case.id} has no D.json yet. Adjudicate the discourse first, or copy D.a.json to D.json if there is only one.")
    parts = [guide("map")] if stage == "map" else [guide("map"), guide("review")]
    E = [f"{e['id']}: {e['rel']} " + (f"parts {e['parts']}" if "parts" in e else f"nucleus {e.get('nucleus', e.get('target'))} "
         f"satellite {e.get('satellite', e.get('source'))}") for e in edges(case).values()]
    parts += [f"## The text\n\n{case.meta.get('situation', '')}\n\n{text_block(case)}", "## D\n\n" + "\n".join(E),
              f"## U\n\n```json\n{dumps(case.U)}\n```", f"## Audience\n\n```json\n{dumps(case.audience)}\n```",
              f"## Questions\n\n```json\n{dumps(case.Q)}\n```"]
    return "\n\n---\n\n".join(parts) + "\n"


def reader(blocks):
    """One reader's packet: [(situation, text or None, questions)]."""
    out = [guide("reader")]
    for i, (sit, text, qs) in enumerate(blocks, 1):
        out.append(f"## Part {i}\n\n{sit}\n\n" + (f"### Text\n\n{text}\n\n" if text else "### Text\n\n(You have no text for this part. Answer from what you know.)\n\n")
                   + "### Questions\n\n" + "\n".join(f"- `{q['id']}` {q['text']}" for q in qs))
    return "\n\n---\n\n".join(out) + "\n"


def grading(questions, answers, seed=0):
    """answers: {reader: {qid: text}}. Returns (packet, key) with readers hidden behind shuffled ids."""
    rng, key, out = random.Random(seed), {}, [guide("grade")]
    for q in questions:
        rows = [(r, a[q["id"]]) for r, a in answers.items() if q["id"] in a]
        rng.shuffle(rows)
        lines = []
        for i, (r, a) in enumerate(rows, 1):
            k = f"{q['id']}.{i}"
            key[k] = [r, q["id"]]
            lines.append(f"- `{k}` {a}")
        out.append(f"## {q['id']}\n\nQuestion: {q['text']}\n\nKey: {q['answer']}\n\n"
                   + (f"Wrong belief: {q['lure']}\n\n" if q.get("lure") else "") + "\n".join(lines))
    return "\n\n".join(out) + "\n", key
