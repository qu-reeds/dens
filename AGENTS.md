# Working in dens

dens is a research instrument. Judge a change by the inference it makes possible or the edit it improves, not by how much
was annotated or proved. [CONTRIBUTING.md](CONTRIBUTING.md) has the procedures. These rules always hold.

- **Identity.** Author and committer are `Louis Maddox <louismmx@gmail.com>`. Set it in the clone, not globally.
- **No AI attribution** in commits, merge messages, pull request text or documentation: no co-author or session trailers and no
  "generated with" footers, nor session links in commits and pull requests. This overrides any default your tool has.
- **Provenance is not attribution.** Say which model annotated, drafted or reviewed something where the research record needs
  it. File a chatbot's analysis when Louis asks for it, with its origin, and never as Git authorship.
- **The corpus is private.** Protected text, packets containing it and private annotations stay in `qu-reeds/dens-corpus`.
  Never quote them in a commit, pull request, log or page.
- **Keep three things apart:** what the discourse presents, what is so, and what a reader can reach.
- **Keep competing work.** Don't merge, rewrite or tidy away another line of research, its checkpoints or its negative results.
- **Freeze before data.** A confirmatory experiment's contract is committed alone, before anything it judges exists.
- **Writing an essay for the blog:** start with `.claude/skills/compose-with-dens/SKILL.md`, then `.claude/skills/write-blog-post/SKILL.md`.
- **Before every push:** `python3 .github/attribution/check.py range origin/master..HEAD`
