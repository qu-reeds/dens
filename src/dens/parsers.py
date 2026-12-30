"""Adapters for external RST parsers. They draft a primary tree and nothing else: no released parser we
found emits eRST's secondary edges or signals (docs/PARSERS.md)."""
import json
import subprocess

# IsaNLP's 15 coarse classes, mapped to the GUM label most frequent in each class. The class is what the
# parser predicts; the fine label is a placeholder for an annotator to replace.
FINE = {"adversative": "adversative-contrast", "attribution": "attribution-positive", "causal": "causal-cause",
        "context": "context-background", "contingency": "contingency-condition", "elaboration": "elaboration-additional",
        "evaluation": "evaluation-comment", "explanation": "explanation-justify", "joint": "joint-list",
        "mode": "mode-means", "organization": "organization-heading", "purpose": "purpose-goal",
        "restatement": "restatement-partial", "same-unit": "same-unit", "topic": "topic-question"}
NN = {"adversative": "adversative-contrast", "joint": "joint-list", "restatement": "restatement-repetition", "same-unit": "same-unit"}

WORKER = r'''
import json, sys
from isanlp_rst.parser import Parser
p = Parser(hf_model_name="tchewik/isanlp_rst_v3", hf_model_version="gumrrg", cuda_device=-1)
def tree(t):
    if t.left is None:
        return t.text.strip()
    return [t.relation, t.nuclearity, tree(t.left), tree(t.right)]
for line in sys.stdin:
    edus = json.loads(line)
    print("TREE " + json.dumps(tree(p.from_edus(edus)["rst"][0])), flush=True)
'''


def draft(edus, python):
    """A draft D over given EDUs from isanlp-rst (GUM model), run in its own interpreter."""
    if len(edus) < 2:
        return {"relations": [], "secondary": [], "signals": []}
    r = subprocess.run([python, "-c", WORKER], input=json.dumps(edus) + "\n", capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if l.startswith("TREE ")), None)
    if line is None:
        raise RuntimeError(f"parser failed: {r.stderr[-800:]}")
    return from_tree(json.loads(line[5:]))


def from_tree(tree):
    """Nested [relation, nuclearity, left, right] to D. Leaves are taken in order."""
    rels, n = [], [0]

    def go(t):
        if isinstance(t, str):
            n[0] += 1
            return [n[0], n[0]]
        rel, nuc, l, r = t
        a, b = go(l), go(r)
        c = rel.split("-")[0].lower() if not rel.lower().startswith("same") else "same-unit"
        c = {"mode": "mode", "textual-organization": "organization"}.get(c, c)
        if nuc == "NN" and c in NN:
            rels.append({"id": f"r{len(rels) + 1}", "rel": NN[c], "parts": [a, b]})
        else:
            fine = FINE.get(c, "elaboration-additional")
            if fine in NN.values():
                fine = {"adversative-contrast": "adversative-concession"}.get(fine, "elaboration-additional")
            nu, sa = (b, a) if nuc == "SN" else (a, b)
            rels.append({"id": f"r{len(rels) + 1}", "rel": fine, "nucleus": nu, "satellite": sa})
        return [a[0], b[1]]
    go(tree)
    return {"relations": rels, "secondary": [], "signals": []}
