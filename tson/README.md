# T.son integration boundary

Upstream base: grapedjuice/ytm-rs `61707c2c89b28a87cf34296ac89cd18f52071e67`, GPL-3.0-only.
Fork: santihenrysf/ytm-rs, branch `tson-integration`.

This directory adapts the anonymous catalogue and lyric parsing to T.son's existing Python/browser deployment. It is **not** the complete Rust desktop player running inside T.son.

- `provider/transport.py`: HTTP, bounded replies, timeout, version discovery and backoff. No account session, proxy, filesystem or audio.
- `provider/parsing.py`: pure response-to-domain conversion, derived from `src/ytm.rs`.
- `provider/service.py`: catalogue use cases; transport injected for deterministic tests.
- `lyrics.mjs`: bounded line/word lyric model, adapted from `src/lyrics.rs`, independent of UI and persistence. Seconds at the integration boundary. Existing T.son positive-offset convention preserved.

The host owns download, storage, playback and presentation adapters. Video IDs remain YouTube canonical IDs. Browsing never saves or reanalyses a user's tracks. Updates are explicit, pinned and retain this notice and the upstream LICENSE.

Anonymous YouTube lyrics are plain text. Do not label them synchronized or generate invented timings. Existing LRCLIB and imported Enhanced LRC/TTML supply synchronization when available. Catalogue responses and availability may change upstream; errors are explicit, without silently replacing music search with video search.
