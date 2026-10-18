# Supplemental static RNG/save lifecycle review

This supplements the reset-only contract without changing its files. The owned
source image and SHA-256 are the same. Only static byte inspection, hashing,
raw-pattern searches and synthetic interval checks were performed. No ROM
instruction, old emulator/runtime/observer, or game was executed. No actual
SRAM or save file was opened or changed.

## Findings for lifecycle design

1. **The SRAM seed advances in the free-running foreground loop.** It is not
   merely updated during initialization and is not a once-per-VBlank counter.
2. **The reviewed ordinary slot and larger suspend save/load operations do not
   serialize or restore the RNG ring or pointer.** They copy different WRAM
   intervals and do not access the seed word. Successful load wrappers validate
   and copy; they contain no call to the RNG initializer.
3. Consequently, at these load boundaries, a same-process load leaves the
   current boot RNG stream intact. A load after hardware reset uses that boot's
   newly prepared stream, rather than an RNG snapshot from the selected save.
   This is a bounded statement about the reviewed loaders and wrappers, not a
   proof that all later scripts are RNG-neutral.
4. A Linux implementation that uses a platform seed initially and persists
   state later needs an explicit product lifecycle. Saving a full RNG snapshot
   inside each campaign save would introduce rewind behavior absent from these
   reviewed original slot payloads. An exact foreground-loop timing imitation
   is unnecessary for a consciously different product policy, but should not
   be labeled original once-per-frame behavior.

## Reset order and invalid SRAM

The reset path calls the RNG initializer first, then the SRAM validator at
`$00:B02A` (file `0x302A`). The validator compares 16 signature bytes in
`$70:0020..002F` against a ROM signature. A mismatch triggers an 8,192-byte clear
of `$70:0000..1FFF`, then signature and invalid-slot sentinel writes.

This clear includes `$70:0030..0031`, but occurs **after** the initializer
already consumed its prior contents and constructed the WRAM ring. Thus an
invalid SRAM signature does not establish that the initial ring was seeded
with zero. No power-on SRAM value is assumed here. On the mismatch path the
persisted seed is zero after the clear, until the foreground loop advances it.
The ring is not rebuilt by the reviewed validation routine.

## Foreground seed cadence

The main loop begins at file `0x004B`, CPU `$00:804B`. It performs a 16-bit
read of `$70:0030`, clears carry, adds one, and writes the word back. The next
iteration returns directly to this loop with a relative branch at file
`0x0069`. Addition wraps modulo 65,536.

A concrete no-frame-wait path exists when:

- Direct-page `$82` bit 6 is clear, so the optional decompression call is skipped
- Sound-queue counters `$68` and `$69` are equal
- `$8C` is zero

The sound dispatcher `$00:DBB2` then branches to `$00:DB84`; that helper takes
its zero branch, clears scratch `$65` and returns. The caller immediately loops
back to the seed increment. None of the instructions on this path waits for
VBlank, a frame counter, or hardware acknowledgement.

Other foreground paths perform decompression or APU-port handshakes and can
consume variable time. The NMI path at `$00:828F` performs frame-related work
and increments a separate counter at direct-page `$81`. Interrupt timing and
foreground workload therefore affect the seed's advancement. Static review
establishes no fixed number of increments per frame.

This background seed increment does not itself advance the 64-word ring. The
seed word feeds a future reset initializer; current RNG draws mutate the WRAM
ring separately.

## Save/load intervals and call sites

All ranges below are inclusive CPU-address ranges.

| Family | Writer / reader | WRAM payload | SRAM payload | Checksum |
| --- | --- | --- | --- | --- |
| Three slots | `$00:B0F8` / `$00:B141` | `$1000..12F4` (757 bytes) | starts `$70:0329`, `$70:0620`, `$70:0917`; each 757 bytes | following 2 bytes |
| Larger suspend/resume | `$00:B07F` / `$00:B0A9` | `$1000..1D05` (3,334 bytes) | `$70:0C0E..1913` | `$70:1914..1915` |

The three regular-slot payloads end at `$70:061D`, `$70:0914` and `$70:0C0B`;
checksums occupy `$061E..061F`, `$0915..0916` and `$0C0C..0C0D` respectively.
The three-slot code masks its selector to two bits, but its reviewed pointer
table contains only three addresses. This review covers selectors 0, 1 and 2;
it does not treat selector 3 as a valid fourth slot.

The slot readers/writers use byte-wide copies with 16-bit indices. Their
checksum validators sum payload bytes into a 16-bit sum and compare the stored
sum; they do not include the WRAM ring/pointer or seed. The larger-family
absolute WRAM accesses use the caller's low-bank WRAM mirror; the identified
script caller runs in bank `$01`. The regular-family copy explicitly addresses
bank `$00`.

The following handlers are reachable through the reviewed command-group
dispatch table at file `0xD9F3`:

- Larger load wrapper at `$01:E781`: calls validator `$00:B0C0`; on the success
  branch calls loader `$00:B0A9`. It also writes an unrelated sentinel to
  `$70:0034`; it does not write `$70:0030`.
- Larger save wrapper at `$01:E7DE`: calls writer `$00:B07F`.
- Three-slot save wrapper at `$01:F1D2`: passes the selected slot to writer
  `$00:B0F8`.
- Three-slot load wrapper at `$01:F1F0`: validates using `$00:B170`, then calls
  loader `$00:B141` on success.

Neither payload interval intersects RNG ring `$1F00..1F7F` or direct-page
pointer `$0083..0084`. Neither SRAM interval intersects seed `$70:0030..0031`.
The reviewed wrapper spans also contain no reset initialization call. They
return through the script dispatch system, whose later state changes and RNG
draws are outside this bounded wrapper review. Labels “regular slot” and
“suspend/resume” describe the inferred roles of the three-slot and larger
save families; menu text and complete UI flows were not traced here.

## Search scope and confidence

Whole-image raw matching of unindexed/indexed long LDA/STA encodings for
address `$70:0030` finds only the initializer read/write and foreground-loop
read/write. Corresponding matches for `$F0:0030` are absent. This is not a
complete access analysis: the SRAM clear reaches the seed through an indexed
base at `$70:0000`; indirect addresses, aliases, copied code and arithmetic
address construction are not excluded by direct-operand searches.

The existing reset review found one raw direct JSR-to-initializer candidate
and no matching direct jump/long-call patterns. That remains supporting
bounded evidence, not proof that arbitrary later control flow cannot reach
or recreate initialization.

A separate generic command at `$01:81B0` can write byte-selected offsets from
base `$1F00`; therefore even a raw “store to `$1F00`” search must not be mistaken
for an RNG-write proof. Its apparent 26-template table uses offsets above the
RNG region, but all command inputs and all potential indirect writes were not
proven. This review deliberately does not claim an exhaustive global list of
ring or pointer writers.

## Implementation consequence

The evidence is sufficient to distinguish the reviewed original load behavior
from save-state rewind: the ring and pointer belong to the running boot, not
these campaign-save payloads. It does not by itself decide Linux entropy,
replay, autosave or crash-recovery policy. Those choices must be recorded as
product behavior, with persistence and save import ownership kept explicit.
An imported original SRAM copy supplies slot data and a separate boot seed;
it does not contain a recoverable full RNG ring/pointer snapshot at these
reviewed addresses.

`save-lifecycle-evidence.json` pins every reviewed span and records searches,
call sites, copy lengths and synthetic interval exclusions. No original table
bytes, full disassembly, SRAM data or game-specific seed is distributed.
