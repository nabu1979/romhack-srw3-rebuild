/* Independent runtime-subsystem test, never links or executes a game. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__FILE__,__LINE__,#x); exit(1); } } while (0)
uint64_t s_frame_count=0, psx_cycle_count=123456789u;
#define PSX_NO_DEBUG_TOOLS 1
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wpedantic"
#pragma GCC diagnostic ignored "-Wunused-function"
#include "../../psxrecomp/runtime/src/mdec.c"
#pragma GCC diagnostic pop
static unsigned alloc_calls, free_calls, fail_at;
static void *stage_alloc(size_t n) { ++alloc_calls; return fail_at==alloc_calls ? NULL : malloc(n); }
static void stage_free(void *p) { if(p)++free_calls; free(p); }
#define SRW_MDEC_STAGE_ALLOC stage_alloc
#define SRW_MDEC_STAGE_FREE stage_free
#include "mdec_checkpoint_stage.inc"

static void u32(uint8_t *p,uint32_t v) { unsigned i;for(i=0;i<4;++i)p[i]=(uint8_t)(v>>(8u*i)); }
static uint8_t *snapshot(uint32_t *len) { uint8_t *p;*len=mdec_snapshot_bytes();p=(uint8_t *)malloc(*len);CHECK(p);mdec_snapshot_write(p);return p; }
static void reset_runtime(void) { free(mdec.input);free(mdec.output);mdec.input=NULL;mdec.output=NULL;mdec_init();psx_cycle_count=123456789u; }
static uint8_t *fixture(int nonempty,uint32_t *len) {
    unsigned i;reset_runtime();
    if(nonempty) {
        mdec_write(0,0x40000001u); /* Original quant-table path, 64 halfwords. */
        for(i=0;i<32;++i)mdec_write(0,0x01020304u+i);
        mdec_write(0,0x60000000u); /* Original scale path, not fabricated tables. */
        for(i=0;i<32;++i)mdec_write(0,0xfff87fffu+i);
        mdec_write(4,0x60000000u);
        mdec_write(0,0x38000006u); /* Six minimal RLE blocks -> 512-byte colour FIFO. */
        for(i=0;i<6;++i)mdec_write(0,0xfe000000u);
        CHECK(mdec.output_size==512u);CHECK(!mdec.busy);CHECK(!mdec.input_count);
        (void)mdec_dma_read_word();CHECK(mdec.output_pos==4u);
    }
    return snapshot(len);
}
static void unchanged(const MDECState *before,uint64_t time,const uint8_t *wire,uint32_t n) {
    uint32_t after_n;uint8_t *after=snapshot(&after_n);
    CHECK(memcmp(before,&mdec,sizeof mdec)==0);CHECK(time==mdec_last_color_decode_cycle);
    CHECK(after_n==n);CHECK(memcmp(after,wire,n)==0);free(after);
}
static void rejected(const uint8_t *wire,uint32_t len,SrwMdecStageError expected) {
    uint32_t old_n;uint8_t *old=snapshot(&old_n);MDECState before=mdec;
    uint64_t time=mdec_last_color_decode_cycle;SrwMdecPrepared *sentinel=NULL,*out;
    /* A real earlier candidate must remain owned and unchanged on rejection. */
    CHECK(srw_mdec_checkpoint_prepare(old,old_n,psx_cycle_count,&sentinel)==SRW_MDEC_OK);
    out=sentinel;
    CHECK(srw_mdec_checkpoint_prepare(wire,len,psx_cycle_count,&out)==expected);
    CHECK(out==sentinel);unchanged(&before,time,old,old_n);
    srw_mdec_checkpoint_dispose(sentinel);free(old);
}
static void differential(const uint8_t *wire,uint32_t len,uint64_t clock) {
    uint8_t *ref,*got,*before_wire;uint32_t rn,gn,bn;SrwMdecPrepared *p=NULL;
    MDECState before;uint64_t time;unsigned calls;
    reset_runtime();psx_cycle_count=clock;
    CHECK(mdec_snapshot_read(wire,len));ref=snapshot(&rn);
    reset_runtime();mdec_write(0,0x60000000u);mdec_write(0,0x12345678u); /* Different ACTIVE live destination. */
    before=mdec;time=mdec_last_color_decode_cycle;before_wire=snapshot(&bn);
    /* Subsystem staging does not decide whether current whole-machine load is safe. */
    CHECK(srw_mdec_checkpoint_prepare(wire,len,clock,&p)==SRW_MDEC_OK);
    unchanged(&before,time,before_wire,bn);calls=alloc_calls;
    psx_cycle_count=clock;srw_mdec_checkpoint_commit(p);
    CHECK(alloc_calls==calls);CHECK(p->ready==0u);got=snapshot(&gn);
    CHECK(rn==gn);CHECK(memcmp(ref,got,rn)==0);
    /* Old destination allocations remain safely owned by the handle until dispose. */
    CHECK(p->candidate.input==before.input);CHECK(p->candidate.output==before.output);
    srw_mdec_checkpoint_dispose(p);
    free(ref);free(got);free(before_wire);
    /* The next legitimate command still reserves input capacity and completes. */
    mdec_write(0,0x60000000u);for(unsigned i=0;i<32;++i)mdec_write(0,0x76543210u+i);
    CHECK(!mdec.busy);CHECK(mdec.input_cap>=64u);
}
static void valid_and_allocation(void) {
    unsigned k;uint32_t n;uint8_t *wire=fixture(1,&n);SrwMdecPrepared *p=NULL;
    for(k=0;k<3;++k)differential(wire,n,k==0?0u:k==1?123456789u:UINT64_MAX-10000u);
    for(k=1;k<=2;++k) {
        MDECState before=mdec;uint64_t t=mdec_last_color_decode_cycle;uint32_t sn;
        uint8_t *s=snapshot(&sn);alloc_calls=0;free_calls=0;fail_at=k;
        CHECK(srw_mdec_checkpoint_prepare(wire,n,psx_cycle_count,&p)==SRW_MDEC_ALLOCATION);
        CHECK(!p);CHECK(alloc_calls==k);CHECK(free_calls==k-1);
        unchanged(&before,t,s,sn);free(s);fail_at=0;
    }
    /* Abandon success without commit cannot change canonical state. */
    {MDECState before=mdec;uint64_t t=mdec_last_color_decode_cycle;uint32_t sn;uint8_t *s=snapshot(&sn);
     CHECK(srw_mdec_checkpoint_prepare(wire,n,psx_cycle_count,&p)==SRW_MDEC_OK);
     memset(wire+340,0x5a,n-340); /* Candidate owns a copy, no mutable-file TOCTOU. */
     CHECK(p->candidate.output[0]!=0x5a);srw_mdec_checkpoint_dispose(p);p=NULL;
     unchanged(&before,t,s,sn);free(s);}
    free(wire);wire=fixture(0,&n);differential(wire,n,123456789u);free(wire);
}
static void malformed(void) {
    uint32_t n;uint8_t *wire=fixture(1,&n),*x=(uint8_t *)malloc(n+1);unsigned i;
    CHECK(x);rejected(NULL,n,SRW_MDEC_NULL);
    for(i=0;i<340;++i)rejected(wire,i,SRW_MDEC_LENGTH);
    memcpy(x,wire,n);u32(x,1);rejected(x,n,SRW_MDEC_VERSION);
    for(i=52;i<60;++i){memcpy(x,wire,n);x[i]=1;rejected(x,n,SRW_MDEC_RESERVED);}
    for(i=0;i<4;++i){unsigned a[]={8,324,64,65};memcpy(x,wire,n);x[a[i]]=1;rejected(x,n,SRW_MDEC_ACTIVE);}
    for(i=60;i<68;++i){if(i==64||i==65)continue;memcpy(x,wire,n);x[i]=255;rejected(x,n,SRW_MDEC_FLAGS);}
    memcpy(x,wire,n);x[60]^=1;rejected(x,n,SRW_MDEC_FLAGS);
    memcpy(x,wire,n);u32(x+328,0xffffffffu);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+48,512u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+328,32u);rejected(x,372u,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+48,513u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+48,1u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+24,8u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+28,13u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+28,11u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+20,13u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+16,7u);rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);memset(x+332,0xff,8);x[332]=0xfe;rejected(x,n,SRW_MDEC_COUNTS);
    memcpy(x,wire,n);u32(x+32,131071u);rejected(x,n,SRW_MDEC_COUNTS);
    for(i=0;i<64;++i){memcpy(x,wire,n);x[196+2*i]=0; x[197+2*i]=0x10;rejected(x,n,SRW_MDEC_TABLE);}
    rejected(wire,n-1,SRW_MDEC_COUNTS);memcpy(x,wire,n);x[n]=0;rejected(x,n+1,SRW_MDEC_COUNTS);
    {SrwMdecPrepared *p=NULL;CHECK(srw_mdec_checkpoint_prepare(wire,n,0,NULL)==SRW_MDEC_NULL);
     uint8_t *unaligned=(uint8_t *)malloc(n+1);CHECK(unaligned);memcpy(unaligned+1,wire,n);
     CHECK(srw_mdec_checkpoint_prepare(unaligned+1,n,0,&p)==SRW_MDEC_OK);srw_mdec_checkpoint_dispose(p);free(unaligned);}
    free(wire);free(x);
}
static void mutations(void) {
    uint32_t n;uint8_t *wire=fixture(1,&n),*x=(uint8_t *)malloc(n);unsigned i;CHECK(x);
    for(i=0;i<4096;++i) {
        SrwMdecPrepared *p=NULL;SrwMdecStageError e;MDECState before=mdec;
        uint64_t t=mdec_last_color_decode_cycle;uint32_t sn;uint8_t *s=snapshot(&sn);
        memcpy(x,wire,n);x[(i*277u)%n]^=(uint8_t)(1u<<(i%8u));
        e=srw_mdec_checkpoint_prepare(x,n,123456789u,&p);unchanged(&before,t,s,sn);free(s);
        if(e==SRW_MDEC_OK){CHECK(p);srw_mdec_checkpoint_dispose(p);if(i%31u==0)differential(x,n,123456789u);}
        else CHECK(!p);
    }
    free(wire);free(x);
}
int main(void) {
    mdec_init();valid_and_allocation();malformed();mutations();
    free(mdec.input);free(mdec.output);mdec.input=NULL;mdec.output=NULL;
    printf("MDEC staged quiescent restore: %u checks passed; real runtime source, no game execution\n",checks);
    return 0;
}
