#ifndef SRW_VISUAL_GAME_NOTIFICATIONS_H
#define SRW_VISUAL_GAME_NOTIFICATIONS_H
#include <stdint.h>
struct CPUState;
#ifdef __cplusplus
extern "C" {
#endif
/* Title ABI implemented by runtime_bridge.cpp and title_decoder.cpp.
 * Serialized emulation thread, nonthrowing, no guest re-entry, no guest writes.
 * Event IDs describe completed original operations or admitted basic blocks.
 * No callback return may replace any original store, transfer or instruction. */
enum SrwVisualGameEvent {
    SRW_VISUAL_INPUT_BEGIN=1,
    SRW_VISUAL_INPUT_PORT_BEGIN=2,
    SRW_VISUAL_INPUT_HEADER=3,
    SRW_VISUAL_INPUT_VALID_BRANCH=4,
    SRW_VISUAL_INPUT_WORD=5,
    SRW_VISUAL_INPUT_PUBLISH=6,
    SRW_VISUAL_VM_ROOT_RESET=7,
    SRW_VISUAL_VM_DISPATCH=8,
    SRW_VISUAL_VM_RETURN=9,
    SRW_VISUAL_CONFIRM_ENTER=10,
    SRW_VISUAL_ANIMATION_BEGIN=11,
    SRW_VISUAL_COMMIT_ENTER=12,
    SRW_VISUAL_COMMIT_TAIL=13
};
void srw_visual_game_note(const struct CPUState*, uint32_t event,
                          uint32_t argument0, uint32_t argument1);
/* Returns exactly 1 only for one eligible fresh square request. The splice
 * then ORs 0x20 into local S0 before the original circle test. It never sets
 * pad banks or the shared game-synthetic field. All other returns are inert.
 * argument is the actual synthetic value already loaded by the original
 * game before its original clear, not a later read of that cleared field. */
int srw_visual_game_confirm(const struct CPUState*, uint32_t game_synthetic);
#ifdef __cplusplus
}
#endif
#endif
