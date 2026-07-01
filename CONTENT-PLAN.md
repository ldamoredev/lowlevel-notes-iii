# Low-Level Atlas III — Content Plan

Target: 8–12 rich notes per branch (same calibration as Atlas II — notes are tied to runnable artifacts, so fewer, denser notes per branch beats Atlas I's 10–15). Reader profile: already completed [Low-Level Atlas I](https://github.com/ldamoredev/lowlevel-notes) and [Low-Level Atlas II](https://github.com/ldamoredev/lowlevel-notes-ii) in full.

## Throughline

Atlas I took the reader from "I can program" to "I understand the machine." Atlas II took them from there to "I built real systems with it" — a shell, a malloc, an HTTP server, a database engine — every branch answering a request or a call and moving on. This atlas is a category shift, not a continuation of the same shape: long-lived connections that need to see each other. A chat message from one client has to reach every other client in its room, right now, without blocking the loop that's also accepting new connections. That's why this atlas exists on its own, not as a tenth branch of Atlas II — the concurrency problem, the state-sharing problem, and the protocol-design problem are all categorically different from "handle many independent requests in parallel."

The reader climbs from raw TCP up: suffer the framing problem by designing a protocol of your own, then adopt the real standard (RFC 6455) once its decisions actually mean something, then make connections concurrent at real scale, then give the resulting chat rooms and presence, then compare two runtimes (C and TypeScript) implementing the exact same protocol side by side.

## Fixed decisions (do not revisit)

- Server language: C throughout, no frameworks, no high-level libraries beyond libc (raw BSD sockets, not libuv/libevent; the WebSocket implementation is hand-written against RFC 6455, not a library).
- Two clients, deliberately: a C terminal client and a TypeScript client, both speaking the identical wire protocol — the comparison is the point, not a chore.
- Every C branch must produce a runnable artifact, not just notes — same rule as Atlas II. `client-in-typescript`'s artifacts run under Node instead of compiling with `gcc`.
- The chat is the spine project, built across nearly every branch in five-plus milestones (v0 → v5), mirroring Atlas I's OS-from-scratch and Atlas II's database-engine milestone structure.
- Design your own binary protocol (`custom-binary-protocol`) *before* implementing WebSocket (`websocket-protocol-from-scratch`) — never skip straight to the standard; the point is feeling the problem first.
- Concurrency (`connection-concurrency-at-scale`) is not a phase completed once — it's the mechanism the messaging-architecture and clients phases depend on from v3 onward.
- Topic slug: `realtime` (fixed — referenced throughout `build.py` and every wikilink).
- Atlas I and II are referenced via full external URLs (`https://ldamoredev.github.io/lowlevel-notes/...`, `https://ldamoredev.github.io/lowlevel-notes-ii/...`) — never wikilinks, the repos are separate.

## Taxonomy (phase → branch)

- **00 · Orientation** — no branches; entry-layer notes only (`start-here`, `must-know`, the section `index`).
- **01 · TCP from Scratch** — `tcp-fundamentals`.
- **02 · Design Your Own Protocol** — `custom-binary-protocol`.
- **03 · WebSocket, for Real** — `websocket-protocol-from-scratch`.
- **04 · Concurrency at Scale** — `connection-concurrency-at-scale`.
- **05 · Messaging Architecture** — `presence-rooms-and-fanout`.
- **06 · Two Clients, One Protocol** — `client-in-c`, `client-in-typescript`.
- **★ · Always Active** — `network-craftsmanship`.

## Progress

Skeleton phase complete: every branch has a populated `index.md` (intro + planned-notes roadmap + core sources + connects-to), but **zero atomic notes and zero `examples/` artifacts exist yet** anywhere in the atlas. This mirrors exactly where Atlas I and Atlas II started.

- [ ] **tcp-fundamentals** — index ✓ (featured) · 0/10 notes written. Suggested write order: socket calls revisited → handshake traced with a capture → TCP_NODELAY/Nagle → send/recv buffers → backpressure → half-close → blocking vs non-blocking → timeouts → detecting a dead peer → v0 echo server + breaking it on purpose.
- [ ] **custom-binary-protocol** — index ✓ · 0/10 notes written. Suggested write order: why naive JSON-over-TCP breaks → length-prefixed vs delimiter framing → designing the header format → endianness → serializing by hand → versioning → heartbeats → incremental client/server → mapping onto WebSocket's real format → fuzzing your own framing.
- [ ] **websocket-protocol-from-scratch** — index ✓ · 0/10 notes written. Suggested write order: reading RFC 6455 as a working doc → the Upgrade handshake → Sec-WebSocket-Accept by hand → the frame format bit by bit → masking → control frames → fragmentation → the close handshake → verifying against a real browser → comparing v1's design choices to RFC 6455's.
- [ ] **connection-concurrency-at-scale** — index ✓ · 0/10 notes written. Suggested write order: why thread-per-connection breaks down for chat specifically → epoll edge vs level-triggered → kqueue → C10K to C10M → thread-pool hybrids → the connection registry → locks vs lock-free, measured → broadcast without blocking the loop → false sharing at scale → load-testing under broadcast load.
- [ ] **presence-rooms-and-fanout** — index ✓ · 0/10 notes written. Suggested write order: modeling rooms/channels → presence and the update-storm problem → message history → delivery guarantees → message ordering → fanout patterns → what breaks past one process → the pub/sub backplane concept → where this atlas draws the line → a load-test postmortem.
- [ ] **client-in-c** — index ✓ · 0/10 notes written. Suggested write order: client-side handshake → parsing frames from the client side → non-blocking terminal UI → the poll/select loop → rendering without corrupting input → handling ping/pong/close mid-input → reconnection with backoff → resuming room state → a minimal .chatrc → comparing against the TypeScript client.
- [ ] **client-in-typescript** — index ✓ · 0/9 notes written. Written *after* `client-in-c` exists, so the comparison notes have something concrete to compare against. Suggested write order: Node vs browser WebSocket → what the runtime already does for you → automatic reconnection → out-of-order/duplicate messages → modeling client state idiomatically → a minimal UI for parity with the C client → where the abstraction leaks → the itemized C-vs-TypeScript comparison → typing the wire protocol.
- [ ] **network-craftsmanship** — index ✓ · 0/10 notes written (playbooks). Written alongside whichever branch is currently active — e.g. write the WebSocket-frame fuzzing playbook while `websocket-protocol-from-scratch` is in progress, not after the whole atlas is done.
- [ ] ES overlay pass — not started; currently relying on `build.py`'s EN-fallback-with-banner for all ES pages (same situation Atlas I and II were in at this stage).

## Per-branch note outlines + core sources

### tcp-fundamentals *(TCP)*

*Sources: Beej's Guide to Network Programming ← spine; TCP/IP Illustrated Vol. 1 (Stevens); man tcp, man setsockopt.*

Socket calls revisited at the kernel-state level · the three-way handshake traced with a packet capture · TCP_NODELAY and Nagle's algorithm · send/recv buffers and SO_SNDBUF/SO_RCVBUF · backpressure from a write()'s return value · half-close with shutdown() · blocking vs non-blocking sockets and O_NONBLOCK · SO_RCVTIMEO/SO_SNDTIMEO timeouts · detecting a dead peer (RST vs silent hang) · building v0 and breaking it on purpose.

### custom-binary-protocol *(Protocol)*

*Sources: The C10K Problem (Kegel) ← design context; RFC 1122; Protocol Buffers wire-format docs (conceptual reference only).*

Why naive JSON-over-TCP breaks on message boundaries · length-prefixed vs delimiter-based framing · designing a minimal binary header (type, length, version) · endianness and htons/htonl · serializing fixed-width and variable-length fields by hand · protocol versioning and unknown-version handling · heartbeats and keepalive without relying on TCP timeouts alone · an incremental client/server (connect → auth → send → broadcast) · mapping this protocol's choices onto WebSocket's actual frame format · fuzzing your own framing.

### websocket-protocol-from-scratch *(WebSocket)*

*Sources: RFC 6455 ← mandatory primary source; MDN "Writing WebSocket Servers"; swss (reference implementation, design comparison only).*

Reading RFC 6455 as a working document · the HTTP Upgrade handshake · computing Sec-WebSocket-Accept by hand (SHA-1 + base64 + magic GUID) · the frame format bit by bit (FIN, RSV, opcode, mask bit, three payload-length encodings) · client-to-server masking and why it's mandatory · control frames (ping/pong/close) and their restrictions · message fragmentation and reassembly · the close handshake and status codes · verifying against a real browser's native WebSocket · comparing v1's design against RFC 6455's actual choices.

### connection-concurrency-at-scale *(Concurrency)*

*Sources: The C10K Problem (Kegel) ← central document, continues from Atlas II's http-server-from-scratch; man epoll, man kqueue; Preshing on Programming.*

Why thread-per-connection breaks down for chat specifically (not just at HTTP-server scale) · epoll edge-triggered vs level-triggered and the bugs each invites · kqueue as the same problem on a different API · C10K to C10M · thread-pool hybrids and connection assignment · the shared connection registry · locks vs lock-free structures, measured · broadcasting from one connection to N without blocking the loop · false sharing in per-connection state at scale · load-testing with hundreds of simulated concurrent clients.

### presence-rooms-and-fanout *(Messaging)*

*Sources: Designing Data-Intensive Applications (Kleppmann), messaging/streaming chapters; Redis Pub/Sub docs (concept only); Discord/Slack engineering blogs.*

Modeling rooms and channels · presence and the update-storm problem · message history for mid-conversation joins · delivery guarantees (at-least-once vs exactly-once) · message ordering under partition · fanout patterns without iterating a global connection list · what breaks past a single server process · the pub/sub backplane concept · where this atlas deliberately stops (v5 is discussed, not built end-to-end) · a load-test postmortem.

### client-in-c *(Clients)*

*Sources: Atlas I/II non-blocking terminal I/O material; man poll, man select; RFC 6455 client-side sections.*

The client-side WebSocket handshake and key generation · parsing frames from the client side (masking-direction asymmetry) · non-blocking terminal UI and raw mode · the poll/select loop serving keyboard and socket at once · rendering incoming messages without corrupting input · handling ping/pong/close mid-input · reconnection with exponential backoff · resuming room state after a reconnect · a minimal .chatrc · a code-size/complexity comparison against the TypeScript client.

### client-in-typescript *(Clients)*

*Sources: MDN WebSocket API; ws (Node) docs (behavior reference only); RFC 6455, re-read from the runtime's perspective.*

Node vs browser WebSocket for this client · everything the runtime's WebSocket object already does for you (framing, masking, fragmentation, UTF-8 validation) · automatic reconnection with backoff · out-of-order/duplicate message handling after a reconnect · modeling client state idiomatically in TypeScript · a minimal UI for parity with the C client · where the high-level abstraction still leaks · an itemized C-vs-TypeScript comparison · typing the wire protocol as TypeScript types.

### network-craftsmanship *(Always-on)*

*Sources: Wireshark docs; libFuzzer/AFL++ docs, carried over from Atlas I/II; Test-Driven Development for Embedded C (Grenning).*

Mock sockets for protocol-logic unit tests · fuzzing the WebSocket frame parser (lying lengths, corrupted masking, invalid UTF-8) · fuzzing the custom binary protocol the same way · reading a Wireshark capture against the RFC 6455 spec · tcpdump filters for WebSocket traffic · connection observability (active count, latency, drops, reconnects) · reproducing a connection-registry race condition reliably · TSan on the concurrent registry · TDD for event-loop-driven code · a code-review checklist for hand-rolled network protocol code.

## Conventions

- Atomic note shape: H1 = title, mental-model-first paragraph, mechanism sections, a runnable artifact under `examples/<branch>/<slug>/` that **must build and run as written** (compiles with `gcc -Wall -Wextra` for C branches; runs under Node for `client-in-typescript`), named pitfalls, a closing `**Connects to:**` line, a `## Sources` section.
- `featured: true` is set on at most one note across the whole atlas (currently `tcp-fundamentals/index.md`, marking the spine project's entry point — `build_home()` only promotes `concept`/`playbook` kind notes to the featured slot, not `index` notes, so once atomic notes exist in that branch, move `featured: true` onto the most representative one).
- `draft: true` excludes a note from the build, search index, and sitemap — use it for in-progress notes instead of half-publishing them.
- Wikilinks use the path form: `[[realtime/branch/slug|Label]]`.
- Cite primary sources; one line of relevance per citation, no bare link dumps.

## Checklist (repo-level)

- [x] Repo scaffold (`content/`, `static/`, `scripts/`, `.github/workflows/`) mirroring Atlas I/II.
- [x] `build.py` adapted: `SECTION`, site metadata, dual `ATLAS_I_`/`ATLAS_II_` constants, `PHASES` (7), `BRANCHES`/`BRANCHES_ES` (8), `UI_STRINGS` with a dual continuity CTA, spine-roadmap home section (v0 → v5), new icons (`plug`, `handshake`, `broadcast`).
- [x] "Signal & Transmission" visual identity applied to `atlas.css` (new accent spectrum, pulse-train graticule body motif, frozen Atlas I/II cameo colors on the two continuity buttons).
- [x] All 8 branch `index.md` + root entry/phase/registry notes (EN).
- [x] Root docs: README, AGENTS, CONTENT-PLAN, SOURCES, GLOSSARY.
- [x] Static assets: favicon, OG image, PWA icons, deploy workflow.
- [ ] Clean `python3 build.py` run with `(unresolved links: 0)` — verify after this checklist is read.
- [ ] First atomic notes (suggested start: `tcp-fundamentals`, since v0 of the chat depends on nothing else).
- [ ] ES overlays (currently 100% EN-fallback).
