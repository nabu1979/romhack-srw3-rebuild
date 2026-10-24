# Native MAP numeric display — 8 MiB integration component

`native_display.py` emits MIPS-I words from an existing authored assembler. It does not read/patch media or start an emulator. The final integration uses the approved DuckStation 8 MiB allocation documented below; component checks are not native game execution.

## Interface

`prepare(a0=resident_state*)` validates the category and constructs a bank-local request before D0 is overridden. False preserves the original D0 route. `step(a0=resident_state*)` is called at the authenticated canonical89/05 boundary, after original89/04 and the original shared postlude. Return0 waits without invoking89/05; return1 permits the caller to tail-call original89/05 exactly once; return2 rejects before mutation after an unexpected admission change (caller performs the explicitly documented safe recovery: original commit once, display unavailable); return3 is an active ownership failure and must not execute the commit or roll back foreign state. The caller must preserve and authenticate its token, generation, VM stack/operand, result publication, category/recipient mapping and extension-bank lifetime. The controller uses an ordinary48B o32 stack frame, preserves s0..s5/ra, does not use gp or HI/LO, and exposes explicit load/branch delay slots.

The44B request holds two12B Side records (actor, damage, HP, padding, raw pointer), display/recovery masks, generation/token and a pointer to the original descriptor238B+palette544B payload. The request is internal; its owner field is the resident pointer and its token is a bank-local serial, rejecting wrap. The resident phase/prefix/canonical-operand proof—not these two fields alone—provides ownership. The caller supplies source-authenticated metadata; no encoded game assets are included here.

## Original behavior reused

OriginalMAP roots15B1(gauge),133A(number),16BF(hit-zero), the original renderer callback, queue entry shape, EE90 task reset and FD10/F84C palette helpers. HP, EN, results, rewards and RNG are never written. A full2560B inactive task-pool snapshot,1326B metadata snapshot and original globals are restored after owned descendants retire, then a normal frame elapses before commit is released. No original89/09 wholesale replay or second combat commit is introduced.

## Current approved8MiB build

The user explicitly permits restricting the CHD to a particular emulator and using expanded RAM. Production therefore requires **DuckStation with Enable8MBRAM**. Standard2MiB behavior is not claimed compatible. The loader must verify capability before touching expansion RAM and initialize this state before publishing the hooks.

Full2560B task-pool backup and1326B metadata backup are restored; production contains no compression codec or capacity-based exclusion. Current code is6040B, state4224B and original metadata payload782B. Placement is code80200000, state80204000, payload80206000; owner code/state are separately allocated by the integrator. The emitter asserts its three spans are non-overlapping and entirely inside expansion RAM. Historical2MiB compression experiments are retained only as private research and are not required to reproduce this production component.

Static MIPS-I opcode, explicit load/branch delay-slot and range checks pass. This does not execute native MIPS. Supported classification is no-link ordinary pair andFB/FC/FD single normal/miss/zero/guard/lethal. Linked/substitute, recovery, modifier40, mitigation80/100/180 and unknown categories preserve the original route at prepare. Unexpected pre-lease rejection after the original postlude uses the documented safe recovery (original commit once, display unavailable); active ownership failure does not silently commit. Zero sides request originalSE15 once. The native window hook restores only fixed template length/opcode/XY at the actual builder boundary.

The narrow component review passed. Resident receipt/capability/loader integration and whole-package structural/media verification are documented separately by the core/media integrator, not represented by this component-only report. Actual DuckStation execution remains unverified and user-owned; no emulator was acquired or run. `CHECKPOINT.json` is the latest local state.

## Final integration gate
Focused emitted-MIPS synthetic execution passed: miss-only, pre-lease rejection, positive start/wait, stubbed root retirement, exact 2560-byte pool and 1326-byte metadata restoration, and next-tick commit-ready. Original game calls are ABI stubs: this is **not native game execution**. The caller owns canonical phase/prefix/token freshness; step checks the resident owner pointer, not an independent token receipt. Full source review found no fatal ABI/overlap issue. Production emitter is frozen at SHA-256 `483fd6bf691cc87494ecf7d9735d925317ac91d0df7afa5c54a45775403b6b2b`.
