/* Prospective include at END of the exact pinned runtime/src/cdrom.c.
 * No existing reader/writer is changed; tests append this include to a separate
 * source-linked executable. Personal prototype, no additional license grant. */
#include "cd_volume_wire.h"
#include <assert.h>
SrwCdVolumeError srw_cd_volume_capture(SrwCdVolumeWire *out){
    SrwCdVolumeState state;
    unsigned i,j;
    if(!out)return SRW_CDV_NULL;
    for(i=0;i<2;++i)for(j=0;j<2;++j){
        state.pending[i][j]=cd_pending_vol[i][j];state.live[i][j]=cd_decode_vol[i][j];
    }
    return srw_cd_volume_encode(&state,out);
}
void srw_cd_volume_commit(SrwCdVolumePrepared *p){
    unsigned i,j;
    assert(p&&p->ready==SRW_CD_VOLUME_PREPARED);
    for(i=0;i<2;++i)for(j=0;j<2;++j){
        cd_pending_vol[i][j]=p->value.pending[i][j];cd_decode_vol[i][j]=p->value.live[i][j];
    }
    p->ready=0; /* Host one-use token; never serialized. */
}
