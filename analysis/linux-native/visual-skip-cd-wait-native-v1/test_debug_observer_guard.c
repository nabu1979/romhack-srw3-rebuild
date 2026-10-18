#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "line %d: %s\n", __LINE__, #x); abort(); \
} } while (0)

#define WTRACE_MAX_RANGES 64
#define WTRACE_BOOT_MAX_RANGES 20
#define WTRACE_TRANS_MAX_RANGES 24
#define MMIO_RTRACE_MAX_RANGES 8
typedef struct { uint32_t lo, hi; } Range;
typedef struct {
    int64_t rec_frame;
    uint64_t frame_count;
    int read_watch, cyc_watch, pc_probe, fn_trace, synth_recurse;
    void *wtrace, *wtrace_boot, *wtrace_trans, *mmio_rtrace;
    int nw, nb, nt, nm;
    Range w[WTRACE_MAX_RANGES], b[WTRACE_BOOT_MAX_RANGES];
    Range t[WTRACE_TRANS_MAX_RANGES], m[MMIO_RTRACE_MAX_RANGES];
} State;
static State state;
#define s_rec_frame state.rec_frame
#define s_frame_count state.frame_count
#define g_ram_read_watch_active state.read_watch
#define s_cyc_watch_armed state.cyc_watch
#define s_pc_probe_armed state.pc_probe
#define s_fn_trace_active state.fn_trace
#define s_synth_recurse_armed state.synth_recurse
#define s_wtrace state.wtrace
#define s_wtrace_boot state.wtrace_boot
#define s_wtrace_trans state.wtrace_trans
#define s_mmio_rtrace state.mmio_rtrace
#define s_wtrace_range_count state.nw
#define s_wtrace_boot_range_count state.nb
#define s_wtrace_trans_range_count state.nt
#define s_mmio_rtrace_range_count state.nm
#define s_wtrace_ranges state.w
#define s_wtrace_boot_ranges state.b
#define s_wtrace_trans_ranges state.t
#define s_mmio_rtrace_ranges state.m
#include "debug_observer_guard.inc"

static uint32_t stores[5] = {
    0x801fdff8u, 0x801fdff4u, 0x801fdff0u, 0x801fdfe8u, 0x8013d134u
};
static void ready(void) {
    memset(&state, 0, sizeof(state));
    state.rec_frame = -1;
    state.frame_count = 10;
}
static void expect(int expected) {
    State before;
    uint32_t before_stores[5];
    memcpy(&before, &state, sizeof(state));
    memcpy(before_stores, stores, sizeof(stores));
    CHECK(srw_cd_wait_debug_observers_quiet(stores, 5) == expected);
    CHECK(memcmp(&state, &before, sizeof(state)) == 0);
    CHECK(memcmp(stores, before_stores, sizeof(stores)) == 0);
}
int main(void) {
    ready(); expect(1);
    CHECK(!srw_cd_wait_debug_observers_quiet(NULL, 5));
    CHECK(!srw_cd_wait_debug_observers_quiet(stores, 4));
    CHECK(!srw_cd_wait_debug_observers_quiet(stores, 6));
#ifdef PSX_NO_DEBUG_TOOLS
    state.rec_frame = 10;
    state.read_watch = state.cyc_watch = state.pc_probe = 1;
    state.fn_trace = state.synth_recurse = 1;
    state.nw = -1; expect(1);
#else
    state.rec_frame = 10; expect(0);
    state.rec_frame = 9; expect(1);
    state.rec_frame = 11; expect(1);
    for (unsigned k = 0; k < 5; ++k) {
        ready();
        int *flags[5] = {&state.read_watch, &state.cyc_watch, &state.pc_probe,
                         &state.fn_trace, &state.synth_recurse};
        *flags[k] = 1; expect(0);
    }
    for (unsigned family = 0; family < 3; ++family) {
        for (unsigned word = 0; word < 5; ++word) {
            ready();
            void **ptr = family == 0 ? &state.wtrace :
                         family == 1 ? &state.wtrace_boot : &state.wtrace_trans;
            int *n = family == 0 ? &state.nw : family == 1 ? &state.nb : &state.nt;
            Range *r = family == 0 ? state.w : family == 1 ? state.b : state.t;
            *n = 1;
            const uint32_t phys = stores[word] & 0x1fffffffu;
            r[0] = (Range){phys, phys + 4}; expect(1); /* no live ring */
            *ptr = &state; expect(0);
            r[0] = (Range){phys + 3, phys + 4}; expect(0); /* partial overlap */
            /* Other stack stores can be adjacent: test half-open endpoints on
             * this word directly, then use an unrelated range for admission. */
            CHECK(!srw_cd_wait_debug_overlap4(phys, phys - 4, phys));
            CHECK(!srw_cd_wait_debug_overlap4(phys, phys + 4, phys + 8));
            r[0] = (Range){0x1000u, 0x1004u}; expect(1);
            r[0] = (Range){phys, phys}; expect(1); /* empty range */
            r[0] = (Range){phys + 4, phys}; expect(1); /* reversed range */
        }
    }
    for (unsigned k = 0; k < 2; ++k) {
        ready(); state.nm = 1;
        const uint32_t phys = k ? 0x1f801110u : 0x1f801814u;
        state.m[0] = (Range){phys, phys + 4}; expect(1);
        state.mmio_rtrace = &state; expect(0);
        state.m[0] = (Range){phys + 3, phys + 4}; expect(0);
        state.m[0] = (Range){phys + 4, phys + 8}; expect(1);
    }
    ready(); state.nm = 2; state.mmio_rtrace = &state;
    state.m[0] = (Range){0x1f801800u, 0x1f801804u};
    state.m[1] = (Range){0x1f801070u, 0x1f801078u}; expect(1); /* default CD/INTC */
    ready(); state.nw = 1; state.wtrace = &state;
    state.w[0] = (Range){0x001fdff8u, 0x001fdffcu};
    stores[0] = 0xa01fdff8u; expect(0); stores[0] = 0x801fdff8u;
    for (unsigned k = 0; k < 4; ++k) {
        const int caps[4] = {WTRACE_MAX_RANGES, WTRACE_BOOT_MAX_RANGES,
                             WTRACE_TRANS_MAX_RANGES, MMIO_RTRACE_MAX_RANGES};
        ready(); int *n[4] = {&state.nw, &state.nb, &state.nt, &state.nm};
        *n[k] = -1; expect(0);
        *n[k] = caps[k] + 1; expect(0);
        *n[k] = caps[k]; expect(1);
    }
#endif
    puts("PASS debug observer guard: capture, armed observers, RAM/MMIO ranges, aliases, no mutation");
    return 0;
}
