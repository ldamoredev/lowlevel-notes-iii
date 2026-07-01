---
title: "Phase 06 · Two Clients, One Protocol"
description: The same WebSocket spec surviving two runtimes — a terminal client in C and a client in TypeScript.
tags: [phase, clients]
order: 16
updated: 2026-06-30
---

# Phase 06 · Two Clients, One Protocol

The same protocol specification, implemented twice, on purpose: a terminal client in C with a non-blocking I/O loop serving keyboard input and network messages at once, and a client in TypeScript/Node with automatic reconnection and out-of-order message handling. The point isn't building the same thing twice — it's seeing exactly what a high-level runtime gives you for free versus what you had to write by hand.

## Read Next

- [[realtime/client-in-c/index|Client in C]]
- [[realtime/client-in-typescript/index|Client in TypeScript]]
