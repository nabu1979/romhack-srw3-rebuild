/* Synthetic source-linked test. No game process, actual disc, save or SPU read.
 * Reuse unchanged upstream controller tests/stubs, preserving their file notice. */
#define main upstream_fifo_test_main
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wpedantic"
#pragma GCC diagnostic ignored "-Wunused-function"
#include "../../psxrecomp/runtime/tests/test_cdrom_sector_fifo.c"
#pragma GCC diagnostic pop
#undef main
#undef CHECK
static unsigned long long volume_checks;
#define CHECK(x) do {++volume_checks;if(!(x)){fprintf(stderr,"FAIL volume %d: %s\n",__LINE__,#x);exit(1);}}while(0)
#include "cd_volume_runtime.inc"
static void set_matrix(const uint8_t a[4]){
    cdrom_write(0x1f801800u,2);cdrom_write(0x1f801802u,a[0]);cdrom_write(0x1f801803u,a[1]);
    cdrom_write(0x1f801800u,3);cdrom_write(0x1f801802u,a[2]);cdrom_write(0x1f801801u,a[3]);
    cdrom_write(0x1f801800u,0);
}
static void latch(unsigned value){cdrom_write(0x1f801800u,3);cdrom_write(0x1f801803u,value);cdrom_write(0x1f801800u,0);}
static SrwCdVolumeWire captured(void){SrwCdVolumeWire out;CHECK(srw_cd_volume_capture(&out)==SRW_CDV_OK);return out;}
static void absence_and_old_wire(void){
    const uint8_t a[4]={15,128,255,0},b[4]={254,129,32,7};
    const uint32_t n=cdrom_snapshot_bytes();uint8_t *old=malloc(n),*again=malloc(n);
    SrwCdVolumePrepared out={{{{1,2},{3,4}},{{5,6},{7,8}}},123},copy=out;
    CHECK(old&&again);cdrom_snapshot_write(old);set_matrix(a);latch(0x20);set_matrix(b);
    cdrom_snapshot_write(again);CHECK(!memcmp(old,again,n)); /* Different volume, identical old wire. */
    CHECK(srw_cd_volume_prepare(NULL,0,&out)==SRW_CDV_NULL);CHECK(!memcmp(&out,&copy,sizeof out));
    CHECK(srw_cd_volume_prepare(old,n,&out)==SRW_CDV_LENGTH);CHECK(!memcmp(&out,&copy,sizeof out));
    SrwCdVolumeWire before=captured();CHECK(cdrom_snapshot_read(old,n));
    SrwCdVolumeWire after=captured();CHECK(!memcmp(&before,&after,sizeof before)); /* Old reader leaves it live. */
    cdrom_snapshot_write(again);CHECK(!memcmp(old,again,n));
    /* Reinitialization does not provide missing matrix bytes either. */
    cdrom_init(NULL);after=captured();CHECK(!memcmp(&before,&after,sizeof before));
    free(old);free(again);
}
static void registers_and_restore(void){
    const uint8_t zero[4]={0,0,0,0},unity[4]={128,0,0,128};
    unsigned slot,value;
    for(slot=0;slot<8;++slot)for(value=0;value<256;++value){
        uint8_t live[4]={29,71,143,251},pending_values[4]={11,53,137,239};
        SrwCdVolumePrepared p={0};SrwCdVolumeWire wire,again;
        if(slot<4)pending_values[slot]=(uint8_t)value;else live[slot-4]=(uint8_t)value;
        set_matrix(live);latch(0x20);set_matrix(pending_values);wire=captured();
        CHECK(!memcmp(wire.bytes+24,pending_values,4));CHECK(!memcmp(wire.bytes+28,live,4));
        latch(0x01);again=captured();CHECK(!memcmp(&wire,&again,sizeof wire)); /* ADPMute is unmodeled; no latch. */
        CHECK(srw_cd_volume_prepare(wire.bytes,sizeof wire.bytes,&p)==SRW_CDV_OK);
        set_matrix(zero);latch(0x20);again=captured();CHECK(!memcmp(again.bytes+28,zero,4));
        srw_cd_volume_commit(&p);CHECK(p.ready==0);again=captured();CHECK(!memcmp(&wire,&again,sizeof wire));
        latch(0x20);again=captured();CHECK(!memcmp(again.bytes+24,pending_values,4));CHECK(!memcmp(again.bytes+28,pending_values,4));
    }
    set_matrix(unity);latch(0x20);set_matrix(zero);SrwCdVolumeWire saved=captured();SrwCdVolumePrepared p={0};
    CHECK(srw_cd_volume_prepare(saved.bytes,32,&p)==SRW_CDV_OK);
    memset(saved.bytes+24,255,8);srw_cd_volume_commit(&p);SrwCdVolumeWire got=captured();
    CHECK(!memcmp(got.bytes+24,zero,4));CHECK(!memcmp(got.bytes+28,unity,4));
}
static void invalid(void){
    SrwCdVolumeWire good=captured();SrwCdVolumePrepared out={0};out.ready=99;
    SrwCdVolumePrepared before=out;unsigned i,bit;
    for(i=0;i<24;++i)for(bit=0;bit<8;++bit){SrwCdVolumeWire bad=good;bad.bytes[i]^=(uint8_t)(1u<<bit);
        SrwCdVolumeWire live=captured();CHECK(srw_cd_volume_prepare(bad.bytes,32,&out)!=SRW_CDV_OK);
        CHECK(!memcmp(&out,&before,sizeof out));SrwCdVolumeWire after=captured();CHECK(!memcmp(&live,&after,sizeof live));}
    for(i=0;i<32;++i){CHECK(srw_cd_volume_prepare(good.bytes,i,&out)==SRW_CDV_LENGTH);CHECK(!memcmp(&out,&before,sizeof out));}
    CHECK(srw_cd_volume_prepare(good.bytes,SIZE_MAX,&out)==SRW_CDV_LENGTH);CHECK(!memcmp(&out,&before,sizeof out));
    uint8_t unaligned[33];memcpy(unaligned+1,good.bytes,32);CHECK(srw_cd_volume_prepare(unaligned+1,32,&out)==SRW_CDV_OK);
    CHECK(!srw_cd_volume_prepare(good.bytes,32,&out));
    CHECK(srw_cd_volume_encode(NULL,&good)==SRW_CDV_NULL);CHECK(srw_cd_volume_capture(NULL)==SRW_CDV_NULL);
}
static int16_t clamp_expected(int32_t x){return (int16_t)(x>32767?32767:x< -32768?-32768:x);}
static int32_t floor128(int32_t n){return n>=0?n/128:-((-n+127)/128);}
static void future_output(void){
    const uint8_t unity[4]={128,0,0,128},matrix[4]={255,17,63,201},pending_values[4]={3,211,199,5};
    int16_t signal[]={32767,-32768,-16381,16383,127,-127,1234,5678};int16_t wanted[8],restored[8];
    SrwCdVolumePrepared p={0};set_matrix(matrix);latch(0x20);set_matrix(pending_values);SrwCdVolumeWire wire=captured();
    memcpy(wanted,signal,sizeof signal);cd_apply_decode_volume(wanted,4);
    for(unsigned i=0;i<4;++i){int32_t l=signal[2*i],r=signal[2*i+1];
        CHECK(wanted[2*i]==clamp_expected(floor128(l*matrix[0])+floor128(r*matrix[2])));
        CHECK(wanted[2*i+1]==clamp_expected(floor128(l*matrix[1])+floor128(r*matrix[3])));}
    CHECK(srw_cd_volume_prepare(wire.bytes,32,&p)==SRW_CDV_OK);set_matrix(unity);latch(0x20);
    srw_cd_volume_commit(&p);memcpy(restored,signal,sizeof signal);cd_apply_decode_volume(restored,4);
    CHECK(!memcmp(restored,wanted,sizeof wanted));latch(0x20);memcpy(restored,signal,sizeof signal);cd_apply_decode_volume(restored,4);
    for(unsigned i=0;i<4;++i){int32_t l=signal[2*i],r=signal[2*i+1];
        CHECK(restored[2*i]==clamp_expected(floor128(l*pending_values[0])+floor128(r*pending_values[2])));
        CHECK(restored[2*i+1]==clamp_expected(floor128(l*pending_values[1])+floor128(r*pending_values[3])));}
}
int main(void){
    CHECK(SRW_CD_VOLUME_RUNTIME_READY==0);CHECK(upstream_fifo_test_main()==0);
    cdrom_init(NULL);absence_and_old_wire();registers_and_restore();invalid();future_output();
    printf("CD volume stage: %llu checks passed; existing controller FIFO regression also passed; runtime unconnected\n",volume_checks);
    return 0;
}
