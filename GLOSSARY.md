# Guía de traducción ES — glosario y convenciones

Leé esto antes de traducir cualquier nota. Esta guía hereda el registro y la mayoría de la terminología de las de [atlas I](https://github.com/ldamoredev/lowlevel-notes/blob/main/GLOSSARY.md) y [atlas II](https://github.com/ldamoredev/lowlevel-notes-ii/blob/main/GLOSSARY.md) — no las duplica, solo agrega los términos nuevos que introduce este atlas (protocolos de red, WebSocket, concurrencia de conexiones). Si un término ya está resuelto en alguna de esas guías, usá esa misma resolución acá.

## Arquitectura de la traducción (igual que los atlas I y II)

Mismo mecanismo de overlay: un archivo ES vive en la misma ruta relativa bajo `content/es/`. Si falta, `build.py` muestra la fuente EN con un banner de "traducción pendiente" — nunca una página rota. Workflow:

1. Listá las notas EN sin overlay ES.
2. Creá el archivo ES correspondiente con la misma ruta relativa.
3. `python3 build.py` y verificá `(unresolved links: 0)`.

## Registro

Igual que los atlas I y II: español rioplatense, voseo (`Usá`, `Pensá`, `Tené en cuenta` — nunca tú/usted), densidad técnica equivalente al original, código/identificadores/flags siempre en inglés y en monospace.

## Terminología nueva (EN → ES) — específica de este atlas

| EN | ES (preferido) | Nota |
|---|---|---|
| socket | socket | dejar en inglés, término establecido |
| three-way handshake | three-way handshake | dejar en inglés |
| framing | framing | dejar en inglés, glosar la primera vez ("delimitar mensajes en un stream de bytes") |
| backpressure | backpressure | dejar en inglés |
| half-close | half-close | dejar en inglés |
| heartbeat / keepalive | heartbeat / keepalive | dejar en inglés |
| wire format | formato de cable | traducir |
| handshake (WebSocket Upgrade) | handshake | dejar en inglés |
| frame (WebSocket) | frame | dejar en inglés, nunca "cuadro" |
| masking | masking | dejar en inglés |
| fragmentation (WebSocket) | fragmentación | traducir |
| close handshake | close handshake | dejar en inglés |
| event loop | event loop | dejar en inglés, mismo término que el atlas II |
| thread-per-connection | thread-per-connection | dejar en inglés |
| connection registry | registro de conexiones | traducir |
| fanout | fanout | dejar en inglés |
| presence | presence | dejar en inglés (jerga de chat establecida, no "presencia") |
| room / channel | sala / canal | traducir |
| delivery guarantee | garantía de entrega | traducir |
| at-least-once / exactly-once | at-least-once / exactly-once | dejar en inglés |
| pub/sub backplane | backplane pub/sub | dejar en inglés, glosar la primera vez |
| reconnection with backoff | reconexión con backoff | traducir parcialmente, "backoff" queda |
| out-of-order (messages) | fuera de orden | traducir |
| spine project | proyecto vertebrador | mismo término que los atlas I y II |

## Reglas finas (igual que los atlas I y II)

- Primera mención bilingüe: glosá el término en inglés entre paréntesis la primera vez que aparece en una nota si no es de uso 100% establecido.
- Nunca traduzcas el *target* de un wikilink, solo el *label*: `[[realtime/tcp-fundamentals/index|TCP Fundamentals]]` se traduce como `[[realtime/tcp-fundamentals/index|Fundamentos de TCP]]`, no se toca la ruta.
- Espejá la cantidad y el orden de encabezados `##` del original — el TOC y los anchors dependen de eso.
- Las citas en `## Sources` quedan en su idioma original, no se traducen.
- Los nombres de los otros atlas en prosa van como "atlas I" / "atlas II", minúscula, igual que en sus propias guías.
