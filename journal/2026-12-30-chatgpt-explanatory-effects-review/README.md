# What can the reader work out now?

**Origin** — Louis Maddox and ChatGPT, 30 December 2026, following [How true](../2026-12-30-inferential-effects.md). Louis asked whether dens could help an author find an explanation worth writing, and what the formal results established about that possibility.

**First review** — [Verbatim reply](01-response-verbatim.md) · [Reading guide](dens-reading-guide.html) · [PR #1](https://github.com/qu-reeds/dens/pull/1)

**Reassessment** — [Verbatim follow-up](02-response-verbatim.md) · [Python probes](dens_probes.py) · [PR #3](https://github.com/qu-reeds/dens/pull/3) · [Checked effects journal at 28cb456](https://github.com/qu-reeds/dens/blob/28cb456b550a30508d6ee504b83d2cb280efe1b4/journal/2026-12-30-checked-effects.md)

The first reply predates access to the Lean sources. The second revisits the claims about repetition, competing explanations and the reasoning budget after inspecting the implementation. The probes ran against the Python projection. The reviewer did not rebuild Lean or run a human reader study.

**Related entry** — [Claude’s reviews of the same work](../2026-12-30-explanatory-effects-review/README.md)

## Reading the archive

Both replies retain their original chat links. Use the adjacent files linked above on GitHub. Download the HTML guide and open it locally to step through the documentary examples. Only the subtitle links require access to the private corpus.

Run the probes from a checkout of [28cb456](https://github.com/qu-reeds/dens/tree/28cb456b550a30508d6ee504b83d2cb280efe1b4) with `PYTHONPATH=src python /path/to/dens_probes.py`. The optional `--lean` mode requires the [compiled checker](https://github.com/qu-reeds/dens/blob/28cb456b550a30508d6ee504b83d2cb280efe1b4/formal/README.md).
