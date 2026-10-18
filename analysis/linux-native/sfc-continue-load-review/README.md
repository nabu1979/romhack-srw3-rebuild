# Ordinary CONTINUE boundaries and the blank-card fixture mismatch

## Result

The two failed run006 cards contain a valid new save payload in data block 1,
but **all 15 directory entries are free**. The existing slot10 PST restored a
BIOS cached directory with an allocated `BISLPS-02530SRW3SYS` entry. The original
game/BIOS existing-file path can consequently overwrite block 1 without creating
a directory entry on the newly blank host card. This is a **test-fixture setup
mismatch**, not evidence that the ordinary-card runtime generally cannot save.

No card repair, file allocation, guest execution, new guest logging, runtime
change or original-file write was performed here. No new license is granted.
The prior sources/notices remain unchanged.

This directory also establishes the exact SYS load/apply/cancel route. It does
not connect a live owner, release an unproven lease, or certify full machine
snapshot restore. `runtime_ready` remains false.

## Reproducible static comparison

Run `sh public/sfc-continue-load-review/run_tests.sh` from the workspace root.
The scripts read hash-pinned inputs before and after analysis and write their
results only to stdout. They do not silently re-pin a changed source.

- `compare_cards.py`: ordinary raw-card structure, block-1 payload checksum,
  six-byte save-to-save diff, and the existing PST's cached BIOS TOC.
- `verify_static.py`: 186 bounded source/dispatch/branch/identity assertions.
- `test_card_reader.py`: 17 synthetic Python host tests, including orphan data,
  bad directory checksums, framing, duplicate sections, truncation and inflate
  bounds. These are reader tests, not native guest/owner tests.
- `card-comparison.json`, `static-checks.json`, `tests.log`: retained results.
- `source-evidence.json`: 31 whole-file identities, 41 BOOT spans and six BIOS
  spans. The source pin is the existing UI-modified BOOT, not pristine stock.

The exact card hashes are:

| Input | SHA-256 |
| --- | --- |
| run006 first-save copy | `fe6240009a10414bbc08e2f6b3135cf8e6a28d4b16fa85982a1b582fbe7b8bcf` |
| run006 second-save card | `be825bac2e06465cb0a938b1c00fa2f9b4cf7eef34fca49b3a7eb57c44bdaa43` |
| existing run009 baseline | `268a30d7ff695634036b866df0ee2328acf8e7fb68004945dfd0e717ce89228c` |
| run006 copied slot10 PST | `21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7` |

Both run006 cards have valid raw-card directory frame XOR checksums, status
`A0` in entries 1 through 15, no SYS filename and no allocated file. Their data
block 1 starts with the ordinary SC save header. This payload is **orphan data**;
its signature must not be promoted to a directory entry by a reader or repair.

The baseline has directory 1 status `51`, length 8192, no next block (`FFFF`),
and the SYS filename. The PST's RAM `[80004E28,80004E48)` exactly equals the
baseline directory entry's first 32 bytes. This is OpenBIOS's compact cached
TOC format, not a 128-byte on-card directory frame. It differs from both new
cards' blank directory entry. A second cached filename is present in the game's
listing buffer at `80152788`; the BIOS cache is the decisive source below.

### Save checksum and marker

The SYS file size used by the game is `1E80`. The original checksum function
`80057F20..80057F98` first replaces file offsets `200..207` with four little-endian
words `0000, FFFF, 0000, FFFF`, then computes the wrapping byte sum and byte XOR
of the entire `1E80` bytes. It writes each result and its 16-bit complement.
All four stored words match this recomputation in all three cards.

- Both new cards: `8C14, 73EB, 0050, FFAF`.
- Baseline: `9430, 6BCF, 00DE, FF21`.
- SYS offset `218`, the byte examined by normal CONTINUE apply, is `01` in all
  three payloads. Neither new payload is marked `FE` or `FF`.

The first-to-second card difference is exactly six bytes:

| Card offsets (end exclusive) | First | Second |
| --- | --- | --- |
| `2208..220A` | `30 94` | `14 8C` |
| `220C..220E` | `CF 6B` | `EB 73` |
| `2210..2211` | `DE` | `50` |
| `2214..2215` | `21` | `AF` |

These are SYS offsets `208/20C/210/214`: the four prior-checksum values stored
as 32-bit progress words. `8006CE24..8006CE3C` copies the freshly calculated
checksum words into live progress after serializing the file; the next save
therefore serializes that prior checksum. The paired sum/complement and
XOR/complement retain the same aggregate contribution, explaining why the new
file checksum itself is unchanged. No directory byte changed between saves.

## Why the stale TOC can skip allocation

All addresses below are from the pinned original game/BIOS bytes. This is a
static causal explanation consistent with the observed files, not a new capture
of the runtime branch actually taken.

1. Game card-write subop `0D/08` is `8006C314..8006C490`. It calls `80057704`
   to enumerate files and `800577D0` to match the SYS name. Found: it passes
   `create=0` to `8005791C` at `8006C418`. Absent: it passes `create=1` at
   `8006C460`.
2. `8005791C` opens with `(block_count << 16) | 0200` only for `create=1`
   (`80057988..800579B8`). It then opens with flags 2, writes and closes in
   either case. The existing-file path does not allocate a directory entry.
3. OpenBIOS `buNextFileInternal` at `BFC01A84` searches cached entries at
   `00004E28 + card_index * 15 * 32`, requiring first-block state `51` and
   matching the cached name.
4. OpenBIOS `dev_bu_open` at `BFC01BC4` separates the create flag `0200`.
   The existing-file branch `BFC01EB8..BFC01EEC` calls the cached lookup, then
   joins `BFC01DCC` to set the file descriptor's block, length and offset.
   It never calls `buWriteTOC`.
5. The create branch populates the TOC and calls `buWriteTOC` at `BFC01DA4`.
   Thus a successful data overwrite is not proof that the directory exists on
   the inserted card.
6. `buDevInit` (`BFC01830..BFC019B4`) reads sector zero/header. The ordinary
   successful MC-header branch returns with the existing cached TOC. The
   separate new-card/status branch tail-calls `buInit`; a full TOC refresh is
   not unconditional on each ordinary open. Do not assume a new filesystem
   path supplies the original guest a card-removal/new-insertion event.
7. The v9 PST's 19-section schema restores main RAM and SIO FSM. It contains no
   memory-card image section. `runtime/src/memcard.c` separately initializes
   host card images, and an absent path is formatted blank. A RAM/SIO fixture
   and an unrelated blank `.mcd` therefore need not describe the same card.

The minimal test correction is to seed a separate trial card directory with
copies of the existing compatible run009 cards, verify the copies before boot,
and preserve source-card hashes. This changes only disposable harness inputs;
it does not invent or patch an on-card directory. Card-only cold boot then
checks the actual persistence result. The parent is performing those normal-UI
controls separately; they are not claimed as runs performed by this module.

### Initial SYS creation is a real but insufficient explanation

The new-SYS script `80016ABB` serializes with mode 0 at `80016AFE`.
The map-save caller invokes it at `80016E70`; logical result 1 at `80016E73`
jumps directly to `80016EF1`, bypassing the normal mode-1 serializer at
`80016EE0`. This explains why a creation-complete dialog alone is not a
universal proof of a normal map save.

However, serializer mode 0 only writes the `FE` no-map marker when the live
map-state bit at `801503D8 & 1` is clear (`8006C9EC..8006CA20`). Both run006
payloads have marker `01` and valid checksums. The missing on-card directory,
not an `FE` marker, is the material mismatch in these particular artifacts.

## Exact ordinary SYS load boundary

The current UI BOOT SHA-256 is
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
File mapping is CPU address minus `8000F800`. Existing copied UI helpers are
part of that source identity and must be preserved.

The title/root selector's index-3 route reaches `80016DB0`, a relative call to
`8001699D`. Its return is `80016DB3`. The adjacent numbered-DAT route is a
separate call at `80016D7C` to `8001670A`. Existing normal-UI records corroborate
the SYS route as CONTINUE; no new live PC observation is claimed here.

- **Begin**: immediately before the exact call at `80016DB0`, with owner idle,
  an authenticated source and the current VM stack prefix bound to the lease.
- **Validated staged file**: `0D/07 selector0` at `80016A0F`, implemented by
  `8006C1BC`, reads SYS into `801C0000` and verifies its checksum. Return `6006`
  advances to `80016A16`. It has not applied game progress.
- **Progress applied**: `0D/13 mode0` at `80016A16`, implemented by
  `8006C5A4`, returns `6004` after the progress/actor/robot/pilot/ammo copies.
  Script `80016A1B` writes logical 1 and returns. The caller's result-1 branch
  at `80016DB3` reaches `80016DB8`.
- **No-apply cancellation**: a proven retry-exhaustion dialog path goes through
  `80016B30 -> 80016BBF`. Cross at `80016BD2` reaches `80016BF5`, then writes
  logical 0 at `80016BFB`; the outer SYS callee returns 0 via `800169C3` and
  the caller branches to `80016E02`. Circle with semantic choice 1 uses the
  same no reply. A zero result alone does not identify physical Cancel.
- **Map ready**: apply success is followed by scenario/cache reconstruction.
  The candidate final normal input dispatch is opcode `52/00 mode1 mask7F`
  at `80010D04`, operand `80010D05`. Bind this to the complete same-call
  lineage; a matching PC or old logical flag by itself is insufficient.

Mode 0 rejects saved marker `FE/FF` before copies. Mode 1 is different: `FE`
can be applied and then return `5002`. Never generalize failure atomicity from
one caller to all uses of `8006C5A4`. System creation/format/numbered slots are
separate flows, and may mutate progress before a logical zero result.

See `bridge-contract.md` for the minimal future connection and finite remaining
proof obligations. See the frozen reusable owner under `public/sfc-reusable-owner`
(parent commit `70a644f`, artifact manifest SHA-256
`5e89a12faa447aed57501c960e03ac4390e8ba3477a57bca4661850cefc3dbf8`).

## Normal-card positive control retained by the parent

The parent subsequently seeded the trial with a copy of the existing compatible
run009 card. Its saved run007 card and cold004 card are byte-identical:
`3da40daf5756580f087ee62f260b6335feab281e0ab7792ea457f982242278f9`.
They retain the allocated SYS directory. Parent-authored result records are pinned
alongside the cards; the parent reported ordinary map/unit-menu return and exit 0.
This module independently checks the following saved-data facts, without a new
runtime observation:

- Game serializer `8006CAAC` copies actor records to SYS +5F8, and
  `8006CAF4` copies robot records to SYS +1008.
- Actor slot62 selects robot row22/id224; its 16-bit HP at robot offset22 is
  **75**, versus **800** in the baseline.
- Actor slot10 selects robot row0/id1. Its persistent ammo row10/index0 is
  **9**, versus **10** in the baseline. Player HP remains1500.
- The serializer packs 74 ammo rows of18 bytes from progress +10A into SYS +314,
  trimming trailing zeros and ending each row with FF. The original apply code
  clears 0x534 bytes and unpacks FF-separated rows at stride18. The reader here
  bounds that exact region and refuses malformed rows; it does not invent a
  weapon-to-ammo mapping. Index0's rifle mapping comes from the already reviewed
  `sfc-gundam-rifle-runtime/runtime_reader.cpp`, not a new inference.

The prior blank-card failure and this compatible-card control must stay separate
in reporting. The fixed-trial harness correction does not establish a reusable
product owner or a live same-process card-load bridge; that work is separate.
