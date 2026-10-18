#!/usr/bin/env python3
"""Prepare a private, opt-in host CPU component profiler over frozen wait-v2."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wait_native_v2',HERE.parent/'visual-skip-wait-v2/prepare_wait.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
v4=base.v4;sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'runtime/src/gpu.c': '4c89ffd4b467d2ea643d09c3b0c537a0d2fa8647daaf4df3053bab200863ce71', 'runtime/src/spu.c': 'cd9571e30717577c5fdc5752db26ff540532dd3c83213d074fb823d138f99d85', 'runtime/src/cdrom.c': '454eda387419af1655a10d64c377dd3eb2ac2b72577bd550ca16baccf8dad63e', 'runtime/src/timers.c': '7c1f826b7fb064667791dbc2437277841a210594a5bb09d1ad19b74eeeb2dc9c'}
AUTHOR_PINS={'profile_core.h': '0bb86edee5112cf08c9af695b00a8a53284bdeda333da191fa98a8420b4d07ce', 'visual_cpu_profile.h': 'ab367579de748ef6d04ee016c4ebfa013151e6073a19bd8328a193ff93a3cdb1', 'visual_cpu_profile.cpp': '20239c59ad19c19840e140cb3574d4070cf8938bf9e54dc27fa8f006087e86b7', '../visual-skip-wait-v2/prepare_wait.py': '59765d4b9dc5f9ba4dab617a83ab41c714c940218f7656b34449a11889b544a7'}
CHANGED=['runtime/src/main.cpp','runtime/src/gpu.c','runtime/src/spu.c','runtime/src/cdrom.c','runtime/src/timers.c','runtime/src/visual_cpu_profile.cpp']

def include(text):return '#include "visual_cpu_profile.h" /* SRW host CPU profile */\n'+text

def wrapped(text,signature,body_signature,call,category):
    # Only host entry spelling changes; the original complete body follows intact.
    original=signature+' {\n'
    wrapper=(body_signature+';\n'+signature+' {\n'
        '    const uint64_t srw_profile_ticket = srw_visual_profile_active ?\n'
        '        srw_visual_profile_enter('+category+') : 0;\n'
        '    '+call+';\n'
        '    if (srw_profile_ticket) srw_visual_profile_leave(srw_profile_ticket);\n'
        '}\n'+body_signature+' {\n')
    return v4.once(text,original,wrapper)

def patch_files(out,source):
    out=dict(out)
    main=include(out['runtime/src/main.cpp'].decode())
    main=wrapped(main,'static void sdl_audio_pump(bool discard_output = false)',
        'static void srw_profile_audio_pump_body(bool discard_output)',
        'srw_profile_audio_pump_body(discard_output)','SRW_PROFILE_AUDIO')
    out['runtime/src/main.cpp']=main.encode()
    host=out['runtime/src/srw_visual_skip_runtime_host.inc'].decode()
    host=v4.once(host,'    void quiet(bool value) noexcept {\n',
        '    void quiet(bool value) noexcept {\n        if (!value) srw_visual_profile_boundary(0);\n')
    host=v4.once(host,'        s_srw_visual_audio_quiet.store(value ? 1 : 0, std::memory_order_release);\n',
        '        s_srw_visual_audio_quiet.store(value ? 1 : 0, std::memory_order_release);\n'
        '        if (value) srw_visual_profile_boundary(1);\n')
    out['runtime/src/srw_visual_skip_runtime_host.inc']=host.encode()
    gpu=include((source/'runtime/src/gpu.c').read_text())
    gpu=v4.once(gpu,'void gpu_write_gp0(uint32_t val) {\n',
        'void gpu_write_gp0(uint32_t val) {\n'
        '    const uint64_t srw_profile_ticket = srw_visual_profile_active ?\n'
        '        srw_visual_profile_enter(SRW_PROFILE_GPU) : 0;\n')
    gpu=v4.once(gpu,'    gpu_write_gp0_body(val);\n    g_exec_phase = prev_phase;\n',
        '    gpu_write_gp0_body(val);\n    g_exec_phase = prev_phase;\n'
        '    if (srw_profile_ticket) srw_visual_profile_leave(srw_profile_ticket);\n')
    gpu=v4.once(gpu,'uint32_t gpu_read_gpustat(void) {\n',
        'uint32_t gpu_read_gpustat(void) {\n'
        '    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_GPUSTAT_READ);\n')
    out['runtime/src/gpu.c']=gpu.encode()
    spu=include((source/'runtime/src/spu.c').read_text())
    spu=v4.once(spu,'    if (!frames || s_catching_up) return;\n',
        '    if (!frames || s_catching_up) return;\n'
        '    const uint64_t srw_profile_ticket = srw_visual_profile_active ?\n'
        '        srw_visual_profile_enter(SRW_PROFILE_SPU) : 0;\n')
    spu=v4.once(spu,'    s_catching_up = 0;\n}\n\nuint32_t spu_output_available',
        '    s_catching_up = 0;\n'
        '    if (srw_profile_ticket) srw_visual_profile_leave(srw_profile_ticket);\n'
        '}\n\nuint32_t spu_output_available')
    out['runtime/src/spu.c']=spu.encode()
    cd=include((source/'runtime/src/cdrom.c').read_text())
    out['runtime/src/cdrom.c']=wrapped(cd,'void cdrom_advance(uint32_t cycles)',
        'static void srw_profile_cdrom_advance_body(uint32_t cycles)',
        'srw_profile_cdrom_advance_body(cycles)','SRW_PROFILE_CD').encode()
    timers=include((source/'runtime/src/timers.c').read_text())
    out['runtime/src/timers.c']=v4.once(timers,'uint32_t timers_read(uint32_t addr) {\n',
        'uint32_t timers_read(uint32_t addr) {\n'
        '    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_TIMER_READ);\n').encode()
    for name in ['profile_core.h','visual_cpu_profile.h']:out['runtime/include/'+name]=(HERE/name).read_bytes()
    out['runtime/src/visual_cpu_profile.cpp']=(HERE/'visual_cpu_profile.cpp').read_bytes()
    out['runtime/runtime.cmake']=v4.once(out['runtime/runtime.cmake'].decode(),
        '    ${PSXRECOMP_ROOT}/runtime/src/wait_runtime.cpp\n',
        '    ${PSXRECOMP_ROOT}/runtime/src/wait_runtime.cpp\n'
        '    ${PSXRECOMP_ROOT}/runtime/src/visual_cpu_profile.cpp\n').encode()
    return out

def prepare(source,boot,generated):
    for name,digest in AUTHOR_PINS.items():v4.require(sha((HERE/name).read_bytes())==digest,'unapproved profile dependency '+name)
    for name,digest in PINS.items():v4.require(sha((source/name).read_bytes())==digest,'unapproved component source '+name)
    return patch_files(base.prepare(source,boot,generated),source)

def materialize(source,boot,generated,output,private_root,overlay_only):
    source=source.resolve();output=output.resolve();private_root=private_root.resolve()
    v4.require(private_root in output.parents,'new output must be under selected private root')
    v4.require(not output.exists() and source!=output and source not in output.parents and output not in source.parents,'separate absent output required')
    out=prepare(source,boot,generated)
    if overlay_only:output.mkdir(parents=True)
    else:shutil.copytree(source,output,ignore=shutil.ignore_patterns('.git','build','.build','__pycache__'))
    for name,data in out.items():
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    manifest={'schema':'srw-visual-cpu-profile-v1','base':'wait-v2','input_pins':PINS,'authored_pins':AUTHOR_PINS,
        'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only,'changed_translation_units':CHANGED}
    (output/'visual-profile-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
if __name__=='__main__':main()
