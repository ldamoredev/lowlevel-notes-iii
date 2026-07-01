---
title: "Phase 02 · Design Your Own Protocol"
description: Framing, binary serialization, versioning, and heartbeats over raw TCP — before adopting WebSocket.
tags: [phase, protocol]
order: 12
updated: 2026-06-30
---

# Phase 02 · Design Your Own Protocol

Before RFC 6455 hands you the answers, hit the questions yourself: how do you delimit messages in a byte stream with no boundaries, how do you serialize binary data, how do you version a protocol without breaking old clients, how do you know a silent client is alive or dead. A custom protocol working between N clients, deliberately not WebSocket yet.

## Read Next

- [[realtime/custom-binary-protocol/index|Custom Binary Protocol]]
