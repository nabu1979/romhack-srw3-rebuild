# UI Linux AOT caller contract: static findings

2026-10-18. Read-only inspection of the approved psxrecomp 53a057f output for UI BOOT SHA256 `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`. No runtime patch, breakpoint, target callback, guest-memory observer, or old diagnostic program was installed or executed for this inspection. Generated game C remains private.

## Result producer is a resumable guest function

`func_8009426C` transfers to `func_8009510C` at guest callsite 800949F8, return address 80094A00. The generated transfer sets guest PC and returns to the dispatcher (CPS); it is not a synchronous C function call with an ordinary native result. Its delay-slot assignment is applied before the transfer.

`func_8009510C` has a 0x1F8-byte guest stack frame and 74 entry continuation cases before the normal entry log. The generator describes 75 blocks. Nine CPS callsite occurrences target eight distinct helper addresses, including the shared calculation helper 8007B598. A naive wrapper that runs logic every time the C function is entered would also see resumed continuations; replacing it with a plain arithmetic function would lose scheduler and guest-state effects.

Static incoming data at the visible caller:
- a0 is a pointer loaded from s6 + (s2 * 4) + 0x5A0.
- a1 is loaded from caller stack + (s1 * 8) + 0x778.
- a2 receives caller s2; a3 receives caller s1 in the call delay slot.
- stack +0x10 receives caller s6; +0x14 receives caller t2; +0x18 receives caller sp+0x380; +0x1C receives caller sp+0x710; +0x20 receives byte at caller s0.
- The callee preserves a0 in s3, a2 in s5, a3 in s7. After its prologue it reads original incoming stack +0x18 and byte +0x20, and saves incoming a1 to its frame.

These are dataflow facts, not yet a semantic actor or weapon identity contract. In particular, labels such as attacker, defender, selected weapon, pilot ID, or resolved terrain must not be assigned solely from register numbers.

At guest addresses 80095758 and 8009575C the same s2 value is stored as a halfword at s3+4 and s3+2. This supports the historical distinction between display amount and commit amount, but not a proof that every special branch or a zero-result path traverses these writes. The original commit remains separately identified at 800957A8; no writer ownership was changed.

## What the existing fixed battle proves

The ARM64 and x86 GL-free runs both displayed GM HP900→564 and enemy HP800→474, then returned to a next-enemy prompt with GM564 retained. The visible prompt identifies GM / ハヤト / ビームスプレーガン and enemy ドラッツェ / 兵士 / ビームサーベル. A screen label is not a unique internal unit/pilot/weapon ID. Current static mapping of two historical tuples remains a proposal and does not silently bind those IDs to this running exchange.

## Remaining interface before a game-connected shadow calculation

1. Prove how caller s6, s1, s2 and the loaded record pointer select the action/receiving participant association, including an alternate linked receiver, and the lifetime of that association across the CPS continuation chain.
2. Establish the exact relationship of incoming a1 and stack arguments to selected weapon, flags and prepared values; distinguish preview inputs from resolved results.
3. Resolve SFC-side growth, terrain, parts/mech-upgrade and special-condition values for this particular exchange. Byte-identical selected static storage does not provide dynamic levels, morale, terrain or state flags.
4. Keep shadow calculation side-effect free: it must not call RNG or change flags, guest CPU/stack, HP, resources or result records. No shadow hook exists yet.
5. Any later replacement must preserve CPS resume semantics, timing/scheduler obligations, final result flags and existing commit ownership, and cover the exceptional branches before it is enabled.

The next safe work is static def-use/caller interpretation and existing saved evidence. If new targeted dynamic observation becomes indispensable, specify its exact API, data and purpose and compare its scope with the old stopped observer experiment before starting it. This document does not reinterpret that stop as a blanket ban on Linux development or as permission to retry it.

## Static interpretation refined from caller and historical evidence

The initial generic dataflow above can now be narrowed:

- Caller s6 is sp+0x1D0, an effective robot output constructed by 800B627C. Its +0x5A0 addressing reaches sp+0x770, the caller's result-pointer array. Treating it as a robot structure field would be wrong.
- a0 selects result-pointer array[i]. a2 is i; a3 is j=1−i.
- a1 selects descriptor-pointer table[j][0]. It is not the selected weapon pointer.
- Stack +0x10/+0x14 identify the caller's action-side effective robot/pilot outputs; +0x18/+0x1C are the opposing-side effective outputs.
- Stack +0x20 is an FF-sentinel-bearing map-slot-derived value obtained through 800817EC from BFFC[j]. On its non-FF path the caller rebuilds the opposing effective data and ORs bit80 into the BFFC[j]-derived argument before the shared damage helper, without implying a write to the BFFC array. It is not a weapon ID.
- The ordinary 8007B598 call uses BFFC[i], BFFC[j] (possibly marked), and C0AC[i]; it does not directly take the prepared SFC14 inputs.

The absolute pointer table at CPU80052818, file0x43018, is 16 bytes: two rows of two u32 pointers, row stride8. The caller copies it to sp+0x778..0x787 (inclusive). Its original/UI bytes match and both match historical expected rows [8015A428,801557C0] / [8015D948,80156278]. `descriptor-table-comparison.json` records both new hashes and distinguishes them from an unavailable historical hash. This proves current static table values, not the pointed-to live descriptor contents.

Sources: original `analysis/sfc-ps1-rules/ps1/result-boundary/boundary-evidence.json` pointer_gates, `analysis/sfc-ps1-rules/integration/ps1-en-chain/evidence.json`, and private generated caller/callee C. No old tool was run. The two selected static actor proposals and their UI byte equality still cannot uniquely bind the current visual exchange without resolving the relevant dynamic association/lifetime.

## Callsite-limited ownership and exceptions

Let C be the caller 8009426C's guest SP after its prologue. The ordinary path uses result[0]=8013C110/result[1]=8013C108, action robot C+1D0, action pilot C+6E0, receiving robot C+380 and receiving pilot C+710. The latter two can instead be rebuilt for the linked alternate target; they must not always be labelled as BFFC[j] itself. Map-unit lookup uses *8013BD28 with stride0x10 and robot-row field+2; raw robot lookup uses *8013BD34 with stride0x1E and pilot-row field+0x10. 800B627C/800B3E90 build the effective buffers. These are static paths, not captured current IDs.

C0AC[i] values FB/FC/FD bypass this callsite. The callee has special writes to primary descriptor a1+0x1A/+0x1B, so a1 cannot be declared an immutable input. Result+0 holds flags, while +2/+4 have distinct later ownership.

There is another direct CPS callsite in `func_80096FC4` at 800974D0. Its argument semantics match the ordinary nine-argument ABI, with different stack-buffer offsets and different surrounding state handling. The ordinary caller's pre/postconditions must therefore not be installed as a function-wide replacement contract. Static inspection found this second caller in private shard137; its existence further prevents treating this producer as a single-purpose arithmetic API.

Additional sources: `analysis/sfc-ps1-rules/ps1/counter-action/REPORT.md` §4; `analysis/sfc-ps1-rules/integration/ps1-en-chain/en_chain.py::inspect`; `analysis/sfc-ps1-rules/integration/combat-boundary/ps1-final/build_fixture.py::build`. These were documents/source references only, not executed tools.

## Second direct caller: 80096FC4

At callsite800974D0 (return800974D8), use C=caller post-prologue SP, frame0x5D8. The same nine argument roles apply: result[i] from C+590+4i, primary descriptor[j] from C+598+8j, a2=i/a3=j; stack+10=C+1D0 action robot, +14=C+530 action pilot, +18=C+380 receiver robot, +1C=C+560 receiver pilot, +20=FF constant. s6+3C0 reaches the result-pointer array, not a robot field.

The surrounding contract differs materially:
- BFFC[1] is set from byte8013C13C before construction; no restoration was found within this function.
- No 800817EC alternate-link query; the explicit link argument is FF.
- It saves C0AC[0] on entry and uses that saved slot during result bit0 preparation, unlike the ordinary side-specific slot lookup.
- Result flag0400 is initialized from effective robot+1A4 bit5; the corresponding ordinary path clears it.
- After the side loop, result[1] flag0008 is cleared and its damage+2/+4 zeroed; 8013C140 becomes FFFFFFFF.
- The FB/FC/FD selected-slot bypass also exists here.

The game-facing name of this path is unverified. Its common ABI does not make its surrounding state identical. Zeroing damage afterward does not prove the earlier call can be skipped: RNG, critical scheduling and descriptor effects may still matter. These facts narrow the integration contract without installing an observer or changing game execution.
