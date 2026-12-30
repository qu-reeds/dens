#!/usr/bin/env python3
"""Check the documentation site's sources and its built output.

    uv run --no-project -p 3.13 python docs/scripts/check_site.py [--site DIR]

- Every page under docs/site/ is in the nav of zensical.toml, and every nav entry exists.
- Every internal link, image and stylesheet in the built site (default: site/) resolves to
  a file of the build, with its #anchor present, as served under the base path of
  site_url (/dens/ on GitHub Pages). This includes the absolute URLs of the link-preview
  tags (og:image, og:url, twitter:image), so a social card that names a missing image fails.
- Every nav page has a front-matter description, and is listed once in the llmstxt sections
  of zensical.toml with that same description; the built site has llms.txt, llms-full.txt
  and the page's Markdown copy, and no Markdown copy of any other page.
- Every blog post follows docs/blog-template.md: its file name, front matter and visible date
  agree, its title and description repeat on the page and on its index card, it links to the
  research record behind it, and no placeholder is left. The index and nav list posts newest
  first.

Exits with 1 and lists every problem found.
"""

import argparse
import datetime
import html
import re
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse


ROOT = Path(__file__).resolve().parents[2]


def nav_pages(nav):
    """Yield every page path in a zensical nav, at any depth."""
    for entry in nav:
        if isinstance(entry, str):
            yield entry
        elif isinstance(entry, dict):
            for value in entry.values():
                yield from nav_pages([value] if isinstance(value, str) else value)


# Link-preview tags whose content is a URL on the site: the card image and the page itself.
PREVIEW_URLS = {"og:image", "og:url", "twitter:image"}


class Links(HTMLParser):
    """Collect an HTML page's link targets (including link-preview URLs) and its element ids."""

    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        """Record the tag's id or anchor name, and its href or src."""
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        if tag == "meta" and (attrs.get("property") or attrs.get("name")) in PREVIEW_URLS:
            if attrs.get("content"):
                self.links.append(attrs["content"])
        for key in ("href", "src"):
            value = attrs.get(key)
            if value and not (tag == "link" and attrs.get("rel") in ("preconnect", "dns-prefetch")):
                self.links.append(value)


def check_nav(config, problems):
    """Every page is in the nav, and every nav entry exists."""
    docs = ROOT / config["project"]["docs_dir"]
    pages = {p.relative_to(docs).as_posix() for p in docs.rglob("*.md")}
    listed = set(nav_pages(config["project"]["nav"]))
    for page in sorted(pages - listed):
        problems.append(f"not in the nav: {page}")
    for page in sorted(listed - pages):
        problems.append(f"in the nav but missing: {page}")


def check_source_link(url, problems):
    """Resolve links into the public checkout even before their revision is pushed."""
    match = re.fullmatch(r"/qu-reeds/dens/(blob|tree|edit)/[^/]+/(.+)", url.path)
    if url.netloc != "github.com" or not match:
        return False
    kind, path = match.groups()
    target = ROOT / unquote(path)
    if not (target.is_dir() if kind == "tree" else target.is_file()):
        problems.append(f"missing repository target: {url.path}")
    elif url.fragment and target.suffix == ".md":
        headings = re.findall(r"^#+ (.+)$", target.read_text(), re.MULTILINE)
        anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
        if unquote(url.fragment) not in anchors:
            problems.append(f"{path}: missing heading #{url.fragment}")
    return True


def check_links(config, site, problems):
    """Every internal link of the built site resolves, with its anchor."""
    base = urlparse(config["project"]["site_url"]).path  # "/dens/"
    parsed = {}
    for path in site.rglob("*.html"):
        p = Links()
        p.feed(path.read_text(errors="replace"))
        parsed[path] = p

    def target(url_path):
        if not url_path.startswith(base):
            return None
        rel = unquote(url_path[len(base) :])
        path = site / rel
        if url_path.endswith("/") or path.is_dir():
            path = path / "index.html"
        return path

    checked = 0
    for source, p in sorted(parsed.items()):
        page_url = base + source.relative_to(site).as_posix()
        if page_url.endswith("index.html"):
            page_url = page_url[: -len("index.html")]
        for link in p.links:
            url = urlparse(urljoin("https://host" + page_url, link))
            if check_source_link(url, problems):
                checked += 1
                continue
            if (
                urlparse(link).scheme
                and urlparse(link).netloc
                and not link.startswith(config["project"]["site_url"])
            ):
                continue  # external
            if link.startswith(("mailto:", "javascript:", "data:")):
                continue
            path = target(url.path)
            checked += 1
            where = source.relative_to(site).as_posix()
            if path is None:
                problems.append(f"{where}: {link} leaves the base path {base}")
            elif not path.exists():
                problems.append(f"{where}: {link} -> missing {path.relative_to(site)}")
            elif url.fragment and path.suffix == ".html":
                ids = parsed[path].ids if path in parsed else set()
                if url.fragment not in ids:
                    problems.append(f"{where}: {link} -> no #{url.fragment}")
    return checked


def check_llms(config, site, problems):
    """Every nav page has a description, listed once in llmstxt, and the built llms files."""
    docs = ROOT / config["project"]["docs_dir"]
    sections = config["project"]["plugins"]["llmstxt"]["sections"]
    listed = [entry for entries in sections.values() for item in entries for entry in item.items()]
    paths = [path for path, _ in listed]
    for page in sorted({p for p in paths if paths.count(p) > 1}):
        problems.append(f"listed more than once in the llmstxt sections: {page}")
    for page in nav_pages(config["project"]["nav"]):
        text = (docs / page).read_text() if (docs / page).exists() else ""
        m = re.match(r'---\n(?:.*\n)*?description: "(.*)"\n(?:.*\n)*?---\n', text)
        if not m:
            problems.append(f"no front-matter description: {page}")
        if page not in paths:
            problems.append(f"not in the llmstxt sections of zensical.toml: {page}")
        elif m and dict(listed)[page] != m.group(1):
            problems.append(f"llmstxt description differs from the front matter: {page}")
    if (site / "index.html").exists():
        for name in ("llms.txt", "llms-full.txt"):
            if not (site / name).exists():
                problems.append(f"no {name} in the built site")
        for page in paths:
            md = md_copy(site, page)
            if not md.exists():
                problems.append(f"no Markdown copy of {page} at {md.relative_to(site)}")
        expected = {md_copy(site, page) for page in paths}
        for md in sorted(set(site.rglob("*.md")) - expected):
            page = md.relative_to(site).as_posix()
            problems.append(f"Markdown copy of a page not in the llmstxt sections: {page}")


def plain(text):
    """Text as read: tags dropped, entities decoded, whitespace collapsed."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", text)).split())


CARD = re.compile(
    r'<a class="post-card" href="(?P<post>[^"]+)">'
    r'<time class="post-card-date" datetime="(?P<date>[^"]+)">(?P<shown>[^<]+)</time>'
    r'<span class="post-card-title">(?P<title>.*?)</span>'
    r'<span class="post-card-dek">(?P<dek>.*?)</span></a>'
)
PLACEHOLDER = re.compile(r"\[\[[A-Z][A-Za-z -]*\]\]")
# Where the research record lives; a post must link to at least one file of it.
RECORD = re.compile(
    r"https://github\.com/qu-reeds/dens/(?:blob|tree)/[^/]+/"
    r"(?:journal/|experiments/|cases/|formal/|docs/(?:JOURNAL|FINDINGS|METHODOLOGY|PREREGISTRATION)\.md)"
)


def check_post(post, card, problems):
    """One post against docs/blog-template.md and its index card."""
    where, text = f"blog/{post.name}", post.read_text()
    if PLACEHOLDER.search(text):
        problems.append(f"{where}: a template placeholder ([[...]]) is left")
    named = re.fullmatch(r"(\d{4}-\d\d-\d\d)-[a-z0-9-]+\.md", post.name)
    try:
        day = datetime.date.fromisoformat(named.group(1)) if named else None
    except ValueError:
        day = None
    if not day:
        problems.append(f"{where}: not named YYYY-MM-DD-slug.md")
        return
    date, shown = day.isoformat(), f"{day.day} {day:%B %Y}"

    front = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta = dict(re.findall(r'^(\w+): "(.*)"$', front.group(1), re.M)) if front else {}
    h1 = re.search(r"^# (.+)$", text, re.M)
    dek = re.search(r"^(.+)\n\{: \.post-dek \}$", text, re.M)
    title, description = plain(meta.get("title", "")), plain(meta.get("description", ""))
    if not title or not h1 or plain(h1.group(1)) != title:
        problems.append(f"{where}: the H1 differs from the front-matter title")
    if not description or not dek or plain(dek.group(1)) != description:
        problems.append(f"{where}: the dek differs from the front-matter description")
    if meta.get("date") != date:
        problems.append(f"{where}: the front-matter date is not the file name's {date}")
    if f'<time datetime="{date}">{shown}</time>\n{{: .post-meta }}' not in text:
        problems.append(f"{where}: the header does not show the date {shown}")
    seen = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    record = re.search(r'<div class="post-record" markdown>(.*?)</div>', seen, re.S)
    if not record or not RECORD.search(record.group(1)):
        problems.append(f"{where}: no link to the research record in its post-record block")

    if card is None:
        problems.append(f"blog/index.md: no card for {post.name}")
        return
    if (card["date"], card["shown"]) != (date, shown):
        problems.append(f"blog/index.md: the card date for {post.name} is not {shown}")
    if plain(card["title"]) != title:
        problems.append(f"blog/index.md: the card title for {post.name} differs from its title")
    if plain(card["dek"]) != description:
        problems.append(f"blog/index.md: the card dek for {post.name} differs from its dek")


def check_posts(config, problems):
    """Every post follows the template, and the index and nav list posts newest first."""
    blog = ROOT / config["project"]["docs_dir"] / "blog"
    posts = [p for p in sorted(blog.glob("*.md")) if p.name != "index.md"]
    index = (blog / "index.md").read_text()
    cards = [m.groupdict() for m in CARD.finditer(index)]
    if len(cards) != index.count('class="post-card"'):
        problems.append("blog/index.md: a card is not in the form docs/SITE.md gives")
    by_post = {card["post"]: card for card in cards}
    if len(by_post) != len(cards):
        problems.append("blog/index.md: a post has more than one card")
    for post in sorted(set(blog.rglob("*.md")) - set(blog.glob("*.md"))):
        problems.append(f"{post.relative_to(blog.parent).as_posix()}: posts go directly in blog/")
    for post in posts:
        check_post(post, by_post.get(post.name), problems)
    if posts and "post-none" in index:
        problems.append("blog/index.md: remove the post-none line now that there are posts")
    nav = [p for p in nav_pages(config["project"]["nav"]) if p.startswith("blog/")]
    if nav[:1] != ["blog/index.md"]:
        problems.append("zensical.toml: blog/index.md is not first in the Blog nav")
    for place, listed in (
        ("blog/index.md", [card["post"] for card in cards]),
        ("the Blog nav", [Path(p).name for p in nav[1:]]),
    ):
        days = [name[:10] for name in listed]
        if days != sorted(days, reverse=True):
            problems.append(f"{place}: posts are not newest first")


def md_copy(site, page):
    """Where the llmstxt plugin writes the Markdown copy of a page."""
    if page == "index.md" or page.endswith("/index.md"):
        return site / page
    return site / page.removesuffix(".md") / "index.md"


def main():
    """Run every check and exit non-zero listing the problems found."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", default=str(ROOT / "site"))
    args = parser.parse_args()
    config = tomllib.loads((ROOT / "zensical.toml").read_text())
    problems = []
    check_nav(config, problems)
    site = Path(args.site)
    if (site / "index.html").exists():
        checked = check_links(config, site, problems)
        print(f"{checked} site and repository links checked", file=sys.stderr)
    else:
        problems.append(f"no built site at {site} (zensical build)")
    check_llms(config, site, problems)
    check_posts(config, problems)
    for problem in problems:
        print(problem)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
