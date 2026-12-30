---
name: link-and-gloss
description: Use on every blog post before it ships, and on any published post a reader found hard to enter. It finds where the text starts in the middle of things, links each term, result and outside work at first use, and puts skippable context in glosses beside the line.
---

# Link and gloss: no reader starts in the middle

Adapted from [lmmx/mibz2](https://github.com/lmmx/mibz2/blob/b3edc8b8/.claude/skills/link-and-gloss/SKILL.md).

A post fails its reader when it leans on eRST, the grounded graph, a pilot case or an earlier finding as if they had followed the
project for a month. There are two remedies, and a post usually needs both: **link** to what already explains the thing, and
**gloss** what needs a few sentences that the argument doesn't.

## 1. Run the audit

```bash
python3 docs/scripts/link_audit.py docs/site/blog/<post>.md
```

It lists terms used before the post explains them, terms that another page of the site explains and this one doesn't link, and
outside work named without a link. It finds candidates, and some are false matches. It also misses internal names used in passing
and numbers with no source, so read the post as a stranger afterwards and add every "what's that?", "says who?" and "which one?".

## 2. Decide for each: link, define, gloss or cut

| The reader needs… | Do this |
| --- | --- |
| a term another page explains, and only its name here | **link at first use** to the page that explains it best |
| a term no page explains, in one clause | **define it** in the sentence that uses it |
| context the argument doesn't use: history, who someone is, why a number is what it is | **a gloss** beside the line |
| an outside name or idea they may not know | **a fleuron link**: `[Toulmin's warrant](url){ .il-ref }` |
| something the essay neither needs nor can explain briefly | **cut it** |

- **The first use gets the link,** not the most convenient one. One link to a term is enough, unless it returns much later.
- **Results and numbers need a source.** Link the finding, journal entry, case or experiment that established them, pinned to a
  commit if the file may change.
- **Every named outside work links to the work itself:** the paper by DOI, arXiv or ACL Anthology, the repository, the book's
  page. Open the link first. Read what the source says about itself, and make the prose match it.
- **For Blue Planet III,** link the programme's own page. Never link or quote the transcript.

## 3. Write a gloss

```markdown
<aside class="il-gloss" markdown>**eRST** describes a text as a tree of relations between its clauses, with further links laid
across it and a note of the words that signal each one.</aside>
```

- **It belongs to one word.** It follows the paragraph holding the term, and its bold opening names the term as the post does.
- **It is skippable.** The paragraph must read correctly without it. What the argument needs goes in the prose.
- **Two to five sentences,** each plain and true, with a source like any other fact. The voice may be a little old-fashioned.
- **Two to six suit a long post.** With more, the asides become the text.
- After a list or inline maths, put the opening tag, the text and `</aside>` on their own lines with blank lines between.

## 4. Check

- [ ] Every line of the audit is linked, defined, glossed or knowingly left.
- [ ] Every term in the title, the dek and the opening is defined or linked where it first appears.
- [ ] Every number links to where it was measured, and every outside work to itself. Each link has been opened.
- [ ] The prose reads correctly with every gloss skipped.
