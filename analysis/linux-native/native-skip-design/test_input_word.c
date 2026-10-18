#include "input_word.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static uint64_t checks;
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static void rejected(Srw3SkipInputFormat format, int valid, uint32_t input,
                     Srw3SkipInputStatus expected) {
    uint16_t out = UINT16_C(0x5a39);
    CHECK(srw3_skip_input_word(format, valid, input, &out) == expected);
    CHECK(out == UINT16_C(0x5a39));
}

int main(void) {
    uint16_t out = 0, other = 0;
    for (uint32_t word = 0; word <= UINT16_MAX; ++word) {
        CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, 1, word, &out) == SRW3_SKIP_INPUT_OK);
        CHECK(out == (uint16_t)(UINT16_MAX - word));
        CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 1, word, &out) == SRW3_SKIP_INPUT_OK);
        CHECK(out == (uint16_t)(((word % 256) * 256) + (word / 256)));
        /* Packet byte serialization + active-high game-held construction. */
        const uint32_t packet2 = word & 255, packet3 = word >> 8;
        const uint32_t bank = ((packet2 * 256 + packet3) ^ UINT32_C(0xffff));
        CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 1, bank, &out) == SRW3_SKIP_INPUT_OK);
        CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, 1, word, &other) == SRW3_SKIP_INPUT_OK);
        CHECK(out == other);
        rejected(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, 0, word, SRW3_SKIP_INPUT_INVALID_PACKET);
        rejected(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 0, word, SRW3_SKIP_INPUT_INVALID_PACKET);
    }
    rejected(SRW3_SKIP_INPUT_UNKNOWN, 1, 0, SRW3_SKIP_INPUT_BAD_FORMAT);
    rejected((Srw3SkipInputFormat)-1, 1, 0, SRW3_SKIP_INPUT_BAD_FORMAT);
    rejected((Srw3SkipInputFormat)3, 1, 0, SRW3_SKIP_INPUT_BAD_FORMAT);
    rejected(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, -1, 0, SRW3_SKIP_INPUT_INVALID_PACKET);
    rejected(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 2, 0, SRW3_SKIP_INPUT_INVALID_PACKET);
    rejected(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, 1, UINT32_C(0x10000), SRW3_SKIP_INPUT_OUT_OF_RANGE);
    rejected(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 1, UINT32_MAX, SRW3_SKIP_INPUT_OUT_OF_RANGE);
    CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, 1, 0, NULL) == SRW3_SKIP_INPUT_BAD_OUTPUT);
    CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 1, 0x80, &out) == SRW3_SKIP_INPUT_OK);
    CHECK(out == 0x8000);
    CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_SIO_ACTIVE_LOW, 1, 0x7fff, &out) == SRW3_SKIP_INPUT_OK);
    CHECK(out == 0x8000);
    CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 1, 0x20, &out) == SRW3_SKIP_INPUT_OK);
    CHECK(out == 0x2000);
    /* A mislabeled policy word would be swapped again. Caller must retain
     * origin; the mathematical converter cannot discover a false tag. */
    CHECK(srw3_skip_input_word(SRW3_SKIP_INPUT_GAME_BANK_ACTIVE_HIGH, 1, 0x8000, &out) == SRW3_SKIP_INPUT_OK);
    CHECK(out == 0x80);
    printf("PASS %" PRIu64 " checks; pure scalar converter only\n", checks);
    return 0;
}
