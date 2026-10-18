#ifndef SRW_CD_VOLUME_WIRE_H
#define SRW_CD_VOLUME_WIRE_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Personal prototype, no additional license grant. An additional mandatory
 * whole-machine section; never an ordinary memcard or inferred old-save value. */
#define SRW_CD_VOLUME_WIRE_BYTES 32u
#define SRW_CD_VOLUME_PREPARED 0x31564443u
#define SRW_CD_VOLUME_RUNTIME_READY 0
/* Matrix indices are [CD source channel][SPU output channel], not reversed. */
typedef struct SrwCdVolumeState { uint8_t pending[2][2], live[2][2]; } SrwCdVolumeState;
typedef struct SrwCdVolumeWire { uint8_t bytes[SRW_CD_VOLUME_WIRE_BYTES]; } SrwCdVolumeWire;
typedef struct SrwCdVolumePrepared { SrwCdVolumeState value; uint32_t ready; } SrwCdVolumePrepared;
typedef enum SrwCdVolumeError {
    SRW_CDV_OK=0, SRW_CDV_NULL, SRW_CDV_LENGTH, SRW_CDV_MAGIC,
    SRW_CDV_VERSION, SRW_CDV_RESERVED
} SrwCdVolumeError;
/* Exact 32-byte schema. Immutable readable input; reporting/output must not
 * alias inputs. Every rejected call leaves its destination unchanged. All 256
 * values of each matrix byte are legitimate register values, including >128. */
SrwCdVolumeError srw_cd_volume_encode(const SrwCdVolumeState*,SrwCdVolumeWire*);
SrwCdVolumeError srw_cd_volume_prepare(const uint8_t*,size_t,SrwCdVolumePrepared*);
/* Prospective additive runtime adapter. Not linked into any current runtime.
 * Capture requires the same serialized immutable lease as every other section.
 * Commit requires a successfully prepared one-use value plus a fully prepared
 * machine bundle; it changes only these 8 bytes and consumes the host handle.
 * The outer source/build/profile gate and safe boundary remain mandatory. */
SrwCdVolumeError srw_cd_volume_capture(SrwCdVolumeWire*);
void srw_cd_volume_commit(SrwCdVolumePrepared*);
#ifdef __cplusplus
}
#endif
#endif
