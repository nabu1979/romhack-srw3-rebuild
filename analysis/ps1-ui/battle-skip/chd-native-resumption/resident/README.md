# Unlinked resident D0 gate prototype

This is authored preparation only, not a runtime-ready CHD patch. No deployment address, hook words, media, loader, input issuer or presentation implementation is selected. No `.bin` output is written. The old 54-callee drain is not used.

## Source basis

Recovered RAM was checked against its approved extraction SHA. The bounded reads establish:

- VM dispatch `80069AEC` is JALR through V0 with a NOP delay slot. Return at `80069AF4` preserves the handler result in V1; zero branches to the original stack/register epilogue at `80069D48`, without the normal operand/opcode advance path. The outer scheduler's actual repeated invocation and overlay lifecycle still need integration evidence.
- `800B9EFC` is the original zero-test branch with NOP delay. The nonzero arm begins `800B9F04` and calls the original transient-condition helper, while the zero arm begins `800B9F14`; both retain the original D0 return logic.
- Player input sample `8006B6B4` and enemy `8006A7A8` have different live registers and semantics; no invented common confirmation hook is emitted here.
- The recovered RAM contains a historical cache hook elsewhere (`80069D30`). It is not represented as an entirely unmodified BOOT image. Each future patch location requires original identity/ownership checking.

The restored authored assembler `analysis/ps1-ui/episode-title/index-cache-native/native_cache.py` matches SHA256 `4fecb919ca95a50b64ea9d781ea1d181c01c9f1971dd88a6716d088b73bd2e96`. Importing it does not build its old cache payload.

## Prototype contract

`emit(code_base, state_base)` returns bytes in memory only. Test addresses are symbolic model addresses, **not** allocation proposals. State starts zero. The32-byte prototype state has no generation counter; only phase and saved route-prefix ownership are tested here. Phase1 may only be minted by a future verified issuer after a fresh confirmed Square and the original calculation return. This missing issuer must validate stationary/moved/enemy callers, original script/opcode/subhandler, native call owner, and result publication; setting phase1 in a model is not that evidence.

The gate preserves every register and HI/LO (untouched), temporarily reserves 16 bytes below original SP, and writes only that temporary stack and the private phase word. At the actual D0 gate it checks operand, route depth1/6 and all saved prefix words. Valid phase1 becomes consumed phase2 and selects the existing nonzero arm once. Unmatched live context cancels phase1 and follows the original V0 decision; repeated/idle requests follow the original decision without forcing anything. The original V0 itself is never changed. The original D0 helper performs all original effects.

RAM/state/temporary-stack reservation, IRQ coexistence, actual trampoline installation, reset on root changes, confirmation issuance, publication identity, overlay loading, cooperative presentation and original commit-once completion are **unresolved**. This prototype must not be installed until these are established. In particular the saved prefix supplied to phase1 is not itself source authentication.

## Measured size and validation

Normal `python -B test_d0_gate.py` executes 68 model checks on emitted MIPS-I instructions: two relocations including low-half sign/carry, original branch values, depth1/6, six-word owner mutations, phase consumption, cancel-before-use, register restoration, restricted writes, explicit load-delay safety and branch/jump delay execution.

- emitted code: **424 bytes**
- private state: **32 bytes**
- subtotal: **456 bytes**
- remaining from the proposed resident ceiling928: **472 bytes**

The remaining input/VM/overlay gates are not included. Therefore this does **not** prove the whole requested controller fits928 bytes. The older4KiB planning estimate is not a resident allocation. Model checks are not R3000A/runtime, IRQ, renderer or game-state validation. Python `-O` disables model asserts and is not counted as independent behavioral test evidence. Emitter input/source-pin/extent/nonoverlap safety gates use explicit ValueError checks and remain active under `-O`.
