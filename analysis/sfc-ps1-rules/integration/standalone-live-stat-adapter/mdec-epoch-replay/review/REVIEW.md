# Phase82 independent review

Status: FAILED_CLOSED_PARTIAL_TERMINAL_EVIDENCE.

The single authorized run passed the former frame 20744 stop. Its third MDEC epoch logged both known 128-byte pre-start admissions, for three epochs and six admissions in total. These log rows establish admission, not DMA completion.

The run then stopped at frame 21791, PC 801060D4, with owner_reject “stack overflow” and process return code 71. Rows 1–13 passed. Row 14 had not reached its boundary; readiness at row 41, actual battle arithmetic/results/writer commits, and the map endpoint were not reached.

The retained event log has one missing sequence, 11212. Sequences 11213 and 11214 preserve the pending CH6 register and rejection. Source ordering narrows the initial host-side exception to raw pending-DMA event emission after allocating the sequence and before durable publication. The owner’s protected Lua callback caught this error. It is not evidence of a guest stack overflow. No traceback identifies the exact leaf operation.

Paused read-only capture succeeded: PC/cycles stable, full 2 MiB RAM, all registers, and exact 832 owner bytes. However, neither stop.json.pending nor stop.json exists. The stop routine suppresses errors during summary/copy/JSON/write/rename; its precise second failure is unavailable. Module counters and the unflushed DMA tail cannot be reconstructed honestly from the surviving files. This is partial failure evidence, not a full runtime pass.

All 13 image receipts and 117 range captures were independently recomputed, and the 106 executed input edges match the frozen prefix. All 2929 frozen paths remain unchanged. Normal and optimized reports/inventories are identical. See aggregate.json and partial-terminal-normal.json for exact checks and source locations.

The earlier prelaunch review remains valid as finite host evidence: original 156, phase78 312, current 373 owner cases and unchanged runner/native/resource/semantic suites passed. It did not predict or establish complete native execution. No emulator/game launch, restart, guest change, state exception, guard relaxation, original-code/TIM research or external write was performed by this review.
