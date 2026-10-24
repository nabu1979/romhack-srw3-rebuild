# Shared-dispatch failure diagnostics v27

Observation only, based on v26 Binding. Existing guard, cancellation and input decisions are unchanged. Enabled only by `PSX_SRW_NATIVE_SKIP_AUDIT=1`, once per issued `(epoch, root, serial)`. The two failure sites are `b9_capture` and `shared_dispatch`. The line records bounded control identity and proof status, never instruction bytes or full RAM. All Binding-consuming TUs must use the new header (three diagnostic identity counters).

## `capture_fail_mask`: set bit means failed condition

0 lease absent; 1 unseen; 2 inactive; 3 started; 4 not exit-watching; 5 shared dynamic; 6 Machine shared-continuation; 7 token depth 6; 8 call depth 8; 9 opcode B9; 10 sub 2; 11 handler CACDC; 12 active script external; 13 full source proof; 14 slot6=11E6E; 15 slot7=1702E; 16 operand RAM bounds; 17 outside fixed script region; 18 component current-proof external; 19 eight-byte range readable; 20 actual opcode B9; 21 actual sub2; 22 callback core pins; 23 diagnostic read valid; 24 nonzero current call occurrence not newer than owner; 25 confirmed/calculation counts nonzero; 26 token confirmed owner; 27 input locked/confirmed owner; 28 input confirmed phase/same serial; 29 input and token timeline equal current owner; 30 captured prefix0..5 equals token prefix.

Bits24..30 cover the subsequent lease-construction check. Construction copies RAM owner, instruction bytes, counts and owner identity directly; this diagnostic reads them without installing a lease.

## `shared_fail_clause` / `shared_fail_mask`

Clause is the first rejecting clause in the unchanged function. Mask bit `(clause-1)` marks that group; zero means that diagnostic mirror found no rejecting group (not an authorization).

1 B9 next-join identity; 2 B9 replay identity; 3 commit before shared done; 4 shared opening identity; 5 active B9 depth/return slot/E7 prohibition; 6 current B9 lease validity; 7 dynamic depth/shared prefix or forbidden calculation/commit; 8 fixed-stage source/depth/prefix; 9 enter EE17; 10 select E8/FF0C; 11 push E8/FFF6; 12 restore EE18; 13 flag11/00; 14 terminal08; 15 unexpected stage.

The other fields give opcode/operand/sub/target, E8 wide_sub/indirect_target, token profile/base depth, call depth, shared/Machine phases, live/current/full proofs, core pins, shared prefix slots, B9 return slots and stage flags. Missing Android context is not inferred from the host test. No depth generalization or unlock is included.

## Reproduce the existing focused host check

Run `bash run_focused.sh /path/to/new-output-directory` from this directory (or use its full path). Requires a C++17 compiler. The test is entirely synthetic; it links v26 Input, the unchanged v10 Machine and repository-only headers. These dependency bodies were byte-compared with the prepared snapshot used for the successful original command. This records the existing test, not a new Android or game-runtime test. Output directories must be fresh.
