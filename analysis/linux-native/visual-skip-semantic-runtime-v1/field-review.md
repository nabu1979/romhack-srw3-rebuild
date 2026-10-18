# Independent field-guard review

Current revision: see the correction appendix below. The original stack-range
restriction escaped the initial review; the initial result and hashes are kept
as historical draft evidence, not as the current guard's validation.

2026-10-18. Static source review and authored synthetic tests only. No game
execution or current guest observations. Reviewed implementation SHA-256
`c350dfc35ca94562d66a8cc398b17f54b101ba16387ce6267d1d90b34daf5ba1`;
header `8113eb70cc7780226eb0c623a31012439e1b2e885328b89d3e6fa9dfab0f58de`.
Neither reviewed file was modified by this review.

## Result

No mismatch found in the requested narrow checks. All679 synthetic queries and
96,876 checks pass separately in debug, O2, NDEBUG, UBSan and ASan+UBSan builds.
Run `sh run_field_tests.sh`; output is recorded in `field-tests.log`.

- D46D4 stores its incoming return at SP+16, and its call into70/05 returns to
  D4708. D5638 remains a leaf before D5660; its initialization clears all16
  S+2090 halfwords. The VM pointer/depth are checked before its original push.
- Prepared control streams use128-byte spacing and text buffers256-byte spacing
  from D3108. The guard recognizes complete000F/0010/0011 records and FFFF;
  unknown commands and stage2-dependent0012 reject.
- D3DEC constructs the text pointer from record+6..+9. Its74818 call reaches
  74A44..74A50 with mode0 and the supplied pointer, then72ACC. The source's
  `((byte+21)&255)<11` classification at72B68..72B70 and72F20..72F28 is exactly
  EB..F5; each consumes a following operand, including an operand byteFF. The
  guard correctly requires a later unescapedFF inside the selected buffer.
- Timer addressing at D3F88/D4004/D4010 indexes the halfword array8010C304 by
  `2*(record_halfword4>>7)`. D4028..D404C multiplies the returned unsigned row by5
  and reads bytes0/1/4 relative to8010C610. The guard's upper check reserves the
  complete five-byte row inside the stated BOOT-payload end8013C800. No table
  count392 is inferred. The full field-derived index is bounded0..511.
- Sticky reader failure prevents further calls to the reader and returns
  unreadable, including failures encountered after scanner/metadata work.

Tests independently mutate every guarded scalar group, all seven VM stack slots,
SP edges, all four control/text buffers, every scanner byte0..255, all11 escape
opcodes at the last three buffer positions, stream ends at126/128, the largest
accepted metadata row and its successor, index391/392/511, and every read in a
valid four-record fixture. Every query compares the entire synthetic2MiB input
and register array unchanged. C++ allocation is trapped by test new/new[].

## Scope boundaries

Bounds are not table membership or byte identity. The adapter must authenticate
the actual indexed halfword and row bytes separately, under a stable snapshot.
The guard does not establish BOOT immutability, current code identity, renderer
destination/portrait/resource closure, quiet audio, future writers, or full stack
and callback safety. It is to be composed with the other admission gates.
Reader nonmutation/coherence/no-throw and a valid32-word GPR array are caller
preconditions. Passing synthetic tests is not an observed entry certificate.

Source hashes reviewed:

- shard125: `62c2c6af08890af33d2b626f64e34d9e3186f2ba0f673bf691073468387b4d39`
- shard126: `c517fabaf1a4abb469c32eed8d63cbc8fa06a5813816d50a95295749eef6e4ae`
- shard158: `d3712670f63dfeb887dc73a0397f0e9a079a06b12c65c08d9c614b9e8659fb7b`

The source files are existing private generated C; no original bytes are included
in these tests or this report.

## Correction appendix: retained outer VM prefix

2026-10-18, later revision. The earlier implementation required all seven VM
return words to lie in `[80010000,80050000)`. The upper bound was not derived
from the owned control flow. The existing `sfc-owned-lethal-trial/cleanup-return-audit.md`
records `80191638` as one outer return in its previously approved saved-state
analysis, which is a counterexample to the BOOT-only assumption. This is not a
new guest observation, and the old saved value does not establish the current
D5660 frame.

The fixed control-flow contract instead preserves the live-captured first six
words beneath the depth7 entry. Original70/05 pushes `80018460` at stack[7];
nested loaded/shared calls unwind to that boundary before restoration at the
70/0F operand. Those first six words are not popped or executed during this
ownership interval. The adapter rechecks the captured prefix exactly, alongside
depth7, stack[6] equal to `80011E61`, no protected live references, and the
separately admitted immutable control-flow identity. Prefix equality alone
does not prove which instructions ran.

The parent changed only this admission restriction: first six words must be in
the conservative canonical-RAM policy `[80010000,80200000)` and outside the two
owned spans `[801606DA,801607F2)` / `[801636DA,8016381C)`. The seventh word keeps
its independent exact-value check. The wider interval is not represented as a
source-derived set of universally valid return targets.

New implementation SHA-256:
`db32cbe990e7065672c68500a4037afd7d192ecb68e1880e7eab30522b03f819`.
Updated test SHA-256:
`1828cf404c63980abc98069e9da54102e007740797c3b5d38ea3158dfeb3158a`.
The header is unchanged from the hash above.

All754 synthetic queries / 103,230 checks now pass separately in debug, O2,
NDEBUG, UBSan and ASan+UBSan, with `-Werror`. For each of the first six slots,
tests cover the canonical lower/upper edges, the old rejected cutoff, the
high-RAM counterexample, both first/last owned bytes, and the adjacent accepted
bytes on each side of both half-open spans. The original seventh-word/wrapper,
read-failure, scanner, metadata and no-mutation checks remain. Current output
is `field-tests.log`; the old679-query count above applies only to the earlier
draft. This reviewer edited tests and this report, not `field_guard.cpp`.
