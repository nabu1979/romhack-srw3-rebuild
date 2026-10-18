/* Include once at the END of the exact pinned runtime/src/mdec.c.
 * This file is not included by the live runtime. Independent tests include the
 * original unchanged mdec.c followed by this prospective additive adapter.
 * Private prototype: no additional license grant. Existing notices retained. */
#include "mdec_checkpoint_stage.h"
#include <assert.h>
/* Fault-injection overrides must remain libc malloc/realloc/free-compatible,
 * including FREE(NULL). Runtime growth reallocates committed output, and
 * post-commit dispose frees old runtime-allocated buffers. No arena allocators. */
#ifndef SRW_MDEC_STAGE_ALLOC
#define SRW_MDEC_STAGE_ALLOC malloc
#endif
#ifndef SRW_MDEC_STAGE_FREE
#define SRW_MDEC_STAGE_FREE free
#endif
struct SrwMdecPrepared {
    MDECState candidate;
    uint64_t color_cycle;
    unsigned ready;
};
static uint16_t srw_mdec_u16(const uint8_t *p) {
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}
static uint32_t srw_mdec_u32(const uint8_t *p) {
    return (uint32_t)srw_mdec_u16(p) | ((uint32_t)srw_mdec_u16(p+2) << 16);
}
static uint64_t srw_mdec_u64(const uint8_t *p) {
    return (uint64_t)srw_mdec_u32(p) | ((uint64_t)srw_mdec_u32(p+4) << 32);
}
SrwMdecStageError srw_mdec_checkpoint_prepare(const uint8_t *p, uint32_t len,
                                            uint64_t clock,
                                            SrwMdecPrepared **out) {
    MDECState n;
    SrwMdecPrepared *next;
    uint32_t count, size, pos, i, command;
    uint64_t age;
    if (!p || !out) return SRW_MDEC_NULL;
    if (len < 340u) return SRW_MDEC_LENGTH;
    if (srw_mdec_u32(p) != 2u) return SRW_MDEC_VERSION;
    if (srw_mdec_u32(p+52) || srw_mdec_u32(p+56)) return SRW_MDEC_RESERVED;
    count=srw_mdec_u32(p+324); size=srw_mdec_u32(p+328);
    pos=srw_mdec_u32(p+48); command=srw_mdec_u32(p+4);
    if (srw_mdec_u32(p+8) || count || p[64] || p[65]) return SRW_MDEC_ACTIVE;
    if (size > MDEC_SNAP_OUTPUT_MAX || (uint64_t)len != 340ull+size ||
        pos>size || (size && pos==size) || size%64u || pos%4u) return SRW_MDEC_COUNTS;
    if (p[60]>1u || p[61]>1u || p[62]>3u || p[63]!=4u || p[66]>1u || p[67]>1u)
        return SRW_MDEC_FLAGS;
    /* init/soft_reset use command=0 and depth=3; a completed command derives
     * these output flags directly from its original command word. */
    if (!(command==0u && p[60]==0u && p[61]==0u && p[62]==3u) &&
        (p[60]!=((command>>25)&1u) || p[61]!=((command>>26)&1u) ||
         p[62]!=((command>>27)&3u))) return SRW_MDEC_FLAGS;
    if (srw_mdec_u32(p+24)>MDEC_STOP_Y3 ||
        srw_mdec_u32(p+28)!=srw_mdec_u32(p+32) ||
        srw_mdec_u32(p+20)>srw_mdec_u32(p+32) ||
        srw_mdec_u32(p+16)>srw_mdec_u32(p+20) ||
        srw_mdec_u32(p+32)>131070u) return SRW_MDEC_COUNTS;
    memset(&n,0,sizeof n);
    n.command=command; n.last_status=srw_mdec_u32(p+12);
    n.decode_macroblocks=srw_mdec_u32(p+16); n.decode_blocks=srw_mdec_u32(p+20);
    n.decode_stop_reason=srw_mdec_u32(p+24); n.decode_input_pos=srw_mdec_u32(p+28);
    n.decode_input_end=srw_mdec_u32(p+32); n.dma_in_words=srw_mdec_u32(p+36);
    n.dma_out_words=srw_mdec_u32(p+40); n.dma_read_underflows=srw_mdec_u32(p+44);
    n.output_pos=pos; n.output_bit15=p[60]; n.output_signed=p[61];
    n.output_depth=p[62]; n.current_block=p[63];
    n.enable_dma_in=p[66]; n.enable_dma_out=p[67];
    memcpy(n.y_quant,p+68,64); memcpy(n.uv_quant,p+132,64);
    for (i=0;i<64u;++i) {
        uint16_t bits=srw_mdec_u16(p+196+2u*i);
        int32_t value=bits<=32767u ? (int32_t)bits : (int32_t)bits-65536;
        /* Source SET_SCALE stores arithmetic i16>>3; reset stores zero. */
        if (value < -4096 || value > 4095) return SRW_MDEC_TABLE;
        n.scale[i]=(int16_t)value;
    }
    age=srw_mdec_u64(p+332);
    if (age!=UINT64_MAX && age>clock) return SRW_MDEC_COUNTS;
    next=(SrwMdecPrepared *)SRW_MDEC_STAGE_ALLOC(sizeof *next);
    if (!next) return SRW_MDEC_ALLOCATION;
    memset(next,0,sizeof *next);
    if (size) {
        n.output=(uint8_t *)SRW_MDEC_STAGE_ALLOC(size);
        if (!n.output) { SRW_MDEC_STAGE_FREE(next); return SRW_MDEC_ALLOCATION; }
        memcpy(n.output,p+340,size);
    }
    n.output_size=size; n.output_cap=size;
    next->candidate=n;
    next->color_cycle=age==UINT64_MAX ? MDEC_NEVER_DECODED : clock-age;
    next->ready=1u;
    *out=next;
    return SRW_MDEC_OK;
}
void srw_mdec_checkpoint_commit(SrwMdecPrepared *p) {
    MDECState old;
    assert(p && p->ready==1u);
    old=mdec;
    mdec=p->candidate;
    mdec_last_color_decode_cycle=p->color_cycle;
    p->candidate=old; /* Replaced buffers stay owned until post-commit dispose. */
    p->ready=0u;
}
void srw_mdec_checkpoint_dispose(SrwMdecPrepared *p) {
    if (!p) return;
    SRW_MDEC_STAGE_FREE(p->candidate.input);
    SRW_MDEC_STAGE_FREE(p->candidate.output);
    SRW_MDEC_STAGE_FREE(p);
}
