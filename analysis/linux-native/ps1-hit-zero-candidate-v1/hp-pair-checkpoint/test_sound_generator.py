from pathlib import Path
import prepare_sound_attestation as p
src=(p.R/'private/project/generated/SLPS_025.30_full_116.c').read_text();out=p.transform(src)
assert out.count('srw_map_sound_block(')==10
for pc in p.SITES:
 start=out.index(f'block_{pc:08X}:\n');at=out.index(f'    srw_map_sound_block(cpu, 0x{pc:08X}u);',start)
 assert out.index(f'if (psx_slice_block(cpu, 0x{pc:08X}u',start)<at<out.index(f'psx_icache_fetch(cpu, 0x{pc:08X}u',start)
 assert out[start:at].count('cpu->write')==0
for bad in [out,src.replace('block_80056ED4:', 'block_NOT_ED4:'),src+'\n'+src]:
 try:p.transform(bad)
 except AssertionError:pass
 else:raise AssertionError('accepted malformed/repeated generation')
print('PASS exact nine hooks; post-yield/pre-instruction, inverse byte equality, bad/duplicate source refused')
