#ifndef SRW3_SKIP_INPUT_WORD_H
#define SRW3_SKIP_INPUT_WORD_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

/* A format tag is mandatory. Neither a live pad reader nor a remap decoder. */
typedef enum {
    SRW3_SKIP_INPUT_UNKNOWN = 0,
    SRW3_SKIP_INPUT_SIO_ACTIVE_LOW = 1,
    SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH = 2
} Srw3SkipInputFormat;

typedef enum {
    SRW3_SKIP_INPUT_OK = 0,
    SRW3_SKIP_INPUT_BAD_OUTPUT,
    SRW3_SKIP_INPUT_BAD_FORMAT,
    SRW3_SKIP_INPUT_INVALID_PACKET,
    SRW3_SKIP_INPUT_OUT_OF_RANGE
} Srw3SkipInputStatus;

/* Converts exactly once into the existing policy's active-high/native-order
 * u16 representation (square=0x8000). Input is widened to reject bad widths.
 * packet_valid must be exactly 1; for a game bank it means the caller has
 * proved that bank belongs to a valid, current packet/sample. Unknown/invalid
 * never becomes an all-released sample. Output is unchanged on any error.
 * Raw/mapped freshness, shared generation, remap identity and prompt/battle
 * ownership remain the caller's responsibility. No RAM or runtime access. */
Srw3SkipInputStatus srw3_skip_input_word(Srw3SkipInputFormat format,
                                      int packet_valid,
                                      uint32_t input,
                                      uint16_t *policy_active_high);
#ifdef __cplusplus
}
#endif
#endif
