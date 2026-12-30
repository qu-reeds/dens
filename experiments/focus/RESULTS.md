# Focus, Retrieval, and Callback Evaluation Results

Generated reproducibly by `experiments/focus/run_eval.py`. Every step-by-step trace
(`auto_fire_evicts=True`) was differentially checked against Lean 4.19.0 (`focus-replay`).
All annotations are automated/blinded (`Annotator A` and independent blinded `Annotator B`);
**no human comprehension or human validation is claimed**.

## 1. Wend Condition Parity

| Condition | Prose words | EDUs | Total units | Added claims to U |
|---|---:|---:|---:|---:|
| `original` | 310 | 47 | 51 | 0 |
| `relevant-callback` | 378 | 52 | 56 | 0 |
| `irrelevant-callback` | 378 | 52 | 56 | 0 |

## 2. Independent Pre-Adjudication Annotator Agreement (A vs Blinded B)

| Condition | eRST Fine F1 (S/N/R/F) | eRST Coarse F | M Available κ (charitable) | M Available κ (strict) | Elements differing |
|---|---|---|---|---|---:|
| `original` | 0.957 / 0.891 / 0.870 / 0.870 | 0.891 | 0.057 | 0.501 | 17 |
| `relevant-callback` | 0.902 / 0.765 / 0.745 / 0.745 | 0.745 | 0.864 | 0.909 | 3 |
| `irrelevant-callback` | 0.882 / 0.765 / 0.706 / 0.706 | 0.745 | 0.747 | 0.909 | 5 |

## 3. Wend Conditions Across Six Accessibility Models (`cap = 4`, all U scope keys)

Scores show `original Q (of 10) / held-out transfer (of 5)` at retrieval budgets `B = 0, 1, 2`.
Persistent grounded fact counts (`facts_n`) are identical across all three conditions under
`perfect-memory` (zero new facts added).

### Annotator A

| Model | Condition | B=0 (Orig / Held-out) | B=1 (Orig / Held-out) | B=2 (Orig / Held-out) | B=4 (Orig / Held-out) | Callbacks |
|---|---|---|---|---|---|---:|
| `perfect-memory` | `original` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8 |
| `perfect-memory` | `relevant-callback` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |
| `perfect-memory` | `irrelevant-callback` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |
| `lru-uniform` | `original` | 2/10 · 0/5 | 7/10 · 3/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8 |
| `lru-uniform` | `relevant-callback` | 5/10 · 0/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |
| `lru-uniform` | `irrelevant-callback` | 2/10 · 0/5 | 6/10 · 2/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |
| `lru-erst-soft` | `original` | 2/10 · 0/5 | 3/10 · 0/5 | 7/10 · 3/5 | 8/10 · 5/5 | 8 |
| `lru-erst-soft` | `relevant-callback` | 5/10 · 0/5 | 6/10 · 0/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |
| `lru-erst-soft` | `irrelevant-callback` | 2/10 · 0/5 | 3/10 · 0/5 | 6/10 · 2/5 | 8/10 · 5/5 | 15 |
| `lru-recency-decay` | `original` | 2/10 · 0/5 | 3/10 · 0/5 | 4/10 · 0/5 | 7/10 · 3/5 | 8 |
| `lru-recency-decay` | `relevant-callback` | 5/10 · 0/5 | 8/10 · 3/5 | 8/10 · 3/5 | 8/10 · 5/5 | 15 |
| `lru-recency-decay` | `irrelevant-callback` | 2/10 · 0/5 | 3/10 · 0/5 | 4/10 · 0/5 | 8/10 · 5/5 | 15 |
| `erst-hard-gate` | `original` | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 8 |
| `erst-hard-gate` | `relevant-callback` | 6/10 · 0/5 | 6/10 · 0/5 | 6/10 · 0/5 | 6/10 · 0/5 | 15 |
| `erst-hard-gate` | `irrelevant-callback` | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 15 |
| `fifo-uniform` | `original` | 2/10 · 0/5 | 7/10 · 3/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8 |
| `fifo-uniform` | `relevant-callback` | 5/10 · 0/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |
| `fifo-uniform` | `irrelevant-callback` | 2/10 · 0/5 | 6/10 · 2/5 | 8/10 · 5/5 | 8/10 · 5/5 | 15 |

### Blinded Annotator B

| Model | Condition | B=0 (Orig / Held-out) | B=1 (Orig / Held-out) | B=2 (Orig / Held-out) | B=4 (Orig / Held-out) | Callbacks |
|---|---|---|---|---|---|---:|
| `perfect-memory` | `original` | 8/10 · 2/5 | 8/10 · 2/5 | 8/10 · 2/5 | 8/10 · 2/5 | 11 |
| `perfect-memory` | `relevant-callback` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 26 |
| `perfect-memory` | `irrelevant-callback` | 7/10 · 2/5 | 7/10 · 2/5 | 7/10 · 2/5 | 7/10 · 2/5 | 25 |
| `lru-uniform` | `original` | 4/10 · 0/5 | 7/10 · 0/5 | 8/10 · 2/5 | 8/10 · 2/5 | 11 |
| `lru-uniform` | `relevant-callback` | 5/10 · 0/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 26 |
| `lru-uniform` | `irrelevant-callback` | 2/10 · 0/5 | 5/10 · 0/5 | 7/10 · 2/5 | 7/10 · 2/5 | 25 |
| `lru-erst-soft` | `original` | 4/10 · 0/5 | 4/10 · 0/5 | 7/10 · 0/5 | 8/10 · 2/5 | 11 |
| `lru-erst-soft` | `relevant-callback` | 5/10 · 0/5 | 6/10 · 0/5 | 8/10 · 5/5 | 8/10 · 5/5 | 26 |
| `lru-erst-soft` | `irrelevant-callback` | 2/10 · 0/5 | 3/10 · 0/5 | 5/10 · 0/5 | 7/10 · 2/5 | 25 |
| `lru-recency-decay` | `original` | 4/10 · 0/5 | 4/10 · 0/5 | 6/10 · 0/5 | 8/10 · 2/5 | 11 |
| `lru-recency-decay` | `relevant-callback` | 5/10 · 0/5 | 8/10 · 3/5 | 8/10 · 5/5 | 8/10 · 5/5 | 26 |
| `lru-recency-decay` | `irrelevant-callback` | 2/10 · 0/5 | 3/10 · 0/5 | 5/10 · 0/5 | 7/10 · 2/5 | 25 |
| `erst-hard-gate` | `original` | 4/10 · 0/5 | 4/10 · 0/5 | 4/10 · 0/5 | 4/10 · 0/5 | 11 |
| `erst-hard-gate` | `relevant-callback` | 6/10 · 0/5 | 6/10 · 0/5 | 6/10 · 0/5 | 6/10 · 0/5 | 26 |
| `erst-hard-gate` | `irrelevant-callback` | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 25 |
| `fifo-uniform` | `original` | 4/10 · 0/5 | 6/10 · 0/5 | 8/10 · 2/5 | 8/10 · 2/5 | 11 |
| `fifo-uniform` | `relevant-callback` | 5/10 · 0/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 26 |
| `fifo-uniform` | `irrelevant-callback` | 2/10 · 0/5 | 5/10 · 0/5 | 7/10 · 2/5 | 7/10 · 2/5 | 25 |

## 4. Capacity Sweep on Wend Conditions (`B = 1`, Annotator A)

Format: `step-trace orig/held-out (snapshot orig/held-out)`.

### `lru-erst-soft`

| Condition | cap=1 | cap=2 | cap=3 | cap=4 | cap=5 | cap=6 | cap=8 |
|---|---|---|---|---|---|---|---|
| `original` | 2/0 (2/0) | 2/0 (2/0) | 2/0 (2/0) | 3/0 (3/0) | 3/0 (3/0) | 4/0 (3/0) | 4/0 (3/0) |
| `relevant-callback` | 2/0 (2/0) | 5/0 (5/0) | 5/0 (5/0) | 6/0 (6/0) | 8/3 (8/3) | 8/3 (8/3) | 8/5 (8/5) |
| `irrelevant-callback` | 2/0 (2/0) | 2/0 (2/0) | 2/0 (2/0) | 3/0 (3/0) | 3/0 (3/0) | 3/0 (3/0) | 5/0 (4/0) |

### `lru-uniform`

| Condition | cap=1 | cap=2 | cap=3 | cap=4 | cap=5 | cap=6 | cap=8 |
|---|---|---|---|---|---|---|---|
| `original` | 2/0 (2/0) | 4/0 (4/0) | 5/0 (5/0) | 7/3 (7/3) | 7/3 (7/3) | 7/3 (7/3) | 8/5 (8/5) |
| `relevant-callback` | 2/0 (2/0) | 5/0 (5/0) | 5/0 (5/0) | 8/5 (8/5) | 8/5 (8/5) | 8/5 (8/5) | 8/5 (8/5) |
| `irrelevant-callback` | 4/0 (3/0) | 4/0 (3/0) | 5/0 (5/0) | 6/2 (6/2) | 7/4 (8/5) | 8/5 (8/5) | 8/5 (8/5) |

### `fifo-uniform`

| Condition | cap=1 | cap=2 | cap=3 | cap=4 | cap=5 | cap=6 | cap=8 |
|---|---|---|---|---|---|---|---|
| `original` | 2/0 (2/0) | 4/0 (4/0) | 5/0 (5/0) | 7/3 (7/3) | 7/3 (7/3) | 6/3 (6/3) | 8/5 (8/5) |
| `relevant-callback` | 2/0 (2/0) | 5/0 (5/0) | 5/0 (5/0) | 8/5 (8/5) | 8/5 (8/5) | 8/5 (8/5) | 8/5 (8/5) |
| `irrelevant-callback` | 4/0 (3/0) | 4/0 (3/0) | 5/0 (5/0) | 6/2 (6/2) | 7/4 (8/5) | 8/5 (8/5) | 8/5 (8/5) |

## 5. Public PR #3 Cases: Soft eRST Cost vs Hard RFC Gate (`cap = 4`, all scope keys)

| Case | Model | B=0 | B=1 | B=2 | B=3 |
|---|---|---:|---:|---:|---:|
| `wend-catch` | `perfect-memory` | 8 | 8 | 8 | 8 |
| `wend-catch` | `lru-uniform` | 2 | 7 | 8 | 8 |
| `wend-catch` | `lru-erst-soft` | 2 | 3 | 7 | 7 |
| `wend-catch` | `lru-recency-decay` | 2 | 3 | 4 | 7 |
| `wend-catch` | `erst-hard-gate` | 3 | 3 | 3 | 3 |
| `bp3-e05-skate` | `perfect-memory` | 7 | 7 | 7 | 7 |
| `bp3-e05-skate` | `lru-uniform` | 3 | 6 | 6 | 7 |
| `bp3-e05-skate` | `lru-erst-soft` | 3 | 3 | 6 | 6 |
| `bp3-e05-skate` | `lru-recency-decay` | 3 | 3 | 6 | 6 |
| `bp3-e05-skate` | `erst-hard-gate` | 3 | 3 | 3 | 3 |
| `mibz2-post9/v062` | `perfect-memory` | 5 | 5 | 5 | 5 |
| `mibz2-post9/v062` | `lru-uniform` | 4 | 5 | 5 | 5 |
| `mibz2-post9/v062` | `lru-erst-soft` | 4 | 4 | 5 | 5 |
| `mibz2-post9/v062` | `lru-recency-decay` | 4 | 4 | 4 | 5 |
| `mibz2-post9/v062` | `erst-hard-gate` | 4 | 4 | 4 | 4 |
| `mibz2-post9/v053` | `perfect-memory` | 2 | 2 | 2 | 2 |
| `mibz2-post9/v053` | `lru-uniform` | 2 | 2 | 2 | 2 |
| `mibz2-post9/v053` | `lru-erst-soft` | 2 | 2 | 2 | 2 |
| `mibz2-post9/v053` | `lru-recency-decay` | 2 | 2 | 2 | 2 |
| `mibz2-post9/v053` | `erst-hard-gate` | 2 | 2 | 2 | 2 |

## 6. eRST Annotator Sensitivity (`D.a` vs `D.b` across 20 `(cap, B)` cells)

| Case | Cells tested | `lru-erst-soft` disagreements | `erst-hard-gate` disagreements |
|---|---:|---:|---:|
| `wend-catch` | 20 | 0 | 0 |
| `bp3-e05-skate` | 20 | 1 | 0 |

## 7. Retained Failed Assumption: Auto-Firing Focus Overwrite Non-Monotonicity

- With `auto_fire_evicts=True`: `cap=2` target accessible = `True` (focus `['b', 'a']`), `cap=3` target accessible = `False` (focus `['c2', 'c1', 'b']`, extra derivations `['R1', 'R2']` evicted `a`).
- With `auto_fire_evicts=False` (snapshot semantics): `cap=2` = `True`, `cap=3` = `True` (monotone).
