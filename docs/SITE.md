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
uv run --no-project -p 3.13 python docs/scripts/build_annotations.py
uv run --no-project -p 3.13 --with-requirements docs/requirements.txt zensical build --clean --strict
uv run --no-project -p 3.13 python docs/scripts/check_site.py
uv run --no-project -p 3.13 python docs/scripts/check_render.py
uv run --no-project -p 3.13 python docs/scripts/check_annotations.py
uv run --no-project -p 3.13 python docs/scripts/check_example.py
```

Replace `build --clean --strict` with `serve` for live reload. The site uses its own Python 3.13 toolchain. To update it, change `docs/requirements.in`, rerun the compile command at the top of `docs/requirements.txt` and review the diff.

For a new page, add one H1 and a double-quoted front-matter description. List the page in both `project.nav` and `project.plugins.llmstxt.sections` in [zensical.toml](../zensical.toml), using the same description. Link local Markdown files by relative path. The build generates `llms.txt`, `llms-full.txt` and per-page Markdown copies.

## Annotation pages

The pages under `docs/site/cases/` hold headings and prose. Their trees, maps and grounded graphs come from the JSON in `cases/`. [build_annotations.py](scripts/build_annotations.py) draws them into `docs/generated/`, which Git ignores, and the pages include them as snippets. Run `just docs-annotations` after editing a case while the live preview is open. Never edit the generated files. [check_annotations.py](scripts/check_annotations.py) reads the built pages back and compares them with the records.

To add a case, add a heading and its snippets to one of those pages. The names are the case path joined by hyphens, then `.tree.html`, `.map.html` or `.graph.html`. The check fails while a case with a `D.json` has no page.

The builder reads only `cases/`, even when `DENS_CORPUS` is set. A case is protected if its `rights` begin with “protected” or its source is the private corpus. Such a case shows IDs, times, lengths and structure. The build stops if it carries text, and any note containing a quotation is withheld from the page. This doesn’t replace `dens leakcheck`, which needs the private sources and should be run over the built `site/` too.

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

Adapted from [lmmx/upigz at c743835](https://github.com/lmmx/upigz/tree/c743835), particularly its Zensical configuration, header and mobile layout, theme palettes, Open Graph override, just recipes, site checks, browser inspection and branch deployment. See the [MIT notice](UPIGZ-LICENSE). The dens mark, comparison and guides are specific to this instrument. DM Sans, IBM Plex Mono and Newsreader ship locally with their [font licences](site/assets/fonts/).
