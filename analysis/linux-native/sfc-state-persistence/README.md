# SFC combat state persistence: source-grounded integration plan

Status: design only. 2026-10-18. Reviewed psxrecomp commit `53a057f548cd1f93f1b4d8300caaeded72f4160d` and the new pure `sfc-resolution-kernel` interface. No runtime source was edited, no game was executed or observed, no personal save was read or written, and no old Redux process was invoked for this work.

## Decision and coverage

Use different lifecycle rules for whole-machine snapshots, ordinary campaign saves, and the next-boot seed. They are not three containers for the same state.

1. **Savestate/rewind:** add a small title-owned section to the existing `boot_state` stream for the current RNG ring, pointer and complete exchange transaction. Prefer this for host-owned SFC state. MODMEM is an alternative only with fixed allocation and pre-apply semantic validation.
2. **Ordinary slot/suspend save/load:** preserve the existing raw `.mcd` game-progress route. The reviewed original SFC save payloads omit the ring and pointer; their load wrappers retain the current boot stream. Per-slot RNG restoration would add behavior absent from that source and is not a requirement for SFC faithfulness.
3. **Boot-seed persistence:** independently maintain a product-defined next-boot seed lifecycle. A first-use platform seed feeding the reviewed SFC initialization formula is an approved implementation decision for this project. No concrete seed, entropy API, persistence schedule or timing approximation is selected by this document.

The correction is grounded in [the supplemental static RNG/save lifecycle review](../sfc-seed-contract/save-lifecycle.md) and its [span/hash evidence](../sfc-seed-contract/save-lifecycle-evidence.json). That review establishes the bounded normal/suspend loader behavior, not that all later scripts are RNG-neutral. It supersedes this document's earlier proposal to require a saved ring paired to each ordinary slot.

These remain proposed runtime integrations. The explicit-input C++ reset component and standalone RNG wire codec now exist; neither is live-connected. A source-exact hardware foreground-loop cadence is not a release requirement when the Linux product policy deliberately differs, but any approximation must be named and tested as such.

| Surface | Existing source route | Intended RNG semantics | Work still required |
| --- | --- | --- | --- |
| Savestate | `savestate_poll` → `boot_state_save/load` | Restore exact captured ring and transaction | State owner, section/arena validation and compatible resume boundary |
| Rewind | `do_capture/do_load` → raw `boot_state` buffers | Restore exact captured ring and transaction | Same owner/validation and exchange safe points |
| Ordinary game save | guest SIO bytes → sector write/flush → `.mcd` | Save game progress; do not add an implicit per-slot ring snapshot | Verify progress compatibility and keep active exchange lifecycle safe |
| Ordinary game load | game reads and validates card data | Retain the initialized current boot stream at the reviewed equivalent load boundary | Do not reseed/rewind on slot selection; verify title-specific cleanup and later scripts separately |
| Cold start/reset | New Linux owner initializes once for the chosen boot lifecycle | Use approved first-use platform seed or persisted next-boot seed through SFC formula | Implement entropy acquisition, seed storage, failure policy and documented advancement cadence |
| Existing PS1 save import | Existing raw card sectors supply guest progress | No ring can or needs to be recovered from the slot; use the current initialized boot stream | Validate progress/gameplay mapping independently; preserve original card bytes |
| Program update | Raw `.mcd` and durable product state kept outside update overwrite set | Preserve progress and boot-seed metadata; `.pst` remains build-gated | Stable schemas, explicit migration and safe update packaging |

## 1. What the pinned source actually does

### Whole-machine snapshots

- `runtime/src/boot_state.c:406–447`: one serializer writes disk and memory snapshots. The header includes codegen identity, ABI, execution/layout cookie, and section count. Allocated MODMEM is emitted beside RAM and scratchpad.
- `runtime/src/boot_state.c:590–623`: compressed and raw buffer writers share `boot_state_save_to`; rewind does not need an independent SFC serializer.
- `runtime/src/boot_state.c:998–1129`: loading first frames, inflates and validates all sections, checks required sections, then applies them. Validation of new state must happen in pass 1, before CPU/RAM mutation.
- `runtime/src/boot_state.c:921–995`: header compatibility checks include BIOS, entry PC, codegen hash, ABI tag, codegen-version/implementation key and layout/execution cookie. Header-only acceptance is not semantic payload validation.
- `runtime/include/boot_state.h:42–90`: current writer version is 9, minimum readable version 7. Unknown section tags are skipped. Therefore adding an indispensable section without a version/profile gate allows an older reader to omit required gameplay state.
- `runtime/src/boot_state.c:1099–1108`: only `BS_SEC_GAME_START` currently has explicit duplicate rejection; a new critical title section must add its own uniqueness rule. A required bit alone does not reject duplicates.
- `runtime/src/psx_rewind.c:499–556`: capture calls `boot_state_save_buffer_raw`; load calls `boot_state_load_buffer`, then validates the resumed PC, resynchronizes clocks/interrupts and resumes via the scheduler.

The existing loader intends malformed-payload rejection before mutation. It is not a general crash-atomic or allocation-failure rollback framework. For example, MODMEM read can allocate a render-pass journal after validation (`memory.c:91–106`, `1887–1907`), and dirty-bitmap application allocates during pass 2 (`boot_state.c:748–781`). A new title section must not add another fallible commit step. Claims of total-machine atomicity under every allocation failure require a broader audit.

### MODMEM is useful but not self-describing title state

- `runtime/src/memory.c:55–77`: the wire is a 16-byte LE envelope followed by allocated CPU arena bytes and GPU-DMA arena bytes.
- `runtime/src/memory.c:80–88`: validation checks only exact snapshot size, envelope version, GPU aperture base, and equality of allocation byte counts.
- `runtime/src/memory.c:60–64`: layout cookie depends on aperture revision and allocated sizes. Two different layouts/semantics with the same totals are not distinguished; the cookie is explicitly non-cryptographic.
- `runtime/src/memory.c:113–122`: allocations are zero-filled and return a guest address. Zero-filled storage is not a source-authorized RNG initializer.
- `runtime/include/mod_memory.h:79–87`: allocations are fixed during activation; snapshots store bytes, not host pointers.

A valid outer MODMEM envelope can currently contain an odd/out-of-range SFC pointer, unknown profile, inconsistent transaction phase, or a stale same-size layout. Rejecting those only when the next combat executes would leave the already restored machine semantically invalid. Reject them in pass 1 instead.

### Existing safe-point machinery

- `runtime/src/savestate.c:886–900`: save/load polling first returns while a mod function-entry callback is active; capture also requires `psx_irq_resume_context_snapshot_safe_at` and a dispatchable resume PC.
- `runtime/src/interrupts.c:651–697`: the shared snapshot-safe function excludes mod callbacks and nested native host-call scopes, then checks interpreter resume conditions. `psx_rewind.c:510–512` calls it too. Rewind capture therefore already inherits these exclusions.
- `runtime/include/mod_plugins.h:92–94`: nested guest calls can retain host registers, so snapshots must wait for the callback context to return.
- `runtime/tests/test_host_snapshot_guard.c`: synthetic tests cover host-call depth and interpreter continuation guards.

An SFC adapter must participate in these existing scopes. A native C++ stack frame, pointer, or local `Result` object is not resumable simply because a guest PC was stored. Also audit load entry paths: rewind's `do_load` does not itself call the snapshot-safe predicate, and raw `boot_state_load_buffer` is callable by more than the ordinary UI. No claim is made here that all load callers already exclude every new adapter phase.

### Ordinary memory-card saves are a separate subsystem

- `runtime/src/memcard.c:24–33`: each card owns a separate 128 KiB image, filepath, present flag and dirty flag.
- `runtime/src/memcard.c:224–240`: sector read/write copies exactly 128 bytes; a write marks that card dirty.
- `runtime/src/sio.c:1901–1937`: after a valid write checksum, SIO calls `memcard_write_sector` and `memcard_flush`, and reports `0x47` (Good). It does not inspect a write return value or durable flush result.
- `runtime/src/memcard.c:243–257`: flush opens the bound file with `"wb"`, writes the whole 128 KiB image, checks write/fflush/fclose, and clears dirty only on success. It returns `void`, performs no temporary-file replace or `fsync`, and offers no whole-game-save transaction notification.
- `runtime/src/memcard.c:120–165`, `294–387`: initialization, raw import, rebind and reload operate on the card images. Optional progress-associated metadata must handle those identity changes explicitly; the current boot RNG is not card-associated and must not be reset just because a card was rebound.
- `runtime/src/sio.c:2970–2979`: the SIO snapshot includes protocol state and 128-byte transfer buffers. It does **not** include the full `cards[]` images from memcard.c. No card-image section is emitted by the reviewed `boot_state_save_to`.

Consequences: restoring a savestate/rewind does not currently restore already flushed card files or the full in-memory card images. Restoring RNG/exchange state must not pretend to undo those external writes. This is separate from ordinary SFC load semantics: the reviewed ordinary loaders retain the running ring, so the absence of a per-slot ring in `.mcd` is not itself a faithfulness gap.

## 2. One explicit title-state ownership contract

Keep the pure arithmetic kernel unchanged. Add a separate runtime-owned state object with one authoritative copy, owned and modified on the emulation thread. No duplicated static RNG in different hooks, and no process-global ring surviving a game/session reset accidentally.

Its logical content must cover:

- Exact gameplay/rules profile, title identity, ID-mapping/data-schema revision and RNG algorithm revision.
- An explicit initialization state/provenance. `uninitialized` is a non-playable state for SFC combat, not a seed value. Initialize through the approved boot/reset product lifecycle; an ordinary slot load does not itself reset or replace an already initialized stream.
- The initialized RNG ring: exactly 64 unsigned 16-bit words and an even byte pointer in `[0,126]`. Keep the external pointer wide until validated.
- The exchange transaction state described below, including enough identity to distinguish repeated evaluations from a genuinely new exchange.
- The logical next-boot seed state, if owned by this component, distinct from the active ring. Its advancement/checkpoint policy must be explicit; ordinary slot selection does not select a different ring or next-boot seed.
- Optional progress-extension or boot-metadata identity only where the implementation actually needs it, represented as data rather than a host path/pointer. Do not require a slot association for the current RNG ring.

Do not persist native struct bytes. `std::optional`, `bool`, enum storage layout, padding, host pointers and container capacities are implementation details. Use explicit little-endian scalars, fixed-size arrays, bounded lengths and defined presence/phase tags. Unused/reserved bytes are zero on encode and rejected when nonzero on decode. Decode to a temporary and publish only after full validation.

The standalone [RNG wire codec](../sfc-rng-wire/README.md) and explicit-input [C++ reset interface](../sfc-seed-contract/reset_seed.hpp) now exist. The former encodes algorithm state; the latter computes the reviewed reset formula from a caller-supplied seed and tables. Neither establishes live initialization, transaction ownership, durable seed storage or correct runtime resume behavior. An all-zero ring is not structurally invalid unless a source-backed rule says so; silently replacing it would introduce an unauthorized policy.

### Exchange transaction states and validation

This is a persistence contract, not a decision about live PS1 commit ownership. That ownership still requires the title adapter's exact caller/continuation evidence.

The preferred first integration is a bounded non-yielding prepare/commit operation that remains inside the existing host-call snapshot exclusion scope. It validates every input, computes on copies, and publishes RNG plus result-record changes at one documented emulation-thread commit boundary. A failed validation publishes neither. No game call, event pump, callback or save can observe half the publish.

If a prepared or committed exchange genuinely spans resumable guest boundaries, serialize it explicitly. A candidate wire needs:

- Phase: idle, prepared-unpublished, or committed-awaiting-known-continuation. Accept only phases whose resume contract has actually been implemented.
- Exchange identity/generation and participant/action/result-slot identity with validated guest-relative addresses or indices. A guest PC or result pointer by itself is not a unique exchange ID.
- For a resumable prepared phase: validated input, pre-draw ring and computed candidate ring/result, or an equivalently complete representation whose consistency can be verified without live mutation.
- For a committed phase: the committed result and one-shot continuation/commit token, so reload cannot redraw RNG or commit HP/result effects twice.
- Exact presence bits and draw counts, matching phase and result shape. The kernel currently draws one or two words per resolution; skipped critical draws must remain absent, not fabricated.

Pass-1 validation must also check the staged RAM/CPU sections where a transaction refers to guest records. Do not validate references against the pre-load live RAM. This requires a bundle-level pre-apply check after all sections are collected if cross-section relationships matter. No callbacks or mutable caches may be touched during validation.

If that complete resume state is not available, defer a snapshot until the existing guest-safe exchange boundary. Do not serialize a partial transaction and label it resumable. A snapshot written at a safe guest point does not imply that native and reference paths reach the same PC with canonical register/timing state.

## 3. Recommended savestate/rewind integration: owned section

For host-owned state, a dedicated title-state section is preferable to using the guest Expansion-1 arena only as an accidental snapshot container. It needs a narrow runtime bridge, not a second save system.

Proposed seams (names illustrative, not existing APIs):

- Fixed activation-time title-state provider: enabled/identity, encoded size/write, non-mutating validate/decode, non-failing restore commit, and snapshot-safety query.
- The owner and codecs live with the SRW3 adapter; `boot_state` sees only the provider interface. Default provider is disabled for all other titles.
- Register before any boot snapshot is checked or captured. Do not change registration/layout mid-session.

Exact integration sites:

1. `runtime/include/boot_state.h` section enum: allocate one unique title-state tag. `0x16` is unused at this pin, but reserve it only when implementing the patch. Keep it below 32 if using the current required/seen bitmask.
2. `boot_state_save_to` (`boot_state.c:406–447`): include enabled section in count and write the encoded owner snapshot. Collect the title payload once at the same safe logical point as RAM; reject/defer before writing if the owner is busy or invalid. Do not allow a late writer callback to seed or advance RNG.
3. `validate_section` (`853–880`): validate title wire without mutation. After framing all sections, reject missing/duplicate critical title sections and do any needed staged CPU/RAM/title cross-checks before pass 2.
4. `apply_section` (`628–835`): assign a previously validated, already allocated decoded state. No I/O, new allocation, RNG initialization, game callbacks or guest continuation here.
5. Header gates (`boot_state_check_buffer`) and build configuration: use an explicit title implementation/rules compatibility key. The existing `PSX_SAVESTATE_IMPL_TAG` contributes to `codegen_ver`; it is separate from the inner title wire version.
6. Protect old readers: advance the emitted PST version for SFC-state-bearing snapshots (for example, a coordinated v10 extension), or use an equivalently guaranteed old-reader rejection gate. Relying on the unknown tag alone is unsafe. Keep non-SFC writer behavior unchanged where possible. An enabled SFC reader must not accept a same-profile blob with its critical section missing.
7. Gate all supported capture/load callers consistently, including rewind and any raw-buffer users. Test the shared serializer rather than adding a separate rewind state copy.

Do not remove existing header checks to make a state from a different build appear compatible. Portable LE wire prevents host-layout mistakes; it does not promise cross-build PC/codegen compatibility. Cross-build ordinary saves and cross-build whole-machine snapshots have different migration requirements.

### If MODMEM is selected instead

A smaller code diff can use one deterministic fixed allocation for a canonical inner title wire. That is acceptable only with all of the following:

- Allocate the exact block at activation before header checks/captures. Fixed size and order are part of the activation ABI; never allocate on first combat or during restore.
- Keep a pinned owner identifier, wire version, rules/map identity and explicit initialization state in the block. The total-size cookie is insufficient.
- Add a registration-based per-owner validator or a title-level bundle validator. Pass it the staged MODMEM bytes/range during pass 1, and bound-check range arithmetic before reading. Do not make the generic memory subsystem interpret SRW3 fields itself.
- Reject duplicate MODMEM when it contains the authoritative critical owner. Reject a missing owner block even if an unrelated arena makes the outer MODMEM present.
- Ensure the title's runtime authority is the restored arena, or explicitly rebuild a host cache only after successful restore. Never retain a stale separate host RNG.
- Respect the render-pass journal path. Ordinary title-state restoration must not newly fail in pass 2 due to journal allocation; either prove that path is outside an active render pass or stage resources before any machine mutation. Do not disable the existing render-pass rollback behavior globally.
- Add an implementation/profile gate so old binaries cannot accept same-sized but differently interpreted state.

This does not change the raw ordinary-card payload. MODMEM is not copied to `.mcd` by any of these functions, and the reviewed SFC ordinary-save semantics do not require a per-slot ring copy. Boot-seed storage, if implemented outside `.pst`, is a separate path.

## 4. Ordinary saves and boot-seed persistence are separate

### Source-backed ordinary-load behavior

The [lifecycle supplement](../sfc-seed-contract/save-lifecycle.md) reviews these original SFC operations:

- Three normal slots: writer `$00:B0F8`, reader `$00:B141`; 757-byte payload from WRAM `$1000..12F4`.
- Larger suspend/resume family: writer `$00:B07F`, reader `$00:B0A9`; 3,334-byte payload from WRAM `$1000..1D05`.
- Validating load wrappers at `$01:F1F0` and `$01:E781` call the respective loaders without calling the reset initializer.

Neither WRAM interval includes the ring at `$1F00..1F7F` or pointer at `$0083..0084`; the SRAM payloads also exclude seed `$70:0030..0031`. Thus, at those reviewed boundaries, same-process ordinary load keeps the current boot stream. Loading after a reset uses that boot's newly prepared stream, not a ring recovered from the selected slot. Later script draws/writes are outside the supplement's bounded proof.

The Linux equivalent should therefore not restore a ring, roll back draw count, or reseed simply because an ordinary save slot was loaded. Repeated ordinary loads may have different subsequent random outcomes if the running stream has advanced between them. This is distinct from repeating a whole-savestate/rewind restore, which must reproduce the captured RNG state.

A pending exchange token is also not an ordinary campaign-save field. The adapter must establish that an ordinary load cannot resume a stale host transaction; any required cleanup belongs at a verified title load boundary. Do not invent a per-slot transaction restore to solve that lifecycle issue. The precise PS1 guest hook and any later load-script effects still require title-specific integration evidence; generic card I/O alone does not identify them.

### Preserve the raw card

Keep the existing `.mcd` representation for original game progress. Do not append bytes, overwrite supposed padding/free sectors, repurpose a game field, or insert a second card file without a verified format contract. The loader reads exactly `MEMCARD_SIZE`, and a file tail could be ignored then dropped on a full-image flush.

Existing PS1 saves do not contain the new SFC ring, but **that absence does not make them unusable or require per-slot RNG migration**. Once the current boot stream is initialized under the product policy, ordinary progress loading uses that stream. Other PS1-to-SFC progress, units, flags or gameplay mapping requirements remain separate and are not resolved by this document.

### Next-boot seed: approved product choice, explicit timing

The project permits a reasonable platform-derived first seed followed by persistent seed evolution and the reviewed SFC initialization formula. The pure reset component still receives an explicit chosen seed and authenticated table inputs; it does not acquire entropy or perform I/O.

Keep three concepts distinct:

1. The seed input used to initialize this boot.
2. The live 64-word ring and pointer advanced by RNG draws during this boot.
3. The evolving seed intended for a future reset/boot.

The original foreground loop at `$00:804B` repeatedly increments the 16-bit SRAM seed, wrapping modulo 65,536. The supplement shows an immediate-loop path without a frame wait. It is **not** one increment per VBlank, and this loop does not itself step the live ring. The reset warmup also returns a seed-word result; the original invalid-SRAM validator runs after initialization and can then clear that seed without rebuilding the ring.

The Linux implementation may choose a simpler cadence or checkpoint policy instead of reproducing that exact hardware sequence. Document the chosen cadence, units, reset/exit/crash behavior and its departure from the original free-running foreground loop. Do not label a once-per-frame timer as the original algorithm, silently step the live ring on those ticks, or infer a zero first seed from invalid SRAM handling. This document chooses no concrete seed value and makes no new gameplay/balance decision.

A minimal durable boot record can hold format/schema identity, rules/table provenance, the next-boot seed and any metadata necessary to apply the chosen cadence consistently. It is session/product state, not per-slot RNG state. First-use entropy failure, corrupt/unknown boot metadata and persistence failure need explicit handling; never silently repair a malformed record with zero or allocator contents. On a valid subsequent boot, feed the persisted value through the explicit reset formula exactly as the product lifecycle specifies.

Whether restart-after-crash resumes the running ring rather than starting a new boot is a separate replay/recovery product feature. Do not introduce it implicitly by saving a ring beside ordinary slots.

### Optional companion metadata and durability

A separate companion file is a candidate only if durable boot-seed state or genuine progress extensions need storage beyond the raw card. It is not a default per-slot ring store, and normal slot load must not consult it to rewind the live ring. A session-global boot record need not be paired atomically with every card-sector write merely because both live under the saves directory.

If future progress-extension metadata must correspond to a particular game save, identify the title's logical snapshot/success/load boundaries and bind that metadata to the exact progress generation. In that optional case, two file renames are not an atomic pair: use a recoverable journal or generation/manifest scheme, preserve the previous usable generation, and reject mismatched pairs. Do not impose that machinery on the current ring merely for SFC faithfulness.

Exact existing runtime seams relevant to durability or optional metadata remain:

- `memcard_write_sector` records 128-byte card changes; one sector is not a complete logical game save.
- `memcard_flush` currently has no success return, atomic replacement or fsync. A future durability improvement can introduce a status-returning API, checked temporary writes, file/directory durability and atomic replacement without altering card contents. This is separate from RNG semantics.
- `sio.c:1910–1913` reports Good without checking durable success; it is not a whole-save commit notification.
- `memcard_init_slots`, `memcard_reload_bound`, `memcard_import_raw` and rebind functions need explicit handling only for metadata whose identity actually depends on the card. Card selection/rebind alone must not select a per-slot RNG or cause an unplanned boot reset.

These functions identify the low-level integration points, but not a precise PS1 logical-save/load guest PC. No such PC is invented here.

### Rewind interaction

Whole-savestate/rewind restores the live ring, pointer and complete transaction together. If the next-boot seed/cadence state is part of the modeled title state, capture its logical value as well; define separately when it is checkpointed to durable product storage. Restoring a `.pst` must not silently overwrite a card or boot record as a file-I/O side effect.

Already flushed card images remain external at this pin. After rewind, an ordinary save writes rewound game progress through the normal card route; it does not need to create a per-slot ring snapshot. A later ordinary load retains the then-current boot stream, including whatever legitimate draws occurred after rewind. Full external-card rollback remains a separate feature.

## 5. Compatibility and migration matrix

- **Same compatible SFC `.pst` + complete valid state:** restore the exact ring and transaction once; do not initialize again. Restore any modeled logical boot-seed state without silently rewriting external files.
- **Legacy or different-build `.pst`:** retain build/ABI/profile checks. Missing required SFC state cannot be reconstructed from a resume PC. Reject safely without changing the original file or live machine. Ordinary card loading remains a separate route.
- **Old raw PS1 `.mcd` without SFC metadata:** preserve the card byte-for-byte. Initialize the current boot through the approved product lifecycle if needed, then load progress without trying to recover or rewind a slot ring. Absence of a ring companion is not itself an error.
- **Same-process ordinary normal/suspend load:** retain the current initialized stream at the reviewed equivalent boundary. Validate progress and clean up transaction lifetime as the actual title flow requires; do not reseed solely because a load succeeded.
- **Cold start/reset followed by ordinary load:** prepare the new boot stream from the selected first-use or persisted next-boot seed, then load progress. Do not use a previously saved slot ring.
- **Known old boot-metadata or optional progress-extension schema:** migrate only through explicit, validated semantics, retaining previous usable files. Boot-global and progress-associated records have different identities.
- **Unknown/corrupt boot metadata:** do not silently generate a replacement seed or reinterpret unknown fields. Apply the documented initialization/recovery policy; this is independent of whether the card's progress bytes are valid.
- **New program build with unchanged gameplay/save semantics:** preserve raw card and any durable boot metadata under stable schemas; avoid binding ordinary progress to arbitrary executable hashes. Whole-machine `.pst` remains subject to stricter PC/codegen/ABI checks.
- **Card import/rebind or new campaign within the same boot:** do not infer an RNG reset from the action name. Follow the established title/product lifecycle. A true boot reset initializes; a normal load uses the current stream. No new campaign seed or gameplay rule is invented here.

The [C++ reset component](../sfc-seed-contract/reset_seed.hpp) and [RNG wire codec](../sfc-rng-wire/README.md) are reusable arithmetic/serialization pieces, not evidence that this lifecycle or its persistence is implemented.

### Update and installation state ownership

Keep card files, any durable boot-seed record, optional progress companions, recovery metadata, settings and user assets beneath the existing writable state root. Never include a blank card or freshly seeded boot record in the overwrite set of an update. Do not place required title state only in a disposable cache, generated-code directory or version-numbered executable directory.

The pinned `main.cpp` (read directly from the pinned git blob) resolves the default card directory beside the executable (`3647–3652`) and applies `--memcard-dir` while clearing explicit slot paths (`18356–18367`). The current self-authored PortMaster prototype already passes a stable `srw3/saves` path in `payload/SRW3 Prototype.sh:112`. Its `package_tool.py:9–13` allowlist excludes that entire directory, so placing future boot records or optional companion/journal files there fits the existing preservation boundary. Review `memcard_init_slots` separately: a truly missing card path is formatted and created; that cannot be used as a fallback for an unrecognized legacy location.

This is a source-level compatibility plan for the local prototype, not evidence of official PortMaster update/uninstall behavior or device durability. The updater commits per-file replacements; preserving the saves directory does not make a partially updated executable set atomic. Updates must not run concurrently with the game, and recovery/migration must keep previous usable save generations until the replacement is validated. Tests must include boot records and unknown companion files under saves so future allowlist changes cannot accidentally erase them.

## 6. Verification required before claiming completion

These are the integration acceptance tests. This correction ran no codec or game tests. The standalone RNG codec and reset component have their own logs; those do not establish runtime persistence.

### Pure codec and transaction tests

- Exact golden LE bytes; encode/decode round-trip; every even pointer including wrap; wide invalid pointer rejection; exact length and reserved-byte checks; version/profile rejection; unchanged output on any decode error.
- Pure codec/reset modules have no implicit initializer or entropy/I/O side effects. First-use platform entropy belongs to the separate approved lifecycle adapter; valid zero data is not replaced, and 1-draw/2-draw/skipped-critical state survives round-trip.
- Malformed phases/presence bits/identities and candidate-versus-committed inconsistency rejected. Replayed committed token cannot redraw or double-commit.
- Same exchange input from two host architectures yields identical bytes; this verifies the codec, not runtime same-PC equivalence.

### Whole-machine integration tests with synthetic state

- Raw and compressed `boot_state` round-trips contain the owner state; a rewind ring contains the same representation.
- Corrupt semantic payload, odd pointer, unknown profile, missing/duplicate section and wrong title schema rejected before any CPU/RAM/owner change.
- Header rejects old readers/writers appropriately; disabled-title snapshots retain their documented compatibility.
- Snapshot/load while native host context is live is deferred or safely refused; no half-published guest result/RNG pair is captured.
- Each actually supported prepared/committed resume phase restores exactly once; all unsupported phases are refused.
- Test failures during preparation/allocation and the remaining existing pass-2 resource paths rather than claiming universal rollback from the two-pass structure alone.

Useful existing fixtures: `runtime/tests/test_boot_state_handoff.c`, `test_psx_ram_runtime_map.c`, `test_mod_memory_snapshot.c`, `test_host_snapshot_guard.c`, and `test_savestate_title_policy.c`. The comment mentioning `test_boot_state_load_atomic` is not a test file present at this pin; do not report that named suite as run.

### Ordinary-save and boot-lifecycle tests with disposable synthetic cards

- Existing card bytes and unrelated slots preserved; failed/cancelled writes keep the previous usable progress generation.
- Same-process normal/suspend load leaves the ring and pointer unchanged at the reviewed loader boundary; it does not reinitialize or restore a per-slot ring. Test later script draws separately rather than assuming global RNG neutrality.
- Advance the stream between two ordinary loads and verify the second load does not rewind it; contrast with a whole `.pst` restore that must restore the captured stream.
- Save → shutdown → restart → ordinary load uses the newly initialized boot stream under the documented seed policy, without requiring a `.pst` or ring companion.
- First-use entropy injection, persisted-seed reuse, reset formula, selected next-boot advancement cadence, rollover, shutdown/crash checkpoints and corrupt/unknown boot-record handling. Verify any timing approximation is labeled and does not inadvertently step the live ring.
- Multiple slots/cards, bare legacy imports, renamed paths and repeated loads do not silently select another ring or trigger an unplanned boot reset.
- Rewind leaves already flushed card data intact; explicit ordinary save after rewind writes progress; subsequent ordinary load keeps the current stream.
- If optional progress companions are introduced, fault-inject every paired durable step and test mismatched metadata separately from boot-global state.
- Update tests use copies and prove progress/boot-record preservation or explicit schema migration without modifying the user's originals.

End-to-end game execution would be a separate verification step under the currently approved task scope. No title runtime, ordinary-save persistence, crash recovery, migration, or same-PC canonicality has been proven by this read-only design.

## Deliverables

- This plan: `README.md`.
- Source manifest: `sources.json`, with the reviewed pin, relevant source SHA-256 values and exact line ranges.

The pure RNG codec and explicit-input reset implementation are available. Next runtime work is the state-owner/transaction integration and documented boot-seed lifecycle, while preserving ordinary-load current-stream behavior. Per-slot RNG restoration is neither a prerequisite nor a default. End-to-end gameplay, save/update compatibility and same-PC canonicality still require their own verification.
