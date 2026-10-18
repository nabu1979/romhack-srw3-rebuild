#include "cd_volume_wire.h"
#include <string.h>
static const uint8_t magic[8]={'S','R','W','C','D','V','0','1'};
static uint16_t u16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
SrwCdVolumeError srw_cd_volume_encode(const SrwCdVolumeState *s,SrwCdVolumeWire *out){
    SrwCdVolumeWire next={{0}};
    unsigned i,j,k=24;
    if(!s||!out)return SRW_CDV_NULL;
    memcpy(next.bytes,magic,8);next.bytes[8]=1;next.bytes[10]=SRW_CD_VOLUME_WIRE_BYTES;
    for(i=0;i<2;++i)for(j=0;j<2;++j)next.bytes[k++]=s->pending[i][j];
    for(i=0;i<2;++i)for(j=0;j<2;++j)next.bytes[k++]=s->live[i][j];
    *out=next;return SRW_CDV_OK;
}
SrwCdVolumeError srw_cd_volume_prepare(const uint8_t *p,size_t n,SrwCdVolumePrepared *out){
    SrwCdVolumePrepared next={{{{0,0},{0,0}},{{0,0},{0,0}}},0};
    unsigned i,j,k=24;
    if(!p||!out)return SRW_CDV_NULL;
    if(n!=SRW_CD_VOLUME_WIRE_BYTES)return SRW_CDV_LENGTH;
    if(memcmp(p,magic,8))return SRW_CDV_MAGIC;
    if(u16(p+8)!=1u)return SRW_CDV_VERSION;
    if(u16(p+10)!=SRW_CD_VOLUME_WIRE_BYTES)return SRW_CDV_LENGTH;
    for(i=12;i<24;++i)if(p[i])return SRW_CDV_RESERVED;
    for(i=0;i<2;++i)for(j=0;j<2;++j)next.value.pending[i][j]=p[k++];
    for(i=0;i<2;++i)for(j=0;j<2;++j)next.value.live[i][j]=p[k++];
    next.ready=SRW_CD_VOLUME_PREPARED;*out=next;return SRW_CDV_OK;
}
