# Limited sound block-attestation design (not implemented)

Goal: permit the already-authenticated controlled zero pair to make exactly one original SE15 request while normal confirmation SE1 is still active, without forcibly stopping active sound. Keep the old free-slot0 gate unchanged. No VM branch wait, new input profile, result modification or generic callback framework.

## Minimal generated-source surface
Add one candidate-only generator `prepare_sound_attestation.py`, reading the exact existing private/project/generated/SLPS_025.30_full_116.c and emitting a separate private/hp-pair-candidate/generated/SLPS_025.30_full_116.c. Do not edit originals. Insert one extern declaration and calls to `srw_map_sound_block(const CPUState*, uint32_t)` at exactly these existing block leaders:

- 80056E98: capture actual queried slot/handle before getter.
- 80056EA4: record actual getter return before its conditional branch.
- 80056E40: admit completed-slot cleanup only after matching getter0; before volume/stop effects.
- 80056E50, E5C, E68: preserve same completed handle and transaction identity through original cleanup/close/tag-clear.
- 80056EC8: attest actual selected index and free-tag route after original scan/cleanup.
- 80056ED4: reject forced reuse before any instruction/effect, always while this scoped call active.
- 80056F0C: attest selected0/1 and valid route before original SE15 tag write/open.

Each call is inserted after the block's existing optional psx_slice_block yield check, before its first original instruction/side effect. This avoids treating a budget yield as execution and catches internal gotos as well as CPS entry. At most 10 inserted C statements including extern; original lines otherwise identical. Reverse transformation must exactly reproduce input bytes/hash. Fail generator on missing/duplicate anchors. Existing generated sound functions and all source game bytes remain unchanged.

`build_candidate.py` adds exactly one object replacement for this emitted shard116, using its existing compile_commands flags/include paths; no install, no changed runtime objects, no broad dispatcher changes. The original shard116 object and baseline/old candidate binaries remain untouched.

## Scoped host contract
Callback immediately returns when no authenticated one-shot sound request is pending, so ordinary game sound calls and the old free0 path retain behavior. New route only admits slot0 tag1 with bounded valid handle/pointer and active state, slot1 FFFF, existing exact bank/count/SE15 pointer pins. Snapshot tags/handles of all4 slots and relevant bank metadata; epoch/receipt/calculation/RAM owner bound to the current pair context. Revalidate just before original call.

Original getter may report natural completion after initial readiness: this is allowed only via recorded actual getter0 for the same slot0 handle, then the original cleanup sequence. Active0→free1 is allowed through the original scan. Never reserve an index solely from the precheck. No slot2/3 selection; no forced reuse. No original sound-state writes in host code. Before each scoped block validate identity/context and expected call/route; reject unknown, reordered or mismatched routes. Fail-closed uses existing isolated-process fatal exit70, not a fallthrough to canonical commit.

On original return require result1, exactly one selected slot0/1 tag15, expected route complete, bank/other slot tags+handles unchanged, and no repeated request. Natural change of play-state byte is not a violation. Physical sound and lower-level open success are separate from accepted path, as before.

## Tests / independent review before runtime
- Generator exact9 block sites and declaration; inverse exact input; unchanged bytes elsewhere; idempotence/refuse already-transformed input; anchors after slice-yield before first instruction.
- Pure host state-machine tests O2/ASan/UBSan: active0→free1, naturally completed0→cleanup→selected0; old free0 parity; all-full, ED4, index2/3, wrong getter handle/result, cleanup without getter0, changed bank/slots/epoch/receipt/owner, reordered/repeated callbacks, nested call, failed request, double request, unselected handle mutation.
- Static bridge ordering and pair admission tests remain, including old716800 parity and every source/snapshot perturbation.
- Reviewer checks actual generated block placements and original control-flow semantics, then author may build isolated candidate.
- One final binary, independent HP10 ○/□ and HP11 ○/□, original computation/results equality, clean composed captures, SE request count1 (audible unverified), metadata restoration and next normal input.

Estimated authored diff: generator/build/test plumbing ~100–160 lines; scoped pure state machine + host callback ~150–250; exhaustive host tests ~150–250. Derived shard116 insertion only10 statements. Risk is medium: new pre-side-effect observation surface plus sound lifetime/state-machine handling; bounded to one approved candidate call, inactive no-op, fail-closed rather than gameplay fallback after beginning an owned presentation. No production promotion proposed.

## Independent review conditions (2026-10-21 04:44 UTC)
All9 block leaders and after-yield/before-instruction placement were independently verified. Conditional implementation approval requires per-call SP(saved entry SP−0x40) and appropriate RA/callee-saved-register verification, not epoch alone. Nested helper calls must reject before effects. Cleanup blocks must validate s0=801564B0+2*slot and s6=FFFF plus the actual load/store operands. EC8/F0C must validate v1/s1/s0 selected indices, s3 base, s5 encodedSE15, s7 offset and bank index; correct event order with wrong target/SE must fail. E98 query-intent and EA4 actual-return are separate phases. Active SP/RA/RAM-owner/epoch/receipt mismatch is fatal, never silently inactive. This is a reviewed design, not implemented sound support.

Further review: recheck same handle/pointer and state0 at E40 before volume0 and E50 before stop; reject restart after query0. After close, E68 must not dereference the old pointee. Tests include wrong SP/nested free-slot path/registers/query0 then state1/yield reentry. Ownership snapshot comparison excludes natural state bytes and legitimate open/close internals.
