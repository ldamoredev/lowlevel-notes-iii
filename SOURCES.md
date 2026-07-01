# SOURCES.md — curated reference sources for Low-Level Atlas III

Cite these in each branch's `index.md` under "Core sources", and in individual notes under `## Sources`. Prefer primary sources (RFCs, canonical books, the original author's own writeup) over secondary blog posts.

## Cross-cutting / general

- [Low-Level Atlas I](https://github.com/ldamoredev/lowlevel-notes) — the first prerequisite atlas; its own SOURCES.md covers the machine model, C, assembly, and concurrency-fundamentals sources this atlas assumes.
- [Low-Level Atlas II](https://github.com/ldamoredev/lowlevel-notes-ii) — the second prerequisite atlas; its own SOURCES.md covers sockets-as-file-descriptors, the HTTP server's event loop, and concurrency-in-practice sources this atlas assumes.
- Dan Kegel, "The C10K Problem" — cited across `custom-binary-protocol` and `connection-concurrency-at-scale`; the connective tissue between protocol design and concurrency at scale.

## tcp-fundamentals

- Beej's Guide to Network Programming (free) — the backbone of this entire branch.
- *TCP/IP Illustrated, Volume 1* — W. Richard Stevens. Deep reference for handshake, teardown, and flow-control internals.
- `man tcp`, `man setsockopt`.

## custom-binary-protocol

- Dan Kegel, "The C10K Problem" — design context for why this protocol needs to survive scale later.
- RFC 1122 — Requirements for Internet Hosts, for framing fundamentals.
- Protocol Buffers wire-format documentation — conceptual reference for length-prefixed framing patterns only; this protocol is hand-designed, not generated.

## websocket-protocol-from-scratch

- RFC 6455 (datatracker.ietf.org/doc/html/rfc6455) — the primary and mandatory source for this branch; read it directly.
- MDN, "Writing WebSocket Servers" — a complementary implementation guide.
- `swss` (C, RFC 6455, no dependencies) — a reference implementation for design comparison; never copy its code.

## connection-concurrency-at-scale

- Dan Kegel, "The C10K Problem" — the central document, continuing directly from Atlas II's `http-server-from-scratch`.
- `man epoll`, `man kqueue`.
- Jeff Preshing (preshing.com) — memory ordering and lock-free patterns, continued from Atlas I and II.

## presence-rooms-and-fanout

- *Designing Data-Intensive Applications* — Martin Kleppmann. Messaging/streaming chapters for delivery guarantees and ordering.
- Redis Pub/Sub documentation — the real-world backplane reference, mentioned as a concept, not implemented in depth.
- Discord engineering blog, Slack engineering blog — documented, real chat-at-scale architecture decisions.

## client-in-c

- Atlas I and II's non-blocking terminal I/O material — direct continuation.
- `man poll`, `man select` — the loop primitives for this client.
- RFC 6455 — the client-side sections specifically (masking direction, close-handshake initiation from a client).

## client-in-typescript

- MDN, WebSocket API.
- `ws` (Node) documentation — referenced only for expected behavior, not used as a dependency.
- RFC 6455 — read again from the "what does the runtime already do for me" angle.

## network-craftsmanship

- Wireshark documentation — filters and dissectors for TCP and WebSocket traffic.
- libFuzzer / AFL++ documentation — continued from Atlas I and II, applied here to WebSocket and custom-protocol frames.
- *Test-Driven Development for Embedded C* — James Grenning. Carried over from Atlas I and II's craftsmanship branches.
