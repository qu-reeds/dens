---
description: "Segment a sentence, prepare an eRST packet, check JSON, ground and map claims, then run the analysis."
---
# Analyse a new text

> The counter reached 8, so the lamp lit.

Does the word “so” give a reason we can check? We’ll record what this sentence says, run the little program it describes and compare the two. The [example files](https://github.com/qu-reeds/dens/tree/master/examples/lamp) let you replay every annotation offline. For your own text, use a fresh directory and replace each example decision.

## Install from the checkout

Use a POSIX shell and Python 3.11 or newer. The editable install keeps the [runbook](https://github.com/qu-reeds/dens/tree/master/runbook) beside the code that reads it. The command line has no runtime dependencies.

```bash
git clone https://github.com/qu-reeds/dens.git
cd dens
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
```

Already have a checkout? Run the last three commands from its root. To try a complete case first, run `dens audit cases/mibz2-post9/v053`.

## 1. Cut the passage

**You choose the boundaries.** Save the original. Put each elementary discourse unit (EDU) on its own line, keeping punctuation. Usually that’s one clause, including a relative clause with its own verb. Keep a phrase like “at noon” with its clause. Put code or output inside triple backticks to count it as an exhibit.

```bash
mkdir -p work/lamp
printf '%s\n' 'The counter reached 8, so the lamp lit.' > work/source.txt
printf '%s\n' 'The counter reached 8,' 'so the lamp lit.' > work/lamp/edus.txt
```

**dens checks and numbers the units.** It checks that each occurs in the source ignoring whitespace. Review order and coverage yourself. The command writes `work/lamp/case.json` with IDs, lengths, hashes and text.

```bash
dens units --source work/source.txt --edus work/lamp/edus.txt --case work/lamp
dens packet discourse work/lamp > work/discourse.md
```

## 2. Get the discourse graph

**dens assembles a prompt.** Open `work/discourse.md`. It contains the [eRST instructions](https://github.com/qu-reeds/dens/blob/master/runbook/discourse.md), relation inventory, output format and numbered passage. No model has been called.

```text
[1] e1: The counter reached 8,
[2] e2: so the lamp lit.
```

**A person or LLM reads the text.** Give only this packet to a fresh session authorised to see it. Save the returned JSON object without Markdown fences as `work/D.a.json`. The annotator records a causal result even if the circuit later disproves it. In this reading, the first clause is the nucleus, the second the satellite and “so” signals their relation.

??? example "See the complete D.json response"

    ```json
    --8<-- "D.json"
    ```

**Replay only** — use this line instead of obtaining a response.

```bash
cp examples/lamp/D.json work/D.a.json
```

**dens checks the response.** Expect `ok`. A malformed tree or misplaced signal needs correction by the annotator. Rerun the check before proceeding.

```bash
dens check-d work/lamp work/D.a.json &&
  cp work/D.a.json work/lamp/D.json
```

That copy adopts one reading for this tutorial. In a study, obtain a second independent response, check it too, then run `dens agree work/D.a.json work/D.b.json --list`. Keep both first submissions. Resolve differences using the [adjudication rules](https://github.com/qu-reeds/dens/blob/master/runbook/README.md#adjudication) and write the final `D.json` with reasons.

## 3. Ground the account

**You check independent sources.** Work without D. Read [circuit.py](https://github.com/qu-reeds/dens/blob/master/examples/lamp/circuit.py) and run it.

```bash
python examples/lamp/circuit.py
```

```python
--8<-- "circuit.py"
```

The output `8 True` establishes the two observations. To check the connection, look at the assignment `lit = count >= 8`. That rule explains why the lamp is on in this simulation. The output alone could equally come from a lamp that is always on.

Write three files following the [grounding guide](https://github.com/qu-reeds/dens/blob/master/runbook/ground.md). These copies supply the worked decisions.

| File | Decision in this example |
| --- | --- |
| [audience.json](https://github.com/qu-reeds/dens/blob/master/examples/lamp/audience.json) | The observer has no prior claims or rules about this circuit. |
| [U.json](https://github.com/qu-reeds/dens/blob/master/examples/lamp/U.json) | Claims `count` and `lamp` are joined by a verified mechanism `switch`. Cite the code, location and scope. |
| [Q.json](https://github.com/qu-reeds/dens/blob/master/examples/lamp/Q.json) | Freeze “Why did the lamp light?” before mapping. The goal is the relation `switch`, so naming the outcome alone won’t answer it. |

??? example "Inspect the audience, evidence and question files"

    **audience.json**

    ```json
    --8<-- "audience.json"
    ```

    **U.json**

    ```json
    --8<-- "U.json"
    ```

    **Q.json**

    ```json
    --8<-- "Q.json"
    ```

```bash
cp examples/lamp/audience.json examples/lamp/U.json examples/lamp/Q.json work/lamp/
dens validate work/lamp
dens packet map work/lamp > work/map.md
```

Validation checks the layers present. An `ok` here still leaves the map to do. For a study include rival explanations, wrong answers and transfer questions. Keep the same audience, U and Q across comparable drafts.

## 4. Map wording to evidence

**An annotator reads the map packet.** Save their JSON as `M.a.json` in the case. In the [worked map](https://github.com/qu-reeds/dens/blob/master/examples/lamp/M.json), `e1` states `count`, `e2` states `lamp`, and the edge `r1` states `switch`. This treats “so” as explicitly crediting the count. The sentence never tells us exactly where the threshold is.

```json
--8<-- "M.json"
```

**For the replay**, adopt the sample map and check the complete case. Look for `2 EDUs  DUMQ text`.

```bash
cp examples/lamp/M.json work/lamp/M.json
dens validate work/lamp
```

**For a study**, before finalising M, inspect unmapped dependencies once. Record evidence-based additions in U’s `gap_pass`, then generate `dens packet review work/lamp > work/review.md`. A fresh reviewer sees the evidence and discourse without the first map. Save `M.b.json`, compare with `dens agree-m work/lamp/M.a.json work/lamp/M.b.json`, record review changes, adjudicate into `M.json` and validate again.

## 5. Run the analysis

**dens computes the verdict and the timeline.** It trusts the supplied evidence and annotations. Validation cannot establish their truth.

```bash
dens audit work/lamp
dens timeline work/lamp
dens why work/lamp why
dens profile work/lamp
dens stress work/lamp
```

- **audit** reports `r1 causal-result warranted switch`. The mechanism fits the presented link.
- **timeline** starts with no licensed question. At `e2` it reports `explains lamp` and `now licensed: why`.
- **why** traces the answer to the disclosed switch relation. The last argument is the question ID.
- **profile** shows 1/1 licensed, also 1 under the strict reading. Add `--json` for the full record.
- **stress** removes `switch` in its drop test. Both the answer and the explanation disappear.

Next, [compare two real drafts](../cases.md) or [write from a graph](../construct.md). The [model](../model.md) explains what counts as disclosed.
