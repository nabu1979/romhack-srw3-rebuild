# SFC snapshot strict preflight, detached prototype

2026-10-18. Personal prototype; no additional license grant. Existing notices in
read-only dependencies remain unchanged.

## Result and limit

This implements the **first, deliberately restricted wire-validation stage** of
[`sfc-save-codec/runtime-integration-plan.md`](../sfc-save-codec/runtime-integration-plan.md).
It closes known outer framing/header acceptance gaps without calling or changing
`boot_state_load_buffer`. It does **not** implement atomic restore, resource
preparation, a runtime provider, snapshot capture, compression, disk persistence,
or rewind. Existing SFC lifetime save/load/rewind blocks must remain in place.

- `check_header`: explicit error status independent of optional diagnostic text.
- `inspect_framing`: validates exact v10 header, 20 complete unique sections,
  canonical dependency-compatible order, flags, lengths, and EOF. Its output
  means **framing only**, not payload validity.
- `inspect_candidate`: reparses framing, decodes the exact-identity SFC title
  section, checks a narrow CPU/RAM checkpoint shape and reset-shaped device
  payloads. Output is a **synthetic candidate**, never a prepared restore token.

The only accepted device domain is `reset_devices_ntsc_2m_v1`. It requires exact
whole-payload reset templates, including their unused bytes. This is useful for
proving the parser fails closed, **not proof that a gameplay checkpoint exists
in this domain**. No real save or post-cleanup machine fixture was read or run.
Do not relax a byte check to make a real checkpoint pass without a new source
review, domain identity, and tests. If no useful checkpoints fit, rescope the
payload stage; do not enable persistence with a synthetic success.

## Exact outer contract

All integers are little-endian explicit field reads; there are no raw struct or
native pointer encodings. The header follows the existing 36-byte PSXB field
layout but requires **version 10 exactly**, never v7-v9 legacy input. The v10/tag
allocation is a local proposal, not a change to the existing v9 runtime writer.
`title_tag = 0x16` was unused in the reviewed `boot_state.h`.

Header fields: magic `0x50535842`, version 10, BIOS checksum, entry PC, codegen
hash, ABI bits, implementation key, section count 20, layout/execution cookie.
The implementation identity must cover this module, its domain, source/profile
and omitted-state semantics before any eventual integration.
The six compatibility words compare exactly against independently trusted
`Expected.build`; the cookie is not treated as zero padding. Section count must
be 20 even when no diagnostics buffer is supplied.

Every section is `u32 tag, u32 flags=0, u64 payload_length, payload bytes`.
All sections, including the SFC title section, are required. Unknown tags are
rejected, whether or not their high/critical bit is set. There is no optional
extension skip path. Duplicate, out-of-order, missing, overlong, truncated and
trailing data is rejected. Compression flag 1 and every other nonzero flag are
unsupported; no inflation or allocation happens. The complete input is capped
at 4 MiB before pointer arithmetic. Exact section sizes additionally bound the
aggregate, so no per-section expansion can bypass the cap.

| Order | Tag | Section | Bytes |
|---:|---:|---|---:|
| 1 | 01 | CPU | 524 |
| 2 | 02 | RAM | 2097152 |
| 3 | 03 | scratchpad | 1024 |
| 4 | 04 | IRQ | 12 |
| 5 | 05 | timers | 48 |
| 6 | 06 | clock | 8 |
| 7 | 07 | GPU | 288 |
| 8 | 08 | VRAM | 1048576 |
| 9 | 09 | SPU | 3316 |
| 10 | 0a | SPU RAM | 524288 |
| 11 | 0b | CDROM | 23744 |
| 12 | 0c | DMA | 253 |
| 13 | 0d | SIO | 565 |
| 14 | 0f | MDEC | 340 |
| 15 | 10 | instruction cache | 4096 |
| 16 | 0e | dirty code bitmap | 64 |
| 17 | 12 | game-start latch | 4 |
| 18 | 15 | SPU CD queue | 4 |
| 19 | 14 | CPU timing | 48 |
| 20 | 16 | SFC title | 624 |

CLOCK precedes its timing/device consumers; RAM precedes DMA. MODMEM, GCS,
legacy section lengths, 8 MiB RAM, private SPU banks, multitap and non-cycle-paced
SIO layouts are all excluded. Actual host configuration still requires a future
activation gate; a matching input header cannot establish that gate itself.

## Checkpoint/title stage

`Expected.title` is the existing codec's independent source/rules/mapping/
cleanup/implementation identity plus native fixed profile. External-prepared,
unknown, active, first-boot and reference-death states are refused. Allowed title
shapes are post-cleanup idle, two-owned complete, and checked enemy-retirement
terminal (including the one consumed post-death reference). Unsupported allied
first-kill cannot become an allowed runtime terminal merely by passing the codec.

The source-qualified candidate PC is `0x80069AD4`. Eight code words must equal
trusted expected words; these are synthetic in tests and must eventually come
from independently verified source. The checkpoint code page must not be marked
dirty. The stage checks zero GPR, GP, SP range/alignment, RA, decoded opcode and
operand, VM depth 5 and VM stack pointer ranges, root spans/non-overlap, both fixed
actor rows and retirement facts, and absence of an eligible queued removal.
Retirement receipt roots must match staged RAM. Tests use invented RAM and code.

These are **local structural conditions**, not a proof of cleanup causality,
original VM stack prefix, admitted HP/result history, source-selected active code,
materialized native registers, scheduler re-entry, or current load-boundary
exclusion. A forged but internally matching shape is not authenticated. The
624-byte title section does not preserve all historical cleanup evidence. A
future design must close that gap or provide a verified checkpoint capture and
staged validation contract. Never call this candidate a resumable machine.

CPU timing validates array-index domains, bounded load absorption, and both
clock-plus-remaining-time additions without overflow. This is a limited scalar
check, not a complete CPU/COP0/GTE semantic audit. RAM/VRAM/SPU RAM/scratchpad are
opaque guest byte arrays apart from the stated checkpoint checks. Dirty bitmap
bits other than the fixed code page are not execution authorization.

## Failure semantics and API ownership

All rejected calls leave output objects byte-for-byte unchanged. Optional
`Diagnostic` and reason buffers are intentionally reporting outputs. Parsing
uses detached stack values and only publishes the output on success. No heap
allocation, I/O, RNG draw, runtime callback, guest write or live global is used.

Callers provide a valid readable span of the declared size, immutable throughout
the call. Output/diagnostic/reason storage must not overlap input or trusted
expectations. Returned section entries are offsets, not pointers and not owning
copies. Keep the buffer immutable while using them. A future prepare stage must
own the input or otherwise prevent time-of-check/time-of-use mutation. Never
reuse `Framing` supplied by an untrusted caller as proof; candidate inspection
reparses the original bytes.

## What still blocks actual restore

1. No runtime checkpoint continuation or useful nonreset-device profile verified.
2. No source/host activation gate, load lease, source-derived expected code words,
   full staged RAM/history proof, or native owner commit implementation.
3. No detached resource preparation: existing DIRTY/VRAM/MDEC readers can still
   allocate/fail after mutations. Even accepted zero-count MDEC calls allocation
   helpers in the existing reader. No best-effort rollback counts as atomicity.
4. Existing CDROM wire omits guest-written pending/live audio volume matrices;
   SIO contains configuration-dependent/unencoded multitap state. A reset payload
   cannot prove those omitted live values match. More completeness review remains.
5. No atomic checkpoint file writer or limited rewind ring. No ordinary memory
   card integration: PS1 slot loads must retain the initialized current-boot SFC
   RNG ring and must not invoke this codec as a side effect.

The declarations `runtime_connection_ready=false` and
`atomic_restore_implemented=false` are intentional. Do not switch them to true
as a substitute for implementing and proving the missing stages.

## Validation

Run `sh public/sfc-snapshot-preflight/run_tests.sh` from the workspace root.
Tests link only pure model/codec sources, never the game/runtime. The script first verifies the exact reviewed input-source hashes, then uses
installed C++17 tooling and strict conversion warnings, then O0, O2, and
ASan+UBSan builds. See `tests.log` and `validation.json` for the actual outcome.
Virtual big-endian scalar storage generates the same synthetic bytes; no actual
big-endian host execution is claimed. LeakSanitizer is disabled in this environment.

See [payload-scope.md](payload-scope.md) for source-backed reset templates and
[evidence.json](evidence.json) for hashes of the reviewed local source inputs.
