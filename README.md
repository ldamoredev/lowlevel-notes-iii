# Low-Level Atlas III

Part 3 of the Low-Level Atlas series: sockets, concurrency, and network protocols to the bone.

This is the networking continuation of [Low-Level Atlas](https://github.com/ldamoredev/lowlevel-notes) (Atlas I) and [Low-Level Atlas II](https://github.com/ldamoredev/lowlevel-notes-ii) — same author, same framework-free static-site architecture, a "Signal & Transmission" visual identity (third sibling of Atlas I's "Copper & Graphite" and Atlas II's "Blueprint & Graphite"). Atlas I built the mental model of the machine; Atlas II built real everyday systems in C on top of it. This atlas is a category shift, not a phase of Atlas II: long-lived connections that need to see each other (broadcast, presence, rooms) under real concurrency, plus designing a network protocol from raw TCP up. The spine project is a real-time chat — server in C, plus two clients (C and TypeScript) speaking the exact same wire format — built in milestones v0 → v5.

## Structure

```
content/en/realtime/           # canonical English notes
content/es/realtime/           # Spanish overlay (same relative paths; missing files fall back to EN)
static/                        # CSS, icons, search.js — copied verbatim into site/
scripts/                       # rasterize-brand-assets.sh — SVG → PNG icon generation
build.py                       # the entire build, Python stdlib only
```

## Build

Requires **Python 3.12+** (`build.py` uses a PEP 701 f-string). The `markdown` package is used if installed; otherwise a built-in fallback renderer is used (CI always installs `markdown`+`pygments`).

```sh
python3 build.py
```

Refuses to wipe `site/` if zero notes are found.

## Serve Locally

```sh
python3 -m http.server 8021 --directory site
```

## Add a Note

```markdown
---
title: Note Title
description: One sentence, used for SEO and search.
tags: [tag-a, tag-b]
order: 4
updated: 2026-06-30
---

# Note Title

Mental-model-first paragraph. Then mechanism, a runnable example, pitfalls.

**Connects to:** [[realtime/other-branch/index|Label]]

## Sources

- **Author — *Title*** — one line on relevance. url
```

## Add a Branch

1. Add an entry to `BRANCHES` in `build.py` (label, group, summary, accent, icon).
2. Add a matching entry to `BRANCHES_ES`.
3. Create `content/en/realtime/<branch>/index.md`.
4. Optionally create `content/es/realtime/<branch>/index.md`.
5. Rebuild.

## Add a Translation

Spanish is an overlay, not a parallel tree: create a file at the identical relative path under `content/es/`. Missing overlays render the English source with a "translation pending" banner — never a broken page. See [GLOSSARY.md](GLOSSARY.md) for register and terminology rules before translating.

## SEO and Deployment

`build.py` emits canonical URLs, hreflang alternates, full OpenGraph/Twitter meta, PWA icons, JSON-LD, `sitemap.xml`, `robots.txt`, and `.nojekyll` — all SEO surface area is generated, none hand-written. `SITE_URL`/`GITHUB_URL` are overridable via env vars (CI sets `SITE_URL` from `actions/configure-pages`). Run `scripts/rasterize-brand-assets.sh` after editing `static/favicon.svg` or `static/assets/og-image.svg`.

## Content

Eight branches across seven phases — TCP fundamentals, then a custom binary protocol designed before adopting a real standard, then RFC 6455 WebSocket by hand, then connection concurrency at scale, then messaging architecture (rooms, presence, fanout), converging on two clients (C and TypeScript) speaking the same protocol, with a network-craftsmanship branch active throughout. Full taxonomy, per-branch outlines, and progress tracking: [CONTENT-PLAN.md](CONTENT-PLAN.md).
