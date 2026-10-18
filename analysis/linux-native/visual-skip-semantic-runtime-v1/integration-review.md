# Independent runtime integration review

2026-10-18, static read-only review. No runtime preparation, compilation, linking,
guest execution, new guest observations or original-source edits were performed
for this review. The separate field tests execute authored synthetic data only.

## Result and addressed findings

Three findings were reported while the draft was being edited, and their fixes
were inspected:

1. **Cancellation boundary.** The initial preparation copied the host include
   unchanged, permitting same-timeline cancellation to release suppression before
   the next semantic notification. The revised include transformation calls
   `srw_semantic_host_cancel(0)` before same-timeline release. Installed ownership
   terminates with the fixed ownership-failure label and `_Exit(78)`. Valid-token
   normal end similarly checks that ownership is no longer installed. Invalid
   token end/cancel calls retain their original no-op behavior.
2. **Missing component.** `build_o2.py` lists six new translation units, including
   resource_guard.cpp. The preparation list now copies that component as well as
   audio_guard.cpp/.hpp, resolving the initial missing-source failure.
3. **Asset binding.** The initial preparer merely hashed an arbitrary supplied
   private header/manifest pair. It now checks the exact v2 header hash, verifies
   the manifest's header hash, pins tape revision9019f77d…324d1, and verifies every
   asset-manifest source pin before creating output.

The completed-owner branch intentionally excludes a second semantic installation
in the same timeline. The author confirmed this is a one-exchange old-SFC-owner
fixture, followed by normal presentation and the next prompt. This is a scope
restriction, not multi-battle support; the completed branch does not change RAM.

The explicit unfinished certificate gate is intentional and was not treated as
a defect or replaced with an assumed proof.

## Hook and ownership order

- The new visual bridge calls the original `decoder.note` first, then passes its
  evaluated epoch/battle/output/terminal status to the semantic owner. Admission
  therefore follows the existing successful visual begin. A pure qualification
  refusal does not call `Owner::install` or write guest RAM; original dispatch
  continues. Existing output-only behavior remains available on such refusal.
- The reused combined shard137 calls SFC commit-enter before visual commit-enter,
  and SFC commit-finish before visual COMMIT_TAIL. Those objects are not rebuilt or
  reordered. The semantic normal-terminal event sees the decoder only after its
  successful normal-tail validation and original host end.
- The restore seam is a valid existing VM_DISPATCH with operand80018461 and
  opcode70, whose immutable shared bytes select0F. Existing decoder validation
  establishes the dispatched target, GP, RA and current call. The adapter then
  checks depth7, original six-word prefix plus saved80011E61, and all64 primary/
  secondary pointers, all32 occupied pending roots, active VM stack entries and
  the current operand for references to either owned span. The bounded owner
  separately requires exact owned-byte equality before any restore write.
- The claim that both loaded frames have popped is conditional on the separately
  admitted fixed script/control-flow identity. A matching depth/prefix alone is
  not a general certificate for arbitrary scripts or foreign writers.
- New-timeline cancellation advances the host serial first, then invokes semantic
  synchronization. `Owner::change_timeline` erases its host backup and binding
  without using the memory callbacks. It does not restore old bytes into a new
  RAM image. Health synchronization also occurs before an installed-state read.
- Both bridge reentry paths call the semantic reentry guard. Once installed,
  reentry stops; write/readback/foreign-byte failures do not request rollback or
  original-entry fallback. The fixed failstop message carries no guest values.

## ABI, includes and object topology

The C-facing header uses the existing `struct CPUState`, uint32_t event and
uint64_t epoch/battle types. Runtime declarations match the existing host and
memory interfaces; the reader's noexcept function is usable through the pure
guard's non-noexcept function-pointer type. The adapter includes the runtime DMA
header instead of introducing a mismatched DMA declaration.

The build prepends private prepared runtime/game headers and the selected frozen
runtime include directory. It includes each copied old-SFC public subdirectory,
so the old bridge's relative RNG/hash includes remain inside that copied tree.
The main.cpp relative third-party image-header include also resolves through the
selected runtime include directory's parent. These are static path checks, not
a successful compilation claim.

The inspected pinned object map contains462 distinct object paths. Each of
main.cpp, srw_visual_runtime_bridge.cpp and the SFC runtime_bridge.cpp has exactly
one matching source basename and exactly one old-link occurrence. The build
replaces those three entries, reuses459, and adds six unique named objects:

semantic_runtime, field_guard, script_owner, audio_guard, resource_guard, task_guard.

Thus the intended linked count is468 and compilation count9. Added objects are
inserted before dependent archives; the old objects are replaced rather than
left in the link alongside their replacements. Output and dependency-file paths
are redirected to a fresh private directory. Existing outputs cannot be reused.

## Remaining reproducibility caveat

The build validates old object hashes and prepared-source hashes before/after
the build, but it derives compiler flags from the live normal build's Ninja
database and does not itself pin every transitive header, linked archive/shared
library or copied asset/config file. In particular, it does not import the entire
base build-plan protected-input map. Its `all_inputs_unchanged` report should be
read as applying to its explicit protected-input set. A fully sealed build needs
dependency/input pinning beyond the verified three-replacement/six-addition
topology. No evidence of object duplication was found.

## Reviewed revision hashes

- semantic_runtime.cpp: `4c066221381f9b0ea4146b41a7b038b1298c6d7769dc5e643f99c96cfb064f59`
- semantic_runtime.h: `a0701d49f170894ebcb0799103865af7889aeda72f003b777105597d7fb8927e`
- prepare_runtime.py: `da93368bea2bfe84eb4bfefb7440e1fea94824527e5238911c35d1896765aa72`
- build_o2.py: `8161d9f1174f8d9cd689b255cdddb82dd49aecdbc72a5f1988df210c10cdfbe6`

These identify the reviewed draft, not a runtime-qualified or frozen release.
