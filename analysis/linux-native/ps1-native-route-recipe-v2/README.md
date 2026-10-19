# Native route integration v2

New private authored integration; no new third-party license grant.
Uses the unchanged, hash-verified game insertions prepared by v1, with the
v2 input and binding modules. Original game code and all v1 results are retained.

The v1 runtime accepted player Square but cancelled the request before the
calculation anchor. The original pre-calculation script includes E8 calls into
scenario data, outside the BOOT-only range assumed by v1. The new contract must
preserve original execution during that prelude and reauthenticate the known
calculation anchor, without pretending dynamic script provenance was proved.
The v2 modules also distinguish original outer return from map-ready and require
a new release before another Square request.

Runtime validation is pending. This is not completed skipping.
