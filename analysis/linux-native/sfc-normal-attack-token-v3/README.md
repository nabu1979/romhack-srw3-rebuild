# Ordinary pending-action recognizer, revision 3

Private authored prototype; no new license grant. Frozen v1/v2 files and their
recorded failures remain unchanged. `native_ready=false`; no battle API exists.

This revision corrects four omitted ordinary waiting outcomes: 51/01 at first
menu 117E0 and weapon menu 11B42, and 60/06 at 11CDD/11CDF accept raw zero with
unchanged operand/command and retain the candidate for the next dispatch. Zero
is not accepted at arbitrary nodes. Invalid results still fail before modifying
host state/output. The existing 199-node scope, source/caller/actor/lifetime
checks, cancellation, unknown-path revocation, original renderer, manual
response selection and resource-ownership handoff remain in place.

The original-instruction audit in `../sfc-normal-dispatch-contract-v3` independently
executes primary/subdispatch and checks 254 main-continuation cases. Pure tests
receive its raw/operand results through a pipe alongside the already-existing
source asset. The synthetic outcome's operand is supplied by that audit, rather
than being an independent handwritten assumption mirroring the recognizer.
Actor/menu fixture writes remain synthetic and are not a claim of full emulation.
No source asset is extracted or stored. Test entropy and reservation files are
synthetic temporary files removed by their owning test fixture.

Additional current-source coverage authenticates the 60/76/7B dispatch tables
and the copied 244-byte main-VM scope against its original BOOT carrier. The
expanded source comparisons cost 209420 bytes across 23 spans per active hook;
MAP_EFF additionally hashes 53889 bytes only during its owned interval. The
cost remains unoptimized and must be separated from real-menu correctness.

Tests cover repeated zero-result waits, subsequent invalid-result rejection,
complete host/output preservation on errors, the new source pins, original
positive/cancellation paths, exact actor OR tracking, resource handoff, ordinary
card invalidation, unchanged RNG and no battle publications. Run
`sh public/sfc-normal-attack-token-v3/run_tests.sh` from the repository root.
O0, O2/NDEBUG and ASan/UBSan each pass 30376 checks. Static verification passes
2073 checks plus the frozen response contract's 1377 checks.

This candidate only reaches the pre-battle confirmation boundary. It does not
establish arbitrary renderer-buffer safety, every menu path, moved-action
provenance, full campaign coverage, or permission to start a real SFC battle.
