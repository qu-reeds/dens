---
name: publish-page
description: Use before opening or merging a pull request that adds or changes a page of the dens site, above all a blog post. It covers the build, the checks, looking at the rendered page and wiring a post in.
---

# Publishing a page

Adapted from [lmmx/mibz2](https://github.com/lmmx/mibz2/blob/b3edc8b8/.claude/skills/publish-page/SKILL.md). The commands in full are in
[docs/SITE.md](../../../docs/SITE.md), and the pull request rules in [CONTRIBUTING.md](../../../CONTRIBUTING.md).

1. **Wire the post in:** its file from the template, its card on the blog index, its navigation entry and its `llmstxt` entry. SITE.md
   gives the form of each.
2. **Keep protected text out before the first push.** A pull request's preview is public as soon as it builds. If the post draws on
   the corpus, build it and run `DENS_CORPUS=../dens-corpus dens leakcheck . --allow corpus/leak-allow.json`, then the same command
   over `site/`. It reads line by line, so also check by eye for a phrase split by a line break or a tag.
3. **Build and check:** `just docs-check`. It fails on a broken link, Markdown that rendered as something else, a post that disagrees
   with its card, or a dek or body outside [check_prose.py](../../../docs/scripts/check_prose.py)'s limits.
4. **Look at it.** A green build doesn't show how a page renders. Commit, run `just docs-look`, and open the screenshots it saves in
   `site-shots/`, at both widths and in both themes. Read each figure, table and gloss as a reader would. Step through every stepper.
5. **Open the pull request** as CONTRIBUTING.md says, and merge on green.
6. **Live means deployed.** Report a post as live once its address serves the new version.

Ship a sound first version, then improve it in small pull requests. Once a post is published, its address and title stay.
