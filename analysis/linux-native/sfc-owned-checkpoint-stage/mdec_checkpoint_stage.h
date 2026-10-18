#ifndef SRW_MDEC_CHECKPOINT_STAGE_H
#define SRW_MDEC_CHECKPOINT_STAGE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Private prototype, no additional license grant. Host handle never goes on wire.
 * UNCONNECTED: this adapter alone does not authorize any whole-machine restore. */
typedef struct SrwMdecPrepared SrwMdecPrepared;
typedef enum SrwMdecStageError {
    SRW_MDEC_OK=0, SRW_MDEC_NULL, SRW_MDEC_LENGTH, SRW_MDEC_VERSION,
    SRW_MDEC_RESERVED, SRW_MDEC_ACTIVE, SRW_MDEC_FLAGS,
    SRW_MDEC_COUNTS, SRW_MDEC_TABLE, SRW_MDEC_ALLOCATION
} SrwMdecStageError;
/* Bounded quiescent v2 field domain: no in-flight input command.
 * This validates source-derived invariants, not complete causal reachability.
 * Pending/consumed output bytes are retained exactly; custom reset-only
 * templates are not substituted. Immutable readable input, no alias to out.
 * On failure both live MDEC and *out are unchanged. Success owns a detached
 * candidate and all its commit-time resources. Does not draw title RNG. */
SrwMdecStageError srw_mdec_checkpoint_prepare(const uint8_t *wire, uint32_t len,
                                            uint64_t staged_clock,
                                            SrwMdecPrepared **out);
/* Preconditions: successful, uncommitted handle from prepare, same serialized
 * emulation thread, all other bundle validation/resources already prepared,
 * no callbacks/reentry, machine CLOCK committed to the supplied staged_clock.
 * Performs only fixed assignments/swaps; no allocation, validation, IO or
 * fallible reader. Consumes the candidate; dispose releases replaced storage.
 * Violating these host preconditions is a programming error, not bad file data. */
void srw_mdec_checkpoint_commit(SrwMdecPrepared *prepared);
/* Abandon before commit, or release replaced resources after commit. */
void srw_mdec_checkpoint_dispose(SrwMdecPrepared *prepared);
#ifdef __cplusplus
}
#endif
#endif
