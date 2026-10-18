# Exact payload scope and staged extension plan

All source paths below are relative to `../../psxrecomp/runtime/`. They were
read at commit `53a057f548cd1f93f1b4d8300caaeded72f4160d`; hashes are in
`evidence.json`. This is a source-only audit, not runtime execution.

## Whitelist representation

For each template, begin with an all-zero byte array of the exact length, then
set only the listed exceptions. Every byte is checked; there are no ignored
fields. u16/u32 mean little-endian integers and intervals are half-open.

| Section | Exact exceptions | Source evidence |
|---|---|---|
| IRQ, 12 | none; empty latches and phase zero, deliberately narrower than hardware domain | `src/boot_state.c:454–464,681–700`; `src/memory.c:1019–1020`; `src/interrupts.c:199,870` |
| TIMER, 48 | none | `src/timers.c:74–100`; wire `src/boot_state.c:350–369` |
| GPU, 288 | u32@96=1; @120=0x200; @124=0xc00; @128=0x10; @132=0x100; @216=@220=0xffffffff; @280=0x200 | `src/gpu.c:3798–3893,7836–7873` |
| DMA, 253 | u32@84=0x07654321 | `src/dma.c:1338–1348,1519–1589` |
| MDEC, 340 | u32@0=2; byte@62=3; byte@63=4; bytes[68,196)=1; bytes[332,340)=0xff | `src/mdec.c:792–859,1069–1133` |
| SPU, 3316 | none | `src/spu.c:1077–1119,1478–1488,1884–1991` |
| SPUCD, 4 | none (empty queue count) | `src/spu.c:144,504–527` |
| ICACHE, 4096 | each of 1024 LE u32 words is 1 | `src/psx_icache.c:76–80` |
| CDROM, 23744 | byte@1=2; byte@3=31; u32@4757=@4795=0xffffffff; bytes@4876,@4877,@4878=0xff; u32@4883=@4887=1; @4891=32; @4935=0x32464443; @23739=0x33464443 | `src/cdrom.c:313,399–407,1213–1220,2802–2891,3344–3398` |
| SIO, 565 | byte@1=0xff; u16@2=5; u16@34=@36=0xffff; bytes@184,@327,@470=8; bytes[541,553)=0xff; bytes@563=@564=1 | `src/sio.c:32–37,66–88,100–123,340–409,694–698,843–906,2924–3049`; `include/sio.h:13–14,58–69` |

GPU matches NTSC reset including the depth24 explicit skip marker. “Idle” alone
is not sufficient for this exact shape: legitimate later idle GPU states retain
old command counts/buffer bytes. DMA reset excludes all async, GPU linked-list
and delayed work. MDEC has no input/output data, no in-flight command, reset
quant/scale tables, and never-decoded timestamp. SPU is private-disabled reset;
its first catch-up anchors the clock without rendering and emits phase zero.

CDROM is specifically cold initialization with ready mounted disc, no sub-Q
replacement, both speed divisors 1 and budget 32. SIO is cold BSS plus init with
two players and cycle pacing, neither arbitrary soft reset nor a general idle
card transaction. Both templates are suitable **only for source-supported parser
fixtures**. Their exact byte matches do not establish source media, card contents,
host settings, omitted device fields, or reachability alongside the title state.

## Core scalar/checkpoint checks

- Core wire sizes/order/header: `include/boot_state.h:42–128` and
  `src/boot_state.c:121–126,322–369,406–571,628–884`.
- 2 MiB dirty bitmap = 512 pages / 32 = 16 LE words:
  `src/memory.c:235–243,836–851`.
- CPU timing fields @41 read_absorb_which (0..31), @42 read_fudge (0..32),
  @43 ld_which_t (0..32), u32@44 ld_absorb (accepted only 0..255). Check both
  u32 remaining durations against UINT64_MAX-clock:
  `src/boot_state.c:536–557,788–805`, `include/psx_cyc.h:203–206,240–245`.
- Local checkpoint facts: `../sfc-owned-lethal-trial/cleanup_guard.cpp:72–130,
  250–263` and `prepare_lethal_source.py:109–110,141–179` relative to `public/`.
  Shape equality is not the causal checks in that live guard. VM stack prefix
  history is deliberately not claimed reconstructed.

## Source findings that remain outside this implementation

Existing validators check only lengths for GPU/SPU/DMA/SIO and various core
sections. This module never invokes them. The exact templates reject negative
voice sample indexes, invalid sample banks, GPU parser counters, DMA LL phase/
index corruption, SIO FIFO indexes and CD prefix counters before any mutation.
It does not make those old validators correct for their general input domain.

MDEC's existing reader still calls both allocation helpers even for counts zero
(`src/mdec.c:1212–1213`). DIRTY conversion and big-endian VRAM staging also allocate
in apply (`src/boot_state.c:727–781`). These remain required future detached-resource
work on the selected accepted restore path, not a demand to repair every loader.

The CD pending/live 2x2 volume matrices (`src/cdrom.c:1229–1230`) are guest-written
at `2961–2989`, affect output at `1232–1244,1426,1839`, and are not emitted by
`3344–3398`. Neither an empty CD queue nor a reset-shaped controller wire proves
those values. Explicit persistence/exclusion and identity rules are necessary
before claiming complete restore. SIO multitap state/layout is also excluded.

## Extension stages, intentionally not implemented

1. Use exact source-selected capture evidence to establish whether the proposed
   post-return PC can be captured and resumed with all CPU/native locals materialized.
2. Broaden **one** device domain at a time using shared pure parsers, complete
   field domains and cross-field relationships. Add rejected and legal fixtures,
   plus an independent acceptance oracle. New semantics require a new domain and
   implementation identity. Unknown/unsupported values remain errors.
3. Own immutable whole-bundle bytes and build all fallible detached resources.
   Validate staged CPU/RAM/title/device relationships and omitted mutable state.
4. Only a separate non-failing, callback-free commit under current-boundary
   exclusion can make a restore atomic. Do not feed a candidate directly to the
   old loader or rely on reserialize-and-rollback after partial application.
