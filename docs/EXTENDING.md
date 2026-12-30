# Adding a text

Needs Python 3.11 or later, and nothing else.

```bash
git clone https://github.com/qu-reeds/dens && cd dens
pip install -e '.[test]'
dens profile cases                      # what is there already
```

## Analyse a passage

```bash
mkdir -p cases/my-text work

# 1. Units: one a line in edus.txt, with fenced blocks for code, output or pictures. Checked against the source.
dens units --edus cases/my-text/edus.txt --source path/to/original.md --case cases/my-text

# 2. Discourse: two annotators, apart. Give each the packet; each returns one JSON file.
dens packet discourse cases/my-text > work/D.md
dens check-d cases/my-text work/D.a.json          # repeat until it passes
dens agree work/D.a.json work/D.b.json --list     # report this first; then adjudicate into cases/my-text/D.json

# 3. What is so. By hand, from sources: audience.json, U.json and Q.json. See runbook/ground.md.
dens validate cases/my-text

# 4. The map, the gap pass, and an independent review.
dens packet map cases/my-text > work/M.md
dens packet review cases/my-text > work/review.md
dens agree-m cases/my-text/M.a.json cases/my-text/M.b.json

# 5. Results.
dens audit cases/my-text         # each presented link, and what is behind it
dens timeline cases/my-text      # what becomes available, and when; --strict leaves out what is only implied
dens why cases/my-text           # what each answer rests on, and what the open ones lack
dens profile cases/my-text       # all measures; --json for everything
dens stress cases/my-text        # do the measures hold up on this text?
dens rs4 cases/my-text > my-text.rs4      # open in rstWeb
```

A **packet** is a complete prompt. Give it to a person, or to a language model in a fresh session with nothing else in view.

**Successive versions of one text** go in one folder each, under a parent that holds the shared `U.json`, `Q.json` and
`audience.json`. See `cases/mibz2-post9`.

**A smaller job.** Steps 3 to 5 don't need D. Without it you lose the audit of presented links and keep everything about what a
reader can work out.

## Subtitles, and protected text

```bash
export DENS_CORPUS=/path/to/dens-corpus
dens units --srt $DENS_CORPUS/blue-planet-iii/s01e05.en.srt --start 32:06 --end 37:07 --edus lines.txt \
    --case $DENS_CORPUS/annotations/my-scene      # cue times are kept, and the words are checked against the cues

dens publish $DENS_CORPUS/annotations/my-scene cases/my-scene     # ids, times, lengths, hashes and structure; no text
python3 corpus/check_leaks.py --range origin/master..HEAD         # before every push; reads $DENS_CORPUS
```

Annotate in the private corpus and publish from there. `publish` drops the text and the words of every signal, and withholds
any note that shares four consecutive words with the text. [check_leaks.py](../corpus/check_leaks.py) looks for any
run of six in the whole repository, and CI runs it on every push. With `DENS_CORPUS` set, the test suite also runs `dens leakcheck`,
which reads line by line and prints the words it finds.

## A whole episode, quickly

`runbook/sequence.md` describes a lighter pass: one entry for each sequence, with the causal chain, when the puzzle and the
mechanism arrive, and an ordinal strength. It is far less work than a full case, and supports only counts and comparisons.

```bash
dens sequences series/blue-planet-iii/s01e05.a.json --corpus $DENS_CORPUS --against series/blue-planet-iii/s01e05.b.json
dens sequences series/blue-planet-iii/s01e05.a.json --summary
```

## Write from the graph

```bash
dens plan cases/my-text --policy reveal --explain c_odd_thing      # what to say, in what order, with fitting connectives
dens plan cases/my-text --questions q_same q_never                 # only these questions
# write draft.dens.md: each line opens with a tag, {c_same R_same}, naming what it carries; {} for lines that carry nothing
dens verify cases/my-text draft.dens.md --planned
dens plain draft.dens.md                                           # without the tags
```

Then treat the result as a new text, and have it mapped by someone who hasn't seen the tags.

## Rerun the experiments

| | |
|---|---|
| Parser accuracy | `experiments/parser_eval/parse_gum.py`, `score.py` (needs isanlp-rst 3.2.2 and GUM) |
| Connective detector | `experiments/signals_eval/lexicon.py GUM_DIR` |
| Strength against connectives, all episodes | `experiments/series/surface_vs_strength.py` (needs the corpus) |
| Robustness to the annotator, and stress tests | `experiments/pilot/robustness.py CASE...` |
| Blinded readers | `experiments/readers/build.py`, `grade.py` |
| The witnesses | `cases/wend-catch/witness.py` (Python 3.14, wend 0.6.1), `cases/mibz2-post9/witness.py`, `cases/mibz2-time/witness.py MIBZ2` |
| The published thread, claim by claim | `cases/mibz2-thread/check.py MIBZ2` (a checkout of mibz2) |
| Tests | `python -m pytest` |
