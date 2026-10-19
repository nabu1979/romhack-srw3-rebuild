# Post-restoration source costs and bounded subdivision

2026-10-19. Static-only inspection of the pinned BOOT and existing generated C. No game execution, saved/live guest-state reads, new guest logging, runtime modification, or changes to frozen packages were performed for this review. Only this authored report is new. Addresses below are original source anchors, not observations from the running game.

## Result and current priority

The completed, separately authorized five-clock trial in `../visual-skip-postrestore-phase-cpu-v1/native-validation.json` puts 1,501,994,699 ns of emulation-thread CPU in the interval from outer map-call dispatch to the subsequent `80/0C` dispatch. The other reported intervals are shutdown 7,496,221 ns, map publication 5,371,037 ns, and later cleanup 12,603,685 ns. This isolates a source region, not a device or function CPU percentage. The original `70/46` count trial observed one immediate completion and no pending return; its fade is excluded as a shortening candidate in this fixture.

**The useful next distinction is initial map reconstruction versus the three later resource-request/wait/decode/install sequences.** Both contain actual work. No newly source-proven removable fixed wait was found. The concrete candidates for further attribution are:

1. `80/00 -> 85550` and `80/01 -> 86244`: resource reading, repeated decompression, byte/word transformation and copying, map/primitive initialization, GPU uploads.
2. `81/0D -> A51FC` at three low-bit sites: request resource selector decimal17 (0x11), IDs B3/B4/B5, through the original `58D8C` loader; then `7A/01` waits for loader quiescence; the corresponding high-bit `81/0D` consumes/decompresses the completed resource.
3. `7B/05`, `/06`, `/07`: install the resulting map-side graphic/task structures, including pixel transforms and GPU uploads. These are not waiting-only handlers.

The existing `80/0C` readback/DrawSync/reupload route is real work, but its separately bounded publication interval was only about 5.37 ms in that trial. It is not the priority for explaining the 1.502 s inner setup interval.

## Five-clock subdivision proposal, with no additional guest reads

This is a source-qualified proposal only. No instrumentation is implemented here. Use the already validated `Call` fields at existing VM_DISPATCH notifications, the active accepted battle/root ownership, and the already captured six-word prefix. The notification is the existing planned native call boundary, not proof that the callee has entered. Report only fixed coarse category durations and validity; never the qualifying values, guest PCs or stack words.

Recommended ordered boundary set:

| Boundary | Operand | Opcode/sub | Existing VM target | Depth | Expected original VM return stack |
|---|---:|---|---:|---:|---|
| A: outer map call | 80011E62 | 05 / FC | 80069DE0 | 6 | captured prefix[0..5] |
| B: start map resource reconstruction | 80013878 | 80 / 01 | 8008550C | 8 | prefix, 80011E64, 80013861 |
| C: first later resource request | 80013899 | 81 / 0D | 800A44A4 | 8 | prefix, 80011E64, 80013861 |
| D: all three resource installations finished | 800138BD | 81 / 1D | 800A44A4 | 8 | prefix, 80011E64, 80013861 |
| E: outer map publication begins | 80013862 | 80 / 0C | 8008550C | 7 | prefix, 80011E64 |

Interpret the four inclusive intervals as:

- A→B: nested original call entry, `80/07`, and `80/00` initialization.
- B→C: `80/01`, `80/0B`, map/cursor/palette setup, original literal waits, and `50/00` resource preparation.
- C→D: all three selector-0x11 request / `7A/01` wait / high-bit `81/0D` decode / `7B` installation sequences.
- D→E: `81/1D` publication, `80/05`, qualified noninteractive `51/00`, final inner-script commands and original nested return.

If the desired split is specifically *after the third decode but before its installation*, replace D by `7B/07` dispatch operand **800138BB**, opcode **7B**, sub **07**, wrapper target **800DDBF4**, depth **8**, with the same expected stack. Then the final interval includes `7B/07`. Prefer 138BD when the intent is to group all three resource installations consistently.

Important existing-data limit: `Call.stack` contains only seven captured words. A depth-eight qualifier can check prefix[0..5], stack[6]=11E64 and depth=8 without any added read. It cannot claim to have directly verified stack[7]=13861. The final word is source-expected from the `05` at 1385E, not dynamically captured. As an optional causal filter, its existing validated dispatch/return can be latched: operand1385F, opcode05, cached sub12, wrapper69DE0, depth7/prefix+11E64, then the same original call returningF000. This establishes that the normal nested call occurred without claiming a later direct read of its eighth stack word. It needs no extra clock or guest read, but is diagnostic ownership only. Do not add that read or silently state a complete eight-word validation. The existing exact site, wrapper target, opcode/sub, valid-call/CPS checks, active owner and ordered marker state remain necessary.

The reviewed script sequence from 13871 through these sites is straight-line. The original command bodies retain their state/resource work; there is no branch in that script segment that reorders these markers. This is a normal-route ordering fact, not a guarantee that arbitrary device faults or unknown behavior eventually complete it. Any missing, duplicate, backward, wrong-owner or malformed marker invalidates the diagnostic. All proposed markers are advancing commands, so no repeated same-marker exception is needed: 80/01 returns 6001; 81/0D returns 6003; 7B/07 and 81/1D return D001 and D002 respectively. The outer 05 returns F000 after installing its original callee frame. Do not take a sixth clock at the final commit; normal-tail qualification can finalize the saved five timestamps without a new clock. A run missing E remains incomplete.

### Previously measured outer boundaries

For reconciliation with the first five-clock package: `70/0F` operand18461 is depth7 with prefix+11E61 and legitimately repeats with phase returns9000,9000,6001. Outer05 operand11E62 is depth6. Both outer80/0C operand13862 and70/46 operand13869 are depth7 with prefix+11E64. `80/0C` completes D002, which advances and yields; it has no VM-level pending-return loop. `70/46` completes **6002**, not6001. The original89/05 normal tail remains the existing sole completion authority at depth7/prefix+11E8A. No synthetic VM pop is proposed.

## Initial map reconstruction: productive loops

`80` dispatch is `8550C`; the BOOT subtable at801224EC selects85550 for00,86244 for01,876B0 for07,87914 for0B, and87DD0 for0C. These identities were read directly from the pinned source.

- **80/00, 85550:** the body reaches synchronous resource reader58FE8, decompressor54538, palette/word transforms7884C/78884, and several primitive constructors. Concrete bounded data loops include8586C and858A0 primitive initialization,859FC/85A54 copy alternatives,85C2C map-entry setup,85CA8 primitive setup, and85D18..85D2C clearing/updating68 records of20 bytes. These loops produce state; none is a counter-only delay. The normal VM result is6002.
- **80/01, 86244:** repeated54538 calls and data processing follow resource reads58FE8. The routine contains numerous aligned/unaligned copy alternatives, including86344/86398,8648C/864E0,86560/865B8,86678/866D0,8673C/86794,86824/86878,868B0/86908 and86960/869B8. It also invokes7884C/78884/788D8, map helpers76B9C/78B58/78BC0/76608, and GPU LoadImage104D78 at86A28 and later image-publication sites. In particular86A28 uploads24×256 halfword pixels at VRAM x768,y0 from801ED000. Its normal VM result is6001. Loop presence alone does not show that every conditional branch is used in the fixed battle.
- **80/0B, 87914:** bounded copy groups87978/879D0,87A30/87A84,87ACC/87B24 and later counterparts update map-owned buffers, then call76B9C. Again these are memory writes, not idle predicates.
- **50/00, 6A324:** two54538 decompressions; palette transforms7884C/78884; a copy through10A7D0; image rearrangement788D8; LoadImage104D78 for64×112 halfwords at x960,y256; final map/UI metadata copies; thenD002. It has no VM fixed-delay loop.

### Shared decompression and data conversion

The original `54538..54830` body is an output-producing byte-stream decoder. Literal-copy loops at54580/54638 copy blocks of eight bytes;545FC handles individual literals; backreference loops54724 and54760 copy from already-produced output and increment both source and destination; the short-reference tail begins547F0. Backreference overlap is intentional source semantics, so an ordinary nonoverlapping bulk copy is not established equivalent. No MMIO or SDK polling occurs in these local loop bodies.

The inspected shard115 covers this entire760-byte range contiguously with nine generated functions:54538,54550,54554,54580,545AC,545FC,546AC,546B0,546BC. Their dispatch entries are present. Small split functions use native fallthrough calls with source-validity guards, and CPS splits retain their normal dispatcher path. Thus **this review did not find a missing generated-code gap in the decompressor**. Source fragmentation does not prove it spends the measured interval in the interpreter. Actual native/interpreter mode and its cost were not observed.

The conversion helpers are also productive:78854 rewrites halfwords byte-order-wise;788A8 updates palette entries using group indexing;788D8 contains nested image-layout loops7896C,789A4,789B4 and789C8 and later output-copy loops78AA8/78B04. The resource/table sizes are not measured here, so no total iteration count or CPU attribution is asserted.

## Three later resource sequences and true readiness waits

The script has three repeated sequences:

| Request | Readiness barrier | Decode | Install |
|---|---|---|---|
|81/0D at13898, mode00, resourceB3|7A/01 at1389C|81/0D at1389E, mode80|7B/05 at138A2|
|81/0D at138A4, mode01, resourceB4|7A/01 at138A8|81/0D at138AA, mode81|7B/06 at138AE|
|81/0D at138B0, mode02, resourceB5|7A/01 at138B4|81/0D at138B6, mode82|7B/07 at138BA|

`81/0D -> A51FC` chooses its low/high-bit route from the original mode. The low-bit route atA52B4 passes selector decimal17 (0x11), indexB3/B4/B5 and destination/staging arguments to58D8C. The immediate is decimal17 (0x11), not0x17. It is a resource selector, **not a proven request type**. The high-bit route atA525C derives source/destination from the slot tables and calls54538 atA52A4; both routes advance with6003.

`7A/01 -> DDB90` is a tiny original VM predicate: pending count at80150D54 must be zero and service state at80150D50 must equal2; otherwise it returns0 and leaves the VM pending. It does not loop recursively within the handler, and it does not complete or cancel any work. It is a global loader/service barrier, not a success/integrity certificate for an individual file. Frame work and device/service consumers must run between polls. These waits cannot be converted into immediate completion merely because their bodies are small.

`7B/05 -> DE0B8` establishes task/resource structures, callsCCF40 and5F650, iterates resource records atDE1C8, rewrites pixel nibbles byte by byte inDE284..DE2A4, callsLoadImage104D78 and5F334 per record, and returnsD001. `7B/06 -> DE3B4` calls5B268, initializes four records atDE428..DE468, and callsDE91C beforeD001. `7B/07 -> DE48C` callsCD140 and publishes several map fields beforeD001. These are installation/graphics work following readiness, not additional literal waits.

### Loader and SDK boundaries that remain conditional

58FE8 is a synchronous resource path reaching58724 through its continuation5913C;58D8C is the queued resource route. The generated UI build diverts those paths through copied helper entries8015DAAC and8015DA54, with another synchronous helper entry8015DDF4. These entries are absent from the inspected generated-function definitions. Their copied-code provenance is an existing enclosing premise, not a new interpreter-cost finding. Do not replace them by stock helper semantics or assert that their interpreter execution is expensive without a separate bounded investigation.

The original synchronous closure includes58724→543A0 and its543A0 loops calling BIOS/SDK file operationsFCBAC/FCBDC/FCC20. The latter loops have different source identities from the dedicated CD retry recurrence. Their conditional reachability in this fixture and their CPU contribution are unmeasured.

## What the scoped accelerators do and do not cover

- The existing scoped VSync compressor authenticates the originalFCFE8..FD080 body and applies only the FD010/FD058 recurrence, retaining deadline/device/IRQ behavior. It may help ordinary scheduler waits surrounding pending7A/01 operations; it does not eliminate7A/01's service predicate or accelerate productive map/decode loops.
- The CD compressor authenticates FCE70..FD1E4 plus FEA1C..FEBEC and its exact19-edge retry sequence. It can apply only when that particular quiet native recurrence is reached and all its existing bounds qualify. It is not a blanket accelerator for58FE8/58D8C, BIOS file operations, copied loader helpers, GPU queues, or arbitrary resource waits. A static caller relationship does not show the measured fixture satisfied its application conditions.
- Neither compressor covers54538 decompression,788xx transformation, the map's explicit copy/primitive loops, or7B installation loops.
- GPU transfer/readiness loops are separate. Pinned SDK dispatch through8012A848→8012A808 resolves StoreImage's primitive to1065AC, LoadImage's to106370, queue admission to106940, and DrawSync(mode0) to106FA0. Original readiness loops include10647C..1064A4 for GPU command-ready,1066B0..1066D8 for readback command-ready,10675C..106784 for readback-ready, and106FFC..107044 for DMA/GPU readiness. DrawSync also processes pending queue work via106BF0 while indices differ at106FD8..106FEC. These loops call107110 for timeout handling and retain real device progress; no new recurrence or acceleration is certified here. Many LoadImage calls are within inner setup, while80/0C's readback/DrawSync occurs after the measured large interval.

## Scope and next decision

The exact proposed subdivision is enough to decide whether to inspect initial reconstruction or the three later resource sequences first. It does not require a PC sampler, additional guest reads, or a hot-path clock. Preserve ordinary original data loading, GPU/SPU/CD processing, decompression results, VM advances, waits and normal commit. No timing number above authorizes disc-speed, guest-clock, timeout, queue-completion or rendered-state substitution.

The original commit957A8 remains downstream state publication with data-dependent result updates and finite record loops. No direct fixed-delay loop was identified in its inspected body, and the independently measured later-cleanup interval is already small. Further transitive commit/shutdown investigation is therefore deferred rather than expanded into a general runtime audit.

## Source provenance

Pinned BOOT SHA-256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`, payload offset800, load base80010000. The proposed markers and dispatch tables were independently read from this source. Main source locations are original generated shards115/116 (decoder/resource loader),123 (50),127 (data transforms),131/132 (80),142 (81),159 (shutdown),161 (7A/7B),175/176 (GPU SDK) and137 (commit), plus the existing original dispatcher. No original image, script or generated function body is included in this report.

Directly rechecked SHA-256 pins for the principal new inspection surfaces:

- shard115:6606ac758a3822cd453e68a44f041c35d972909858689b666c39d18d06daf985
- shard116:05c194bb0d171a409dafce1f4f5d8a5df906d682363c902b1992c0443af0b733
- shard131:e2d9ed9e57947edccc219bd8479d796b3762e438b45a3ba093cf6424f96bc2e3
- shard132:ae3af4e357b6c67f9f8e1960b97075831d3f4c22db03696bd180804079880fdb
- shard142:981b40287b1a6a4a9b7b8fdbcf1c4b91721a8f121b8544e4624cc46292efc5b0
- shard161:7430b0fa56d84ed112da4ca848ff05ef32ece19ad15bee10ac3321def4ebe43e
- shard175:9d4a0bb38d6b5a173c5185902f7e9ca7de6233be00a372c5b2971cb0178fbcec
- shard176:872cac7186bff0a3e4c182957c6d6504998bff0d19751f9fcf4aaa69267fba8f

Related bounded findings remain in `../visual-skip-semantic-residual-v1/postrestore-wait-review.md`, `../visual-skip-postrestore-fade-design-v1/postrestore-overlay-provenance.md`, and the frozen count/timing result packages. Their existing unresolved conditions are not silently upgraded by this static review.
