---
title: "What ‘sometimes’ leaves out"
description: "Keeping the example behind a verdict gives a writer the choice of explaining it immediately or saving it for a reveal."
author: "Louis Maddox"
date: "2026-12-30"
---

<div class="post-hero" markdown>

[dens · Blog](index.md)
{: .post-kicker }

# What ‘sometimes’ leaves out

Keeping the example behind a verdict gives a writer the choice of explaining it immediately or saving it for a reveal.
{: .post-dek }

Louis Maddox
{: .post-meta }

<time datetime="2026-12-30">30 December 2026</time>
{: .post-meta }

</div>

I was trying to read a [tutorial for a library of mine](https://github.com/lmmx/wend/blob/9fbaece/docs/site/tutorial/taxi-dataset.md#L220-L295) and having a surprisingly difficult time of it.
I could assent to practically every sentence and still find the explanation oddly empty.
In one place, as it turned out, the program had gone to the trouble of producing just the example I wanted, and the tutorial had gone to the trouble of throwing it away.
I think quite a few problems of writing admit of a remedy of this sort.
Once I have the example back there’s a choice to be made about when to give the explanation.

The exercise is to count New York taxi trips by the month in which the passenger got in.
There’s already a file for each month, which might seem to save us the bother.
Unfortunately the month a file was published for and the month of a pickup are two different things.
In the [little dataset](https://github.com/qu-reeds/dens/blob/34552ef/cases/wend-catch/witness.py) in the tutorial, February’s file includes a trip made on 31 January.

We split each file up by pickup month.
For each month we make a directory, put the contributions to that month in it and eventually join them together.
Suppose we call each contribution `part-0.csv`.
Can splitting two different files give us exactly the same path to write to?

[Wend](../cases/wend-catch.md) lets us ask this question of the descriptions of the paths, before we’ve read a single trip.
The tutorial calls `relate_runs` and takes one field of the result, `.same`.
The answer is `sometimes`. Two files can write one path.

I quite like that answer.
It invites a further question. In precisely what circumstances?
The result has an `examples` field too, and in it are two sets of values, one for each run, together with the path each would write.
The two files differ and the paths agree.
An example which establishes that something is possible is called a *witness*.
So the tutorial, in printing only the verdict, loses the witness.

I got to wondering about the difference between leaving a question like that unanswered and leaving it unanswered for a while.
Some of the explanations I most enjoy take an extraordinarily long time to arrive.

## The current on the way up

In the fifth episode of [Blue Planet III](https://www.bbcearth.com/shows/blue-planet-iii){ .il-ref } a Pacific white skate is making her way up a seamount against a strong current.
It helps to know where she ordinarily lives, about a kilometre below the summit.
Otherwise there’s very little to account for in the fact of a fish swimming uphill.

About [a minute into the puzzle](../cases/blue-planet-iii.md#skate-episode-5) we learn what business she has up there.
She’s carrying an egg in a protective case and looking for somewhere to lay it.
She deposits it at the summit.
That would have done very well as an explanation of the excursion, had we been following the fortunes of a single egg.

Then there’s the matter of roughly two million egg cases.

That’s the order of magnitude of the [estimate](https://doi.org/10.21203/rs.3.rs-11247248/v1){ .il-ref } for egg cases on the summit.
Most are old.
The accumulation is evidence that females have been coming here to lay for a long time.
It makes the choice of this particular mountain a much more interesting question than the destination of any one skate.

<aside class="il-gloss" markdown>**Egg cases** can remain after the young have gone. The researchers estimate that only about one in twenty cases here is new. The uncertainty in their estimate of the total is larger than the estimate itself.</aside>

At [35 minutes and 31 seconds](https://github.com/qu-reeds/dens/blob/34552ef/cases/bp3-e05-skate/case.json) we have the abundance.
At 36 minutes and 35 seconds we get the connection between warmth and the rate at which an embryo develops.
In the intervening minute the mountain has been identified as an active volcano.
Water around its vents is about a degree warmer than the water elsewhere on the summit.
The young could develop faster in that warmer water, one possible reason to lay here.

What I like about this sequence is how much of it I get to think about twice.
There’s the length of the journey set against the time an egg might spend up there.
And there’s the extraordinary number of cases.
On the way into the explanation they’re evidence of repeated use.
On the way out, repeated use is itself something the advantage of a shorter incubation might help explain.

I’d likened the pleasure of a natural history documentary to that of the reveal in a detective story.
Here the comparison comes with a difficulty.
A detective novelist is at liberty to settle who did it.
The account of the nursery in the programme has a degree of finality to it that I can’t find in the researchers’ own account.

The [preprint by Cherisse Du Preez and colleagues](https://doi.org/10.21203/rs.3.rs-11247248/v1) shares a contributor with the programme, so even the agreement between them needs a little care.
The film assigns a ten-year wait for hatching to the cold seabed below.
In the calculation, ten years is the estimate for ordinary water **at the nursery**, at 2.24 °C.
The extra degree near the vents could bring that down to about five and a half years.
Both durations come from an equation fitted to another species, the Alaska skate.

There’s a possibility in the paper I particularly wish had made it into the film.
The current the mother struggles against might bring oxygen to the egg and carry waste away.
That’s a proposed benefit of currents at nurseries.
The study gives no measurement of that benefit to this egg, and the effects of water flow, terrain and warmth on the choice of site remain to be disentangled.

I’d keep the current exactly where it is on the way up.
It’s after she’s gone that I’d like to come back to it.

## Getting out of prose

That last edit is the sort I was trying to get at when I started thinking about the tutorial.
I’d been wondering what had become of the author’s voice.
There’s a fair amount of my voice in the decision to go back for the current, before I’ve written a word of the sentence.

I’d recently made a [film about decompression](https://lmmx.github.io/mibz2/blog/2026-12-26-how-bzip2-decompression-works-a-film/){ .il-ref }.
I had to work out where to draw a number of paths through a table and where they met.
That meant going back to the implementation.
By the time I came to put the movements into words again I had something quite definite to struggle to express.
I wanted a way of doing that without having to make a film every time I got stuck on a paragraph.

I thought of it as lifting an account out of prose and lowering it back in again.
For the skate I’d put the observations in the order we encounter them and set beside each the explanations it might bear on.
I can move the proposed benefit of the current up to the first mention of her difficulty swimming.
It makes for a neat contrast there.
It also gives away, rather early, that there’s going to be an egg.

For a program I can do considerably more.
I can run it twice, lay out the results side by side, cover up a column and find out whether I can still tell which run is which.
Sometimes it’s in deciding which column to cover that I find an example worth writing about.
Lowering involves choosing how much of that investigation to let someone else do, and in what order.

I’ve been calling the quality I’m after *manifest density*.
My hunch is that some of the pleasure of a reveal comes from how many earlier details acquire a use together.
On that account a writer might take considerable pains to introduce a detail early, quite unencumbered by explanation.

## What I wanted to check

We started [dens](../index.md) to see how much of this work we could make systematic.
Suppose I shorten the passage about the nursery to say that the skates go there because the eggs hatch sooner.
I’ve kept a connection, presented a conjecture as a fact and lost the question of what else the current might be doing.

To catch an edit like that we need separate accounts of how the sentences fit together and of what the evidence supports.
A word like *because* is excellent evidence for the first.
For the second I need to know, among other things, where the temperature was taken.

<aside class="il-gloss" markdown>**[Enhanced Rhetorical Structure Theory](https://aclanthology.org/2025.cl-1.3/)** gives us a way of describing the first of these. It lets us mark which stretch of text offers a reason for which other stretch, and what signals the connection.</aside>

We can already [plan a passage and check a draft](../construct.md) against a set of questions.
For each question we write down what an answer depends on and what we assume the intended reader knows.
Someone has to mark where the text supplies each part.
The program can then work out where the last necessary part arrives, or which part a cut has cost us.

In drafting this essay I found I’d given a perfectly serviceable replacement for the filename and left out the rule for choosing one.
The check picked up the missing rule because I’d asked for an explanation that would apply to a different naming scheme.
It depends on the accuracy of those marks, and the questions were chosen for this essay.
So the check establishes only what the draft offers on that reading. Whether people can use the rule on a fresh problem still needs testing.

## Two ways to tell it

Here’s how I’d put the witness back in the tutorial if I wanted the reason apparent straight away.

The two runs must use different source files.
Wend leaves the pickup months free to agree or differ.
In [one result](https://github.com/qu-reeds/dens/blob/master/cases/what-sometimes-leaves-out/witness.json) it calls the two file months `a` and `b` and gives both runs pickup month `01` in the same year.
Those are stand-ins. We can give them actual dates from the exercise.

January’s file and February’s file each have a trip on 31 January.
Both parts go into January’s directory and both are called `part-0.csv`.
Within this dataset the pickup year and month are all that can vary in the path.
That’s the precise sense of *sometimes*. The paths coincide exactly when the pickup months coincide, counting the year as part of the month.

In this example the second write opens the file for replacement, so the first contribution disappears.
If we appended the rows instead, the paths would still coincide and [both contributions would survive this run](https://github.com/qu-reeds/dens/blob/34552ef/cases/wend-catch/witness.json).

It’s tempting to vary the filename with the pickup month.
Both files would obligingly write `part-01.csv`.
To keep the parts apart we need something in the name guaranteed to differ between the contributors.
Here there’s one input file per publication month, so we can use `from-2024-01.csv` and `from-2024-02.csv` in the very same January directory.

I could also begin with the wreckage. Three January trips have vanished and one remains.
The directory contains a single file called `part-0.csv`.
The surviving contribution came from February’s file. What was it doing in January’s directory?

The pickup month alone determines the path,
and February’s file has that one trip on 31 January.
So the two runs had to write to exactly the same place.
With the witness at the end, the odd date near the beginning supplies the answer.

There’s a further use for the file labels if I want to make a puzzle of diagnosing the fault.
There’s a second way of losing trips. We might join the parts for January as soon as we finish splitting January’s file.
Then February’s contribution arrives too late to be counted, even with impeccable filenames.

The [workbench experiment](https://github.com/qu-reeds/dens/tree/34552ef/journal/2026-12-30-chatgpt-explanation-workbench) searches subsets of the nine trips in the tutorial.
It has these particular faults built into it.
I’d like eventually to be able to ask for a telling example in an unfamiliar program.

For an immediate distinction, February will do beautifully.
February’s file supplies two February trips and March’s supplies a third.
A correct count gives three, an early join gives two and a replacement by March’s contribution leaves just one.

For a puzzle we can pare the data down to the two trips made on 31 January.
We process January’s file first.
Suppose we find just one of the two trips in the output.
It’s dated 31 January.
Which mistake have we made?

Here’s what happens as we put the columns back.

<figure class="bf-fig bf-stepper" markdown>
<p class="bf-title">Which trip survived?</p>
<svg class="bf-step-svg" viewBox="0 0 720 240" role="img" aria-label="Counts, dates and sources for an early join and a replacement" hidden></svg>
<p class="bf-step-text" aria-live="polite" hidden></p>
<div class="bf-step-controls" hidden><button type="button" class="bf-btn" data-act="prev">← Back</button><button type="button" class="bf-btn bf-step-main" data-act="play">Play</button><button type="button" class="bf-btn" data-act="next">Next →</button><input type="range" min="0" max="0" value="0" data-act="slider" aria-label="Step"></div>
<template class="bf-frame" data-text="Count the rows. Each fault leaves one of the two trips."><svg><g transform="scale(2)"><text class="bf-ts" x="90" y="16" text-anchor="middle">Early join</text><g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.00s" dur="0.45s" fill="freeze"/><rect class="bf-card" x="4" y="24" width="172" height="27" rx="7"/><text class="bf-t" x="90" y="42" text-anchor="middle">1 trip</text></g><text class="bf-ts" x="270" y="16" text-anchor="middle">Replacement</text><g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.00s" dur="0.45s" fill="freeze"/><rect class="bf-card" x="184" y="24" width="172" height="27" rx="7"/><text class="bf-t" x="270" y="42" text-anchor="middle">1 trip</text></g></g></svg></template>
<template class="bf-frame" data-text="Read the pickup date. Both trips took place on the same day."><svg><g transform="scale(2)"><text class="bf-ts" x="90" y="16" text-anchor="middle">Early join</text><rect class="bf-card" x="4" y="24" width="172" height="27" rx="7"/><text class="bf-t" x="90" y="42" text-anchor="middle">1 trip</text><g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.00s" dur="0.45s" fill="freeze"/><rect class="bf-card" x="4" y="56" width="172" height="27" rx="7"/><text class="bf-t" x="90" y="74" text-anchor="middle">31 January</text></g><text class="bf-ts" x="270" y="16" text-anchor="middle">Replacement</text><rect class="bf-card" x="184" y="24" width="172" height="27" rx="7"/><text class="bf-t" x="270" y="42" text-anchor="middle">1 trip</text><g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.00s" dur="0.45s" fill="freeze"/><rect class="bf-card" x="184" y="56" width="172" height="27" rx="7"/><text class="bf-t" x="270" y="74" text-anchor="middle">31 January</text></g></g></svg></template>
<template class="bf-frame" data-text="Restore the file labels. Only the early join keeps the first file’s trip."><svg><g transform="scale(2)"><text class="bf-ts" x="90" y="16" text-anchor="middle">Early join</text><rect class="bf-card" x="4" y="24" width="172" height="27" rx="7"/><text class="bf-t" x="90" y="42" text-anchor="middle">1 trip</text><rect class="bf-card" x="4" y="56" width="172" height="27" rx="7"/><text class="bf-t" x="90" y="74" text-anchor="middle">31 January</text><g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.00s" dur="0.45s" fill="freeze"/><rect class="bf-card-hi" x="4" y="88" width="172" height="27" rx="7"/><text class="bf-t-green" x="90" y="106" text-anchor="middle">January file</text></g><text class="bf-ts" x="270" y="16" text-anchor="middle">Replacement</text><rect class="bf-card" x="184" y="24" width="172" height="27" rx="7"/><text class="bf-t" x="270" y="42" text-anchor="middle">1 trip</text><rect class="bf-card" x="184" y="56" width="172" height="27" rx="7"/><text class="bf-t" x="270" y="74" text-anchor="middle">31 January</text><g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.00s" dur="0.45s" fill="freeze"/><rect class="bf-card-hi" x="184" y="88" width="172" height="27" rx="7"/><text class="bf-t-green" x="270" y="106" text-anchor="middle">February file</text></g></g></svg></template>
<div class="bf-step-static" markdown>

1. Each fault leaves one trip.
2. Both surviving dates are 31 January.
3. The early join keeps the trip from January’s file. Replacement keeps the one from February’s.

</div>
<figcaption>Two simulated runs with January’s file first. Each step shows one more property of the surviving row.</figcaption>
</figure>

I’d have to keep a record of the source file to answer that question.
The dates alone in the output can’t tell me.
If the trip came from January’s file we counted too soon. If it came from February’s we overwrote the first part.

It’s the very distinction that disappeared from the path in the original example.
I’d first wanted the file of origin back to show how two writes could coincide.
Now I have a reason to leave it out for a couple of sentences, and a place to put it back.

<div class="post-record" markdown>

## The record behind this essay

- [The original brief](https://github.com/qu-reeds/dens/blob/34552ef/journal/2026-12-29-manifest-density.md) and [what can change when an answer stays true](https://github.com/qu-reeds/dens/blob/34552ef/journal/2026-12-30-inferential-effects.md)
- [The tutorial and the nursery](https://github.com/qu-reeds/dens/blob/34552ef/docs/FINDINGS.md) and [the checked examples](https://github.com/qu-reeds/dens/blob/34552ef/journal/2026-12-30-checked-effects.md)
- [The proposal and the taxi demonstration](https://github.com/qu-reeds/dens/tree/34552ef/journal/2026-12-30-chatgpt-explanation-workbench) and [how we compare versions](https://github.com/qu-reeds/dens/blob/34552ef/journal/2026-12-30-explanation-artifact.md)
- [The annotated essay](../cases/what-sometimes-leaves-out.md) and [the drafts, questions and checks](https://github.com/qu-reeds/dens/tree/master/cases/what-sometimes-leaves-out)

</div>
