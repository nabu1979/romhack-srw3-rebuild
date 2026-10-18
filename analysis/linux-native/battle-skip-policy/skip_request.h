#ifndef SRW3_SKIP_REQUEST_H
#define SRW3_SKIP_REQUEST_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Host-owned, ephemeral request only. No guest memory, RNG, timers or results. */
#define SRW3_INPUT_SQUARE UINT16_C(0x8000)
typedef struct {
    uint64_t epoch, battle, prompt;
    uint8_t active, armed, requested, consumed, square_down;
} Srw3SkipRequest;
void srw3_skip_reset(Srw3SkipRequest *s);
int srw3_skip_begin(Srw3SkipRequest *s, uint64_t epoch, uint64_t battle, uint64_t prompt);
/* Active-high raw/mapped button words. Caller must supply the same verified
 * eligible final-confirmation prompt and a session epoch that changes on reset
 * or state restore. Returns 1 only on a newly accepted, square-only edge. */
int srw3_skip_sample(Srw3SkipRequest *s, uint64_t epoch, uint64_t battle,
                    uint64_t prompt, int eligible, int identity_mapping,
                    uint16_t raw, uint16_t mapped, uint16_t synthetic);
/* Called only after the normal battle-confirmation/setup path has succeeded.
 * It grants one animation-only request, not authority to skip calculation. */
int srw3_skip_consume(Srw3SkipRequest *s, uint64_t epoch, uint64_t battle,
                     uint64_t prompt);
#ifdef __cplusplus
}
#endif
#endif
