# SFC combat state persistence: source-grounded integration plan

Status: design only. 2026-10-18. Reviewed psxrecomp commit `53a057f548cd1f93f1b4d8300caaeded72f4160d` and the new pure `sfc-resolution-kernel` interface. No runtime source was edited, no game was executed or observed, no personal save was read or written, and no old Redux process was invoked for this work.

## Decision and coverage

The least-invasive **complete** design is two independent persistence integrations sharing one versioned, semantically validated title-state codec:

1. A small title-owned section in the existing `boot_state` stream for savestates and rewind. Prefer this for host-owned SFC state. Reuse the existing MODMEM section only if the runtime adapter genuinely needs guest-addressable state and adds pre-apply semantic validation.
2. An explicit ordinary-game-save integration, at verified SRW3 logical save/load boundaries, with versioned companion metadata paired to the relevant saved game. Preserve the original raw `.mcd` representation. The runtime's sector-level card functions alone cannot establish the correct logical boundary or produce a coordinated durable save.

These are proposed changes, not implemented coverage. There is no SRW3 title-save serializer/loader hook established by the reviewed runtime sources. There is also no established legacy-PS1-save-to-SFC-RNG initialization rule. Those are release blockers for claiming that the SFC mode preserves ordinary save/continue behavior.

| Surface | Existing source route | Current SFC coverage | Work still required |
| --- | --- | --- | --- |
| Savestate | `savestate_poll` → `boot_state_save/load` | None: the new kernel is not attached | State owner, section/arena integration, validation and compatible resume boundary |
| Rewind | `do_capture/do_load` → raw `boot_state` buffers | None, but the same serializer can carry the state | Same owner/validation, exchange safe points and restore checks |
| Ordinary game save | guest SIO bytes → `memcard_write_sector` → `memcard_flush` → raw `.mcd` | No automatic MODMEM or native-state persistence | Title logical save/load boundary, paired metadata and durable commit handling |
| Existing PS1 save import | game reads existing raw card sectors | Guest progress remains readable by the existing path | Source-backed SFC initialization/migration; never manufacture a ring |
| Program update | `.mcd` remains a raw card; `.pst` headers bind to build keys | Ordinary guest progress and whole-machine states have different compatibility contracts | Stable title-state schema/migrators, packaged companion files, explicit incompatible-state handling |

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
- `runtime/src/memcard.c:120–165`, `294–387`: initialization, raw import, rebind and reload operate on the card images. A companion integration must cover these paths explicitly, not silently retain a prior card's title state.
- `runtime/src/sio.c:2970–2979`: the SIO snapshot includes protocol state and 128-byte transfer buffers. It does **not** include the full `cards[]` images from memcard.c. No card-image section is emitted by the reviewed `boot_state_save_to`.

Consequences: restoring a savestate/rewind does not currently restore already flushed card files or the full in-memory card images. Restoring RNG/exchange state must not pretend to undo those external writes. Rewind and ordinary-save metadata need coherent generation handling at the next explicit game save/load.

## 2. One explicit title-state ownership contract

Keep the pure arithmetic kernel unchanged. Add a separate runtime-owned state object with one authoritative copy, owned and modified on the emulation thread. No duplicated static RNG in different hooks, and no process-global ring surviving a game/session reset accidentally.

Its logical content must cover:

- Exact gameplay/rules profile, title identity, ID-mapping/data-schema revision and RNG algorithm revision.
- An explicit initialization state/provenance. `uninitialized` is a non-playable state for SFC combat, not a seed value. The source-backed boot/reset/continue contract must decide when it transitions to initialized.
- The initialized RNG ring: exactly 64 unsigned 16-bit words and an even byte pointer in `[0,126]`. Keep the external pointer wide until validated.
- The exchange transaction state described below, including enough identity to distinguish repeated evaluations from a genuinely new exchange.
- Where ordinary-save pairing is enabled, a stable logical-save association and generation token, represented as data rather than a host path/pointer. This is not permission to infer an unknown save identity.

Do not persist native struct bytes. `std::optional`, `bool`, enum storage layout, padding, host pointers and container capacities are implementation details. Use explicit little-endian scalars, fixed-size arrays, bounded lengths and defined presence/phase tags. Unused/reserved bytes are zero on encode and rejected when nonzero on decode. Decode to a temporary and publish only after full validation.

The standalone RNG codec can be implemented and tested now. It does not establish initialization, transaction ownership, game-save hooks or correct runtime resume behavior. In particular, an all-zero ring is not structurally invalid unless a source-backed rule says so; silently replacing it would introduce an unauthorized policy.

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

This still adds **zero** ordinary-card coverage. MODMEM is not copied to `.mcd` by any of these functions.

## 4. Ordinary in-game saves: required separate design

### Preserve the raw card

Do not append bytes to a card image, overwrite supposed padding/free sectors, repurpose a game field, or insert a second card file without a verified format contract. The loader reads exactly `MEMCARD_SIZE`, and the title owns allocation/checksum semantics. A file tail could be ignored and then dropped on the next full-image flush.

A companion format alongside the card is the least invasive candidate for preserving normal PS1 save bytes and interoperability. It is not implemented or silently selected by this document. It must be treated as part of an SFC-aware save set; copying a bare `.mcd` cannot carry information that it never contained.

### Need two levels of hooks

Runtime hooks establish sector/file state; title hooks establish gameplay meaning.

Runtime seams that can support the integration:

- `memcard_write_sector`: records which card bytes changed, without guessing that a sector is a complete save.
- `memcard_flush`: add a status-returning atomic flush API while retaining a compatibility wrapper for existing callers if necessary. Use same-directory temporary output, checked writes, file flush/fsync, atomic rename and directory durability appropriate to Linux. Preserve an existing usable generation on failure.
- `memcard_init_slots`, `memcard_reload_bound`, `memcard_import_raw` and rebind functions: validate or invalidate companion association deliberately; do not load metadata merely because the new path is nonempty.
- `sio.c:1910–1913`: propagate or observe actual write/flush status for the new coordinated path. A Good protocol byte is not proof of a durable logical save.

Title seams still to identify by approved static source analysis:

1. The moment SRW3 selects a concrete save slot/record and freezes the gameplay values serialized into it.
2. The point all sectors/checksums of that logical save have been accepted and the game determines success/failure.
3. The point the selected ordinary save has passed the game's validation and is committed to live guest state, before the next SFC RNG consumer.
4. New-game/reset/continue entry distinctions and any auto-save, suspend-save, retry or alternate-slot paths.

There is no honest fixed guest-PC hook to name from generic runtime code alone. Per-sector writes, the first read, a menu transition or process exit are not substitutes. Freeze companion state at the same logical snapshot boundary as guest progress; taking the live ring at the end of a long save can pair a newer RNG state with earlier guest data.

### Companion contents and commit requirements

A companion generation needs the title wire, stable logical-save/slot identity, profile/schema identity, card/record content binding, and the save generation that produced it. Retain prior generations while a new one is pending. Do not key solely on slot number, path, modification time or a process pointer.

A digest detects a mismatch but does not prove logical uniqueness: two saves can have identical guest card bytes and different hidden SFC ring states. Therefore a raw card digest alone cannot always select a generation. Use explicit paired generation metadata in the managed save set and preserve it through copy/export/import. A bare legacy/external `.mcd` with ambiguous or absent companion metadata needs the migration handling below.

Two file renames do not form an atomic pair. Before claiming durable ordinary saves, implement a recoverable paired-generation protocol, for example a write-ahead journal containing the old/new card binding and title state, or a managed generation bundle with an atomically selected manifest. Define startup recovery for every interrupted write stage. Never auto-attach a candidate ring to card bytes that do not match its committed binding.

This protocol must coordinate the existing per-sector flushes with a verified title logical-save scope. A journal written only after the game announces success leaves an interruption window with new guest data and old/no SFC metadata. Conversely, publishing new metadata before the card commit creates the opposite mismatch. No existing function at this pin closes that gap.

On an ordinary game load, validate the companion and its selected-record association before releasing the newly loaded game into SFC combat. Repeated loads restore the same committed ring; they do not consume a draw. On failure, leave files untouched and report that SFC continuation is unavailable, rather than drawing from the previous session's ring.

### Rewind interaction

Rewind restores game/RNG/exchange state but leaves already flushed card generations external. Do not roll those back or overwrite them simply because a `.pst` was loaded. Preserve the active snapshot's association/generation as historical state; the next explicit ordinary save creates a new paired generation from the rewound gameplay state. A later ordinary load must select the persisted generation of that chosen game save, not whichever ring was live after the rewind.

If full external-card rollback is desired later, that is a separate feature with its own semantics, failure handling and authorization. It is not a consequence of adding the SFC section.

## 5. Compatibility and migration matrix

- **Same compatible SFC `.pst` + complete valid state:** restore the exact ring and transaction once; do not initialize again.
- **Legacy or different-build `.pst`:** retain existing build/ABI/profile checks. Missing SFC state cannot be reconstructed from a resume PC. Reject safely without altering the original file or live machine; use an ordinary save only through its distinct migration path.
- **Old raw PS1 `.mcd` without SFC metadata:** keep the card byte-for-byte. Loadable PS1 progress is not evidence of an SFC seed. Mark SFC initialization pending. Determine the source-backed new-game/reset/continue/import rule before allowing SFC gameplay. Do not silently fall back to PS1 combat if the selected mode promises SFC gameplay.
- **SFC companion with an old known schema:** migrate through an explicit pure old-schema → new-schema function only when semantic equivalence is established. Validate fully, keep the old files/generation, and commit the migrated representation only as a new managed generation.
- **Unknown/newer schema, unknown profile or mismatched card binding:** refuse the SFC restore without changing card or metadata; do not mask flags, truncate fields or substitute defaults.
- **New program build with unchanged title-save semantics:** ordinary-card + companion migration should depend on stable title schema/rules identity, not arbitrary executable build hash. Whole-machine `.pst` remains subject to its stricter PC/codegen/ABI checks.
- **Game reset, title switch, card import/rebind or new game:** explicitly choose the correct initialized/pending state via its established lifecycle. Never reuse stale globals or interpret an allocator's zeros as an approved new campaign.

No seed is selected here. The existing `sfc-seed-contract/seed_model.py` explicitly models a bounded hardware-reset path given an external seed and three tables; it does not establish a PS1-card migration or a generic continue rule.

### Update and installation state ownership

Keep card files, companion generations, recovery journal/manifest, settings and user assets beneath the existing writable state root. Never include a blank card or fresh companion in the overwrite set of an update. Do not place required title state only in a disposable cache, generated-code directory or version-numbered executable directory.

The pinned `main.cpp` (read directly from the pinned git blob) resolves the default card directory beside the executable (`3647–3652`) and applies `--memcard-dir` while clearing explicit slot paths (`18356–18367`). The current self-authored PortMaster prototype already passes a stable `srw3/saves` path in `payload/SRW3 Prototype.sh:112`. Its `package_tool.py:9–13` allowlist excludes that entire directory, so placing future companion/journal files there fits the existing preservation boundary. Review `memcard_init_slots` separately: a truly missing card path is formatted and created; that cannot be used as a fallback for an unrecognized legacy location.

This is a source-level compatibility plan for the local prototype, not evidence of official PortMaster update/uninstall behavior or device durability. The updater commits per-file replacements; preserving the saves directory does not make a partially updated executable set atomic. Updates must not run concurrently with the game, and recovery/migration must keep previous usable save generations until the replacement is validated. Tests must include unknown companion files under saves so future allowlist changes cannot accidentally erase them.

## 6. Verification required before claiming completion

These are planned tests, not executions performed by this document.

### Pure codec and transaction tests

- Exact golden LE bytes; encode/decode round-trip; every even pointer including wrap; wide invalid pointer rejection; exact length and reserved-byte checks; version/profile rejection; unchanged output on any decode error.
- No implicit initializer, no OS RNG, no seed default; valid zero data is not replaced; 1-draw/2-draw/skipped-critical state survives round-trip.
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

### Ordinary-save integration tests with disposable synthetic cards

- Existing card bytes and unrelated slots preserved; failed/cancelled writes keep the previous playable generation.
- Save → process shutdown → restart → ordinary load restores the matching initialized ring and permitted transaction state, without needing a `.pst`.
- Multiple saves, alternate slots/cards, imported cards, renamed paths, repeated load, overwrite, identical guest bytes with different SFC state, and missing/corrupt/unknown companion handling.
- Fault injection before/after every durable step, full disk and short write; recovery never chooses mismatched card/title generations.
- Rewind after a later ordinary save leaves that card generation intact; explicit save after rewind creates a fresh paired generation; later ordinary load chooses the persisted generation.
- Update tests use copies and prove stable-schema continuity or explicit migration without modifying the user's originals.

End-to-end game execution would be a separate verification step under the currently approved task scope. No title runtime, ordinary-save persistence, crash recovery, migration, or same-PC canonicality has been proven by this read-only design.

## Deliverables

- This plan: `README.md`.
- Source manifest: `sources.json`, with the reviewed pin, relevant source SHA-256 values and exact line ranges.

The next independently safe implementation is a pure RNG wire codec. Runtime enablement must wait for the state-owner/transaction contract, verified title save/load boundaries and initialization/migration policy above.
