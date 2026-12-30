"""Tests of dens PR #3 at 28cb456b550a30508d6ee504b83d2cb280efe1b4.

From the repository root run: PYTHONPATH=src python /path/to/dens_probes.py
Optionally build formal/ with Lake, then append --lean to replay the projected
traces through the repo's effects.check. No external modules or corpus needed.
No case is written. All altered inputs are synthetic, not new readings.
"""
import json
import sys
from copy import deepcopy
from itertools import combinations
from pathlib import Path
from dens import effects as E, construct
from dens.model import Case

ROOT = Path("cases")
BAD, FILM, WEND, SKATE = names = ("mibz2-post9/v053", "mibz2-post9/v062", "wend-catch", "bp3-e05-skate")
def case(name):
    return Case(ROOT / name)
def run(report):
    if "--lean" in sys.argv:
        E.check(report)
    return report["trace"]
def frames(*items):
    return [dict(unit=str(i), pos=i, ids=s.split()) for i,s in enumerate(items)]
def signature(t):
    return [(x["state"],x["depths"],x["witnesses"],x["answers"]) for x in t]
def first(t, x):
    return next((r["unit"] for r in t if x in r["witnesses"]), None)
def payload(r):
    return r["theory"], r["budget"], [t["actions"] for t in r["trace"]]
def evaluate(c, **kw):
    return E.evaluate(c, assume="all", **kw)
def noprint(c):
    # Remove Q before selecting candidates. Preserve all semantic disclosures.
    d=deepcopy(c)
    d.Q=None
    return d
def scan(c):
    """Enumerate single unseen U rules that can be used without new givens."""
    blind=noprint(c)
    t=run(evaluate(blind))
    history=[{k:r[k] for k in ("unit","pos","ids")} for r in t]
    for rel in blind.U["relations"]:
        x=rel["id"]
        if x in t[-1]["state"]["offers"]:
            continue
        augmented=history + [dict(unit="extra",pos=history[-1]["pos"]+1,ids=[x])]
        r=run(E.project(blind,augmented,assume="all"))[-1]
        if x in r["witnesses"]:
            yield x, augmented

print("Mode:", "Python with Lean replay" if "--lean" in sys.argv else "PR #3 Python projection only")
# Every observed prefix, two readings, two assumption settings.
count=0
for name in names:
    c=case(name)
    for strict in (False,True):
        for scope in ((),"all"):
            ts=[run(E.evaluate(c,budget=b,strict=strict,assume=scope)) for b in (0,1,3)]
            assert signature(ts[1])==signature(ts[2])
            for t in ts[2]:
                assert set(t["depths"].values()) <= {0}
                assert set(t["witnesses"].values()) <= {1}
            assert all(x["depths"]==y["depths"] for x,y in zip(ts[0],ts[2]))
            count+=len(ts[2])
    print(name, "charitable, all keys, final questions at heights 0,1,3:",
          [len(run(evaluate(c,budget=b))[-1]["answers"]) for b in (0,1,3)])
print("Prefixes including priors:",count,"all accepted facts at depth 0, all witnesses at 1")

# Holding interpretation and spans fixed, change the rhetorical relation.
c=case(FILM)
d=deepcopy(c)
next(r for r in d.D["relations"] if r["id"]=="r4")["rel"]="purpose-goal"
reports=[evaluate(x) for x in (c,d)]
for r in reports: run(r)
assert payload(reports[0])==payload(reports[1])
print("Same Lean request, different audit:",[next(x["verdict"] for x in r["audit"] if x["edge"]=="r4") for r in reports])
d=deepcopy(c)
d.M["map"]=[m for m in d.M["map"] if m.get("edge")!="r4"]
assert first(run(evaluate(d)), "R_fit") is None
# A structural control. The tree still validates. No claim of linguistic plausibility.
c=case(WEND)
d=deepcopy(c)
edges={r["id"]:r for r in d.D["relations"]}
edges["r9"]["satellite"]=[13,14]
edges["r10"]["parts"]=[[13,13],[14,14]]
a,b=[run(evaluate(x)) for x in (c,d)]
assert signature(a)[-1]==signature(b)[-1]
print("Rebracketing delays R_over:",first(a,"R_over"),first(b,"R_over"))
# Remove secondary edges and their signals together, retaining the mapped primary edges.
c=case(SKATE)
d=deepcopy(c)
ids={r["id"] for r in d.D["secondary"]}
d.D["secondary"]=[]
d.D["signals"]=[r for r in d.D["signals"] if r["on"] not in ids]
assert ids and payload(evaluate(c))==payload(evaluate(d))
print("Removing skate secondary edges leaves the request fixed:",sorted(ids))

# Replay a given versus make a derived claim explicit. Same kernel membership at the middle prefix.
def simulate(*steps,budget=1):
    return run(E.project(case(WEND),frames(*steps),budget=budget))
a,b=[simulate("p_two p_mix R_rule",x,"R_pickup") for x in ("p_mix","c_rule")]
assert all(a[1]["state"][k]==b[1]["state"][k] for k in ("facts","offers","used"))
assert a[1]["depths"]["c_rule"]==1 and b[1]["depths"]["c_rule"]==0
assert "q_pickup" not in a[-1]["answers"] and "q_pickup" in b[-1]["answers"]
print("Same facts/offers/uses. Different depth for c_rule. Next q_pickup:",a[-1]["answers"],b[-1]["answers"])
# Actual authored draft. Change one tag at line 13 without changing prose.
txt=Path("experiments/effects/wend.dens.md").read_text()
c=case(WEND)
def draft(text,b):
    prior=dict(unit="prior",pos=-1,ids=c.audience["claims"]+c.audience["relations"])
    fs=[prior]+[dict(unit=x["id"],pos=x["line"],ids=x["u"]) for x in construct.parse_prose(text)]
    return run(E.project(c,fs,budget=b))
for text in (txt,txt.replace("{R_rule}", "{c_rule R_rule}")):
    assert construct.plain(text)==construct.plain(txt)
    print("Same Wend prose, pickup transfer at budgets 1 and 2:",[draft(text,b)[-1]["depths"].get("c_pickup") for b in (1,2)])

# Offer order vs literal repetition and vs changing one record's name.
c=case(FILM)
r=run(E.project(c,frames("c_pack c_fit c_load","R_why","R_why2","R_why c_pack"),assume="all"))
assert r[1]["answers"]==r[2]["answers"] and r[1]["witnesses"]!=r[2]["witnesses"]
assert r[2]["witnesses"]==r[3]["witnesses"] and not r[3]["gains"]
copy=deepcopy(next(x for x in c.U["relations"] if x["id"]=="R_fit"))
copy["id"]="R_fit_copy"
c.U["relations"].append(copy)
r=run(E.project(c,frames("c_pack c_fit R_fit","R_fit_copy")))
print("Same grounds and dependency, fresh ID:",r[-1]["gains"])
assert len(r[-1]["witnesses"])==2
# Same earlier observation, conditional alternative. Causal links cannot manufacture endpoints.
c=case(SKATE)
base=run(evaluate(c))
history=[dict(unit=t["unit"],pos=t["pos"],ids=[x for x in t["ids"] if x not in {"T_site","T_only","w_only"}]) for t in base]
def current(c,extra):
    return run(E.project(c,history+[dict(unit="edit",pos=2300,ids=extra.split())],assume="all"))[-1]
no=current(c,"T_oxy T_site2")
yes=current(c,"s_oxy T_oxy T_site2")
assert "T_site2" not in no["witnesses"] and "T_site2" in yes["witnesses"]
assert "q_site" not in yes["answers"] and "q_current" in yes["answers"]
next(q for q in c.Q["questions"] if q["id"]=="q_site")["goal"]=[["T_site","T_site2"]]
assert "q_site" in current(c,"s_oxy T_oxy T_site2")["answers"]
print("Current alternative needs an endpoint and a question accepting either explanation.")

# Fresh scout outside the PR. Only restore Q after generating candidates.
for name in names:
    c=case(name)
    candidates=list(scan(c))
    base=run(evaluate(c))[-1]
    for x,h in candidates:
        t=run(E.project(c,h,assume="all"))[-1]
        print(name,x,"additional questions",sorted(set(t["answers"])-set(base["answers"])))
    print("Candidates without Q:",[x for x,_ in candidates])
# Compare identical payloads with different destinations, without looking at Q or U.
rows=json.loads((ROOT/"mibz2-post9/witness.json").read_text())["facts"]["entries"]
print("Same bytes, different next rows:",[(i,j,word,d,e) for (i,word,d,_),(j,v,e,_) in combinations(rows,2) if word==v and d!=e])

# The original planner, a question-free discriminator and an interpretation failure.
c=case(WEND)
assert not construct.plan(c.U,c.audience,[])["moves"]
assert "R_when" not in construct.plan(c.U,c.audience,c.Q["questions"])["elements"]
d=deepcopy(c)
d.M["map"].append(dict(id="new",at=["e47"],act="states",u=["R_when"]))
a,b=[run(evaluate(x))[-1] for x in (c,d)]
assert a["answers"]==b["answers"] and a["pilot_live"]==["v_order"] and b["pilot_live"]==[]
print("R_when loses one predeclared rival in the pilot only. Answers unchanged.")
goals=[q for q in c.Q["questions"] if q["id"] in {"q_same","q_loss","q_never","q_pickup"}]
plan=construct.plan(c.U,c.audience,goals,policy="reveal",explain=["c_same"])
wrong=txt.replace("The paths must differ too.", "The paths can be identical.")
assert txt!=wrong
for text in (txt,wrong,txt.replace("{R_rule}","{c_rule R_rule}")):
    audit=construct.verify(text,c.U,c.audience,goals,planned=plan)
    assert audit["ok"] and not audit["warnings"]
assert draft(txt,3)==draft(wrong,3)
print("Reversing the prose under identical tags: same proposed trace, zero pilot warnings.")

# A proposed editorial search over the recorded table. Enumerate failures of
# single-column functional dependencies, filtering out constant columns.
# A pair refutes a dependency on this table. A missing pair proves no general law.
def collisions(table):
    columns=range(len(table[0]))
    for i in columns:
        if len({r[i] for r in table})<=1:
            continue
        for j in columns:
            if i==j:
                continue
            pairs=[(r,s) for r,s in combinations(table,2) if r[i]==s[i] and r[j]!=s[j]]
            if pairs:
                yield i,j,pairs
labels=["starting row","bytes","next row","length"]
for i,j,pairs in collisions(rows):
    print(labels[i],"does not determine",labels[j], "in rows",[(r[0],s[0]) for r,s in pairs])
# A finite version of the scope check for extending TaxiModel with R_when.
months=((2024,1),(2024,2))
for f in (lambda a,m:(m,"part-0.csv"), lambda a,m:(months[0],"part-0.csv")):
    fixed=all(f(a,m)==f(b,m) for a in months for b in months for m in months)
    iff=all((f(a,m)==f(b,n))==(m==n) for a in months for b in months for m in months for n in months)
    print("Source independent for fixed pickup:",fixed,"equality iff pickups agree:",iff)
