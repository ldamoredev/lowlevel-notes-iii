#!/usr/bin/env python3
"""Build Low-Level Atlas III as a static bilingual knowledge site.

The canonical notes live in content/en/. Translated overlays live in
content/<locale>/ with the same relative paths. The generated site is written
to site/<locale>/ plus a small language landing page at site/index.html.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT_ROOT = ROOT / "content"
CANONICAL_CONTENT = CONTENT_ROOT / "en"
STATIC = ROOT / "static"
OUT = ROOT / "site"

SECTION = "realtime"
LOCALES = ("en", "es")
DEFAULT_LOCALE = "en"
CURRENT_LOCALE = DEFAULT_LOCALE

SITE_NAME = "Low-Level Atlas III"
SITE_SHORT_NAME = "Low-Level Atlas III"
SITE_AUTHOR = "Nicolas Bottarini"
SITE_URL = os.environ.get("SITE_URL", "https://ldamoredev.github.io/realtime-notes").rstrip("/")
GITHUB_URL = os.environ.get("GITHUB_URL", "https://github.com/ldamoredev/realtime-notes")
THEME_COLOR = "#e85fb0"

# Atlas I and II — the prerequisites. Same author, separate repos/sites; linked, never duplicated.
ATLAS_I_SITE_URL = "https://ldamoredev.github.io/lowlevel-notes"
ATLAS_I_GITHUB_URL = "https://github.com/ldamoredev/lowlevel-notes"
ATLAS_II_SITE_URL = "https://ldamoredev.github.io/lowlevel-notes-ii"
ATLAS_II_GITHUB_URL = "https://github.com/ldamoredev/lowlevel-notes-ii"

SITE_DESCRIPTION = (
    "A personal low-level systems atlas, part III: sockets, concurrency, and "
    "network protocols from scratch in C — raw TCP, a hand-rolled binary "
    "protocol, RFC 6455 WebSocket, connection concurrency at scale, and a "
    "real-time chat with a C client and a TypeScript client speaking the same "
    "wire format. Assumes Low-Level Atlas I and II."
)
SITE_DESCRIPTION_ES = (
    "Un atlas personal de sistemas de bajo nivel, parte III: sockets, "
    "concurrencia y protocolos de red desde cero en C — TCP crudo, un "
    "protocolo binario propio, WebSocket según RFC 6455, concurrencia de "
    "conexiones a escala, y un chat en tiempo real con un cliente en C y otro "
    "en TypeScript hablando el mismo formato de cable. Asume los atlas I y II."
)
SITE_KEYWORDS = [
    "socket programming",
    "TCP from scratch",
    "websocket protocol",
    "RFC 6455",
    "epoll",
    "kqueue",
    "C10K problem",
    "binary protocol design",
    "realtime chat server",
    "concurrency",
]

OG_LOCALE = {"en": "en_US", "es": "es_ES"}
LOCALE_LABEL = {"en": "EN", "es": "ES"}
LOCALE_NAME = {"en": "English", "es": "Español"}

PHASES = (
    {
        "key": "Orientation",
        "num": "00",
        "href": "realtime/phase-00-orientation.html",
        "icon": "compass",
    },
    {
        "key": "TCP",
        "num": "01",
        "href": "realtime/phase-01-tcp-fundamentals.html",
        "icon": "plug",
    },
    {
        "key": "Protocol",
        "num": "02",
        "href": "realtime/phase-02-a-protocol-of-your-own.html",
        "icon": "layout",
    },
    {
        "key": "WebSocket",
        "num": "03",
        "href": "realtime/phase-03-websocket-from-scratch.html",
        "icon": "handshake",
    },
    {
        "key": "Concurrency",
        "num": "04",
        "href": "realtime/phase-04-concurrency-at-scale.html",
        "icon": "gauge",
    },
    {
        "key": "Messaging",
        "num": "05",
        "href": "realtime/phase-05-presence-rooms-and-fanout.html",
        "icon": "broadcast",
    },
    {
        "key": "Clients",
        "num": "06",
        "href": "realtime/phase-06-two-clients-one-protocol.html",
        "icon": "layers",
    },
    {
        "key": "Always-on",
        "num": "★",
        "href": "realtime/phase-always-on.html",
        "icon": "spark",
    },
)
PHASE_KEYS = tuple(p["key"] for p in PHASES)

# Cards shown in the Orientation phase section on the home page. Orientation has
# no branches, so it surfaces the entry-layer notes instead of a branch grid.
# (root slug, icon, accent)
ORIENTATION_ENTRY_CARDS = (
    ("start-here", "compass", "sky"),
    ("must-know", "spark", "emerald"),
    ("index", "nodes", "slate"),
)

BRANCHES = {
    "tcp-fundamentals": {
        "label": "TCP Fundamentals",
        "group": "TCP",
        "summary": "BSD sockets to the bone: the three-way handshake seen from code, TCP_NODELAY and Nagle's algorithm, send/recv buffers and backpressure, half-close, and real network error handling.",
        "accent": "cyan",
        "icon": "plug",
    },
    "custom-binary-protocol": {
        "label": "Custom Binary Protocol",
        "group": "Protocol",
        "summary": "Before adopting WebSocket, design your own application protocol over raw TCP: framing, binary serialization, protocol versioning, heartbeats — suffer the problem before a standard solves it.",
        "accent": "amber",
        "icon": "layout",
    },
    "websocket-protocol-from-scratch": {
        "label": "WebSocket Protocol from Scratch",
        "group": "WebSocket",
        "summary": "RFC 6455 by hand in C: the HTTP Upgrade handshake, Sec-WebSocket-Accept (SHA-1 + base64 + magic GUID), the full frame format, control frames, fragmentation, and the close handshake.",
        "accent": "rose",
        "icon": "handshake",
    },
    "connection-concurrency-at-scale": {
        "label": "Connection Concurrency at Scale",
        "group": "Concurrency",
        "summary": "Long-lived connections that need to see each other: epoll/kqueue event loops vs thread-per-connection vs hybrid pools, the C10K→C10M problem, and lock vs lock-free connection registries.",
        "accent": "red",
        "icon": "gauge",
    },
    "presence-rooms-and-fanout": {
        "label": "Presence, Rooms & Fanout",
        "group": "Messaging",
        "summary": "The chat's domain problem: rooms, presence, message history, delivery guarantees and ordering, and the pub/sub backplane concept for scaling a server across processes.",
        "accent": "violet",
        "icon": "broadcast",
    },
    "client-in-c": {
        "label": "Client in C",
        "group": "Clients",
        "summary": "A real terminal client: connecting, parsing WebSocket frames client-side, a non-blocking UI loop that serves keyboard input and incoming messages at once, and reconnection with backoff.",
        "accent": "teal",
        "icon": "terminal",
    },
    "client-in-typescript": {
        "label": "Client in TypeScript",
        "group": "Clients",
        "summary": "The same protocol in TypeScript/Node: automatic reconnection, out-of-order message handling, and a direct comparison of what the high-level runtime gives you for free versus raw C.",
        "accent": "blue",
        "icon": "code",
    },
    "network-craftsmanship": {
        "label": "Network Craftsmanship",
        "group": "Always-on",
        "summary": "Testing network protocols: mock sockets, fuzzing malformed frames, Wireshark/tcpdump debugging, connection observability (active count, latency, drops, reconnects), and TDD for async code.",
        "accent": "fuchsia",
        "icon": "shield",
    },
}

BRANCHES_ES = {
    "tcp-fundamentals": {"label": "Fundamentos de TCP", "summary": "Sockets BSD a fondo: el three-way handshake visto desde código, TCP_NODELAY y el algoritmo de Nagle, buffers de send/recv y backpressure, half-close, y manejo real de errores de red."},
    "custom-binary-protocol": {"label": "Protocolo Binario Propio", "summary": "Antes de adoptar WebSocket, diseñar un protocolo de aplicación propio sobre TCP crudo: framing, serialización binaria, versionado de protocolo, heartbeats — sufrir el problema antes de que un estándar lo resuelva."},
    "websocket-protocol-from-scratch": {"label": "Protocolo WebSocket desde Cero", "summary": "RFC 6455 implementado a mano en C: el handshake HTTP Upgrade, Sec-WebSocket-Accept (SHA-1 + base64 + GUID mágico), el frame format completo, frames de control, fragmentación y el close handshake."},
    "connection-concurrency-at-scale": {"label": "Concurrencia de Conexiones a Escala", "summary": "Conexiones de larga vida que necesitan verse entre sí: event loops epoll/kqueue vs thread-per-connection vs pools híbridos, el problema C10K→C10M, y registros de conexiones lock vs lock-free."},
    "presence-rooms-and-fanout": {"label": "Presence, Salas y Fanout", "summary": "El problema de dominio del chat: salas, presence, historial de mensajes, garantías de entrega y ordering, y el concepto de backplane pub/sub para escalar un servidor a varios procesos."},
    "client-in-c": {"label": "Cliente en C", "summary": "Un cliente real de terminal: conexión, parsing de frames WebSocket del lado cliente, un loop de UI no bloqueante que atiende teclado y mensajes entrantes a la vez, y reconexión con backoff."},
    "client-in-typescript": {"label": "Cliente en TypeScript", "summary": "El mismo protocolo en TypeScript/Node: reconexión automática, manejo de mensajes fuera de orden, y una comparación directa de qué te regala el runtime de alto nivel contra hacerlo a mano en C."},
    "network-craftsmanship": {"label": "Craftsmanship de Red", "summary": "Testing de protocolos de red: mock sockets, fuzzing de frames malformados, debugging con Wireshark/tcpdump, observabilidad de conexiones (activas, latencia, drops, reconexiones), y TDD para código async."},
}

GROUP_LABELS = {
    "en": {
        "Orientation": "Orientation",
        "TCP": "TCP from Scratch",
        "Protocol": "Design Your Own Protocol",
        "WebSocket": "WebSocket, for Real",
        "Concurrency": "Concurrency at Scale",
        "Messaging": "Messaging Architecture",
        "Clients": "Two Clients, One Protocol",
        "Always-on": "Always Active",
    },
    "es": {
        "Orientation": "Orientación",
        "TCP": "TCP desde Cero",
        "Protocol": "Diseñar un Protocolo Propio",
        "WebSocket": "WebSocket, de Verdad",
        "Concurrency": "Concurrencia a Escala",
        "Messaging": "Arquitectura de Mensajería",
        "Clients": "Dos Clientes, un Protocolo",
        "Always-on": "Siempre Activo",
    },
}

# v0 → v5 roadmap for the spine project (the real-time chat, built across every
# branch below), surfaced on the home page the way atlas I surfaces os-from-scratch
# and atlas II surfaces the database engine as their spine projects.
SPINE_BRANCHES = (
    "tcp-fundamentals",
    "custom-binary-protocol",
    "websocket-protocol-from-scratch",
    "connection-concurrency-at-scale",
    "presence-rooms-and-fanout",
    "client-in-c",
    "client-in-typescript",
)
SPINE_ROADMAP = (
    {
        "version": "v0",
        "icon": "plug",
        "en": {"title": "Raw TCP echo server", "summary": "One client, one message, round trip. No protocol yet — just a socket that works."},
        "es": {"title": "Servidor de eco TCP crudo", "summary": "Un cliente, un mensaje, ida y vuelta. Todavía sin protocolo — solo un socket que funciona."},
    },
    {
        "version": "v1",
        "icon": "layout",
        "en": {"title": "Custom binary protocol", "summary": "A hand-rolled framing and serialization format working between N clients — no WebSocket yet."},
        "es": {"title": "Protocolo binario propio", "summary": "Un formato propio de framing y serialización funcionando entre N clientes — todavía sin WebSocket."},
    },
    {
        "version": "v2",
        "icon": "handshake",
        "en": {"title": "RFC 6455 WebSocket", "summary": "Migrate to a compliant WebSocket implementation, verified against a real browser client."},
        "es": {"title": "WebSocket según RFC 6455", "summary": "Migrar a una implementación de WebSocket compliant, verificada contra un cliente de navegador real."},
    },
    {
        "version": "v3",
        "icon": "broadcast",
        "en": {"title": "Rooms, presence, scale", "summary": "Broadcast to hundreds of simulated connections with real concurrency, not a toy loop."},
        "es": {"title": "Salas, presence, escala", "summary": "Broadcast a cientos de conexiones simuladas con concurrencia real, no un loop de juguete."},
    },
    {
        "version": "v4",
        "icon": "layers",
        "en": {"title": "Two clients, side by side", "summary": "A complete C client and a complete TypeScript client, both talking to the same server."},
        "es": {"title": "Dos clientes, lado a lado", "summary": "Un cliente en C completo y uno en TypeScript completo, ambos hablando con el mismo servidor."},
    },
    {
        "version": "v5",
        "icon": "nodes",
        "en": {"title": "Pub/sub backplane (optional)", "summary": "Scale the server across processes — the door into distributed infrastructure, discussed when reached."},
        "es": {"title": "Backplane pub/sub (opcional)", "summary": "Escalar el servidor a varios procesos — la puerta a la infraestructura distribuida, a discutir cuando se llegue."},
    },
)

UI_STRINGS = {
    "en": {
        "brand_sub": "Knowledge Atlas",
        "theme_toggle": "Toggle theme",
        "light_mode": "Light",
        "dark_mode": "Dark",
        "atlas_home": "Atlas Home",
        "entry_layer": "Entry Layer",
        "ai_index": "Low-Level Index",
        "learning_path": "Learning Path",
        "reference_system": "Reference System",
        "registries": "Registries",
        "overview": "Overview",
        "updated_short": "updated",
        "nav_toggle": "Toggle navigation",
        "skip_to_content": "Skip to content",
        "search_placeholder": "Search notes, playbooks, tags...",
        "bc_home": "Home",
        "bc_ai": "Low-Level",
        "min_read": "min read",
        "reading_time_title": "Estimated reading time",
        "updated": "Updated",
        "last_updated_title": "Last updated",
        "on_this_page": "On This Page",
        "on_this_page_aria": "On this page",
        "back_to_top": "Back to top",
        "previous": "Previous",
        "next": "Next",
        "related_notes": "Related notes",
        "lang_switch_aria": "Language",
        "translation_pending": "This note is not translated yet, so the English source is shown.",
        "home_title": "Low-Level Atlas III",
        "home_subtitle": "From “I built real systems” to “I built systems that talk to each other”",
        "home_lede": "Part III of the Low-Level Atlas series: sockets, concurrency, and network protocols to the bone — raw TCP, a hand-rolled binary protocol, RFC 6455 WebSocket, connection concurrency at scale, and a real-time chat with a C client and a TypeScript client speaking the same wire format. No frameworks, no shortcuts. Assumes you already did Atlas I and II.",
        "home_explore": "Explore branches",
        "home_playbooks": "Network craftsmanship playbooks",
        "scheme_aria": "Live connection trace for the real-time chat: a C client sends a framed message to the server event loop, which dispatches it to a room and fans it out to C and TypeScript clients using the same wire protocol.",
        "scheme_caption": "Live connection trace",
        "scheme_protocol": "wire format",
        "scheme_sender": "Sending client",
        "scheme_server": "Server / event loop",
        "scheme_registry": "connection registry",
        "scheme_room": "room #systems",
        "scheme_fanout": "fanout",
        "scheme_recipients": "Subscribed clients",
        "scheme_pressure": "backpressure guard",
        "stat_notes": "Notes",
        "stat_branches": "Branches",
        "stat_playbooks": "Playbooks",
        "stat_registries": "Registries",
        "path_eyebrow": "Build order",
        "path_h2": "Read it as a build queue, not a course catalog.",
        "path_p": "Start with raw TCP, suffer through designing your own framing before adopting WebSocket, then make connections concurrent at scale and give the chat rooms and presence — with a C client and a TypeScript client speaking the same protocol at the end.",
        "path_cta": "Open Start Here",
        "phase_label": "Phase",
        "phase_overview": "Phase page",
        "branch_singular": "branch",
        "branch_plural": "branches",
        "note_singular": "note",
        "note_plural": "notes",
        "branch_explore": "Explore",
        "branch_notes_suffix": "notes",
        "featured_label": "Featured note",
        "ref_eyebrow": "Reference layer",
        "ref_h2": "Registries and operating memory",
        "ref_p": "Registries keep external references, specs, tools, and source material normalized behind short atomic notes.",
        "footer_about": "A static personal atlas for network systems projects, built from local Markdown and designed to grow without a framework. Part III of a series — Atlas I covers the machine model and Atlas II builds real systems in C.",
        "footer_start": "Start Here",
        "footer_index": "Full index",
        "landing_title": "Choose your language",
        "landing_sub": "Low-Level Atlas III",
        "title_index": "Low-Level Atlas III Index",
        "title_notes": "Notes",
        "tag_Orientation": "Map the build queue",
        "tag_TCP": "Understand the wire",
        "tag_Protocol": "Suffer, then design",
        "tag_WebSocket": "Speak the real standard",
        "tag_Concurrency": "Make connections scale",
        "tag_Messaging": "Model the chat's domain",
        "tag_Clients": "Compare the runtimes",
        "tag_Always-on": "Keep the discipline",
        "intent_Orientation": "Where to start, what Atlas I and II you need first, and how this atlas is organized as a build queue.",
        "intent_TCP": "Raw BSD sockets to the bone: the three-way handshake, TCP_NODELAY, socket buffers, backpressure, half-close, and real network error handling — a simple echo server understood all the way down.",
        "intent_Protocol": "Design your own application protocol over raw TCP before adopting WebSocket: framing, binary serialization, versioning, heartbeats — feel the problem a real standard exists to solve.",
        "intent_WebSocket": "RFC 6455 implemented by hand in C: the HTTP Upgrade handshake, Sec-WebSocket-Accept, the frame format, control frames, fragmentation, and the close handshake.",
        "intent_Concurrency": "Long-lived connections that need to see each other: epoll/kqueue vs thread-per-connection vs hybrid pools, the C10K→C10M problem, and lock vs lock-free connection registries.",
        "intent_Messaging": "Rooms, presence, message history, delivery guarantees and ordering — and the pub/sub backplane concept for scaling a server across processes.",
        "intent_Clients": "The same protocol surviving two runtimes: a terminal client in C and a client in TypeScript, side by side, low-level vs high-level solving the same network problem.",
        "intent_Always-on": "Testing network protocols: mock sockets, fuzzing malformed frames, Wireshark/tcpdump debugging, connection observability, and TDD applied to async and concurrent code.",
        "continuity_eyebrow": "Part 3 of the series",
        "continuity_h2": "You understood the machine, then you built with it. Now make it talk.",
        "continuity_p": "Atlas I covered the machine model, C, pointers and memory, assembly, the toolchain, systems programming, concurrency basics, and a small OS. Atlas II built real everyday systems in C — a shell, a malloc, an HTTP server, a database engine. This atlas is a category shift: long-lived connections that need to see each other, not many stateless requests in parallel — so it gets its own space instead of diluting into a phase of Atlas II.",
        "continuity_cta": "Open Atlas I",
        "continuity_cta_ii": "Open Atlas II",
        "spine_eyebrow": "Spine project",
        "spine_h2": "The real-time chat, v0 → v5",
        "spine_p": "Built across every branch in this atlas — a raw TCP echo server, then a binary protocol, then RFC 6455 WebSocket, then rooms and scale, then two clients speaking the same wire format — the same way Atlas I built an OS and Atlas II built a database engine: in milestones, not all at once.",
        "spine_cta": "Open TCP Fundamentals",
    },
    "es": {
        "brand_sub": "Atlas de Conocimiento",
        "theme_toggle": "Cambiar tema",
        "light_mode": "Claro",
        "dark_mode": "Oscuro",
        "atlas_home": "Inicio del Atlas",
        "entry_layer": "Capa de entrada",
        "ai_index": "Índice Low-Level",
        "learning_path": "Ruta de aprendizaje",
        "reference_system": "Sistema de referencia",
        "registries": "Registros",
        "overview": "Resumen",
        "updated_short": "actualizado",
        "nav_toggle": "Alternar navegación",
        "skip_to_content": "Saltar al contenido",
        "search_placeholder": "Buscar notas, playbooks, tags...",
        "bc_home": "Inicio",
        "bc_ai": "Low-Level",
        "min_read": "min de lectura",
        "reading_time_title": "Tiempo estimado de lectura",
        "updated": "Actualizado",
        "last_updated_title": "Última actualización",
        "on_this_page": "En esta página",
        "on_this_page_aria": "En esta página",
        "back_to_top": "Volver arriba",
        "previous": "Anterior",
        "next": "Siguiente",
        "related_notes": "Notas relacionadas",
        "lang_switch_aria": "Idioma",
        "translation_pending": "Esta nota todavía no está traducida, así que se muestra la fuente en inglés.",
        "home_title": "Low-Level Atlas III",
        "home_subtitle": "De “construí sistemas reales” a “construí sistemas que se hablan entre sí”",
        "home_lede": "Parte III de la serie Low-Level Atlas: sockets, concurrencia y protocolos de red a fondo — TCP crudo, un protocolo binario propio, WebSocket según RFC 6455, concurrencia de conexiones a escala, y un chat en tiempo real con un cliente en C y otro en TypeScript hablando el mismo formato de cable. Sin frameworks, sin atajos. Asume que ya hiciste los atlas I y II.",
        "home_explore": "Explorar ramas",
        "home_playbooks": "Playbooks de craftsmanship de red",
        "scheme_aria": "Traza de conexiones vivas del chat en tiempo real: un cliente C envía un mensaje con framing al event loop del servidor, que lo despacha a una sala y hace fanout hacia clientes en C y TypeScript usando el mismo protocolo de cable.",
        "scheme_caption": "Traza de conexiones vivas",
        "scheme_protocol": "formato de cable",
        "scheme_sender": "Cliente emisor",
        "scheme_server": "Servidor / event loop",
        "scheme_registry": "registro de conexiones",
        "scheme_room": "sala #sistemas",
        "scheme_fanout": "fanout",
        "scheme_recipients": "Clientes suscriptos",
        "scheme_pressure": "guarda de backpressure",
        "stat_notes": "Notas",
        "stat_branches": "Ramas",
        "stat_playbooks": "Playbooks",
        "stat_registries": "Registros",
        "path_eyebrow": "Orden de construcción",
        "path_h2": "Leelo como cola de build, no como catálogo de cursos.",
        "path_p": "Arrancá con TCP crudo, sufrí diseñar tu propio framing antes de adoptar WebSocket, después hacé que las conexiones escalen de verdad y dale al chat salas y presence — con un cliente en C y uno en TypeScript hablando el mismo protocolo al final.",
        "path_cta": "Abrir Start Here",
        "phase_label": "Fase",
        "phase_overview": "Página de fase",
        "branch_singular": "rama",
        "branch_plural": "ramas",
        "note_singular": "nota",
        "note_plural": "notas",
        "branch_explore": "Explorar",
        "branch_notes_suffix": "notas",
        "featured_label": "Nota destacada",
        "ref_eyebrow": "Capa de referencia",
        "ref_h2": "Registros y memoria operativa",
        "ref_p": "Los registros mantienen referencias externas, specs, herramientas y material fuente normalizados detrás de notas atómicas cortas.",
        "footer_about": "Un atlas estático personal para proyectos de sistemas de red, construido desde Markdown local y pensado para crecer sin framework. Parte 3 de una serie — el atlas I cubre el modelo de máquina y el atlas II construye sistemas reales en C.",
        "footer_start": "Empezar acá",
        "footer_index": "Índice completo",
        "landing_title": "Elegí tu idioma",
        "landing_sub": "Low-Level Atlas III",
        "title_index": "Índice de Low-Level Atlas III",
        "title_notes": "Notas",
        "tag_Orientation": "Mapear la cola de build",
        "tag_TCP": "Entender el cable",
        "tag_Protocol": "Sufrir, después diseñar",
        "tag_WebSocket": "Hablar el estándar real",
        "tag_Concurrency": "Hacer que las conexiones escalen",
        "tag_Messaging": "Modelar el dominio del chat",
        "tag_Clients": "Comparar los runtimes",
        "tag_Always-on": "Sostener la disciplina",
        "intent_Orientation": "Por dónde empezar, qué atlas I y II necesitás antes, y cómo se organiza este atlas como cola de construcción.",
        "intent_TCP": "Sockets BSD crudos a fondo: el three-way handshake, TCP_NODELAY, buffers de socket, backpressure, half-close y manejo real de errores de red — un servidor de eco simple entendido hasta el fondo.",
        "intent_Protocol": "Diseñar un protocolo de aplicación propio sobre TCP crudo antes de adoptar WebSocket: framing, serialización binaria, versionado, heartbeats — sentir el problema que un estándar real existe para resolver.",
        "intent_WebSocket": "RFC 6455 implementado a mano en C: el handshake HTTP Upgrade, Sec-WebSocket-Accept, el frame format, frames de control, fragmentación y el close handshake.",
        "intent_Concurrency": "Conexiones de larga vida que necesitan verse entre sí: event loops epoll/kqueue vs thread-per-connection vs pools híbridos, el problema C10K→C10M, y registros de conexiones lock vs lock-free.",
        "intent_Messaging": "Salas, presence, historial de mensajes, garantías de entrega y ordering — y el concepto de backplane pub/sub para escalar un servidor a varios procesos.",
        "intent_Clients": "El mismo protocolo sobreviviendo a dos runtimes: un cliente de terminal en C y un cliente en TypeScript, lado a lado, bajo nivel vs alto nivel resolviendo el mismo problema de red.",
        "intent_Always-on": "Testear protocolos de red: mock sockets, fuzzing de frames malformados, debugging con Wireshark/tcpdump, observabilidad de conexiones, y TDD aplicado a código async y concurrente.",
        "continuity_eyebrow": "Parte 3 de la serie",
        "continuity_h2": "Entendiste la máquina, después construiste con ella. Ahora hacela hablar.",
        "continuity_p": "El atlas I cubrió el modelo de máquina, C, punteros y memoria, assembly, el toolchain, programación de sistemas, concurrencia básica y un OS chico. El atlas II construyó sistemas reales y cotidianos en C — un shell, un malloc, un servidor HTTP, un motor de base de datos. Este atlas es un cambio de categoría: conexiones de larga vida que necesitan verse entre sí, no muchas requests stateless en paralelo — por eso tiene su propio espacio en vez de diluirse como una fase del atlas II.",
        "continuity_cta": "Abrir el Atlas I",
        "continuity_cta_ii": "Abrir el Atlas II",
        "spine_eyebrow": "Proyecto vertebrador",
        "spine_h2": "El chat en tiempo real, v0 → v5",
        "spine_p": "Construido a través de todas las ramas de este atlas — un servidor de eco TCP crudo, después un protocolo binario, después WebSocket según RFC 6455, después salas y escala, después dos clientes hablando el mismo formato de cable — de la misma forma en que el atlas I construyó un OS y el atlas II un motor de base de datos: por hitos, no de una sola vez.",
        "spine_cta": "Abrir TCP Fundamentals",
    },
}

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
WIKILINK_RE = re.compile(r"\[\[([^\]\|]+)(?:\|([^\]]+))?\]\]")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
TAG_RE = re.compile(r"(?<!\w)#([A-Za-z][A-Za-z0-9_\-/]*)")


@dataclass
class Note:
    section: str
    rel_path: Path
    title: str
    slug: str
    body_md: str
    tags: list[str] = field(default_factory=list)
    frontmatter: dict = field(default_factory=dict)
    source_path: Path | None = None

    @property
    def out_path(self) -> Path:
        return OUT / CURRENT_LOCALE / self.rel_path.with_suffix(".html")

    @property
    def url(self) -> str:
        return self.rel_path.with_suffix(".html").as_posix()


def t(key: str) -> str:
    loc = UI_STRINGS.get(CURRENT_LOCALE, UI_STRINGS[DEFAULT_LOCALE])
    return loc.get(key, UI_STRINGS[DEFAULT_LOCALE].get(key, key))


def parse_scalar(value: str):
    value = value.strip()
    if not value:
        return ""
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [parse_scalar(part.strip()) for part in inner.split(",")]
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    return value


def parse_frontmatter(raw: str) -> tuple[dict, str]:
    m = FRONTMATTER_RE.match(raw)
    if not m:
        return {}, raw
    fm: dict = {}
    current_key: str | None = None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        if line.startswith("  - ") and current_key:
            fm.setdefault(current_key, []).append(parse_scalar(line[4:]))
            continue
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            key = key.strip()
            if value.strip():
                fm[key] = parse_scalar(value)
                current_key = None
            else:
                fm[key] = []
                current_key = key
    return fm, raw[m.end():]


def title_from_markdown(body: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if m:
        return strip_markdown_inline(m.group(1)).strip()
    return fallback


_TITLE_CACHE: dict[tuple[str, str], str] = {}


def display_title(note: Note) -> str:
    """Locale-aware title for navigation elements rendered from canonical notes."""
    if CURRENT_LOCALE == DEFAULT_LOCALE:
        return note.title
    key = (CURRENT_LOCALE, note.rel_path.as_posix())
    if key in _TITLE_CACHE:
        return _TITLE_CACHE[key]
    overlay = CONTENT_ROOT / CURRENT_LOCALE / note.rel_path
    title = note.title
    if overlay.exists():
        fm, body = parse_frontmatter(overlay.read_text(encoding="utf-8"))
        title = str(fm.get("title") or title_from_markdown(body, note.title))
    _TITLE_CACHE[key] = title
    return title


def load_note(path: Path) -> Note:
    raw = path.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(raw)
    rel = path.relative_to(CANONICAL_CONTENT)
    title = str(fm.get("title") or title_from_markdown(body, path.stem.replace("-", " ").title()))
    tags = fm.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    return Note(
        section=rel.parts[0] if rel.parts else "",
        rel_path=rel,
        title=title,
        slug=path.stem,
        body_md=body,
        tags=[str(tag).lstrip("#") for tag in tags],
        frontmatter=fm,
        source_path=path,
    )


def is_draft(note: Note) -> bool:
    value = note.frontmatter.get("draft")
    return value is True or str(value).strip().lower() == "true"


def load_notes() -> list[Note]:
    root = CANONICAL_CONTENT / SECTION
    if not root.exists():
        print(f"[error] missing content root: {root}", file=sys.stderr)
        return []
    notes = [load_note(path) for path in sorted(root.rglob("*.md"))]
    published = [n for n in notes if not is_draft(n)]
    drafts = len(notes) - len(published)
    if drafts:
        print(f"[info] skipped {drafts} draft note(s).", file=sys.stderr)
    return published


def loc_root() -> Path:
    return OUT / CURRENT_LOCALE


def branch_slug(note: Note | None) -> str:
    if note and len(note.rel_path.parts) >= 3 and note.rel_path.parts[0] == SECTION:
        return note.rel_path.parts[1]
    return ""


def page_kind(note: Note) -> str:
    branch = branch_slug(note)
    if note.slug.startswith("reference-registry"):
        return "registry"
    if branch == "network-craftsmanship":
        return "playbook"
    if note.rel_path.name == "index.md":
        return "index"
    if note.slug.startswith("phase-"):
        return "phase"
    if note.slug in {"start-here", "must-know"}:
        return "entry"
    return "concept"


def branch_group(slug: str) -> str:
    return BRANCHES.get(slug, {}).get("group", "Always-on")


def group_label(group: str) -> str:
    return GROUP_LABELS.get(CURRENT_LOCALE, GROUP_LABELS[DEFAULT_LOCALE]).get(group, group)


def branch_label(slug: str) -> str:
    if CURRENT_LOCALE == "es" and slug in BRANCHES_ES:
        return BRANCHES_ES[slug]["label"]
    return BRANCHES.get(slug, {}).get("label", slug.replace("-", " ").title())


def branch_summary(slug: str) -> str:
    if CURRENT_LOCALE == "es" and slug in BRANCHES_ES:
        return BRANCHES_ES[slug]["summary"]
    return BRANCHES.get(slug, {}).get("summary", "")


def branch_accent(slug: str) -> str:
    return BRANCHES.get(slug, {}).get("accent", "cyan")


def build_slug_index(notes: list[Note]) -> tuple[dict[str, list[Note]], dict[str, Note]]:
    by_slug: dict[str, list[Note]] = {}
    by_path: dict[str, Note] = {}
    for note in notes:
        for key in {note.slug, note.slug.lower(), slugify(note.title)}:
            by_slug.setdefault(key, []).append(note)
        path_key = note.rel_path.with_suffix("").as_posix()
        by_path[path_key] = note
        by_path[path_key.lower()] = note
    return by_slug, by_path


def resolve_link(raw: str, source: Note, by_slug: dict[str, list[Note]], by_path: dict[str, Note]) -> Note | None:
    raw = raw.strip().removesuffix(".md")
    if "/" in raw:
        return by_path.get(raw.strip("/")) or by_path.get(raw.strip("/").lower())
    candidates = by_slug.get(raw) or by_slug.get(raw.lower()) or by_slug.get(slugify(raw))
    if not candidates:
        return None
    unique: list[Note] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.rel_path.as_posix()
        if key not in seen:
            unique.append(candidate)
            seen.add(key)
    if len(unique) == 1:
        return unique[0]
    source_folder = source.rel_path.parent.as_posix()
    for candidate in unique:
        if candidate.rel_path.parent.as_posix() == source_folder:
            return candidate
    for candidate in unique:
        if candidate.section == source.section:
            return candidate
    return unique[0]


def rewrite_links(md_text: str, note: Note, by_slug: dict[str, list[Note]], by_path: dict[str, Note]) -> str:
    here = (loc_root() / note.rel_path).parent

    def rel_href(target: Note) -> str:
        return os.path.relpath(loc_root() / target.rel_path.with_suffix(".html"), here)

    def wikilink_sub(match: re.Match) -> str:
        target_raw = match.group(1).strip()
        label = (match.group(2) or target_raw.split("/")[-1]).strip()
        target_ref, _, anchor = target_raw.partition("#")
        target = resolve_link(target_ref, note, by_slug, by_path)
        if not target:
            return f'<span class="unresolved-link" title="Unresolved: {html.escape(target_ref)}">{html.escape(label)}</span>'
        href = rel_href(target)
        if anchor:
            href += "#" + slugify(anchor)
        return f"[{label}]({href})"

    def mdlink_sub(match: re.Match) -> str:
        label = match.group(1)
        href = match.group(2).strip()
        if href.startswith(("http://", "https://", "mailto:", "#", "/")):
            return match.group(0)
        if href.endswith(".md") or ".md#" in href:
            return f"[{label}]({href.replace('.md#', '.html#').replace('.md', '.html')})"
        return match.group(0)

    return MD_LINK_RE.sub(mdlink_sub, WIKILINK_RE.sub(wikilink_sub, md_text))


def localized_note(note: Note) -> tuple[Note, bool]:
    if CURRENT_LOCALE == DEFAULT_LOCALE:
        return note, False
    overlay = CONTENT_ROOT / CURRENT_LOCALE / note.rel_path
    if not overlay.exists():
        return note, True
    fm, body = parse_frontmatter(overlay.read_text(encoding="utf-8"))
    merged = dict(note.frontmatter)
    merged.update(fm)
    title = str(merged.get("title") or title_from_markdown(body, note.title))
    return Note(
        section=note.section,
        rel_path=note.rel_path,
        title=title,
        slug=note.slug,
        body_md=body,
        tags=note.tags,
        frontmatter=merged,
        source_path=overlay,
    ), False


def display_description(note: Note) -> str:
    localized, _ = localized_note(note)
    return note_description(localized)


def build_sidebar_tree(notes: list[Note]) -> dict[str, dict[str, list[Note]]]:
    tree: dict[str, dict[str, list[Note]]] = {}
    for note in notes:
        sub = "/".join(note.rel_path.parts[1:-1])
        tree.setdefault(note.section, {}).setdefault(sub, []).append(note)
    for section in tree:
        for sub in tree[section]:
            tree[section][sub].sort(key=lambda n: (int(n.frontmatter.get("order", 99)) if str(n.frontmatter.get("order", "")).isdigit() else 99, n.slug != "index", n.title.lower()))
    return tree


def branch_notes(tree: dict[str, dict[str, list[Note]]], slug: str) -> list[Note]:
    return tree.get(SECTION, {}).get(slug, [])


def branch_note_count(tree: dict[str, dict[str, list[Note]]], slug: str) -> int:
    return len(branch_notes(tree, slug))


def relpath_from(note: Note | None, target: Path) -> str:
    here = (loc_root() / note.rel_path).parent if note else loc_root()
    return os.path.relpath(target, here)


def render_sidebar(tree: dict[str, dict[str, list[Note]]], current: Note | None) -> str:
    home_href = relpath_from(current, loc_root() / "index.html")
    current_branch = branch_slug(current)
    current_group = branch_group(current_branch) if current_branch else ""
    section_root = tree.get(SECTION, {}).get("", [])
    root_by_slug = {n.slug: n for n in section_root}
    entry_notes = [root_by_slug[s] for s in ("index", "start-here", "must-know") if s in root_by_slug]
    registry_notes = [n for n in section_root if n.slug.startswith("reference-registry")]

    lines = ['<nav class="sidebar" aria-label="Primary navigation">']
    lines.append(
        '<div class="sidebar-head">'
        f'<a class="sidebar-brand" href="{html.escape(home_href)}">{icon_svg("pulse", "brand-icon")}'
        f'<span class="brand-text"><span class="brand-title">{html.escape(SITE_NAME)}</span><span class="brand-sub">{html.escape(t("brand_sub"))}</span></span></a>'
        f'<button class="theme-toggle" id="theme-toggle" type="button" aria-pressed="false" aria-label="{html.escape(t("theme_toggle"))}">'
        f'<span class="label-light">{icon_svg("sun")} {html.escape(t("light_mode"))}</span>'
        f'<span class="label-dark">{icon_svg("moon")} {html.escape(t("dark_mode"))}</span>'
        '<span class="toggle-pill"></span></button>'
        '</div>'
    )
    lines.append('<div class="sidebar-body">')
    lines.append(f'<a class="sidebar-home" href="{html.escape(home_href)}">{icon_svg("home")}<span>{html.escape(t("atlas_home"))}</span></a>')

    if entry_notes:
        lines.append(f'<section class="sidebar-section"><h3>{html.escape(t("entry_layer"))}</h3>')
        for note in entry_notes:
            label = t("ai_index") if note.slug == "index" else display_title(note)
            lines.append(render_sidebar_link(note, current, label=label))
        lines.append("</section>")

    lines.append(f'<section class="sidebar-section"><h3>{html.escape(t("learning_path"))}</h3>')
    for phase in PHASES:
        group = phase["key"]
        branches = [slug for slug in BRANCHES if branch_group(slug) == group and branch_notes(tree, slug)]
        phase_note = root_by_slug.get(Path(str(phase["href"])).stem)
        if not branches and not phase_note:
            continue
        count = sum(branch_note_count(tree, slug) for slug in branches)
        is_current_phase = bool(current and phase_note and current.rel_path == phase_note.rel_path)
        open_attr = " open" if (group == current_group and current_branch) or is_current_phase else ""
        count_html = f'<span class="count">{count}</span>' if count else ""
        lines.append(
            f'<details class="nav-group"{open_attr}><summary>'
            f'<span class="nav-summary-left">{icon_svg(str(phase["icon"]), "sec-ico")}<span><span class="phase-num">{html.escape(str(phase["num"]))}</span>{html.escape(group_label(group))}</span></span>'
            f'<span class="nav-summary-right">{count_html}{icon_svg("chevron", "chev")}</span>'
            '</summary><div class="nav-children">'
        )
        if phase_note:
            phase_href = relpath_from(current, loc_root() / phase_note.rel_path.with_suffix(".html"))
            phase_active = " active" if is_current_phase else ""
            lines.append(f'<a class="nav-leaf nav-leaf-overview{phase_active}" href="{html.escape(phase_href)}">{html.escape(t("phase_overview"))}</a>')
        for slug in branches:
            notes = branch_notes(tree, slug)
            index_note = next((n for n in notes if n.slug == "index"), notes[0])
            leaves = [n for n in notes if n.slug != "index"]
            active = " active" if current_branch == slug else ""
            open_branch = " open" if current_branch == slug else ""
            lines.append(
                f'<details class="nav-branch accent-{html.escape(branch_accent(slug))}{active}"{open_branch}>'
                '<summary>'
                f'<span class="nav-summary-left">{icon_svg(BRANCHES[slug]["icon"], "branch-ico")}<span>{html.escape(branch_label(slug))}</span></span>'
                f'<span class="nav-summary-right"><span class="count">{len(notes)}</span>{icon_svg("chevron", "chev")}</span>'
                '</summary><div class="nav-leaves">'
            )
            overview_href = relpath_from(current, loc_root() / index_note.rel_path.with_suffix(".html"))
            overview_active = " active" if current and current.rel_path == index_note.rel_path else ""
            lines.append(f'<a class="nav-leaf nav-leaf-overview{overview_active}" href="{html.escape(overview_href)}">{html.escape(t("overview"))}</a>')
            for leaf in leaves:
                href = relpath_from(current, loc_root() / leaf.rel_path.with_suffix(".html"))
                leaf_active = " active" if current and current.rel_path == leaf.rel_path else ""
                leaf_title = display_title(leaf)
                visible = leaf_title if len(leaf_title) < 58 else leaf_title[:55] + "..."
                lines.append(f'<a class="nav-leaf{leaf_active}" href="{html.escape(href)}" title="{html.escape(leaf_title)}">{html.escape(visible)}</a>')
            lines.append("</div></details>")
        lines.append("</div></details>")
    lines.append("</section>")

    if registry_notes:
        open_attr = " open" if current and page_kind(current) == "registry" else ""
        lines.append(f'<section class="sidebar-section"><h3>{html.escape(t("reference_system"))}</h3>')
        lines.append(
            f'<details class="nav-group"{open_attr}><summary>'
            f'<span class="nav-summary-left">{icon_svg("database", "sec-ico")}<span>{html.escape(t("registries"))}</span></span>'
            f'<span class="nav-summary-right"><span class="count">{len(registry_notes)}</span>{icon_svg("chevron", "chev")}</span>'
            '</summary><div class="nav-children">'
        )
        for note in registry_notes:
            lines.append(render_sidebar_link(note, current, extra_class="nav-child"))
        lines.append("</div></details></section>")

    lines.append("</div>")
    lines.append(f'<div class="sidebar-footer"><span>{html.escape(t("updated_short"))} · {date.today().isoformat()}</span><span>v0.1</span></div>')
    lines.append("</nav>")
    return "\n".join(lines)


def render_sidebar_link(note: Note, current: Note | None, label: str | None = None, extra_class: str = "sidebar-link") -> str:
    href = relpath_from(current, loc_root() / note.rel_path.with_suffix(".html"))
    active = " active" if current and current.rel_path == note.rel_path else ""
    return f'<a class="{extra_class} kind-{page_kind(note)}{active}" href="{html.escape(href)}">{html.escape(label or display_title(note))}</a>'


def breadcrumb_html(note: Note) -> str:
    crumbs = [f'<a href="{html.escape(relpath_from(note, loc_root() / "index.html"))}">{html.escape(t("bc_home"))}</a>']
    ai_index = loc_root() / SECTION / "index.html"
    crumbs.append(f'<a href="{html.escape(relpath_from(note, ai_index))}">{html.escape(t("bc_ai"))}</a>')
    slug = branch_slug(note)
    if slug:
        branch_index = loc_root() / SECTION / slug / "index.html"
        crumbs.append(f'<a href="{html.escape(relpath_from(note, branch_index))}">{html.escape(branch_label(slug))}</a>')
    crumbs.append(f'<span>{html.escape(note.title)}</span>')
    return '<nav class="breadcrumbs" aria-label="Breadcrumb">' + '<span class="sep">/</span>'.join(crumbs) + "</nav>"


def reading_time_minutes(note: Note) -> int:
    if page_kind(note) in {"index", "registry"}:
        return 0
    text = strip_markdown(note.body_md)
    words = len(re.findall(r"\w+", text))
    return max(1, round(words / 220))


def note_last_modified(note: Note) -> str:
    if isinstance(note.frontmatter.get("updated"), str):
        return str(note.frontmatter["updated"])
    try:
        return date.fromtimestamp((note.source_path or (CANONICAL_CONTENT / note.rel_path)).stat().st_mtime).isoformat()
    except OSError:
        return date.today().isoformat()


def page_meta_html(note: Note) -> str:
    chips = [f'<span class="meta-chip">{html.escape(page_kind(note))}</span>']
    slug = branch_slug(note)
    if slug:
        chips.append(f'<span class="meta-chip accent-{html.escape(branch_accent(slug))}">{html.escape(branch_label(slug))}</span>')
    minutes = reading_time_minutes(note)
    if minutes:
        chips.append(f'<span class="meta-chip" title="{html.escape(t("reading_time_title"))}">~{minutes} {html.escape(t("min_read"))}</span>')
    if page_kind(note) not in {"index"}:
        chips.append(f'<span class="meta-chip" title="{html.escape(t("last_updated_title"))}">{html.escape(t("updated"))} {html.escape(note_last_modified(note))}</span>')
    chips.extend(f'<span class="meta-chip tag">#{html.escape(tag)}</span>' for tag in note.tags)
    return '<div class="page-meta">' + "".join(chips) + "</div>"


def extract_toc(html_body: str) -> list[tuple[int, str, str]]:
    headings = []
    for m in re.finditer(r'<h([23]) id="([^"]+)">(.*?)</h\1>', html_body, re.DOTALL):
        label = html.unescape(strip_html(m.group(3))).strip()
        if label:
            headings.append((int(m.group(1)), m.group(2), label))
    return headings[:18]


def render_toc(html_body: str) -> str:
    headings = extract_toc(html_body)
    if not headings:
        return ""
    lines = [f'<aside class="toc" aria-label="{html.escape(t("on_this_page_aria"))}"><div class="toc-inner"><h2>{html.escape(t("on_this_page"))}</h2>']
    for level, anchor, label in headings:
        lines.append(f'<a class="toc-level-{level}" href="#{html.escape(anchor)}">{html.escape(label)}</a>')
    lines.append(f'<a class="back-to-top" href="#top">{html.escape(t("back_to_top"))}</a></div></aside>')
    return "\n".join(lines)


def root_asset(root_href: str, asset_path: str) -> str:
    return f"{root_href.rstrip('/')}/{asset_path.lstrip('/')}" if root_href not in {"", "."} else asset_path.lstrip("/")


def absolute_site_url(path: str) -> str:
    return f"{SITE_URL}/{path.lstrip('/')}"


def locale_url(note: Note, loc: str) -> str:
    if note.section == "" and note.rel_path == Path("index.md"):
        return f"{SITE_URL}/{loc}/"
    return f"{SITE_URL}/{loc}/{note.url}"


def canonical_url(note: Note) -> str:
    return locale_url(note, CURRENT_LOCALE)


def site_description() -> str:
    return SITE_DESCRIPTION_ES if CURRENT_LOCALE == "es" else SITE_DESCRIPTION


def page_title(note: Note) -> str:
    slug = branch_slug(note)
    if note.section == "" and note.rel_path == Path("index.md"):
        return f"{t('home_title')} | {t('home_subtitle')}"
    if note.rel_path == Path(f"{SECTION}/index.md"):
        return f"{t('title_index')} | {SITE_NAME}"
    if page_kind(note) == "index" and slug:
        return f"{branch_label(slug)} {t('title_notes')} | {SITE_NAME}"
    if slug:
        return f"{note.title} - {branch_label(slug)} | {SITE_NAME}"
    return f"{note.title} | {SITE_NAME}"


def note_description(note: Note) -> str:
    for key in ("description", "summary"):
        if isinstance(note.frontmatter.get(key), str) and note.frontmatter[key].strip():
            return truncate(strip_html(str(note.frontmatter[key])))
    if note.section == "" and note.rel_path == Path("index.md"):
        return site_description()
    slug = branch_slug(note)
    if page_kind(note) == "index" and slug:
        return truncate(branch_summary(slug))
    paragraph = first_content_paragraph(note.body_md)
    if paragraph:
        return truncate(paragraph)
    return site_description()


def page_keywords(note: Note) -> list[str]:
    values = list(SITE_KEYWORDS)
    slug = branch_slug(note)
    if slug:
        values.append(branch_label(slug))
    values.append(note.title)
    values.extend(note.tags)
    seen: set[str] = set()
    result = []
    for value in values:
        key = str(value).lower()
        if key not in seen:
            seen.add(key)
            result.append(str(value))
    return result[:14]


def breadcrumb_items(note: Note) -> list[tuple[str, str]]:
    items = [(t("bc_home"), f"{SITE_URL}/{CURRENT_LOCALE}/")]
    if note.section:
        items.append((t("bc_ai"), f"{SITE_URL}/{CURRENT_LOCALE}/{SECTION}/index.html"))
    slug = branch_slug(note)
    if slug:
        items.append((branch_label(slug), f"{SITE_URL}/{CURRENT_LOCALE}/{SECTION}/{slug}/index.html"))
    if not (note.section == "" and note.rel_path == Path("index.md")):
        items.append((note.title, canonical_url(note)))
    return items


def json_ld_for(note: Note) -> str:
    canonical = canonical_url(note)
    site = {"@type": "WebSite", "@id": SITE_URL + "/#website", "name": SITE_NAME, "url": SITE_URL + "/"}
    author = {"@type": "Person", "@id": SITE_URL + "/#author", "name": SITE_AUTHOR}
    page_type = "WebSite" if note.section == "" else "CollectionPage" if page_kind(note) == "index" else "TechArticle"
    page = {
        "@context": "https://schema.org",
        "@type": page_type,
        "@id": canonical + ("#website" if page_type == "WebSite" else "#page"),
        "name": page_title(note),
        "headline": note.title,
        "description": note_description(note),
        "url": canonical,
        "inLanguage": CURRENT_LOCALE,
        "isPartOf": site,
        "author": author,
    }
    if page_type != "WebSite":
        page["dateModified"] = note_last_modified(note)
        page["keywords"] = page_keywords(note)
    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": url}
            for i, (name, url) in enumerate(breadcrumb_items(note))
        ],
    }
    return json.dumps([page, breadcrumb], ensure_ascii=False, separators=(",", ":"))


def seo_head(note: Note, root_href: str) -> str:
    title = page_title(note)
    description = note_description(note)
    canonical = canonical_url(note)
    kind = "article" if page_kind(note) in {"concept", "playbook", "registry", "phase", "entry"} else "website"
    og_image = absolute_site_url("assets/og-image.png")
    lines = [
        f"<title>{html.escape(title)}</title>",
        f'<meta name="description" content="{html.escape(description)}">',
        f'<meta name="author" content="{html.escape(SITE_AUTHOR)}">',
        f'<meta name="application-name" content="{html.escape(SITE_SHORT_NAME)}">',
        f'<meta name="keywords" content="{html.escape(", ".join(page_keywords(note)))}">',
        f'<meta name="theme-color" content="{THEME_COLOR}">',
        '<meta name="color-scheme" content="light dark">',
        '<meta name="referrer" content="strict-origin-when-cross-origin">',
        '<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">',
        f'<link rel="canonical" href="{html.escape(canonical)}">',
        f'<link rel="icon" href="{html.escape(root_asset(root_href, "favicon.svg"))}" type="image/svg+xml">',
        f'<link rel="icon" sizes="192x192" href="{html.escape(root_asset(root_href, "assets/icon-192.png"))}" type="image/png">',
        f'<link rel="apple-touch-icon" href="{html.escape(root_asset(root_href, "apple-touch-icon.png"))}">',
        f'<link rel="manifest" href="{html.escape(root_asset(root_href, "site.webmanifest"))}">',
        f'<meta property="og:site_name" content="{html.escape(SITE_NAME)}">',
        f'<meta property="og:locale" content="{OG_LOCALE.get(CURRENT_LOCALE, "en_US")}">',
        *[f'<meta property="og:locale:alternate" content="{OG_LOCALE[loc]}">' for loc in LOCALES if loc != CURRENT_LOCALE],
        f'<meta property="og:type" content="{kind}">',
        f'<meta property="og:title" content="{html.escape(title)}">',
        f'<meta property="og:description" content="{html.escape(description)}">',
        f'<meta property="og:url" content="{html.escape(canonical)}">',
        f'<meta property="og:image" content="{html.escape(og_image)}">',
        '<meta property="og:image:type" content="image/png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{html.escape(SITE_NAME)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{html.escape(title)}">',
        f'<meta name="twitter:description" content="{html.escape(description)}">',
        f'<meta name="twitter:image" content="{html.escape(og_image)}">',
        f'<script type="application/ld+json">{json_ld_for(note).replace("</", "<\\/")}</script>',
    ]
    for loc in LOCALES:
        lines.append(f'<link rel="alternate" hreflang="{loc}" href="{html.escape(locale_url(note, loc))}">')
    x_default = f"{SITE_URL}/" if note.section == "" else locale_url(note, DEFAULT_LOCALE)
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{html.escape(x_default)}">')
    return "\n".join(lines)


PAGE_TEMPLATE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{seo_head}
<script>(function(){{try{{var t=localStorage.getItem('theme');if(!t)t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="{css_href}?v={asset_ver}">
</head>
<body id="top" data-root="{root_href}" data-locale-root="{locale_root}">
<a class="skip-link" href="#main">{skip_to_content}</a>
<div class="app {layout_class}">
{sidebar}
<div class="main-col">
<header class="topbar">
  <button id="sidebar-toggle" class="icon-btn menu-toggle" title="{nav_toggle}" aria-label="{nav_toggle}">{menu_icon}</button>
  <div class="topbar-search search-shell">
    {search_icon}
    <input id="search" type="search" placeholder="{search_placeholder}" autocomplete="off" aria-label="{search_placeholder}">
    <kbd>⌘K</kbd>
  </div>
  <div class="topbar-actions">
    {lang_switcher}
    <a class="github-link" href="{github_url}" target="_blank" rel="noopener" aria-label="GitHub">{github_icon}<span class="gh-label">GitHub</span></a>
  </div>
</header>
<div id="search-results" hidden></div>
<div class="main-row">
<main class="content" id="main" tabindex="-1">
{breadcrumbs}
<header class="page-hero">
{page_meta}
</header>
<article class="{article_class}">
{body}
</article>
</main>
{toc}
</div>
</div>
</div>
<script src="{search_js_href}?v={asset_ver}"></script>
</body>
</html>
"""


def render_lang_switcher(note: Note, here: Path) -> str:
    links = []
    for loc in LOCALES:
        target = OUT / loc / note.rel_path.with_suffix(".html")
        href = os.path.relpath(target, here)
        active = loc == CURRENT_LOCALE
        links.append(
            f'<a class="lang-link{" active" if active else ""}" hreflang="{loc}" href="{html.escape(href)}" '
            f'aria-current="{"page" if active else "false"}">{html.escape(LOCALE_LABEL[loc])}</a>'
        )
    return f'<div class="lang-switch" role="group" aria-label="{html.escape(t("lang_switch_aria"))}">{"".join(links)}</div>'


def render_page(note: Note, body: str, sidebar: str, tree: dict[str, dict[str, list[Note]]], all_notes: list[Note]) -> str:
    here = note.out_path.parent
    root_href = os.path.relpath(OUT, here) or "."
    locale_root = os.path.relpath(loc_root(), here) or "."
    css_href = os.path.relpath(OUT / "assets" / "atlas.css", here)
    search_js_href = os.path.relpath(OUT / "assets" / "search.js", here)
    is_home = note.section == "" and note.rel_path == Path("index.md")
    toc = "" if is_home else render_toc(body)
    if not is_home:
        body += branch_nav_html(note, all_notes)
        body += related_notes_html(note, all_notes)
    return PAGE_TEMPLATE.format(
        lang=CURRENT_LOCALE,
        seo_head=seo_head(note, root_href),
        css_href=html.escape(css_href),
        asset_ver=ASSET_VER,
        root_href=html.escape(root_href),
        locale_root=html.escape(locale_root),
        layout_class="with-toc" if toc else "no-toc",
        sidebar=sidebar,
        nav_toggle=html.escape(t("nav_toggle")),
        skip_to_content=html.escape(t("skip_to_content")),
        menu_icon=icon_svg("menu"),
        search_icon=icon_svg("search", "search-ico"),
        search_placeholder=html.escape(t("search_placeholder")),
        lang_switcher=render_lang_switcher(note, here),
        github_url=html.escape(GITHUB_URL),
        github_icon=icon_svg("github"),
        breadcrumbs="" if is_home else breadcrumb_html(note),
        page_meta="" if is_home else page_meta_html(note),
        article_class="article-home" if is_home else "article-note",
        body=body,
        toc=toc,
        search_js_href=html.escape(search_js_href),
    )


def branch_nav_html(note: Note, all_notes: list[Note]) -> str:
    if page_kind(note) not in {"concept", "playbook"}:
        return ""
    slug = branch_slug(note)
    if not slug:
        return ""
    siblings = sorted(
        [n for n in all_notes if branch_slug(n) == slug and page_kind(n) in {"concept", "playbook"}],
        key=lambda n: (int(n.frontmatter.get("order", 99)) if str(n.frontmatter.get("order", "")).isdigit() else 99, n.title.lower()),
    )
    try:
        idx = next(i for i, n in enumerate(siblings) if n.rel_path == note.rel_path)
    except StopIteration:
        return ""
    here = note.out_path.parent
    parts = ['<nav class="branch-nav" aria-label="Within this branch">']
    prev_note = siblings[idx - 1] if idx > 0 else None
    next_note = siblings[idx + 1] if idx + 1 < len(siblings) else None
    if prev_note:
        href = os.path.relpath(loc_root() / prev_note.rel_path.with_suffix(".html"), here)
        parts.append(f'<a class="branch-nav-link" href="{html.escape(href)}"><span>{html.escape(t("previous"))}</span><strong>{html.escape(display_title(prev_note))}</strong></a>')
    else:
        parts.append('<span></span>')
    if next_note:
        href = os.path.relpath(loc_root() / next_note.rel_path.with_suffix(".html"), here)
        parts.append(f'<a class="branch-nav-link next" href="{html.escape(href)}"><span>{html.escape(t("next"))}</span><strong>{html.escape(display_title(next_note))}</strong></a>')
    parts.append("</nav>")
    return "\n" + "".join(parts)


def related_notes_html(note: Note, all_notes: list[Note]) -> str:
    if page_kind(note) not in {"concept", "playbook", "phase", "entry"}:
        return ""
    note_tags = {tag.lower() for tag in note.tags}
    slug = branch_slug(note)
    scored = []
    for other in all_notes:
        if other.rel_path == note.rel_path or page_kind(other) in {"index", "registry"}:
            continue
        score = 0
        if slug and branch_slug(other) == slug:
            score += 5
        score += len(note_tags.intersection({tag.lower() for tag in other.tags})) * 3
        if score:
            scored.append((score, other.title.lower(), other))
    if not scored:
        return ""
    here = note.out_path.parent
    cards = []
    for _, _, other in sorted(scored, key=lambda item: (-item[0], item[1]))[:4]:
        href = os.path.relpath(loc_root() / other.rel_path.with_suffix(".html"), here)
        label = branch_label(branch_slug(other)) if branch_slug(other) else t("bc_ai")
        cards.append(
            f'<a class="related-card" href="{html.escape(href)}"><span>{html.escape(label)}</span>'
            f'<strong>{html.escape(display_title(other))}</strong><small>{html.escape(display_description(other))}</small></a>'
        )
    return f'\n<section class="related-notes"><h2>{html.escape(t("related_notes"))}</h2><div class="related-grid">{"".join(cards)}</div></section>'


def root_by_slug_for_branch(tree: dict[str, dict[str, list[Note]]], slug: str) -> Note | None:
    notes_for_branch = branch_notes(tree, slug)
    return next((n for n in notes_for_branch if n.slug == "index"), None)


def build_home(tree: dict[str, dict[str, list[Note]]], notes: list[Note]) -> str:
    note_count = len(notes)
    section_root = tree.get(SECTION, {}).get("", [])
    root_by_slug = {n.slug: n for n in section_root}
    registry_notes = [n for n in section_root if n.slug.startswith("reference-registry")]
    playbook_count = branch_note_count(tree, "network-craftsmanship")
    lines: list[str] = []
    lines.append('<section class="home-hero signal-hero">')
    lines.append('<div class="hero-copy">')
    lines.append('<div class="hero-crumb"><span>signal.console</span><span>/</span><span>personal-atlas</span></div>')
    lines.append(f'<h1>{html.escape(t("home_title"))}</h1>')
    lines.append(f'<p class="hero-subtitle">{html.escape(t("home_subtitle"))}</p>')
    lines.append(f'<p class="lede">{html.escape(t("home_lede"))}</p>')
    lines.append('<div class="cta-row">')
    lines.append(f'<a class="btn btn-primary" href="{SECTION}/start-here.html">{icon_svg("compass")}{html.escape(t("home_explore"))}</a>')
    lines.append(f'<a class="btn btn-ghost" href="{SECTION}/network-craftsmanship/index.html">{icon_svg("playbook")}{html.escape(t("home_playbooks"))}</a>')
    atlas_i_href = f"{ATLAS_I_SITE_URL}/{CURRENT_LOCALE}/index.html"
    atlas_ii_href = f"{ATLAS_II_SITE_URL}/{CURRENT_LOCALE}/index.html"
    lines.append(f'<a class="btn btn-atlas-i" href="{html.escape(atlas_i_href)}" target="_blank" rel="noopener">{icon_svg("book")}{html.escape(t("continuity_cta"))}</a>')
    lines.append(f'<a class="btn btn-atlas-ii" href="{html.escape(atlas_ii_href)}" target="_blank" rel="noopener">{icon_svg("book")}{html.escape(t("continuity_cta_ii"))}</a>')
    lines.append('</div></div>')
    lines.append(
        f'<div class="signal-transmission-map" role="img" aria-label="{html.escape(t("scheme_aria"))}">'
        f'<div class="stm-caption"><span>{html.escape(t("scheme_caption"))}</span><b>chatd :8021</b></div>'
        f'<div class="stm-frame"><span>{html.escape(t("scheme_protocol"))}</span><b>0x81</b><b>len 0x002a</b><i>room / payload</i></div>'
        '<div class="stm-flow">'
        f'<section class="stm-client stm-sender"><small>{html.escape(t("scheme_sender"))}</small><strong>C CLIENT</strong><code>./chat --room systems</code><span>send(frame)</span></section>'
        '<div class="stm-arrow stm-ingress"><i></i><b>TCP</b><em>read()</em></div>'
        f'<section class="stm-server"><header><small>{html.escape(t("scheme_server"))}</small><strong>chatd</strong></header><div class="stm-loop"><span>accept()</span><b>epoll_wait()</b><span>dispatch()</span></div><div class="stm-registry"><i></i><span>{html.escape(t("scheme_registry"))}</span><b>1,024</b></div></section>'
        '<div class="stm-arrow stm-egress"><i></i><b>frame</b><em>write()</em></div>'
        f'<section class="stm-delivery"><small>{html.escape(t("scheme_recipients"))}</small><div class="stm-room"><span>{html.escape(t("scheme_room"))}</span><b>42 peers</b></div><div class="stm-recipient"><strong>C</strong><code>terminal</code></div><div class="stm-recipient ts"><strong>TS</strong><code>browser</code></div></section>'
        '</div>'
        f'<div class="stm-footer"><span><i></i>{html.escape(t("scheme_fanout"))} 1 → 42</span><span><i></i>{html.escape(t("scheme_pressure"))} &gt; 64 KiB</span><span class="stm-pulse"><i></i><i></i><i></i></span></div>'
        '</div>'
    )
    lines.append('<div class="hero-stats">')
    for value, label, icon in (
        (note_count, t("stat_notes"), "file"),
        (len(BRANCHES), t("stat_branches"), "nodes"),
        (playbook_count, t("stat_playbooks"), "playbook"),
        (len(registry_notes), t("stat_registries"), "database"),
    ):
        lines.append(f'<div class="hero-stat">{icon_svg(icon)}<div><strong>{value}</strong><span>{html.escape(label)}</span></div></div>')
    lines.append("</div></section>")

    lines.append('<section class="continuity-banner">')
    lines.append(f'<span class="section-eyebrow">{html.escape(t("continuity_eyebrow"))}</span>')
    lines.append(f'<h2>{html.escape(t("continuity_h2"))}</h2><p>{html.escape(t("continuity_p"))}</p>')
    atlas_i_href = f"{ATLAS_I_SITE_URL}/{CURRENT_LOCALE}/index.html"
    atlas_ii_href = f"{ATLAS_II_SITE_URL}/{CURRENT_LOCALE}/index.html"
    lines.append('<div class="continuity-cta-row">')
    lines.append(f'<a class="continuity-cta" href="{html.escape(atlas_i_href)}" target="_blank" rel="noopener">{html.escape(t("continuity_cta"))}{icon_svg("arrow")}</a>')
    lines.append(f'<a class="continuity-cta continuity-cta-ii" href="{html.escape(atlas_ii_href)}" target="_blank" rel="noopener">{html.escape(t("continuity_cta_ii"))}{icon_svg("arrow")}</a>')
    lines.append('</div>')
    lines.append("</section>")

    lines.append('<section class="path-intro">')
    lines.append(f'<div><span class="section-eyebrow">{html.escape(t("path_eyebrow"))}</span><h2>{html.escape(t("path_h2"))}</h2><p>{html.escape(t("path_p"))}</p></div>')
    lines.append(f'<a class="path-intro-cta" href="{SECTION}/start-here.html">{html.escape(t("path_cta"))}{icon_svg("arrow")}</a>')
    lines.append("</section>")

    for phase in PHASES:
        group = str(phase["key"])
        branches = [slug for slug in BRANCHES if branch_group(slug) == group and branch_notes(tree, slug)]
        entry_cards = ORIENTATION_ENTRY_CARDS if group == "Orientation" else []
        if not branches and not entry_cards:
            continue
        lines.append(f'<section class="phase-section" id="phase-{slugify(group)}">')
        lines.append(
            '<header class="phase-section-head">'
            f'<div class="phs-num">{html.escape(str(phase["num"]))}</div><div>'
            f'<div class="phs-eyebrow">{html.escape(t("phase_label"))} {html.escape(str(phase["num"]))} · {html.escape(t("tag_" + group))}</div>'
            f'<h2>{html.escape(group_label(group))}</h2><p>{html.escape(t("intent_" + group))}</p></div>'
            f'<a class="phs-open" href="{html.escape(str(phase["href"]))}">{html.escape(t("phase_overview"))}{icon_svg("arrow")}</a>'
            '</header>'
        )
        lines.append('<div class="branch-grid">')
        for slug, icon, accent in entry_cards:
            note = root_by_slug.get(slug)
            if not note:
                continue
            label = t("ai_index") if slug == "index" else display_title(note)
            lines.append(
                f'<a class="branch-card entry-card accent-{accent}" href="{html.escape(note.url)}">'
                f'<div class="bc-head"><span class="bc-icon">{icon_svg(icon)}</span></div>'
                f'<h3>{html.escape(label)}</h3><p>{html.escape(display_description(note))}</p>'
                f'<span class="bc-link">{html.escape(t("branch_explore"))}{icon_svg("arrow")}</span></a>'
            )
        for slug in branches:
            notes_for_branch = branch_notes(tree, slug)
            href = f"{SECTION}/{slug}/index.html"
            index_note = next((n for n in notes_for_branch if n.slug == "index"), None)
            if index_note:
                href = index_note.url
            lines.append(
                f'<a class="branch-card accent-{html.escape(branch_accent(slug))}" href="{html.escape(href)}">'
                f'<div class="bc-head"><span class="bc-icon">{icon_svg(BRANCHES[slug]["icon"])}</span><span class="bc-count">{count_label(len(notes_for_branch), "note_singular", "note_plural")}</span></div>'
                f'<h3>{html.escape(branch_label(slug))}</h3><p>{html.escape(branch_summary(slug))}</p>'
                f'<span class="bc-link">{html.escape(t("branch_explore"))}{icon_svg("arrow")}</span></a>'
            )
        lines.append("</div>")
        lines.append("</section>")

    spine_index = root_by_slug_for_branch(tree, SPINE_BRANCHES[0])
    if spine_index:
        lines.append('<section class="spine-section" id="spine">')
        lines.append(f'<span class="section-eyebrow">{html.escape(t("spine_eyebrow"))}</span><h2>{html.escape(t("spine_h2"))}</h2><p>{html.escape(t("spine_p"))}</p>')
        lines.append('<div class="spine-roadmap">')
        for step in SPINE_ROADMAP:
            copy = step[CURRENT_LOCALE] if CURRENT_LOCALE in step else step["en"]
            lines.append(
                f'<div class="spine-step"><div class="spine-step-head">{icon_svg(str(step["icon"]))}<span class="spine-version">{html.escape(str(step["version"]))}</span></div>'
                f'<h3>{html.escape(str(copy["title"]))}</h3><p>{html.escape(str(copy["summary"]))}</p></div>'
            )
        lines.append("</div>")
        lines.append(f'<a class="spine-cta" href="{html.escape(spine_index.url)}">{html.escape(t("spine_cta"))}{icon_svg("arrow")}</a>')
        lines.append("</section>")

    featured = (
        next((n for n in notes if n.frontmatter.get("featured") is True and page_kind(n) in {"concept", "playbook"}), None)
        or next((n for n in notes if page_kind(n) == "concept"), None)
        or next((n for n in notes if page_kind(n) == "playbook"), None)
    )
    if featured:
        lines.append('<section class="featured-section">')
        lines.append(f'<div class="section-eyebrow">{html.escape(t("featured_label"))}</div>')
        lines.append(
            f'<a class="featured-card" href="{html.escape(featured.url)}"><div>'
            f'<span class="pill">{html.escape(branch_label(branch_slug(featured)))}</span>'
            f'<h2>{html.escape(display_title(featured))}</h2><p>{html.escape(display_description(featured))}</p>'
            f'<div class="tag-row">{"".join(f"<span>#{html.escape(tag)}</span>" for tag in featured.tags[:4])}</div>'
            f'</div>{icon_svg("arrow", "featured-arrow")}</a></section>'
        )

    if registry_notes:
        lines.append('<section class="reference-panel" id="registries">')
        lines.append(f'<span class="section-eyebrow">{html.escape(t("ref_eyebrow"))}</span><h2>{html.escape(t("ref_h2"))}</h2><p>{html.escape(t("ref_p"))}</p>')
        lines.append('<div class="reference-list">')
        for note in registry_notes:
            lines.append(f'<a href="{html.escape(note.url)}">{html.escape(note.title)}</a>')
        lines.append("</div></section>")

    lines.append('<footer class="home-footer">')
    lines.append(f'<div><strong>{html.escape(SITE_NAME)}</strong><p>{html.escape(t("footer_about"))}</p></div>')
    lines.append(f'<div class="footer-links"><a href="{html.escape(GITHUB_URL)}" target="_blank" rel="noopener">GitHub</a><a href="{SECTION}/start-here.html">{html.escape(t("footer_start"))}</a><a href="{SECTION}/index.html">{html.escape(t("footer_index"))}</a></div>')
    lines.append("</footer>")
    return "\n".join(lines)


def count_label(count: int, singular_key: str, plural_key: str) -> str:
    return f"{count} {t(singular_key) if count == 1 else t(plural_key)}"


def md_to_html(md_text: str) -> str:
    try:
        import markdown  # type: ignore

        return markdown.Markdown(
            extensions=["extra", "tables", "fenced_code", "sane_lists", "toc"],
            extension_configs={"toc": {"permalink": False}},
        ).convert(md_text)
    except Exception:
        return simple_markdown_to_html(md_text)


def simple_markdown_to_html(md_text: str) -> str:
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    paragraph: list[str] = []
    code: list[str] = []
    in_code = False
    code_lang = ""

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            out.append("<p>" + parse_inline(" ".join(line.strip() for line in paragraph)) + "</p>")
            paragraph = []

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code:
                out.append(f'<pre><code class="language-{html.escape(code_lang)}">{html.escape("\\n".join(code))}</code></pre>')
                code = []
                code_lang = ""
                in_code = False
            else:
                flush_paragraph()
                in_code = True
                code_lang = stripped[3:].strip()
            i += 1
            continue
        if in_code:
            code.append(line)
            i += 1
            continue
        if not stripped:
            flush_paragraph()
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            label = strip_markdown_inline(heading.group(2))
            out.append(f'<h{level} id="{slugify(label)}">{parse_inline(heading.group(2))}</h{level}>')
            i += 1
            continue
        if stripped.startswith(">"):
            flush_paragraph()
            quotes = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quotes.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>" + parse_inline(" ".join(quotes)) + "</p></blockquote>")
            continue
        if is_table_start(lines, i):
            flush_paragraph()
            headers = split_table_row(lines[i])
            aligns = split_table_row(lines[i + 1])
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1
            out.append(render_table(headers, aligns, rows))
            continue
        ul_match = re.match(r"^[-*+]\s+(.+)$", stripped)
        ol_match = re.match(r"^\d+\.\s+(.+)$", stripped)
        if ul_match or ol_match:
            flush_paragraph()
            tag = "ol" if ol_match else "ul"
            pattern = r"^\d+\.\s+(.+)$" if ol_match else r"^[-*+]\s+(.+)$"
            items: list[str] = []
            current: str | None = None
            while i < len(lines):
                s = lines[i].strip()
                m = re.match(pattern, s)
                if m:
                    if current is not None:
                        items.append(current)
                    current = m.group(1)
                    i += 1
                    continue
                # Lazy continuation: a wrapped line that is not a new block joins
                # the current item (mirrors how real Markdown treats soft wraps).
                if (current is not None and s and "|" not in s
                        and not s.startswith(("#", ">", "```", "- ", "* ", "+ "))
                        and not re.match(r"^\d+\.\s", s)):
                    current += " " + s
                    i += 1
                    continue
                break
            if current is not None:
                items.append(current)
            out.append(f"<{tag}>" + "".join("<li>" + parse_inline(it) + "</li>" for it in items) + f"</{tag}>")
            continue
        paragraph.append(line)
        i += 1
    flush_paragraph()
    return "\n".join(out)


def is_table_start(lines: list[str], i: int) -> bool:
    if i + 1 >= len(lines) or "|" not in lines[i]:
        return False
    return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", lines[i + 1]))


def split_table_row(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def render_table(headers: list[str], aligns: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{parse_inline(cell)}</th>" for cell in headers)
    body_rows = []
    for row in rows:
        body_rows.append("<tr>" + "".join(f"<td>{parse_inline(cell)}</td>" for cell in row) + "</tr>")
    return "<table><thead><tr>" + head + "</tr></thead><tbody>" + "".join(body_rows) + "</tbody></table>"


def parse_inline(text: str) -> str:
    code_tokens: list[str] = []

    def code_sub(match: re.Match) -> str:
        code_tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"@@CODE{len(code_tokens)-1}@@"

    text = re.sub(r"`([^`]+)`", code_sub, text)
    safe = html.escape(text, quote=False)
    safe = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}">', safe)
    safe = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{html.escape(html.unescape(m.group(2)), quote=True)}">{m.group(1)}</a>', safe)
    safe = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", safe)
    for idx, token in enumerate(code_tokens):
        safe = safe.replace(f"@@CODE{idx}@@", token)
    return safe


def strip_markdown_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_~#>`]", "", text)
    return html.unescape(text).strip()


def strip_markdown(text: str) -> str:
    text = FRONTMATTER_RE.sub("", text)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = WIKILINK_RE.sub(lambda m: m.group(2) or m.group(1).split("/")[-1], text)
    text = re.sub(r"^#{1,6}\s+.*$", "", text, flags=re.MULTILINE)
    text = TAG_RE.sub(r"\1", text)
    return normalize_ws(text)


def first_content_paragraph(md_text: str) -> str:
    cleaned = strip_markdown(md_text)
    for block in re.split(r"\n\s*\n", cleaned):
        block = normalize_ws(block)
        if len(block) >= 40:
            return block
    return cleaned[:180]


def strip_html(value: str) -> str:
    return re.sub(r"<[^>]+>", " ", value)


def normalize_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def truncate(value: str, limit: int = 165) -> str:
    value = normalize_ws(value)
    if len(value) <= limit:
        return value
    clipped = value[: limit - 1]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(".,;:-") + "..."


def slugify(value: str) -> str:
    value = strip_markdown_inline(value).lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "section"


def compute_asset_version() -> str:
    h = hashlib.sha1()
    for path in (STATIC / "assets" / "atlas.css", STATIC / "assets" / "search.js", STATIC / "favicon.svg"):
        if path.exists():
            h.update(path.read_bytes())
    return h.hexdigest()[:10]


def copy_static_assets() -> None:
    if not STATIC.exists():
        return
    for path in STATIC.rglob("*"):
        if path.is_dir():
            continue
        target = OUT / path.relative_to(STATIC)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def write_manifest() -> None:
    manifest = {
        "name": SITE_NAME,
        "short_name": SITE_SHORT_NAME,
        "description": SITE_DESCRIPTION,
        "start_url": "./",
        "display": "standalone",
        "background_color": "#0c0d10",
        "theme_color": THEME_COLOR,
        "icons": [
            {"src": "favicon.svg", "sizes": "any", "type": "image/svg+xml"},
            {"src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    (OUT / "site.webmanifest").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def xml_escape(value: str) -> str:
    return html.escape(value, quote=True)


def write_sitemap(notes: list[Note]) -> None:
    today = date.today().isoformat()
    pages: list[tuple[str, str]] = [(SITE_URL + "/", today)]
    pages.extend((f"{SITE_URL}/{loc}/", today) for loc in LOCALES)
    for note in notes:
        lastmod = note_last_modified(note)
        for loc in LOCALES:
            pages.append((locale_url(note, loc), lastmod))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lastmod in pages:
        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(url)}</loc>")
        lines.append(f"    <lastmod>{html.escape(lastmod)}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>\n")
    (OUT / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")


def write_robots() -> None:
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {absolute_site_url('sitemap.xml')}\n", encoding="utf-8")


def write_language_landing() -> None:
    global CURRENT_LOCALE
    CURRENT_LOCALE = DEFAULT_LOCALE
    links = "".join(f'<a class="lang-choice" href="{loc}/" hreflang="{loc}">{html.escape(LOCALE_NAME[loc])}</a>' for loc in LOCALES)
    alts = "\n".join(f'<link rel="alternate" hreflang="{loc}" href="{SITE_URL}/{loc}/">' for loc in LOCALES)
    html_doc = f"""<!doctype html>
<html lang="{DEFAULT_LOCALE}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(SITE_NAME)}</title>
<meta name="description" content="{html.escape(SITE_DESCRIPTION)}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{SITE_URL}/">
{alts}
<link rel="alternate" hreflang="x-default" href="{SITE_URL}/">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="{THEME_COLOR}">
<style>
html,body{{height:100%;margin:0}}body{{display:grid;place-items:center;background:#0b1020;color:#e5eefb;font-family:Inter,system-ui,sans-serif;padding:24px}}.landing{{display:grid;gap:18px;text-align:center}}.landing-sub{{color:#22d3ee;font-weight:700}}h1{{font-size:2rem;margin:0}}.lang-choices{{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}}.lang-choice{{color:#e5eefb;text-decoration:none;border:1px solid #26324d;background:#11182b;padding:10px 18px;border-radius:8px;font-weight:700}}.lang-choice:hover{{border-color:#22d3ee;color:#22d3ee}}
</style>
<script>
(function(){{var locales={json.dumps(list(LOCALES))};var saved;try{{saved=localStorage.getItem('preferred-locale')}}catch(e){{}}var nav=(navigator.language||'en').slice(0,2).toLowerCase();var pick=(saved&&locales.indexOf(saved)>=0)?saved:(locales.indexOf(nav)>=0?nav:'{DEFAULT_LOCALE}');location.replace(pick+'/');}})();
</script>
</head>
<body><main class="landing"><div class="landing-sub">{html.escape(t("landing_sub"))}</div><h1>{html.escape(t("landing_title"))}</h1><div class="lang-choices">{links}</div></main></body>
</html>
"""
    (OUT / "index.html").write_text(html_doc, encoding="utf-8")


def redirect_html(target: str) -> str:
    target_attr = html.escape(target, quote=True)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<title>Redirecting...</title><link rel="canonical" href="{target_attr}">'
        '<meta name="robots" content="noindex, follow">'
        f'<meta http-equiv="refresh" content="0; url={target_attr}">'
        f'<script>location.replace({json.dumps(target)});</script></head>'
        f'<body>Redirecting to <a href="{target_attr}">{target_attr}</a>.</body></html>'
    )


def write_redirect_stubs(notes: list[Note]) -> None:
    for note in notes:
        target_path = OUT / note.rel_path.with_suffix(".html")
        if target_path.exists():
            continue
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(redirect_html(locale_url(note, DEFAULT_LOCALE)), encoding="utf-8")


ICON_PATHS = {
    "arrow": '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "chart": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    "chip": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
    "cpu": '<rect x="7" y="7" width="10" height="10" rx="1"/><rect x="10" y="10" width="4" height="4"/><path d="M10 2v2M14 2v2M10 20v2M14 20v2M2 10h2M2 14h2M20 10h2M20 14h2"/>',
    "braces": '<path d="M7 3a2 2 0 0 0-2 2v4a2 2 0 0 1-2 2 2 2 0 0 1 2 2v4a2 2 0 0 0 2 2"/><path d="M17 3a2 2 0 0 1 2 2v4a2 2 0 0 0 2 2 2 2 0 0 1-2 2v4a2 2 0 0 1-2 2"/>',
    "memory": '<rect x="2" y="7" width="20" height="10" rx="1"/><path d="M6 7v10M10 7v10M14 7v10M18 7v10"/><path d="M5 21v-2M9 21v-2M13 21v-2M17 21v-2"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "disk": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/><path d="M12 3a9 9 0 0 1 8 5"/>',
    "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-4.5-4.5L7 20"/>',
    "scale": '<path d="M12 3v18"/><path d="M8 21h8"/><line x1="4" y1="7" x2="20" y2="7"/><path d="M4 7l-2 6h4z"/><path d="M20 7l-2 6h4z"/>',
    "chevron": '<polyline points="6 9 12 15 18 9"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
    "gauge": '<path d="M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"/><path d="M12 12l4-4"/><path d="M7.5 15.5h9"/>',
    "github": '<path fill="currentColor" stroke="none" d="M12 .5C5.7.5.7 5.6.7 12c0 5.1 3.3 9.4 7.9 10.9.6.1.8-.3.8-.6v-2c-3.2.7-3.9-1.4-3.9-1.4-.5-1.3-1.3-1.7-1.3-1.7-1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.7 1.3 3.4 1 .1-.8.4-1.3.7-1.6-2.6-.3-5.2-1.3-5.2-5.7 0-1.3.5-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.2 1.2a11 11 0 0 1 5.8 0c2.2-1.5 3.2-1.2 3.2-1.2.6 1.6.2 2.8.1 3.1.7.8 1.2 1.8 1.2 3.1 0 4.4-2.7 5.4-5.3 5.7.4.4.8 1.1.8 2.1v3.1c0 .3.2.7.8.6 4.6-1.5 7.9-5.8 7.9-10.9C23.3 5.6 18.3.5 12 .5z"/>',
    "home": '<path d="M3 11 12 3l9 8"/><path d="M5 10v10h14V10"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "layout": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "message": '<path d="M21 15a4 4 0 0 1-4 4H7l-4 4V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4z"/>',
    "moon": '<path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z"/>',
    "nodes": '<circle cx="6" cy="6" r="3"/><circle cx="18" cy="7" r="3"/><circle cx="12" cy="18" r="3"/><path d="M8.6 7.4 15.4 6.6M7.5 8.5 10.5 15.5M16.5 9.5 13.5 15.5"/>',
    "playbook": '<path d="M8 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3"/><path d="M16 3h3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-3"/><path d="m10 8 4 4-4 4"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "spark": '<path d="M13 2 3 14h7l-1 8 10-12h-7z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M6.3 17.7l-1.4 1.4M19.1 4.9l-1.4 1.4"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
    "workflow": '<rect x="3" y="4" width="6" height="6" rx="1"/><rect x="15" y="14" width="6" height="6" rx="1"/><path d="M9 7h3a3 3 0 0 1 3 3v4"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-8 8l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 8-8z"/>',
    "plug": '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v4a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8z"/>',
    "handshake": '<path d="M11 17 5.8 11.8a3.3 3.3 0 0 1 0-4.6 3.3 3.3 0 0 1 4.6 0L12 8.6"/><path d="M13 17l5.2-5.2a3.3 3.3 0 0 0 0-4.6 3.3 3.3 0 0 0-4.6 0L12 8.6"/><path d="m9.5 13.5 2 2"/><path d="m14.5 13.5-2 2"/>',
    "broadcast": '<path d="M12 2v4"/><path d="M5.5 10a6.5 6.5 0 0 1 13 0"/><path d="M2 10a10 10 0 0 1 20 0"/><circle cx="12" cy="17" r="2.2"/>',
    "pulse": '<path d="M2 15h4v-6h3v9h3v-12h3v6h3v-4h4"/>',
}


def icon_svg(name: str, cls: str = "") -> str:
    class_attr = f' class="{html.escape(cls)}"' if cls else ""
    paths = ICON_PATHS.get(name, ICON_PATHS["file"])
    fill = ' fill="none"'
    if name == "github":
        fill = ""
    return f'<svg{class_attr} viewBox="0 0 24 24"{fill} stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>'


def build_locale(notes: list[Note], tree: dict[str, dict[str, list[Note]]], by_slug: dict[str, list[Note]], by_path: dict[str, Note]) -> tuple[int, int, list[dict]]:
    pages = 0
    unresolved = 0
    search_entries: list[dict] = []
    for base_note in notes:
        note, fallback = localized_note(base_note)
        rewritten = rewrite_links(note.body_md, note, by_slug, by_path)
        unresolved += rewritten.count("unresolved-link")
        body = md_to_html(rewritten)
        if fallback and CURRENT_LOCALE != DEFAULT_LOCALE:
            body = f'<div class="translation-pending" role="note">{html.escape(t("translation_pending"))}</div>\n' + body
        sidebar = render_sidebar(tree, note)
        page = render_page(note, body, sidebar, tree, notes)
        note.out_path.parent.mkdir(parents=True, exist_ok=True)
        note.out_path.write_text(page, encoding="utf-8")
        slug = branch_slug(note)
        search_entries.append(
            {
                "title": note.title,
                "url": note.url,
                "section": note.section,
                "branch": branch_label(slug) if slug else t("bc_ai"),
                "group": group_label(branch_group(slug)) if slug else t("reference_system"),
                "kind": page_kind(note),
                "tags": note.tags,
                "description": note_description(note),
                "keywords": page_keywords(note),
                "text": strip_html(body)[:2200],
            }
        )
        pages += 1

    home = Note(section="", rel_path=Path("index.md"), title=t("home_title"), slug="index", body_md="", frontmatter={}, source_path=None)
    home_body = build_home(tree, notes)
    sidebar = render_sidebar(tree, home)
    home.out_path.parent.mkdir(parents=True, exist_ok=True)
    home.out_path.write_text(render_page(home, home_body, sidebar, tree, notes), encoding="utf-8")
    (loc_root() / "search.json").write_text(json.dumps(search_entries, ensure_ascii=False), encoding="utf-8")
    return pages + 1, unresolved, search_entries


ASSET_VER = "0"


def validate_taxonomy(notes: list[Note]) -> int:
    """Warn about structural drift between content and the BRANCHES/PHASES config.

    Non-fatal: a typo in a branch group or a content folder without a BRANCHES
    entry would otherwise silently drop cards/labels from the site.
    """
    warnings: list[str] = []
    for slug, meta in BRANCHES.items():
        if meta.get("group") not in PHASE_KEYS:
            warnings.append(f"branch '{slug}' has group '{meta.get('group')}' with no matching phase")
    content_branches = {branch_slug(n) for n in notes if branch_slug(n)}
    for slug in sorted(content_branches):
        if slug not in BRANCHES:
            warnings.append(f"content folder '{SECTION}/{slug}/' has no BRANCHES entry (no card, label, or accent)")
    for slug in BRANCHES:
        if slug not in content_branches:
            warnings.append(f"branch '{slug}' is configured but has no notes in content/ yet")
    for message in warnings:
        print(f"[warn] {message}", file=sys.stderr)
    return len(warnings)


def main() -> int:
    global ASSET_VER, CURRENT_LOCALE
    ASSET_VER = compute_asset_version()
    notes = load_notes()
    if not notes:
        print("[error] loaded 0 notes; refusing to clear site/.", file=sys.stderr)
        return 1
    validate_taxonomy(notes)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True, exist_ok=True)

    by_slug, by_path = build_slug_index(notes)
    tree = build_sidebar_tree(notes)
    total_pages = 0
    total_unresolved = 0
    for loc in LOCALES:
        CURRENT_LOCALE = loc
        pages, unresolved, _ = build_locale(notes, tree, by_slug, by_path)
        total_pages += pages
        total_unresolved += unresolved

    CURRENT_LOCALE = DEFAULT_LOCALE
    copy_static_assets()
    write_manifest()
    write_sitemap(notes)
    write_robots()
    write_language_landing()
    write_redirect_stubs(notes)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built {total_pages} localized pages from {len(notes)} notes into {OUT} (unresolved links: {total_unresolved}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
