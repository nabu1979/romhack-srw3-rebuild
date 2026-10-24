/* Android ARM64 host fibers: same cooperative API, no guest scheduler changes. */
#include "psx_fiber.h"
#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>
#include <stdio.h>

#if !defined(__aarch64__) || (!defined(__ANDROID__) && !defined(SRW_FIBER_LINUX_TEST))
#error This backend is only for AArch64
#endif
/* Ordinary AAPCS64 only: not SVE/SME vector PCS or shadow-call-stack. */
#if defined(__ARM_FEATURE_SVE) || defined(__ARM_FEATURE_SME)
#error Unsupported vector PCS feature in cooperative host fiber backend
#endif
#if defined(__has_feature)
# if __has_feature(shadow_call_stack)
#  error ShadowCallStack requires a separate fiber-owned shadow stack
# endif
#endif
struct context { uint64_t x[12], sp, fpcr, fpsr, reserved, d[8]; };
_Static_assert(offsetof(struct context,sp)==96 && offsetof(struct context,fpcr)==104 && offsetof(struct context,fpsr)==112 && offsetof(struct context,d)==128 && sizeof(struct context)==192,"assembly context layout");
struct fiber { struct context ctx; void* allocation; psx_fiber_entry entry; void* arg; const void* owner; };
static _Thread_local struct fiber* current;
static _Thread_local unsigned char owner_cookie;
extern void srw_android_context_swap(struct context*, const struct context*);
extern void srw_android_fiber_bootstrap(void);
static void invalid(void) { fputs("invalid cooperative host fiber operation\n",stderr); abort(); }

psx_fiber_t psx_fiber_convert_thread(void) {
    if(!current) { current=calloc(1,sizeof(*current)); if(current) current->owner=&owner_cookie; }
    return current;
}
psx_fiber_t psx_fiber_current(void) { return current; }
psx_fiber_t psx_fiber_create(size_t size,psx_fiber_entry entry,void* arg) {
    if(!entry) return NULL;
    if(size<16384) size=16384;
    if(size>SIZE_MAX-15) return NULL;
    struct fiber* f=calloc(1,sizeof(*f)); if(!f) return NULL;
    f->allocation=malloc(size+15); if(!f->allocation) { free(f); return NULL; }
    f->entry=entry; f->arg=arg; f->owner=&owner_cookie;
    f->ctx.sp=((uintptr_t)f->allocation+size+15)&~(uintptr_t)15;
    f->ctx.x[0]=(uintptr_t)f; /* x19 bootstrap argument */
    f->ctx.x[11]=(uintptr_t)&srw_android_fiber_bootstrap; /* x30 initial return target */
    __asm__ volatile("mrs %0, fpcr":"=r"(f->ctx.fpcr));
    __asm__ volatile("mrs %0, fpsr":"=r"(f->ctx.fpsr));
    return f;
}
void psx_fiber_switch(psx_fiber_t target) {
    struct fiber* to=target; struct fiber* from=current;
    if(!to || to==from) return;
    if(!from || from->owner!=&owner_cookie || to->owner!=&owner_cookie) invalid();
    current=to;
    srw_android_context_swap(&from->ctx,&to->ctx);
    if(current!=from) invalid();
}
void psx_fiber_destroy(psx_fiber_t value) {
    struct fiber* f=value; if(!f) return;
    if(f==current || f->owner!=&owner_cookie || !f->allocation) invalid();
    free(f->allocation); free(f);
}
__attribute__((noreturn)) void srw_android_fiber_start(void* value) {
    struct fiber* f=value;
    if(f!=current || f->owner!=&owner_cookie || !f->entry) invalid();
    f->entry(f->arg);
    invalid(); /* Original BIOS thread entry must not return either. */
    __builtin_unreachable();
}
