#!/usr/bin/env python3
"""Local server for the Gona Ves HTMX PWA.

Full page requests return a complete HTML document. HTMX requests return
HTML fragments. Sample posts live in memory and reset when the server restarts.
"""

from __future__ import annotations

import html
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8080"))
PAGE_SIZE = 3
MAX_BODY = 8_192
MAX_POST = 280

SAMPLE_POSTS = [
    {
        "id": 1,
        "author": "Mira Chen",
        "handle": "mira",
        "body": "Morning light on the harbor. The ferry is late again, and nobody seems to mind.",
        "likes": 12,
    },
    {
        "id": 2,
        "author": "Jonas Pell",
        "handle": "jonas",
        "body": "Trying a quieter feed today. Short notes, fewer tabs, more walking.",
        "likes": 4,
    },
    {
        "id": 3,
        "author": "Asha Raman",
        "handle": "asha",
        "body": "If the market still has mangoes after noon, I am making the sticky rice again.",
        "likes": 19,
    },
    {
        "id": 4,
        "author": "Leo Martins",
        "handle": "leo",
        "body": "Recorded the rain on the tin roof. It sounds like a crowd leaving a theater.",
        "likes": 7,
    },
    {
        "id": 5,
        "author": "Nia Okonkwo",
        "handle": "nia",
        "body": "Finished the last chapter on the train. The ending was kinder than I expected.",
        "likes": 9,
    },
    {
        "id": 6,
        "author": "Theo Walsh",
        "handle": "theo",
        "body": "Club practice ran long. Hands smell like rosin and the hallway coffee is gone.",
        "likes": 3,
    },
]

THREADS = [
    {
        "id": "mira",
        "name": "Mira Chen",
        "preview": "Are you coming by the studio after lunch?",
        "messages": [
            ("Mira Chen", "Are you coming by the studio after lunch?"),
            ("You", "Yes. I can bring the prints."),
            ("Mira Chen", "Perfect. Door will be open."),
        ],
    },
    {
        "id": "leo",
        "name": "Leo Martins",
        "preview": "Sent you the rain recording.",
        "messages": [
            ("Leo Martins", "Sent you the rain recording."),
            ("You", "Listening now. The last minute is the best part."),
        ],
    },
]

posts = [dict(post) for post in SAMPLE_POSTS]
liked_ids: set[int] = set()
next_post_id = 7


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def is_htmx(handler: BaseHTTPRequestHandler) -> bool:
    return handler.headers.get("HX-Request", "").lower() == "true"


def find_post(post_id: int) -> dict | None:
    for post in posts:
        if post["id"] == post_id:
            return post
    return None


def like_button(post: dict) -> str:
    liked = post["id"] in liked_ids
    label = "Liked" if liked else "Like"
    pressed = "true" if liked else "false"
    return (
        f'<button class="like{" is-liked" if liked else ""}" type="button" '
        f'hx-post="/posts/{post["id"]}/like" hx-swap="outerHTML" '
        f'aria-pressed="{pressed}">{label} · {post["likes"]}</button>'
    )


def render_post(post: dict) -> str:
    return f"""
<article class="post" id="post-{post["id"]}">
  <header class="post-head">
    <span class="avatar" aria-hidden="true">{esc(post["author"][:1])}</span>
    <div>
      <strong>{esc(post["author"])}</strong>
      <span class="handle">@{esc(post["handle"])}</span>
    </div>
  </header>
  <p>{esc(post["body"])}</p>
  <footer>{like_button(post)}</footer>
</article>
"""


def sample_posts() -> list[dict]:
    return [post for post in posts if post["handle"] != "you"]


def user_posts() -> list[dict]:
    return [post for post in posts if post["handle"] == "you"]


def render_feed_page(page: int) -> str:
    samples = sample_posts()
    start = (page - 1) * PAGE_SIZE
    chunk = samples[start : start + PAGE_SIZE]
    items = "".join(render_post(post) for post in chunk)
    more = ""
    if start + PAGE_SIZE < len(samples):
        more = (
            f'<div id="feed-more">'
            f'<button class="more" type="button" hx-get="/feed/more?page={page + 1}" '
            f'hx-target="#feed-more" hx-swap="outerHTML" hx-indicator="#feed-more">'
            f'<span class="htmx-indicator">Loading…</span>'
            f'<span class="more-label">Load more</span>'
            f"</button></div>"
        )
    elif page > 1:
        more = '<p class="muted" id="feed-more">You are caught up.</p>'
    return items + more


def render_composer() -> str:
    return """
<form class="composer" hx-post="/posts" hx-target="#feed-list" hx-swap="afterbegin"
      hx-on::after-request="if(event.detail.successful) this.reset()">
  <label for="post-body">Share a note</label>
  <textarea id="post-body" name="body" maxlength="280" rows="3" required
            placeholder="What is happening nearby?"></textarea>
  <button type="submit">Post</button>
</form>
"""


def render_feed() -> str:
    return f"""
<section class="panel">
  <p class="eyebrow">Sample feed</p>
  <h1>Home</h1>
  {render_composer()}
  <div id="feed-list">{"".join(render_post(post) for post in user_posts())}{render_feed_page(1)}</div>
</section>
"""


def render_messages(thread_id: str | None = None) -> str:
    if thread_id:
        thread = next(item for item in THREADS if item["id"] == thread_id)
        bubbles = "".join(
            f'<p class="bubble{" mine" if sender == "You" else ""}"><strong>{esc(sender)}</strong> {esc(text)}</p>'
            for sender, text in thread["messages"]
        )
        return f"""
<section class="panel">
  <p class="eyebrow"><a href="/messages">Messages</a></p>
  <h1>{esc(thread["name"])}</h1>
  <div class="thread">{bubbles}</div>
</section>
"""

    items = "".join(
        f"""
<a class="thread-link" href="/messages/{esc(thread["id"])}">
  <strong>{esc(thread["name"])}</strong>
  <span>{esc(thread["preview"])}</span>
</a>
"""
        for thread in THREADS
    )
    return f"""
<section class="panel">
  <p class="eyebrow">Sample inbox</p>
  <h1>Messages</h1>
  <div class="thread-list">{items}</div>
</section>
"""


def render_profile() -> str:
    mine = [post for post in posts if post["handle"] == "you"]
    body = "".join(render_post(post) for post in mine) or '<p class="muted">Notes you post will show up here.</p>'
    return f"""
<section class="panel">
  <p class="eyebrow">Sample profile</p>
  <h1>You</h1>
  <p class="muted">@you · Local session for this HTMX setup</p>
  <div class="stack">{body}</div>
</section>
"""


def nav_link(href: str, label: str, current: str) -> str:
    active = " is-active" if current == href else ""
    current_attr = ' aria-current="page"' if current == href else ""
    return f'<a class="nav-link{active}" href="{href}"{current_attr}>{label}</a>'


def render_page(title: str, content: str, current: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#1c1915">
  <meta name="description" content="Gona Ves, an HTMX progressive web app for interactive social notes.">
  <title>{esc(title)} · Gona Ves</title>
  <link rel="manifest" href="/manifest.webmanifest">
  <link rel="apple-touch-icon" href="/static/icons/apple-touch-icon.png">
  <link rel="icon" href="/static/icons/icon-192.png">
  <link rel="stylesheet" href="/static/css/app.css">
  <script src="/static/js/vendor/htmx.min.js" defer></script>
  <script src="/static/js/app.js" defer></script>
</head>
<body hx-boost="true">
  <div class="app">
    <header class="topbar">
      <a class="brand" href="/">Gona Ves</a>
      <p class="sample-tag">Sample data</p>
    </header>
    <main id="main">
      {content}
    </main>
    <nav class="bottom-nav" aria-label="Primary">
      {nav_link("/", "Home", current)}
      {nav_link("/messages", "Messages", current)}
      {nav_link("/profile", "Profile", current)}
    </nav>
  </div>
</body>
</html>
"""


class AppHandler(BaseHTTPRequestHandler):
    server_version = "GonaVes/0.1"

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} {fmt % args}")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/sw.js":
            return self.send_file(STATIC / "sw.js", "text/javascript; charset=utf-8")
        if path == "/manifest.webmanifest":
            return self.send_file(STATIC / "manifest.webmanifest", "application/manifest+json")
        if path == "/offline.html":
            return self.send_file(STATIC / "offline.html", "text/html; charset=utf-8")
        if path.startswith("/static/"):
            return self.serve_static(path)
        if path == "/feed/more":
            page = self.parse_page(query.get("page", ["1"])[0])
            return self.send_html(render_feed_page(page))
        if path in ("/", "/index.html"):
            return self.respond_page("Home", render_feed(), "/")
        if path == "/messages":
            return self.respond_page("Messages", render_messages(), "/messages")
        if path.startswith("/messages/"):
            thread_id = path.removeprefix("/messages/")
            if not any(item["id"] == thread_id for item in THREADS):
                return self.send_error_page(404, "That conversation is unavailable.")
            return self.respond_page("Messages", render_messages(thread_id), "/messages")
        if path == "/profile":
            return self.respond_page("Profile", render_profile(), "/profile")

        self.send_error_page(404, "Page not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length > MAX_BODY:
            return self.send_error_page(413, "That note is too large.")
        raw = self.rfile.read(length) if length else b""
        form = parse_qs(raw.decode("utf-8", errors="replace"))

        if path == "/posts":
            return self.create_post(form.get("body", [""])[0])
        if path.startswith("/posts/") and path.endswith("/like"):
            post_id = path.removeprefix("/posts/").removesuffix("/like")
            return self.toggle_like(post_id)

        self.send_error_page(404, "Page not found")

    def create_post(self, body: str) -> None:
        global next_post_id
        text = " ".join(body.split())
        if not text:
            return self.send_html('<p class="error">Write a note before posting.</p>', status=422)
        if len(text) > MAX_POST:
            return self.send_html('<p class="error">Notes can be 280 characters.</p>', status=422)
        post = {
            "id": next_post_id,
            "author": "You",
            "handle": "you",
            "body": text,
            "likes": 0,
        }
        next_post_id += 1
        posts.insert(0, post)
        self.send_html(render_post(post))

    def toggle_like(self, raw_id: str) -> None:
        try:
            post_id = int(raw_id)
        except ValueError:
            return self.send_error_page(404, "Post not found")
        post = find_post(post_id)
        if post is None:
            return self.send_error_page(404, "Post not found")
        if post_id in liked_ids:
            liked_ids.remove(post_id)
            post["likes"] = max(0, post["likes"] - 1)
        else:
            liked_ids.add(post_id)
            post["likes"] += 1
        self.send_html(like_button(post))

    def respond_page(self, title: str, content: str, current: str) -> None:
        # Boosted navigations still receive a full document. HTMX swaps the body.
        self.send_html(render_page(title, content, current))

    def parse_page(self, raw: str) -> int:
        try:
            page = int(raw)
        except ValueError:
            return 1
        return max(1, page)

    def serve_static(self, path: str) -> None:
        relative = path.removeprefix("/static/")
        target = (STATIC / relative).resolve()
        if STATIC not in target.parents and target != STATIC:
            return self.send_error_page(404, "File not found")
        if not target.is_file():
            return self.send_error_page(404, "File not found")
        mime, _ = mimetypes.guess_type(target.name)
        self.send_file(target, mime or "application/octet-stream")

    def send_file(self, path: Path, content_type: str) -> None:
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def send_html(self, body: str, status: int = 200) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if is_htmx(self):
            self.send_header("Vary", "HX-Request")
        self.end_headers()
        self.wfile.write(data)

    def send_error_page(self, status: int, message: str) -> None:
        content = f'<section class="panel"><h1>{esc(message)}</h1><p><a href="/">Back home</a></p></section>'
        if is_htmx(self) and self.headers.get("HX-Target") not in (None, "", "main"):
            self.send_html(f'<p class="error">{esc(message)}</p>', status=status)
            return
        self.send_html(render_page("Error", content, "/"), status=status)


def main() -> None:
    mimetypes.add_type("application/manifest+json", ".webmanifest")
    mimetypes.add_type("text/javascript", ".js")
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print(f"Gona Ves running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped")
        server.server_close()


if __name__ == "__main__":
    main()
