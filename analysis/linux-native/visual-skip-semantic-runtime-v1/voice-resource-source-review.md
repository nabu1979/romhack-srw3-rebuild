# Original voice consumer, resource ownership, and completion

2026-10-18. Static-only review of the approved BOOT, generated C, disc directory, and the existing audio contracts. No guest run, saved-state read, capture, logging, runtime edit, setting change, or audio reset was performed. This document does not assert that a live entry passes its proposed checks.

## Result

The original command-0D voice path uses a fixed eight-entry **type-2 CD request** queue. It retains a scalar voice ID and selector, not a script pointer or a CPU destination. Its real-mode audio is XA streaming from `VOICE2.STR` through the original CD-input mixer. It does not allocate an SEQ/VAB handle, an ADPCM voice/sample allocation, or a CPU buffer into either replaced script span.

For a normally completed valid request, the original path issues **Mute 0B, then Pause 09**, before marking the request terminal and decrementing the outstanding count. The retained original 61/09 wait therefore follows the game's Pause command issuance, provided request bookkeeping, device service, metadata identities, and the closed producer relation remain valid. The game does not issue Stop 08 on this ordinary completion path. No new stop, cancel, reset, queue clear, or mode rewrite is needed or justified.

The important new metadata requirement is a **bounded first-match scan**, not the timer path's first record alone. Source count is 387; voice ID selects two index boundaries, and the low-seven-bit selector is compared with each five-byte record's first byte. It is not an offset added to the first row.

## 1. Ring admission and exact table lookup

Use `B = 801564B0`, `D = 80150D50`, and `R = 801562A0`. All addresses are hexadecimal; structure offsets below marked with `0x` are hexadecimal.

`554FC` dispatches command 0D to `56B94`. At `56B98`, the consumer reads the current scalar command at `B+12`. It extracts:

- `id = (command >> 8) & 0xFFFF`;
- `selector = command & 0xFF` (the text producer supplies the low seven bits).

The exact original lookup at `56BB4..56C68`, repeated by the CD service at `5A078..5A124`, is:

1. `count = u16le(8010C304)`; BOOT count is **387**.
2. ID zero or ID greater than count reaches the original dequeue path without making a request.
3. `start = u16le(8010C304 + 2*id)`.
4. `end = u16le(8010C304 + 2*(id+1))`.
5. For `i` from start up to but excluding end, inspect `8010C610 + 5*i` and select the first record where `(record[0] & 0x7F) == selector`.
6. No matching row, or an empty span, also takes the original dequeue-without-request path.

The consumer does **not** use `start + selector`, and it does **not** always consume the first row. Merely authenticating the start halfword and the first five bytes is insufficient for voice-enabled records.

Minimum exact metadata authentication for each future `(id, selector)` is the source count, both applicable index halfwords, and every row inspected through the first matching row. If there is no match, the entire selected span must be authenticated to preserve that result. Comparing the entire selected span is a simpler sufficient alternative. The same data must remain unchanged through the later service lookup. A record should not be changed to manufacture a match or a timer-only result.

Static BOOT bounds:

- Index bytes: `[8010C304,8010C60E)`, 389 halfwords including count and the final boundary.
- Index boundaries for IDs 1..387 are monotonic, beginning at row 0 and ending at row 9828.
- Record bytes: `[8010C610,80118604)`, 9828 five-byte records.

All of these ranges are disjoint from `[801606DA,801607F2)` and `[801636DA,8016381C)`.

On a match, `56C4C` calls `58BC8(id, selector)`. If allocation returns -1, the command remains at the audio ring head. Otherwise the consumer advances the head with its original wrap and decrements the ring count at `56C88..56CA8`. A successful dequeue establishes admission, not playback completion.

## 2. Request ownership and absence of a CPU data destination

`585A0` allocates only from eight fixed 36-byte records at `[801562A0,801563C0)`. Reusable states are 80, 81, and 8A. Its allocation cursor must already be in 0..7; arbitrary cursor values are not made safe by the fixed table base.

`58BC8` writes the selected entry as follows:

| Field | Original write | Meaning on this path |
|---|---|---|
| +0x00 | 83 at 58C0C | Queued |
| +0x04 | 2 at 58C14 | Voice/CD stream type |
| +0x08 | 0 at 58C20 | Retry field |
| +0x10 | `id` at 58C24 | Scalar voice ID |
| +0x14 | `selector` at 58C28 | Scalar selector |

The request creator increments `D+4` at `58C38`. It does not set or use a RAM-transfer destination. Stale fields +0x0C, +0x18, +0x1C, and +0x20 are not followed by this type-2 transition chain.

The real service table at `800102EC` selects state 83 -> `59DBC`, 8B -> `5A9D8`, and 8C -> `5AA3C`. State 83 first branches on request type at `59DE0..59DE8`; type 2 takes the voice branch and never reaches the other request types' CPU-read/copy states 84..89. In particular, the calls to `100C10` using request +0x1C, and later RAM copy/decompression paths, belong to those other request types. They must not be attributed to voice just because they share `59D3C`'s generated function body.

The original current-index selection at `59274` and the original service callback `5AB54` retain the request until terminal. Quiet-entry/all-terminal request checks, valid indices, original dispatch identities, and exclusion of unclassified request mutation remain necessary. Nothing here permits ignoring unrelated queued loaders.

## 3. Actual source file and resource fields

In real mode (`D+0x0C == 1`), the voice branch uses the cached directory entry for `VOICE2.STR`:

- Filename pointer cell `8011D1AC` contains BOOT pointer `80010158` to the NUL-terminated string `\VOICE2.STR`.
- Cached location starts at `D+0xB6 = 80150E06`.
- Cached byte size is `D+0x138 = 80150E88`.
- If cached size is zero, `59DFC..5A040` performs the original filename copy and `FFBA0` directory lookup, then caches its result.

The approved disc's ISO directory contains `VOICE2.STR;1` at LBA **23**, size **319553536 bytes**, or **156032 logical 2048-byte sectors**. `FE3C0` reads only the first three BCD location bytes; the expected location bytes for LBA 23 are `00 02 23`. The unused fourth location byte need not be invented or forced to zero.

This is **CD subsystem cache slot 29**, not main-script-owned storage. `584A8..584C8` initializes all 32 entries at `D+0x42+4*i` and `D+0xC4+4*i`. Original service initialization at `5AD34..5AD64` populates them, and the lazy voice lookup at `5A020..5A040` fills the same entry if necessary. Its scalar file location and size survive request completion; they are not reclaimed when a battle text record or main tape advances.

Neither replaced main-tape span overlaps this owner. The retained side-1 bank loader does not turn this scalar cache into a script pointer, and the type-2 request does not use it as a CPU destination. No new cache alias or shortened-lifetime hazard was identified from this tape change. Therefore **no additional cache-value live guard is required by this differential result** under the same normal original CDFS/disc provenance premise as ordinary voice playback. Preserve the original cache fill/search route when needed. The directory values above document the source owner, not values to write or freeze in RAM; they do not require re-proving every unchanged CDFS descriptor.

For a selected five-byte row `r`, the original real-mode calculations are:

- CD filter file = 1; channel = `r[1] & 31`.
- Relative start sector = `r[2] + (r[3]<<8) + ((r[4]&3)<<16)`.
- Duration units = `(r[4]>>2) + ((r[1]&0xE0)<<1) + ((r[0]&0x80)<<2)`.
- Absolute start LBA = cached file LBA + relative start.
- Absolute end LBA = absolute start + `32*durationUnits`.
- Initial delay = floor(`64*durationUnits/5`).

The fixed output fields are `D+0x148/+0x149` (filter), `D+0x14C` (start MSF), `D+0x150` (end MSF), and `D+0x154` (delay). Selected scalar identity/channel/volume is also written at `B+0x58C..B+0x595`. Reply scratch is at `D+0x32` and debug/position bytes at `801579F2..801579F4`.

A static scan of all 9828 source rows found duration units 1..512, initial delays 12..6553, and maximum relative endpoint **155977**, below the file's 156032-sector extent. These are asset facts, not live observations or a promised time-to-completion.

## 4. SPU destination and no script-span alias

At `59F3C..59F68`, the voice path calls `F472C(0,0,1)`, `F472C(0,1,0)`, and `F5E4C(0,0x78,0x78)`. Their masks select the common CD input/control and CD volume fields in `F47EC`:

- SPU base pointer `80123988` is source-defined as `1F801C00`.
- Common control changes are at base +0x1AA (`1F801DAA`).
- CD left/right volume changes are at base +0x1B0/+0x1B2 (`1F801DB0/1F801DB2`).

The selected voice-stream data path calls no SEQ opener, VAB allocator, sample-memory allocator, SPU transfer uploader, or RAM-buffer allocator. XA output belongs to the CD-input/mixer path. Ordinary CDFS metadata lookup is separate unchanged library work, not a voice-sample destination. The slot-1 SEQ/VAB loader and its resource lifetime are separate unchanged work covered by `audio-resource-lifetime.md`.

The voice path's fixed request/state/metadata ranges do not intersect either overwritten main-script span. It does not retain the text-record address once the producer has supplied the scalar command. Stack writes still require the existing valid, non-aliasing original stack/CPS contract. Fixed table-derived MMIO pointers must retain their original values; accepting any pointer merely because it points into RAM would invalidate this argument.

This is a scoped destination/lifetime result. It does not certify arbitrary SDK callbacks, malformed queues, or non-voice request types, and it retains the ordinary original CDFS/disc premise.

## 5. Start, retained timer, and ordinary completion

For a selected voice row, the original state-83 real branch configures Unmute 0C, Setfilter 0D, Setloc 02, and SeekL 15 at `59F6C..59FCC`, then records state 8B at `5A158`.

State 8B checks command status at `5A9D8..5AA04`, then calls `100EE0(0xC8)` at `5AA0C`. `100EE0` calls `FDE5C` for Setmode 0E with byte C8 and then ReadS 1B. It does not call the general RAM-read routine `100C10`. State 8C is published at `5AA38`.

The original frame scheduler supplies the needed countdown. At `689B8`, s2 is bound to D. `68A94..68AB4` checks whether the current request has state 8C. `68ABC..68AD8` then subtracts the actual frame delta from `D+0x154`, clamping to zero. This occurs before the ascending callback walk at `68AFC..68B20`, including audio ring callback slot 1 and CD service slot 2. Large initial delays are therefore not a reason to add a timer overwrite. Retain this original scheduler work and valid frame progression.

State 8C at `5AA3C` waits until the delay is less than byte `8013C0FC`, sets the next poll delay to 2, gets current location with command 10, and compares its LBA with the endpoint at D+0x150. If current LBA is before the endpoint, it remains active.

When the endpoint is reached:

1. `5AACC`: `FDE5C(0B,0,0)`.
2. `5AAE4`: `FDE5C(09,0,0)`.
3. `5AB0C`: store request state 80.
4. `5AB1C`: decrement outstanding request count.
5. On the later ordinary service pass, `5AE50` can publish service idle 2 when count is zero.

This is the original completion order, not a skip-added cancellation. The separate synthetic mode 0 uses the same scalar lookup and countdown, but does not create this XA stream; its normal state-8C completion is `59CB8..59D0C`. Do not change the user's original service mode to select it.

## 6. Pause issuance and the canonical-audio boundary

The game ignores `FDE5C`'s return at normal voice completion. That does **not**, by itself, prove the command was successfully processed. The lower SDK path supplies a stronger and useful source fact:

- `FDE5C(09,0,0)` reaches `FEEE4(09,0,0,0)`.
- The source parameter-count table row `u32(8012588C + 4*09)` is zero. Thus the missing-parameter early return at `FEF60..FEFA0` is not taken.
- The preceding `FE99C` synchronization return is not used to bypass command submission.
- `FF038` writes index 0 through `8012590C`; `FF094` writes command 09 through `80125910` before the response polling/timeout loop.
- Source pointer values are `8012590C = 1F801800`, `80125910 = 1F801801`, and `80125914 = 1F801802`.

Accordingly, under original code/table/pointer identity and normal call completion, the command-register Pause write precedes request retirement even if the SDK later reports a response failure. There is no source branch directly from a valid playing request's endpoint comparison to terminal retirement that skips both original commands.

To connect this game-level proof to canonical XA/CDDA/PCM state, the linked CD runtime must process that original command-register write with its ordinary Pause semantics. The separately audited runtime's Pause handler, rather than a new skip reset, is the proper owner of stopping read/CDDA activity and clearing queued CD-input state. A host output-buffer drop only discards already produced host samples and is not a substitute for that canonical Pause effect. This document proves the game's issuance order; the exact linked runtime/object identity and Pause implementation are a separate source check.

The original service also has device-error routes. For example, the status/lid path at `5ABA0..5ABE4` invokes `58514` and enters service state 5, whose table entry is `5ADD8`; it does not establish the successful three-part 61/09 predicate. No universal deadline or device-fault recovery certificate is claimed. A post-write timeout must not clear the request, fabricate success, restart the full original animation, or reset audio.

## 7. Minimal additional live obligations for voice-enabled admission

Retain the existing quiet-entry ring/CD profile, callback/CPS identity checks, original service mode, original wait placement, and complete original text producer/endpoint proof. Beyond those, the source supports these concrete additions:

1. Authenticate the actual future voice lookup, including the count, both boundaries, and bounded first-match row prefix described above. Preserve these bytes through both ring admission and CD service re-lookup.
2. Preserve the existing CD-owned `VOICE2.STR` cache and original lookup lifetime. No added cache-value check is needed for this tape change: its known owner is disjoint from both replaced spans, and unchanged normal CDFS/disc validity remains the common premise. Do not introduce an arbitrary unused-RAM assumption or write the cached source values.
3. Cover the CD service table entries for 83/8B/8C, the relevant SDK command-table rows, and original CD/SPU MMIO pointer values if they are not already included in the live SDK-data identity guard. In particular, Pause's zero parameter-count row and the index/command pointers are directly relevant to completion.
4. Keep the original `68A94..68AD8` countdown and callback scheduling. Frame-delta progress and ordinary CD/device behavior remain environmental progress assumptions.
5. Preserve valid allocator/current indices, fixed request ownership, no unrelated request/callback mutation, and the original non-aliasing stack. No additional voice-specific RAM destination or VAB allocation guard is needed, because this path does not create one.

The producer worker must separately prove audio-ring capacity at every enqueue, termination of every retained text source, absence of later animation-owned voice producers, and placement of original 61/09 before resource teardown. This consumer review does not replace those obligations.

### 7.1 Exact source-stable SDK fields

The small live data-identity extension can compare the following original words. These are immutable source table/pointer identities, not a comparison of mutable SDK state against a snapshot. No alternate initialized values are needed on the inspected original type-2 path. This does not require a new proof of the entire unchanged IRQ implementation.

MMIO bindings:

| Cell | Required source word | Use |
|---|---|---|
| 8012590C | 1F801800 | CD index/status |
| 80125910 | 1F801801 | CD command/response |
| 80125914 | 1F801802 | CD parameter/interrupt-enable |
| 80125918 | 1F801803 | CD interrupt/request control |
| 80123988 | 1F801C00 | SPU common-control base |

For each command `c` below, compare words at `base + 4*c` for these four bases:

- `A = 8012570C`: ACK/completion classification, read at `FE700`.
- `R = 8012578C`: ready-state reset classification, read at `FF018`.
- `S = 8012580C`: whether the response is a status byte, read at `FE580`.
- `P = 8012588C`: parameter count, read at `FEF58` and `FF044`.

| Command c | A | R | S | P |
|---|---:|---:|---:|---:|
| 01 Getstat | 0 | 0 | 1 | 0 |
| 02 Setloc | 0 | 0 | 1 | 3 |
| 09 Pause | 1 | 0 | 1 | 0 |
| 0B Mute | 0 | 0 | 1 | 0 |
| 0C Unmute | 0 | 0 | 1 | 0 |
| 0D Setfilter | 0 | 0 | 1 | 2 |
| 0E Setmode | 0 | 0 | 1 | 1 |
| 10 GetlocL | 0 | 0 | 0 | 0 |
| 15 SeekL | 1 | 1 | 1 | 0 |
| 1B ReadS | 0 | 1 | 1 | 0 |

`FDE5C` additionally reads its pre-Setloc flag table at `801255C0+4*c` only when the argument pointer is nonzero. The voice route's three applicable cells are `801255C8`, `801255F4`, and `801255F8`, all source word zero (commands 02, 0D, 0E). The other listed commands pass a null argument pointer, so that table lookup is bypassed. Getstat 01 is included because ordinary service/start checks and the SDK's own status preflight use it. Unmute, Setloc, and SeekL are included because they occur before the requested active/terminal voice phases.

These 48 words comprise the five MMIO bindings, 40 per-command words, and three nonnull-argument pre-Setloc words. The callback identities already covered by the original integration contract remain in force. Do **not** add blanket BOOT comparisons over `80125648..80125668`, `80125924..80125926`, reply buffers, last-command bytes, cached locations, or other mutable SDK state. In particular, default callback identities are a separate existing guard, not justification for freezing the adjacent status words.

### 7.2 Original request/service dispatch tables

The complete original table extents are small and separate from those 48 SDK words. Compare these exact spans with BOOT if they are not already covered by the static identity guard; do not include the four-byte gaps after the request tables:

| Span | Words | Dispatcher |
|---|---:|---|
| `[800102B4,800102E8)` | 13 | Synthetic mode-0 request states 80..8C, indexed at 594C8..594DC |
| `[800102EC,80010320)` | 13 | Real mode-1 request states 80..8C, indexed at 59DA0..59DB4 |
| `[80010324,8001033C)` | 6 | Real service states 0..5, indexed at 5AC00..5AC14 |

Mode-0 table targets, in state order 80..8C:
`80059D10, 80059D10, 80059BC4, 800595E0, 800594E4, 800594E4, 80059D10, 80059A28, 80059D10, 80059BF0, 80059D10, 80059C78, 80059CB8`.

Mode-1 table targets:
`8005AB20, 8005AB20, 8005A91C, 80059DBC, 8005A528, 8005A4CC, 8005AB20, 8005A808, 8005A584, 8005A948, 8005AB20, 8005A9D8, 8005AA3C`.

Service table targets for 0..5:
`8005AC1C, 8005AC64, 8005AD98, 8005AD98, 8005AE54, 8005ADD8`.

For the qualified matched type-2 route, mode 0 proceeds directly from state 83 to 8C at `596F8..59700`; mode 1 proceeds 83 -> 8B -> 8C. Real service states 2 and 3 both use `5AD98`, so that service table is part of the retained real voice path. Mode 0 bypasses the real service table through `5AE00..5AE44`. These are normal original data identities, with no CDFS-wide scope extension.

## 8. Source pins and checks

BOOT `private/project/disc/SLPS_025.30` SHA-256:
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.

Generated source paths use `private/project/generated/SLPS_025.30_full_<shard>.c`:

| Shard | SHA-256 |
|---|---|
| 115 | 6606ac758a3822cd453e68a44f041c35d972909858689b666c39d18d06daf985 |
| 116 | 05c194bb0d171a409dafce1f4f5d8a5df906d682363c902b1992c0443af0b733 |
| 117 | 9b786efa6b2454ccb1ef070c602c98c9938bb196bc7b175b8638ba8455ff6efa |
| 122 | 864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002 |
| 169 | a09cab75a385344359d3b7cf91d4dec2bab103494d1adf6218a8357d5ad5c806 |
| 170 | dad56848c7d1aa11874ebaec5f70e3c6adae2312cbb9103e090f28690c5576df |
| 173 | 643ee2de054b19bec84e2b7bdba81bc30176fedf09faabab333d026146258a80 |
| 174 | bf145f63e418051b692e76ed04aad0dcb25a14a0f972def0ce0260bf1e922972 |

Static region SHA-256:

- `[8010C304,8010C60E)`: `924439aae76749a69aab32e56bfea1662984266dd6d68fa24490b1d5bd600963`.
- `[8010C610,80118604)`: `d6905392aff73d157178aee4695485e03a1294ba6581fd877d4d91337b7530bd`.
- Real request dispatch `[800102EC,80010320)`: `c1cb2596a1956bf10abb8df0cfaef97cbf2d8a35f6e52561e5ae70aa7589ed56`.

A read-only cross-check compared generated instruction-word comments against BOOT for the reviewed consumer, allocator, service, countdown, SPU common-control, SDK command, and ReadS helper ranges. It found no mismatch in 2149 distinct-address checks across those ranges. The generated comments do not include every branch instruction; the BOOT words were also decoded directly for the control-flow review. No disassembly or media copy was written to disk.
