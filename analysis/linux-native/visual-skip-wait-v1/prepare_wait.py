#!/usr/bin/env python3
"""Create a new private runtime with visual v4 and source-bound wait v1.

No generated shard or original runtime is edited. Private expected instruction
bytes are emitted only after BOOT, shard172, runtime and authored pins match.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil, struct

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('visual_v4_prepare',HERE.parent/'visual-skip-runtime-v4/prepare_runtime.py')
v4=importlib.util.module_from_spec(spec);spec.loader.exec_module(v4)
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={
 'runtime/src/psx_cycles.c':'1bffce1d408336471196fdf43f814423b48079e79e0870836628cfd07a0b6b29',
 'runtime/src/interrupts.c':'c590e6dab481915a6649aa13e57c7666581bb248f865bd9050c017ae258fa373',
 'runtime/src/memory.c':'32063349188a99b6651e84ebfa3ce8061137a2abac9b85d1c5045b468684b915',
 'runtime/include/cpu_state.h':'9b9f3b9406da827aacecb71ac01062dcc8d223b443c41ece1895ed11233b74fe',
 'runtime/include/psx_cyc.h':'ce8622933e7321b7dadc945cc4a0c03a2232c8df18421aaee8be31a6c61f36b2',
 'runtime/include/psx_icache.h':'fc9454ae4fe06bfe337e0a218ea37c890baab99f4cd7d6659b84a8cee9c42005',
 'runtime/src/psx_icache.c':'d22ffe2bc12c49d87fa6094742bfb6d1cbdd849e902b6595d8ab35b16c40aa17',
 'runtime/include/psx_memory.h':'12216569ce2096dca26146de1ebb5c92f41340f6e252e3034df21869e02cbac3',
 'runtime/include/psx_cycles.h':'d52d4390d5735810fb9cf126f2f6bd4c27358a9f330d6dd1a29df7357f6f9bdc',
 'runtime/include/psx_cycle_freeze.h':'12686240885002e384956561561bd00e2d430ad5b17fa120fe2a19e9f61c4bac',
}
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
SHARD_SHA='283e5031e65bdaefd3fe18b5185fb5db7c2af40762b0443d12849b4f99d4eecd'
WAIT_SHA='f109caea871d4252eb2db2bc82777246514891226ae6f534a175216700f2e3bc'
AUTHOR_PINS={'wait_plan.h': 'bbffa063f34c4e9ca11b87261c9eb2609a6c68c145a1d10fefa69ba70202da61', 'wait_plan.cpp': '83503988069160235b1754681ff5a1c9f7a94262e084d53d903af701593bf7b1', 'wait_runtime.h': 'b446cdb26761c415c96bf9c3b4bd94c8a284e18ac8c9beaa85ac1cfe9425aa05', 'wait_runtime.cpp': '5cc941a5dee9d9afc23f95394f42fce9adab124a33f647e637d2ded79be4254f', 'internal_distance.inc': '90ccc8829fcb749571b0f48bf189eb611e16ea7d2bbdc5f04acc0dd13fe7aaa0', 'interrupt_seam.inc': 'cd67dc6b24356a4c6b241d666e2c67a550f921e0c94e3642ec644a865aa0f5ef', 'plain_word.inc': 'bc5ce36a5ae6eea31d909276dea135b273884d6faecc8fd88a0c126812959b7e', '../visual-skip-runtime-v4/prepare_runtime.py': 'a9845e82d1f75406487351d8169901631ebb19b7f0d11d70207627c2e6cff9c0', '../visual-skip-runtime-v4/runtime_host.inc': '45e7402359c592b0f5d8c2b492fa66d3628c4201ca013d7d74d8f4b91e6da681', '../visual-skip-runtime-v4/host_output_scope.h': 'c8c83d0d7fd1f2fa9d7db927fa3a0a27d56f24a800a4bd02ccb3b184fa804a72', '../visual-skip-runtime-v4/drc_output_reset.h': '8ba30dd55ecb35c73ab9868d75cb8297cdd717f87002dc669f1195427d50c0ec', '../visual-skip-runtime-v4/srw_visual_skip_host.h': '24f988274f612ffcd299b771ffec9b50dba61c9bbc6fafe6458ac4aee398fa7c', '../visual-skip-runtime-v4/debug_input_pending.inc': '7f2fec18842ea39b084410a4a6a6da01249ac25db2db6d636e3a0a2c3da056ce'}

def prepare(source,boot,generated):
    for name,digest in AUTHOR_PINS.items():v4.require(sha((HERE/name).read_bytes())==digest,"unapproved authored dependency "+name)
    for name,digest in PINS.items():v4.require(sha((source/name).read_bytes())==digest,'unapproved wait dependency '+name)
    data=boot.read_bytes();v4.require(sha(data)==BOOT_SHA,'unapproved BOOT')
    shard=(generated/'SLPS_025.30_full_172.c').read_bytes()
    v4.require(sha(shard)==SHARD_SHA,'unapproved native wait shard')
    base=struct.unpack_from('<I',data,0x18)[0]
    expected=data[0x800+0x800fcfe8-base:0x800+0x800fd080-base]
    v4.require(len(expected)==0x98 and sha(expected)==WAIT_SHA,'wait instruction identity')
    out=v4.prepare(source)
    main=out['runtime/src/main.cpp'].decode()
    out['runtime/src/main.cpp']=v4.once(main,'#include "srw_visual_skip_host.h"\n',
        '#include "srw_visual_skip_host.h"\n#include "wait_runtime.h"\n').encode()
    host=out['runtime/src/srw_visual_skip_runtime_host.inc'].decode()
    host=v4.once(host,'    void quiet(bool value) noexcept {\n',
        '    void quiet(bool value) noexcept {\n        srw_visual_wait_boundary(value ? 1 : 0);\n')
    host=v4.once(host,'static void srw_visual_skip_cancel_host(bool new_timeline) {\n',
        'static void srw_visual_skip_cancel_host(bool new_timeline) {\n    srw_visual_wait_boundary(0);\n')
    out['runtime/src/srw_visual_skip_runtime_host.inc']=host.encode()
    interrupts=(source/'runtime/src/interrupts.c').read_text()
    interrupts=v4.once(interrupts,'#include "interrupts.h"\n','#include "interrupts.h"\n#include "wait_runtime.h"\n')
    interrupts=v4.once(interrupts,'    if (g_psx_guest_time_frozen) return;\n',
        '    if (g_psx_guest_time_frozen && g_srw_visual_wait_active) srw_visual_wait_reset();\n'
        '    if (g_psx_guest_time_frozen) return;\n')
    interrupts=v4.once(interrupts,'    const int np_active = psx_netplay_active();\n',
        '    const int np_active = psx_netplay_active();\n'+(HERE/'interrupt_seam.inc').read_text())
    out['runtime/src/interrupts.c']=interrupts.encode()
    cycles=(source/'runtime/src/psx_cycles.c').read_text()
    cycles=v4.once(cycles,'static void psx_devices_recompute_deadline(void) {\n',
        (HERE/'internal_distance.inc').read_text()+'\nstatic void psx_devices_recompute_deadline(void) {\n')
    out['runtime/src/psx_cycles.c']=cycles.encode()
    memory=(source/'runtime/src/memory.c').read_text()
    out['runtime/src/memory.c']=v4.once(memory,'/* Host stores: the same paths as a guest store, but never cache-isolated\n',
        (HERE/'plain_word.inc').read_text()+'\n/* Host stores: the same paths as a guest store, but never cache-isolated\n').encode()
    cmake=out['runtime/runtime.cmake'].decode()
    out['runtime/runtime.cmake']=v4.once(cmake,'    ${PSXRECOMP_ROOT}/runtime/src/srw_visual_skip_scope.cpp\n',
        '    ${PSXRECOMP_ROOT}/runtime/src/srw_visual_skip_scope.cpp\n'
        '    ${PSXRECOMP_ROOT}/runtime/src/wait_plan.cpp\n'
        '    ${PSXRECOMP_ROOT}/runtime/src/wait_runtime.cpp\n').encode()
    for name in ['wait_runtime.h','wait_plan.h']:out['runtime/include/'+name]=(HERE/name).read_bytes()
    for name in ['wait_runtime.cpp','wait_plan.cpp']:out['runtime/src/'+name]=(HERE/name).read_bytes()
    out['runtime/include/srw_visual_wait_expected.h']=(
        '/* Private input-derived signature. Do not distribute. */\n'
        'static const unsigned char srw_visual_wait_expected[152] = {\n'+
        ','.join('0x%02x'%b for b in expected)+'\n};\n').encode()
    return out

def materialize(source,boot,generated,output,private_root,overlay_only):
    source=source.resolve();output=output.resolve();private_root=private_root.resolve()
    v4.require(private_root in output.parents,'new output must be under selected private root')
    v4.require(not output.exists() and source!=output and source not in output.parents and output not in source.parents,'separate absent output required')
    out=prepare(source,boot,generated)
    if overlay_only:output.mkdir(parents=True)
    else:shutil.copytree(source,output,ignore=shutil.ignore_patterns('.git','build','.build','__pycache__'))
    for name,data in out.items():
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    manifest={'schema':'srw-visual-wait-v1','boot_sha256':BOOT_SHA,'shard172_sha256':SHARD_SHA,
        'wait_instruction_sha256':WAIT_SHA,'runtime_pins':dict(v4.PINS,**PINS),'authored_pins':AUTHOR_PINS,
        'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only}
    (output/'visual-wait-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
if __name__=='__main__':main()
