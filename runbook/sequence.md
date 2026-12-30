# Series pass: explanatory sequences in an episode

A coarser reading than stages 1–4, to describe a whole episode and to choose sequences for close work. You
have one episode's timed subtitles and its scene notes. Read all of it.

A **sequence** is one continuous stretch on one animal, place or process. List every sequence, in order, from
first narration to last. For each:

```json
{"id": "e05s07", "start": "31:58", "end": "37:16", "subject": "…",
 "puzzle": "32:40", "mechanism": "34:55",
 "chain": [["condition or process", "causes", "next"], ["next", "causes", "what was seen"]],
 "levels": ["physical", "physiology", "behaviour"],
 "tinbergen": ["adaptive", "mechanism"],
 "hedged": false, "reveal": "retrospective", "rivals": "none mentioned",
 "strength": 3, "note": "…"}
```

- Times are cue start times (`mm:ss`). Do not estimate. `puzzle`: when something is shown or said that calls for an
  explanation. `mechanism`: when one is given. Use `null` for either if there is none.
- `chain`: only links the **narration or an interviewee says**. In your own words, a few words each. `[]` if none. Verbs:
  `causes`, `enables`, `requires`, `evolved-for`, `prevents`.
- `levels`, any of: `molecular`, `physiology`, `behaviour`, `population`, `ecosystem`, `physical`, `evolutionary`, `human`.
- `tinbergen`, any of: `mechanism` (how it works), `development` (how it comes about in a life), `adaptive`
  (what it is for), `evolution` (what it came from), `none`.
- `reveal`: `retrospective` (the mechanism explains something shown earlier), `prospective` (given first, then seen at work),
  `simultaneous`, or `none`.
- `strength`: 0 no explanation; 1 a bare reason; 2 one link stated; 3 two or more links chained; 4 a chain that
  crosses three or more levels.
- `note`: one sentence of your own on what the explanation leaves out, or why the sequence works without one.

**Do not copy the narration.** No run of six or more words from the subtitles or the scene notes may appear in
your file. The file is checked for this.

Many sequences have no explanation at all. Record them as 0 or 1. An episode in which everything scores 3 has been read
too generously.
