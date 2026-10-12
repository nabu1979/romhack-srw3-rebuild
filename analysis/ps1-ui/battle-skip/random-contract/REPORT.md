# Fixed OpenBIOS shared-random observer contract

## Result and scope

The approved original EXE and fixed OpenBIOS provide one observable shared rand state at physical RAM `00008464` (cached alias `80008464`). The game reseeds it from a changing SDK callback counter. A matching final seed does **not** establish an equal draw history: reseeding can hide extra or missing draws.

This inspection used original bytes and existing captures. It did not run another combat, patch the game, edit original media/saves, install software, or write a repository/Drive. One separately approved fixed-Redux host-only LuaJIT process ran arithmetic checks with guest cycles **0 → 0** and no `-run`, media or BIOS argument.

## Fixed identity and address gates

- Original EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- OpenBIOS SHA-256: `23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f`
- Redux changeset: `9272f4405b38affe1cf0a866691f43e628cb4a99`
- Game rand stub `8010A7F0`: tail jump to BIOS A0, selector `2F` set in the jump delay slot.
- Game srand stub `8010A800`: same vector, selector `30`.
- Saved original RAM A0 vector goes to `00002990`, dispatcher table base `00000200`; slot `000002BC` → `BFC062FC` rand, `000002C0` → `BFC06328` srand. RA is preserved along this dispatch, so the rand return owner is the original game caller's RA.
- rand reads physical `00008464`, stores the new 32-bit state at PC `BFC06318`, then at `BFC0631C` the store has executed. `BFC06320` is JR RA; its delay slot `BFC06324` masks v0. Read the final v0 at saved RA, **not** at the JR.
- srand enters `BFC06328`; `BFC0632C` is JR RA and its delay slot `BFC06330` stores a0 to the same state. A hook at `BFC06334` is **not** its post-store point. Its saved RA is the post-delay return point. No meaningful srand return value is asserted.

The exact unsigned model is state' = (state × 1103515245 + 12345) mod 2^32, v0 = (state' >> 16) & 32767. Signed MULT produces the same low 32 bits. `static-evidence.json` includes address-region hashes and 23 direct JAL rand candidates; that scan is not proof that every candidate runs.

## Seed mutation paths relevant to the restored combat

`80068FEC` is the one direct JAL to the srand stub in this original image. It supplies `*8013C020`. The branch at `80068FDC` skips the call when `80155800 & 0x20` is nonzero.

`8013C020` is filled at `80068AE8` from `800FCE70(-1)`; initialization also fills it at `800696C4`. The negative-argument path at `800FCED4` returns `*80125550`. That SDK callback counter is incremented at `800FD7C4` by callback `800FD798`, and zeroed at `800FD764` by initialization `800FD740`. This report does not claim that its timing is universally identical to GPU Vsync or that initialization runs during the observed battle.

All 18 pre-existing initial/final captures from battle23 through battle31 have BIOS state equal to the game seed-source slot. `existing-snapshot-values.json` contains only the 18 source input hashes, equality count and observed range; snapshots alone cannot count intervening draws.

## Ordinary input timing and difference classification

During the saved original prompt wait, before the first controller press, the observation records 30 prompt-input entries and 30 srand entries with 30 distinct seed arguments, advancing by one between recorded entries. There are no recorded rand calls in that waiting interval. All those reseed entries have `80155800 & 0x20 == 0`, consistent with the original branch/call above. This is an aggregate observation of seed progression before player input, not an alternative-timing experiment.

The original code therefore supports the inference that waiting longer before a normal-play input can change which SDK-counter-derived seed is available to later rand calls. No new input-timing comparison was run, and this does not assert that every input delay necessarily changes every later random result. It establishes that counter-derived reseeding is an existing game behavior, rather than a new RNG mechanism introduced by skipping.

The UI-skip investigation preserves that original counter → seed-source → srand mechanism, alongside the current battle's calculation/results and ordered random calls. It introduces no separate stream, seed freezing, compensation or reseed correction. Exact future-seed identity was not requested, and this report does not claim that the user explicitly approved a particular future-seed difference.

Classify comparison results separately:

- Current-battle correctness: preserve calculation/results, recorded draw count/order, return owners and required returned values. Extra or missing calls, changed current outcomes, and unaccounted writers remain discrepancies to investigate.
- Existing timing effect: a shorter display interval can reach the semantic return with a different SDK counter and hence different counter-derived reseed. Classify this as timing-associated only when the original reseeding path is unchanged and the observed boundaries support that explanation. An arbitrary seed mismatch is not automatically explained away.
- Strict mutation identity: retain the full draw/reseed comparison as a diagnostic of exact execution-history equality. Failure of exact reseed-sequence or terminal-seed identity alone is not a mandatory UI-skip product rejection. The incomplete write/post-srand coverage of the saved observation remains a stated limitation.

## Existing original combat: independently checked recorded calls

The saved original prompt-to-first-outer-return observation records 8 rand entry/return pairs and 1,301 srand entries. Every recorded rand was checked against the exact integer model, together with the ordered seed-boundary chain treating each recorded srand argument as its predicted next state. All checks passed.

- Phase totals: calculation 4 draws; result-script 4 draws.
- Return-owner totals: `800982F4` × 2, `8007CBC8` × 1, `800981C8` × 1, `800D3B58` × 4.
- Individual frame/call sequences, state transitions and returned-value rows remain private and are not part of the public deliverable.

These are counts for this one original execution. They are not universal per-battle counts. The trace has no BIOS state-write watch or direct post-srand hook. Consequently, the boundary-chain consistency does not prove the absence of a hidden writer or transient extra activity between hooks, and it must not be promoted to complete mutation coverage. See `measured-runtime-evidence.json` and its input hash.

## Observer completeness and comparison diagnostics

1. Pin EXE, BIOS, Redux and restored snapshot identities. Gate the restored A0 vector/dispatcher, table entries and instruction-region hashes before starting. Arm after restoration and before guest continuation, then check the starting seed, seed-source and SDK counter. Stop at the same verified semantic outer-return boundary in both runs, not an arbitrary equal frame count.
2. Hook **actual BIOS rand entry**, not only the game stub. Log a global event sequence, rand ordinal, PC, saved RA, SP, cycle, frame, old state, semantic VM/battle phase. Stub hooks may annotate ownership but cannot be the completeness counter. Retain unknown RA owners rather than dropping them.
3. Watch physical state `00008464` for all overlapping writes, with normalized RAM aliases. Record address, width, cause, actual PC and old state. Require exactly one known rand store or srand store per completed call. Any foreign owner, DMA/host write, partial-width write or unclassified mutation invalidates strict equivalence until accounted for. A snapshot restore starts a new window, not an ordinary RNG mutation.
4. On rand store `BFC06318`, match the active entry, record v0 as proposed new state and validate the effective store address. At `BFC0631C`, read and verify committed state. At the saved RA, after the mask delay slot, match RA/SP context, check v0 and read final state. Use token/stack-aware return matching; a repeated static RA may belong to many different calls. Reentry, interrupts, lost callbacks, or a nonempty pending-call/store set at the end must be explicitly handled or fail closed.
5. Hook srand entry and its state write at `BFC06330`. Read committed state at saved RA, after the JR delay slot, and require equality to captured a0. Independently count entries, writes and completions. At `80068FEC`, record `80155800`, `8013C020`, `80125550`; observe their writes if their order/timing matters to the candidate. Record the skip branch or phase to distinguish a deliberately skipped call from a missing observer event.
6. Keep a mutation-ordered journal containing every draw and reseed, not just final state or totals. Verify all transitions, returns and writer/entry/return counts; require no observer faults or pending operations. Preserve a raw private event log and publish only minimal scalar results/hashes.
7. Compare ordered draw owners, before/after states and returns, plus the full reseed/mutation sequence. `compare_journals.py` reports this strict diagnostic and refuses unverified coverage; it does not decide UI-skip acceptance. Synthetic tests prove that an extra or missing draw followed by the same reseed is detected despite identical final seeds.
8. A shorter animation can change callback-counter-derived reseeds even when current-battle draws are preserved. Report that difference under the classification above. Preserve the existing counter-based reseeding behavior; do not add seed compensation or separate streams. Exact future-seed identity is a diagnostic property, not an added mandatory requirement for the requested time-saving UI skip.

The existing Redux interpreter/debugger reports Exec and CPU-write breakpoints before the selected instruction. The fixed source also normalizes breakpoint aliases. Integration must still retain a successful probe of callback timing and store/return ownership for the actual observer; source inspection and arithmetic tests alone are not a combat-runtime test.

## Arithmetic and verification

`random_math.lua` multiplies 16-bit parts using explicit floating-point operands. It never computes the potentially >53-bit full seed×multiplier in a Lua number. Its largest intermediate is below 2^32, so the required integers are exactly represented as doubles.

The fixed Redux LuaJIT `2.1.1785598229` passed 2,056 positive seeds, including 0, FFFFFFFF and 80000000, and six invalid-input cases. AppRun/math hashes were unchanged; `luajit-validation.json` records 0 → 0 guest cycles. Eight Python tests previously passed normally and with `-O`: identity/dispatcher mutation rejection, exact model, malformed journal rejection, and draw insertion/deletion hidden by reseed. The historical Lua5.4 host test used a pre-existing system library twice before the later instruction to switch to fixed Redux; it installed or fetched nothing, had no guest execution, and is disabled by default. Its package provenance was not established. The fixed LuaJIT result supersedes that runtime evidence.

Reproduce static gates with `python inspect_random.py EXE BIOS RESTORED_RAM --output evidence.json`. The supplied files remain read-only. `check_existing_trace.py` reads an existing trace only and emits aggregate evidence by default. Its optional `--private-details` output is restricted to a private directory and is excluded from publication. These utilities do not launch an emulator. The separately recorded fixed host-only process is not automatically repeated by these commands.

## Primary sources

- [Redux fixed submodule mapping](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/.gitmodules): src/mips is pcsx-redux/nugget, pinned by the Redux tree at `7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30`.
- [Pinned OpenBIOS rand/srand source](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/libcmisc.c): corroborates state ownership and formula; the supplied fixed BIOS bytes establish numeric addresses.
- [Pinned debugger implementation](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.cc): instruction-associated Exec/write checks and alias normalization.
- [Pinned Lua breakpoint bridge](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxlua.cc): callbacks and exception behavior. A callback exception may delete a breakpoint, so treat any error as a failed observer run rather than silently continuing.

Public material contains original inspection/helper source, addresses, scalar observations, hashes and this contract. No original game/BIOS bytes, dump, snapshot, media, save, raw trace or private source file is included.
