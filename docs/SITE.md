# Maintaining the dens site

Edit `docs/site/`. Keep the full research archive, runbook and experiment records at their original paths and link to them. Only the public site directory feeds Zensical. Never put private inputs, prompts, model responses or text-bearing documentary annotations there. Builds need no corpus checkout or credentials.

## Local development

Use [uv](https://docs.astral.sh/uv/) and optionally [just](https://just.systems/). Run from the repository root.

```sh
just docs-serve
just docs-build
just docs-check
```

The first command serves a live preview at the URL Zensical prints. The second rebuilds `site/` from scratch in strict mode. The third builds and checks navigation, links and anchors, repository references, page metadata, Markdown exports, rendering and the runnable examples. It executes the documented Bash examples (apart from installation) in temporary folders. Review changes to those blocks before running them.

Without just, use the same commands as CI.

```sh
uv run --no-project -p 3.13 --with-requirements docs/requirements.txt zensical build --clean --strict
uv run --no-project -p 3.13 python docs/scripts/check_site.py
uv run --no-project -p 3.13 python docs/scripts/check_render.py
uv run --no-project -p 3.13 python docs/scripts/check_example.py
```

Replace `build --clean --strict` with `serve` for live reload. The site uses its own Python 3.13 toolchain. To update it, change `docs/requirements.in`, rerun the compile command at the top of `docs/requirements.txt` and review the diff.

For a new page, add one H1 and a double-quoted front-matter description. List the page in both `project.nav` and `project.plugins.llmstxt.sections` in [zensical.toml](../zensical.toml), using the same description. Link local Markdown files by relative path. The build generates `llms.txt`, `llms-full.txt` and per-page Markdown copies.

## Blog posts and journal entries

The [blog](site/blog/index.md) holds finished essays for a general reader. The [journal](../journal/README.md) holds dated research records, including conjectures, negative results and competing interpretations. A journal entry never becomes a post by being copied. An essay makes its own argument and links to the records it rests on. Later evidence goes in a new journal entry, and the essay is corrected to match.

To add a post:

1. Copy [blog-template.md](blog-template.md) to `docs/site/blog/YYYY-MM-DD-slug.md`, using the publication date, and replace every `[[placeholder]]`. The dek is one or two sentences on a single line and is repeated as the description. Titles and deks are plain text without Markdown. Use curly quotation marks in them, because a straight `"` ends the front-matter value.
2. Add its card at the top of the list in `docs/site/blog/index.md`, on one line in the form below. Remove the `post-none` line when adding the first post.
3. List it under `Blog` in both `project.nav` (newest first) and `project.plugins.llmstxt.sections` of [zensical.toml](../zensical.toml).
4. Run `just docs-check`, which checks the dates, titles, deks, order and record links against each other. Commit, then run `just docs-look`, which looks only at committed changes.

```html
<a class="post-card" href="YYYY-MM-DD-slug.md"><time class="post-card-date" datetime="YYYY-MM-DD">D Month YYYY</time><span class="post-card-title">Title</span><span class="post-card-dek">Dek</span></a>
```

A draft on a pull request gets a public preview, so treat opening one as publishing. Keep text that quotes protected sources out of the branch altogether.

## Inspect the rendered result

```sh
uv run --no-project -p 3.13 --with playwright==1.56.0 playwright install chromium
just docs-look origin/master
```

This checks committed changes relative to the base, including all pages for shared asset changes. To check every page including uncommitted edits, run `just docs-build` and then the command below. Pass `--chromium /path/to/chromium` to use a system browser instead of downloading one.

```sh
uv run --no-project -p 3.13 --with playwright==1.56.0 python docs/scripts/look_pages.py --all
```

Read `site-shots/report.md` and inspect the desktop and phone screenshots in both themes. Also try Tab, Enter and Escape in the mobile menu, use the arrow keys to compare drafts, search for “lamp”, copy a code block and reload after switching themes. Check the shortest layout at 320 px and confirm tables can scroll by keyboard.

## GitHub Pages

[site.yml](../.github/workflows/site.yml) builds with read-only repository access and uploads only `site/` as a seven-day artifact. A push to `master` publishes the root of `gh-pages` with `.nojekyll`, retaining `pr-preview/`. The first production run creates the branch.

**One-time owner step.** After the first production run, open [Settings → Pages](https://github.com/qu-reeds/dens/settings/pages). Choose **Deploy from a branch**, select **gh-pages** and **/ (root)**, then save. Check [the production site](https://qu-reeds.github.io/dens/) after Pages finishes publishing.

Relevant pull requests build under `/dens/pr-preview/pr-N/`. Asset URLs carry the build revision. Source links point to the PR commit. For same-repository PRs with the Pages source above, the preview job downloads the artifact, publishes it and comments with the link. It verifies the served asset version and removes the preview on close. The write job checks out the default branch. Forks and repositories without the Pages source still get build artifacts. No separate deployment token or manual dispatch is required.

## Provenance

Adapted from [lmmx/upigz at c743835](https://github.com/lmmx/upigz/tree/c743835), particularly its Zensical configuration, header and mobile layout, theme palettes, Open Graph override, just recipes, site checks, browser inspection, blog header and index cards, and branch deployment. The rule that each post repeats its title and dek on its card comes from [lmmx/mibz2](https://github.com/lmmx/mibz2)'s site check. See the [MIT notice](UPIGZ-LICENSE). The dens mark, comparison and guides are specific to this instrument. DM Sans, IBM Plex Mono and Newsreader ship locally with their [font licences](site/assets/fonts/).
