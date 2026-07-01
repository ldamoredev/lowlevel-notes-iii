---
title: "Phase 04 · Concurrency at Scale"
description: Long-lived connections that need to see each other — event loops, thread pools, and the C10K→C10M problem.
tags: [phase, concurrency]
order: 14
updated: 2026-06-30
---

# Phase 04 · Concurrency at Scale

The central problem of this atlas: connections that stay open for the life of a session and need to see each other. `epoll`/`kqueue` event loops vs thread-per-connection vs hybrid thread pools, the C10K problem and its evolution to C10M, broadcasting from one connection to N without blocking the loop, and lock vs lock-free data structures for the registry of active connections.

## Read Next

- [[realtime/connection-concurrency-at-scale/index|Connection Concurrency at Scale]]
