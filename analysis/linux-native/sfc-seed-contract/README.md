# Bounded SFC reset RNG seed contract

This review establishes a **hardware-reset-path contract**, not a new-game,
load-game, save-file, campaign, or general-caller contract. The initial 16-bit
word read at CPU address `$70:0030` remains an external input. No default seed
is selected. No game/runtime, old emulator, old observer, or original program
was executed; no game or SRAM data was changed.

## Result

For the reviewed reset path only:

- The initializer's first ADC starts with **carry 1**. Subsequent rows start
  with carry 0. All three ADCs within a row chain their own carry-outs.
- The seed word is reloaded for every row. It is not the previous row result.
- Both bytes of the direct-page pointer at `$00:0083..0084` are zero before
  the initializer. The initializer itself only clears its low byte, so it
  cannot establish this precondition for an arbitrary caller.
- Three 64-word input slices produce a 64-word ring. The initial byte pointer
  is the last prepared word masked by `$007E`.
- The initializer advances the ring generator **256 times**, then stores the
  last generated word back at `$70:0030`. After 256 two-byte advances modulo
  128, the final pointer equals the initial pointer.
- This supports a pure explicit-input model. It does **not** authorize a
  campaign seed policy, establish an SRAM persistence lifecycle, or prove how
  many further RNG draws happen before battle.

## Reviewed source boundary

Owned headerless image: 1,572,864 bytes; SHA-256
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`.
All offsets below are zero-based file offsets with exclusive ends:

| Purpose | File interval | CPU address under reviewed LoROM mapping |
| --- | --- | --- |
| Reset through initializer call | `[0x0000, 0x0032)` | `$00:8000..8031` |
| Initializer | `[0x2D98, 0x2DCF)` | `$00:AD98..ADCE` |
| Ring generator | `[0x2DCF, 0x2E03)` | `$00:ADCF..AE02` |
| First 64-word table slice | `[0x10000, 0x10080)` | `$02:8000..807F` |
| Second 64-word table slice | `[0x10100, 0x10180)` | `$02:8100..817F` |
| Third 64-word table slice | `[0x10200, 0x10280)` | `$02:8200..827F` |

The source header's map-mode byte is `$20`; its bank-zero reset vector is
`$8000`. `source-validation.json` records span hashes without original code,
table values, extracted binaries, or input-specific seeds. The scalar model
contains newly written arithmetic only.

## Carry and pointer derivation

The [WDC datasheet, §2.25, page 15](https://www.westerndesigncenter.com/wdc/documentation/w65c816s.pdf#page=15)
establishes hardware-reset E=1 and DBR=PBR=0. WDC's
[Programming the 65816, pages 367 and 423](https://wiki.superfamicom.org/uploads/assembly-programming-manual-for-w65c816.pdf#page=367)
specifies that XCE exchanges E and carry; MVN preserves status flags, processes
accumulator-plus-one bytes, increments both indices, and places its destination
bank in DBR. Its object-code bank operands are destination then source.

The reviewed reset path clears carry and exchanges it with E. This leaves E=0
and carry=1. Decimal mode is cleared. The intervening loads, stores, transfers,
mode masks, block moves, bank stack operations and subroutine call do not
change carry. No other call occurs before the initializer. The initializer's
mode mask and low-byte pointer reset also preserve carry. Therefore its first
ADC has carry=1 on this path. This does not depend on the unspecified power-on
value of carry, because the explicit clear precedes the exchange.

Before the block moves, direct page is zero, data and index widths are 16 bits,
X=0, Y=1, accumulator=`$FFFF`, and the first WRAM word is zero. With the reviewed
SNES WRAM mapping:

1. The first move copies bank `$7E` to itself for 65,536 bytes, starting source
   offset 0 and destination offset 1. The increasing overlap deliberately
   propagates zero through offsets 1..65535 and finally back to offset 0.
2. The resulting X=0, Y=1, accumulator=`$FFFF` supply another 65,536-byte move,
   this time from `$7E` to `$7F`. Its wrapped destination offsets cover the whole
   second bank. Both banks are zero.
3. The bank stack operations restore DBR from PBR=0. Direct-page word `$0083`
   therefore refers to the cleared first WRAM bank. The later stack operations
   are in the initialized stack region and do not write this pointer.

The initializer's low-byte clear uses a 16-bit `$00FF` mask. It preserves the
pointer's high byte. The reset clear is consequently essential to the bounded
pointer proof; treating this operation as an unconditional 16-bit zero would
be incorrect.

## Arithmetic contract

Let `s` be the explicit 16-bit value read at `$70:0030`, and `T0`, `T1`, `T2`
be the three explicit arrays of 64 unsigned words. For rows `i=0..63`:

1. Set `a=s`, `c=1` for row zero, otherwise `c=0`.
2. For `j=0,1,2`, calculate `total=a+Tj[i]+c`, then set `a=total mod 65536`
   and `c=1` exactly when `total>=65536`.
3. Store `a` as ring word `i`.

The loop increments its byte offset by two and compares it with 128. The
comparison overwrites carry with 0 on every continuing iteration, regardless
of the preceding ADC's carry-out. The final comparison sets carry=1 but does
not start another row. A single wide sum truncated once is not equivalent:
intermediate ADC carry-outs feed the next addition.

After preparation, byte pointer `b=ring[63]&126`. For each of 256 warmup draws,
using word index `p=b/2`:

- `value=ring[(p-55) mod 64] XOR ring[(p-24) mod 64]`
- Replace `ring[p]` with `value`
- Advance `p` by one modulo 64

The final `value` is the value written to `$70:0030`. This description assumes
the seed and tables are stable during this bounded reset sequence; arbitrary
interrupt/device modifications are outside the analysis.

## Reproducible checks

Run from this directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_contract.py
PYTHONDONTWRITEBYTECODE=1 python verify_source.py /explicit/path/to/owned.sfc
```

`verify_source.py` only reads the explicitly named source, rejects the wrong
size or whole-image SHA-256, checks the pinned spans/header/vector, and scans
raw absolute JSR/JMP and long JSL/JML patterns targeting low word `$AD98`.
It does not execute or interpret ROM instructions and does not read SRAM.

The reviewed image has one JSR-pattern candidate at file offset `0x2F` and no
matching absolute JMP or long JSL/JML candidates (the long scan permits any
bank byte). Manual decoding of the reset span establishes this particular
JSR as a real call. The whole-image pattern scan is **not** a complete call
graph: byte matches can be data, and indirect/computed/relative transfers,
copied code, alternate entry points and dynamically constructed addresses are
not excluded. “One raw candidate” must not become “only possible caller.”

`seed_model.py` requires an explicit seed and all three tables. It validates
word ranges and table lengths and returns immutable values, without reading
files or persisting a seed. It is not connected to the Linux port.

The 12 tests use synthetic values only: ADC boundaries and intermediate
carries; carry reset between rows; seed reload; all 64 even pointer starts;
256 synthetic table/seed cases against byte-column and rotating-buffer
oracles; overlapping-copy zero propagation; retained pointer high bytes;
invalid inputs, immutability, repeatability, raw-scan boundaries and source
identity rejection. `tests.log` records the passing run. These are host-side
arithmetic checks, not original CPU observations or game-equivalence proof.

## Still unresolved

- What initializes `$70:0030` on uninitialized or invalid SRAM, and whether
  validation occurs before or after this reset-path read.
- Whether new campaign, continue, load, soft reset, or other entries overwrite
  the seed/ring/pointer and under what conditions.
- Which RNG state is preserved in saves and what later draws separate reset
  setup from a particular action.
- Complete caller coverage, interrupt interaction, draw ownership, replay
  policy and an authorized implementation/persistence contract.

Until those are established, do not invent seed zero, a fixed seed, a clock
seed, a “new campaign” initializer, save state, or a campaign connection from
this reset-only result.
