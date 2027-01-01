# Gona Ves

HTMX progressive web app for interactive social notes.

This branch is the initial HTMX setup. Pages are HTML documents. HTMX swaps fragments for likes, new notes, inbox threads, and feed paging. The feed uses sample data held in memory.

## HTMX

- Library: [htmx 2.0.11](https://htmx.org/docs/#installing), vendored at `static/js/vendor/htmx.min.js`
- Navigation uses `hx-boost` so links stay regular anchors and still swap without a full reload
- Mutations return HTML, not JSON: posting a note and liking a post replace only the affected markup

## Run

```bash
python3 server.py
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080).

Optional environment variables: `HOST` (default `127.0.0.1`) and `PORT` (default `8080`).

## PWA

`static/manifest.webmanifest` and `static/sw.js` make the shell installable. The service worker caches the shell and static assets, prefers the network for pages, and falls back to `/offline.html` when a navigation cannot be loaded.
