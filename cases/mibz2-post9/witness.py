"""Executable ground truth for post 9, from first principles and from the pinned Rust source.

    python cases/mibz2-post9/witness.py [path/to/mibz2 clone] > cases/mibz2-post9/witness.json

Builds the film's banana block, keeps the rows of runs shorter than three plus the start row, and
decodes it with two layouts of the same table: one packed word per entry, or two separate arrays.
With a clone given, also reads the emitter at the commit of the posted thread.
"""
import json
import subprocess
import sys

block = b"a banana, a banana, a banana!!!!" + bytes([2])
n = len(block)
rows = sorted(range(n), key=lambda i: block[i:] + block[:i])
last = bytes(block[i - 1] for i in rows)
mark = rows.index(0)
first = sorted(range(n), key=lambda r: (last[r], r))         # row -> next row of the walk (psi)
runs, r = [], 0
while r < n:
    e = r
    while e < n and last[e] == last[r]:
        e += 1
    runs.append((r, e - r))
    r = e
keep = sorted({x for a, w in runs if w < 3 for x in range(a, a + w)} | {mark})


def step(row):
    """One ordinary step: the byte the row starts with, and the row whose rotation starts one later."""
    nxt = first[row]
    return last[nxt], nxt


def returns(keep):
    out = {}
    for k in keep:
        word, row, steps = bytearray(), k, 0
        while True:
            b, row = step(row)
            word.append(b)
            steps += 1
            if row in keep:
                break
        out[k] = (bytes(word), row, steps)
    return out


ret = returns(set(keep))
words = sorted({w for w, _, _ in ret.values()})
rank = {k: i for i, k in enumerate(keep)}
bits = max(len(keep) - 1, 1).bit_length()
nxt = [rank[ret[k][1]] for k in keep]
code = [words.index(ret[k][0]) for k in keep]
packed = [c << bits | j for c, j in zip(code, nxt)]


def walk(entry):
    out, j, hops = bytearray(), rank[mark], 0
    while True:
        c, j = entry(j)
        out += words[c]
        hops += 1
        if j == rank[mark]:
            return bytes(out), hops


one = walk(lambda j: (packed[j] >> bits, packed[j] & (1 << bits) - 1))
two = walk(lambda j: (code[j], nxt[j]))
more = returns(set(keep) | {5, 17, 28})
facts = {
    "rows": n, "kept": keep, "mark": mark,
    "entries": [[k, ret[k][0].decode("latin1"), ret[k][1], ret[k][2]] for k in keep],
    "hops_packed": one[1], "hops_separate": two[1], "hops_ordinary": n,
    "bytes_per_entry": {"packed": 4, "two u32 arrays": 8},
    "hops_with_three_more_rows_kept": len(more),
    "longest_word": {"before": max(len(v[0]) for v in ret.values()), "after": max(len(v[0]) for v in more.values())},
}
checks = {
    "both_layouts_write_the_block": one[0] == two[0] == block,
    "whole_words_without_packing": two[1] == one[1] == len(keep) < n,
    "same_word_different_next_row": any(a[1] == b[1] and a[2] != b[2] for a in facts["entries"] for b in facts["entries"]),
    "return_is_to_any_kept_row": any(k != d for k, _, d, _ in facts["entries"]),
    "word_is_the_ordinary_walk": sum(v[2] for v in ret.values()) == n,
    "keeping_more_rows_means_more_hops": facts["hops_with_three_more_rows_kept"] > one[1],
}
if len(sys.argv) > 1:
    show = lambda path, rev="29ce1ebc82": subprocess.run(["git", "-C", sys.argv[1], "show", f"{rev}:{path}"], capture_output=True, text=True, check=True).stdout
    src = show("src/open.rs")
    emit = src[src.index("fn emit("):]
    emit = emit[:emit.index("\n}\n")]
    probe = show("docs/journal/2026-11-27-explore/w4-v3-mlp-layout-probe.md")
    checks |= {
        "rust_packs_code_and_next_row": "edge >> bits" in emit and "edge & mask" in emit,
        "rust_has_an_unpacked_layout": "extra[j as usize]" in emit and "let pack = if wide { 0 }" in src,
        "rust_copies_a_word_per_hop_either_way": emit.count("inline16[code]") == 2 and emit.index("extra[j as usize]") < emit.index("copy_from_slice"),
        "journal_gives_footprint_as_the_reason": "Widening `edges` to `u64` would double L3 footprint" in probe,
        "lean_defines_return_words_for_any_permutation": "Perm" in show("research/lean-bwt/LeanBwt/FirstReturn.lean"),
    }
    facts["source"] = {"repo": "lmmx/mibz2", "commit": "29ce1ebc82"}
print(json.dumps({"facts": facts, "checks": checks}, indent=1))
