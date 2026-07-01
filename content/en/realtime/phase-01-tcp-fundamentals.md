---
title: "Phase 01 · TCP from Scratch"
description: Raw BSD sockets to the bone — the handshake, Nagle, buffers, backpressure, and real network errors.
tags: [phase, tcp]
order: 11
updated: 2026-06-30
---

# Phase 01 · TCP from Scratch

The entry point: a simple TCP echo server, but understood all the way down — the three-way handshake as seen from code, `TCP_NODELAY` and Nagle's algorithm, socket send/recv buffers, backpressure, half-close, and what a timeout, a hung connection, or an RST actually look like in your code.

## Read Next

- [[realtime/tcp-fundamentals/index|TCP Fundamentals]]
