"""
Quick local preview of the site without installing Ruby/Jekyll.

It understands the subset of Jekyll this site uses (layouts, includes, _data,
_posts, Markdown) and builds the result into _site/, then serves it at
http://localhost:4000. GitHub Pages runs the real Jekyll, so tiny differences
are possible (e.g. the RSS feed and sitemap are only made by GitHub).

One-time setup (from the site folder):
    python -m venv .venv
    .venv\\Scripts\\pip install python-liquid markdown pyyaml

Then, every time:
    .venv\\Scripts\\python _tools\\preview.py            # build + serve
    .venv\\Scripts\\python _tools\\preview.py --drafts   # also show _drafts
    .venv\\Scripts\\python _tools\\preview.py --build    # build only
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import functools
import html
import http.server
import json
import re
import shutil
import socketserver
import sys
from pathlib import Path

import markdown
import yaml
from liquid import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
POST_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-(.+)\.(md|markdown|html)$")


def read_doc(path: Path):
    text = path.read_text(encoding="utf-8")
    m = FM_RE.match(text)
    if not m:
        return None, text
    return (yaml.safe_load(m.group(1)) or {}), text[m.end():]


def md(text: str) -> str:
    return markdown.markdown(text, extensions=["fenced_code", "tables", "sane_lists", "attr_list"])


def jekyll_to_liquid(src: str, site: dict) -> str:
    """Rewrite the few Jekyll-only tags into plain Liquid."""
    src = re.sub(r"{%\s*include\s+([\w./-]+)\s*%}", r"{% include '\1' %}", src)
    src = src.replace("{% seo %}",
                      "<title>{% if page.title and page.url != '/' %}{{ page.title }} · {% endif %}{{ site.title }}</title>\n"
                      "<meta name=\"description\" content=\"{{ page.description | default: site.description | strip_html | strip }}\">")
    src = src.replace("{% feed_meta %}",
                      '<link rel="alternate" type="application/atom+xml" href="/feed.xml" title="{{ site.title }}">')
    return src


def as_datetime(value):
    if isinstance(value, dt.datetime):
        return value
    if isinstance(value, dt.date):
        return dt.datetime(value.year, value.month, value.day)
    if value in ("now", "today", None):
        return dt.datetime.now()
    return dt.datetime.fromisoformat(str(value))


def f_date(value, fmt="%Y-%m-%d"):
    d = as_datetime(value)
    fmt = fmt.replace("%-d", str(d.day)).replace("%-m", str(d.month))
    return d.strftime(fmt)


def make_env(site: dict) -> Environment:
    baseurl = site.get("baseurl") or ""
    class IncludeLoader(FileSystemLoader):
        def get_source(self, *a, **k):
            s = super().get_source(*a, **k)
            field = "text" if hasattr(s, "text") else "source"  # liquid 3 vs older
            new = jekyll_to_liquid(getattr(s, field), site)
            if dataclasses.is_dataclass(s):
                return dataclasses.replace(s, **{field: new})
            return s._replace(**{field: new})

    env = Environment(loader=IncludeLoader(str(ROOT / "_includes")))
    filters = {
        "relative_url": lambda v: baseurl + str(v),
        "absolute_url": lambda v: (site.get("url") or "") + baseurl + str(v),
        "date": f_date,
        "date_to_xmlschema": lambda v: as_datetime(v).astimezone().isoformat(),
        "number_of_words": lambda v: len(str(v).split()),
        "xml_escape": lambda v: html.escape(str(v)),
        "markdownify": lambda v: md(str(v)),
        "jsonify": lambda v: json.dumps(v, default=str),
    }
    v3 = hasattr(env, "parse")  # python-liquid 3 passes a filter context first
    for name, fn in filters.items():
        env.filters[name] = (lambda f: (lambda _ctx, v, *a: f(v, *a)))(fn) if v3 else fn
    return env


def render(env, src, **ctx):
    src = jekyll_to_liquid(src, ctx["site"])
    if hasattr(env, "parse"):  # python-liquid 3.x
        return env.parse(src).render(ctx)
    return env.from_string(src).render(**ctx)  # python-liquid 1.x / 2.x


def apply_layouts(env, layouts, name, content, page, site):
    while name and name in layouts:
        fm, body = layouts[name]
        content = render(env, body, content=content, page=page, site=site, layout=fm)
        name = fm.get("layout")
    return content


def out_path(url: str) -> Path:
    if url.endswith("/"):
        return OUT / url.lstrip("/") / "index.html"
    return OUT / url.lstrip("/")


def build(drafts: bool = False):
    config = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8")) or {}
    excluded = set(config.get("exclude", []))
    site = dict(config)
    site["time"] = dt.datetime.now()
    site["data"] = {p.stem: yaml.safe_load(p.read_text(encoding="utf-8"))
                    for p in (ROOT / "_data").glob("*.yml")}

    layouts = {}
    for p in (ROOT / "_layouts").glob("*.html"):
        fm, body = read_doc(p)
        layouts[p.stem] = (fm or {}, body)

    env = make_env(site)

    # Posts
    sources = list((ROOT / "_posts").glob("*"))
    if drafts and (ROOT / "_drafts").exists():
        sources += list((ROOT / "_drafts").glob("*.md"))
    posts = []
    for p in sources:
        fm, body = read_doc(p)
        if fm is None:
            continue
        m = POST_RE.match(p.name)
        if m:
            y, mo, d, slug, ext = m.groups()
            date = dt.datetime(int(y), int(mo), int(d))
        else:  # draft without a date
            slug, ext, date = p.stem, p.suffix[1:], dt.datetime.now()
        if "date" in fm:
            date = as_datetime(fm["date"])
        page = {**fm, "date": date, "slug": slug, "layout": fm.get("layout", "post"),
                "url": f"/blog/{date:%Y}/{date:%m}/{slug}/", "_body": body, "_ext": ext}
        page.setdefault("tags", [])
        posts.append(page)
    posts.sort(key=lambda x: x["date"], reverse=True)

    sep = config.get("excerpt_separator", "\n\n")
    for i, post in enumerate(posts):
        body = post["_body"]
        excerpt_src = body.split(sep, 1)[0] if sep in body else body.strip().split("\n\n", 1)[0]
        post["excerpt"] = md(excerpt_src)
        post["content"] = md(body) if post["_ext"] != "html" else body
        post["next"] = posts[i - 1] if i > 0 else None
        post["previous"] = posts[i + 1] if i + 1 < len(posts) else None
    site["posts"] = posts

    # Empty _site rather than deleting it: OneDrive/Explorer often lock the folder itself.
    OUT.mkdir(exist_ok=True)
    for child in OUT.iterdir():
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink(missing_ok=True)

    for post in posts:
        content = render(env, post["content"], page=post, site=site)
        html_out = apply_layouts(env, layouts, post["layout"], content, post, site)
        dest = out_path(post["url"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html_out, encoding="utf-8")

    # Pages and static files
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if p.is_dir() or any(part.startswith(("_", ".")) for part in rel.parts):
            continue
        if rel.parts[0] in excluded or str(rel).replace("\\", "/") in excluded:
            continue
        fm, body = (read_doc(p) if p.suffix in (".html", ".md") else (None, None))
        if fm is None:
            dest = OUT / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            continue
        if "permalink" in fm:
            url = fm["permalink"]
        elif rel.name in ("index.html", "index.md"):
            url = "/" + "/".join(rel.parts[:-1]) + ("/" if len(rel.parts) > 1 else "")
        else:
            url = "/" + str(rel.with_suffix(".html")).replace("\\", "/")
        page = {**fm, "url": url}
        content = render(env, body, page=page, site=site)
        if p.suffix == ".md":
            content = md(content)
        html_out = apply_layouts(env, layouts, fm.get("layout", "default"), content, page, site)
        dest = out_path(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html_out, encoding="utf-8")

    print(f"Built {len(posts)} post(s) into {OUT}")


def serve(port: int = 4000):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Preview at http://localhost:{port}  (Ctrl+C to stop)")
        httpd.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafts", action="store_true", help="include posts in _drafts")
    ap.add_argument("--build", action="store_true", help="build only, don't serve")
    ap.add_argument("--port", type=int, default=4000)
    args = ap.parse_args()
    build(drafts=args.drafts)
    if not args.build:
        try:
            serve(args.port)
        except KeyboardInterrupt:
            sys.exit(0)
