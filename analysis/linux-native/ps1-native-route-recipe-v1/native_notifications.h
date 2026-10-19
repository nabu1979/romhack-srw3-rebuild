#ifndef SRW_NATIVE_SKIP_NOTIFICATIONS_H
#define SRW_NATIVE_SKIP_NOTIFICATIONS_H
// Newly authored private integration; no new license grant.
#include <stdint.h>
struct CPUState;
enum {
 SRW_VISUAL_INPUT_BEGIN=1, SRW_VISUAL_INPUT_PORT_BEGIN=2,
 SRW_VISUAL_INPUT_HEADER=3, SRW_VISUAL_INPUT_VALID_BRANCH=4,
 SRW_VISUAL_INPUT_WORD=5, SRW_VISUAL_INPUT_PUBLISH=6,
 SRW_VISUAL_VM_ROOT_RESET=7, SRW_VISUAL_VM_DISPATCH=8,
 SRW_VISUAL_VM_RETURN=9, SRW_VISUAL_CONFIRM_ENTER=10,
 SRW_VISUAL_ANIMATION_BEGIN=11, SRW_VISUAL_COMMIT_ENTER=12,
 SRW_VISUAL_COMMIT_TAIL=13
};
#ifdef __cplusplus
extern "C" {
#endif
// Read-only notifications; no return may redirect guest control flow.
void srw_native_skip_note(const struct CPUState*,uint32_t,uint32_t,uint32_t);
// Explicit game adaptation contracts, separate from notification API.
// Confirm returns authorize one local Circle bit only; no pad-bank writes.
int srw_native_skip_confirm(const struct CPUState*,uint32_t);
int srw_native_skip_player_confirm(const struct CPUState*);
// Selects original D0 true arm only for this validated battle request.
// Caller changes its local branch predicate; persistent game flag is untouched.
int srw_native_skip_branch(const struct CPUState*);
#ifdef __cplusplus
}
#endif
#endif
