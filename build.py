import datetime
import json
import re
import shutil
import textwrap
from urllib.parse import urlparse
from pathlib import Path

import frontmatter
import markdown
from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader
from markdown.extensions.toc import slugify
from markupsafe import Markup, escape


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "compiled"

SITE_URL = "https://github.com/s0fyy/filler-website-name"
BASE_PATH = urlparse(SITE_URL).path.rstrip("/") + "/"

SITE = {
    "site_url": SITE_URL,
}

NOT_PUBLIC = {
    ".git",
    ".github",
    "compiled",
    "posts",
    "templates",
    "credits",
    "tools",
    "build.py",
    "requirements.txt",
    ".gitignore",
    "LICENSE",
}

MARKDOWN_EXTENSIONS = [
    "fenced_code",
    "tables",
    "toc",
]

MARKDOWN_EXTENSION_CONFIGS = {
    "toc": {
        "baselevel": 2,
    },
}

env = Environment(
    loader=FileSystemLoader(ROOT / "templates"),
    autoescape=True,
)


def render(template, /, **context):
    for key, value in context.items():
        if key.endswith("_html") and value is not None:
            context[key] = Markup(value)

    return env.get_template(template).render(**context)


def write_page(dest, template, page_title, site, /, root=None, **context):
    if root is None:
        depth = len(Path(dest).parent.parts)
        root = "../" * depth or "./"

    page_context = {
        **site,
        **context,
        "root": root,
    }

    content = render(template, **page_context)

    page = render(
        "base.html",
        root=root,
        page_title=page_title,
        content_html=content,
        **site,
    )

    path = OUT / dest
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")


def convert(text):
    lines = []
    fence = None

    for line in text.splitlines():
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)

        if fence is not None:
            lines.append(line)

            closing = (
                rf"^ {{0,3}}{re.escape(fence[0])}"
                rf"{{{len(fence)},}}[ \t]*$"
            )

            if re.match(closing, line):
                fence = None

            continue

        if opening:
            fence = opening.group(1)
            lines.append(line)
            continue

        line = re.sub(
            r"^#img[ \t]+(\S+)",
            r"![](\1)",
            line,
        )

        line = re.sub(
            r"^#L[ \t]+",
            "# ",
            line,
        )

        lines.append(line)

    source = "\n".join(lines)

    parser = markdown.Markdown(
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
    )

    body_html = parser.convert(source)

    return body_html, parser.toc_tokens


def toc_html(headings):
    def render_items(items):
        output = []

        for heading in items:
            heading_id = escape(heading["id"])
            heading_name = escape(heading["name"])

            children = render_items(heading["children"])

            if children:
                children = f"<ul>{children}</ul>"

            output.append(
                f'<li><a href="#{heading_id}">'
                f"{heading_name}</a>{children}</li>"
            )

        return "".join(output)

    if not headings:
        return ""

    return (
        '<details class="toc">'
        "<summary>Table of Contents</summary>"
        f"<ul>{render_items(headings)}</ul>"
        "</details>"
    )


def read_time(words):
    if words < 119:
        return "<1 minute"

    minutes = max(1, (words + 237) // 238)

    unit = "minute" if minutes == 1 else "minutes"

    return f"{minutes} {unit}"


def load_posts():
    posts = []
    slugs = set()

    post_directory = ROOT / "posts"

    for post_file in sorted(post_directory.glob("*.md")):
        if post_file.stem == "template":
            continue

        try:
            post = frontmatter.load(post_file)
        except Exception as error:
            raise SystemExit(
                f"{post_file.name}: couldn't read the front matter. "
                f"Put quotes around values containing colons.\n{error}"
            )

        title = str(post.get("title") or post_file.stem)

        slug = (
            str(post.get("slug"))
            if post.get("slug")
            else slugify(title, "-")
        ) or "post"

        if slug in slugs:
            raise SystemExit(
                f"Two posts use the slug '{slug}' ({post_file.name}). "
                "Give one a different 'slug:'."
            )

        slugs.add(slug)

        try:
            date = datetime.date.fromisoformat(
                str(post.get("date"))[:10]
            )
        except (ValueError, TypeError):
            date = datetime.date.fromtimestamp(
                post_file.stat().st_mtime
            )

        post_content = env.from_string(post.content).render(root=f"../../", images=f"../../files/", files=f"../../files/")
        body_html, headings = convert(post_content)

        soup = BeautifulSoup(body_html, "html.parser")
        plain_text = soup.get_text(" ", strip=True)

        writers = post.get("writer", "")

        if isinstance(writers, list):
            writers = [str(writer).strip() for writer in writers]
        else:
            writers = [
                writer.strip()
                for writer in str(writers).split(",")
            ]

        writers = [writer for writer in writers if writer]

        description = post.get("description") or textwrap.shorten(
            plain_text,
            width=140,
            placeholder=" ...",
        )

        posts.append({
            "title": title,
            "slug": slug,
            "date": date,
            "date_slash": date.strftime("%Y/%m/%d"),

            "writer": ", ".join(writers),
            "writer_list": ",".join(writers),
            "writers": writers,

            "description": description,
            "search": (
                f"{title} {description} {' '.join(writers)}"
            ).lower(),

            "read_time": read_time(len(plain_text.split())),

            "body_html": body_html,
            "toc_html": toc_html(headings),
        })

    return sorted(
        posts,
        key=lambda post: post["date"],
        reverse=True,
    )


def load_credits():
    credit_directory = ROOT / "credits"

    people = [
        json.loads(credit_file.read_text(encoding="utf-8"))
        for credit_file in credit_directory.glob("*.json")
    ]

    return sorted(
        people,
        key=lambda person: person.get("order", 99),
    )


def post_nav(newer, older):
    def link(post, kind, label):
        if post is None:
            return ""

        slug = escape(post["slug"])
        title = escape(post["title"])

        return (
            f'<a class="post-link {kind}" '
            f'href="../{slug}/index.html">'
            f"<small>{label}</small>"
            f"{title}</a>"
        )

    return (
        link(older, "older", "Previous Post")
        + '<a class="post-link" href="../index.html">'
        "Return to blog</a>"
        + link(newer, "newer", "Next Post")
    )


def build_site():
    posts = load_posts()

    shutil.rmtree(OUT, ignore_errors=True)

    shutil.copytree(
        ROOT,
        OUT,
        ignore=lambda directory, names: (
            NOT_PUBLIC & set(names)
            if Path(directory) == ROOT
            else set()
        ),
    )

    newest = posts[0] if posts else None

    site = {
        **SITE,
        "year": datetime.date.today().year,
        "latest_title": newest["title"] if newest else "no posts yet",
        "latest_path": (
            f"blogs/{newest['slug']}/"
            if newest
            else "blogs/"
        ),
    }

    for index, post in enumerate(posts):
        newer = posts[index - 1] if index > 0 else None

        older = (
            posts[index + 1]
            if index + 1 < len(posts)
            else None
        )

        write_page(
            f"blogs/{post['slug']}/index.html",
            "post.html",
            f"{post['title']} - Queer Engine",
            site,
            nav_html=post_nav(newer, older),
            **post,
        )

    credits = "".join(
        render(
            "credit.html",
            **{
                **site,
                "root": "./",
                **person,
            },
        )
        for person in load_credits()
    )

    write_page("index.html", "home.html", "Queer Engine", site, credits_html=credits)

    write_page("404.html", "404.html", "Queer Engine", site, root=BASE_PATH, credits_html=credits)

    writers = sorted({
        writer
        for post in posts
        for writer in post["writers"]
    })

    tabs = (
        '<button class="tab on" data-writer="all">All</button>'
        + "".join(
            f'<button class="tab" data-writer="{escape(writer)}">'
            f"{escape(writer)}</button>"
            for writer in writers
        )
    )

    cards = "".join(
        render(
            "card.html",
            **{
                **site,
                "root": "../",
                **post,
            },
        )
        for post in posts
    )

    write_page("blogs/index.html", "blogs.html", "Queer Engine", site, tabs_html=tabs, cards_html=cards)

    print(f"Built {len(posts)} posts")


if __name__ == "__main__":
    build_site()