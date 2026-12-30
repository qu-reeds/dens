"""Print the inline figure for What ‘sometimes’ leaves out, from the reduced model."""
import json
from calendar import month_name
from datetime import date
from pathlib import Path

from figures import card, fade

model = json.loads((Path(__file__).resolve().parents[2] /
                    "cases/what-sometimes-leaves-out/witness.json").read_text())["model"]
steps = [
    "Count the rows. Each fault leaves one of the two trips.",
    "Read the pickup date. Both trips took place on the same day.",
    "Restore the file labels. Only the early join keeps the first file’s trip.",
]
print("""<figure class="bf-fig bf-stepper" markdown>
<p class="bf-title">Which trip survived?</p>
<svg class="bf-step-svg" viewBox="0 0 720 240" role="img" aria-label="Counts, dates and sources for an early join and a replacement" hidden></svg>
<p class="bf-step-text" aria-live="polite" hidden></p>
<div class="bf-step-controls" hidden><button type="button" class="bf-btn" data-act="prev">← Back</button><button type="button" class="bf-btn bf-step-main" data-act="play">Play</button><button type="button" class="bf-btn" data-act="next">Next →</button><input type="range" min="0" max="0" value="0" data-act="slider" aria-label="Step"></div>""")
for step, line in enumerate(steps):
    svg = ""
    for x, key, label in [(4, "early", "Early join"), (184, "replacement", "Replacement")]:
        rows = model[key]
        source, day = rows[0]
        values = [f"{len(rows)} trip", date.fromisoformat(day).strftime("%d %B"),
                  month_name[int(source[-2:])] + " file"]
        svg += f'<text class="bf-ts" x="{x+86}" y="16" text-anchor="middle">{label}</text>'
        for i, value in enumerate(values[:step+1]):
            box = card(x, 24 + 32*i, 172, 27, [value],
                       "bf-card-hi" if i == 2 else "bf-card", "bf-t-green" if i == 2 else "bf-t")
            svg += fade(box, 0) if i == step else box
    print(f'<template class="bf-frame" data-text="{line}"><svg><g transform="scale(2)">{svg}</g></svg></template>')
print("""<div class="bf-step-static" markdown>

1. Each fault leaves one trip.
2. Both surviving dates are 31 January.
3. The early join keeps the trip from January’s file. Replacement keeps the one from February’s.

</div>
<figcaption>Two simulated runs with January’s file first. Each step shows one more property of the surviving row.</figcaption>
</figure>""")
