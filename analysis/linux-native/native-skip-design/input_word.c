#include "input_word.h"
#include <stddef.h>

Srw3SkipInputStatus srw3_skip_input_word(Srw3SkipInputFormat format,
                                      int packet_valid, uint32_t input,
                                      uint16_t *policy_active_high) {
    uint16_t result;
    if (policy_active_high == NULL) return SRW3_SKIP_INPUT_BAD_OUTPUT;
    if (format != SRW3_SKIP_INPUT_SIO_ACTIVE_LOW &&
        format != SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH)
        return SRW3_SKIP_INPUT_BAD_FORMAT;
    if (packet_valid != 1) return SRW3_SKIP_INPUT_INVALID_PACKET;
    if (input > UINT16_MAX) return SRW3_SKIP_INPUT_OUT_OF_RANGE;
    if (format == SRW3_SKIP_INPUT_SIO_ACTIVE_LOW)
        result = (uint16_t)(input ^ UINT32_C(0xffff));
    else
        result = (uint16_t)((input >> 8) | ((input & UINT32_C(0xff)) << 8));
    *policy_active_high = result;
    return SRW3_SKIP_INPUT_OK;
}
