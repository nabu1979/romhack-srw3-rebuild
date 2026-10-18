#!/usr/bin/env python3
"""Bind source-pinned native wait edges, keeping generic IRQ boundaries non-authoritative."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wait_decision_prepare',HERE.parent/'visual-skip-wait-admission-v1/prepare_wait_admission.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
v4=base.v4;sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'native_irq.inc': '570b498cb07f173fad8798e231faabd7cbb14345aae02cdc89766c405d2a222c', 'native_seam.inc': '5183fefd26634d1afdf1ad47bd6ee25b4d08d780c157878249f97cea91617866', 'native_evidence.inc': 'b21893ba4eea6efa62c59dece1baa6323e1259c28446a8505248b4439df9007d', '../visual-skip-wait-admission-v1/prepare_wait_admission.py': 'b525de2467a843dcf15bd0ad89c84b751e424b4534b85170aa07dc6dafce72e3'}
def patch_runtime(text):
    text=text.replace('planner.reset();','reset_evidence();')
    text=v4.once(text,'bool busy=false;\n','bool busy=false;\n'+(HERE/'native_evidence.inc').read_text())
    text=v4.once(text,'    boundaries, anchor_seen, inner_seen, other_edge, busy,',
        '    boundaries, anchor_seen, inner_seen, other_edge, busy, native_edge, untrusted, duplicate, duplicate_changed,')
    text=v4.once(text,'    "boundaries","anchor_seen","inner_seen","other_edge","busy",',
        '    "boundaries","anchor_seen","inner_seen","other_edge","busy","native_edge","untrusted","duplicate","duplicate_changed",')
    text=v4.once(text,'bool usable(CPUState* cpu,int safe) noexcept {','bool usable(CPUState* cpu,int safe,bool proven_candidate) noexcept {')
    text=v4.once(text,'SRW_WAIT_REQUIRE(!g_dirty_interp_active, dirty_interp)',
        'SRW_WAIT_REQUIRE(!g_dirty_interp_active||proven_candidate, dirty_interp)')
    text=v4.once(text,'extern "C" void srw_visual_wait_note(CPUState* cpu,uint32_t pc,int safe) {',
        'extern "C" void srw_visual_wait_note(CPUState* cpu,uint32_t pc,int safe,int native_origin) {')
    text=v4.once(text,'    if(!usable(cpu,safe)){reset_evidence();return;}',
        '''    if(native_origin!=0&&native_origin!=1){record(WaitDecision::untrusted);reset_evidence();return;}
    if(native_evidence_valid&&native_evidence_cpu!=cpu)reset_evidence();
    if(!native_origin&&!native_evidence_valid){record(WaitDecision::untrusted);reset_evidence();return;}
    if(!usable(cpu,safe,native_origin==1||native_evidence_valid)){reset_evidence();return;}''')
    text=v4.once(text,'    Decision decision=Decision::invalid_observation;',
        '''    if(!native_origin){
        if(same_observation(observation,native_evidence))record(WaitDecision::duplicate);
        else {record(WaitDecision::duplicate_changed);reset_evidence();}
        return; // Generic boundaries can never learn, plan, or apply.
    }
    record(WaitDecision::native_edge);
    native_evidence=observation;native_evidence_cpu=cpu;native_evidence_valid=true;
    Decision decision=Decision::invalid_observation;''')
    return v4.once(text,'if(!usable(cpu,safe)||!native_wait(ram)',
        'if(!usable(cpu,safe,native_origin==1)||!native_wait(ram)')
def patch_interrupts(text):
    text=v4.once(text,'void psx_check_interrupts(CPUState* cpu) {',
        'static void srw_check_interrupts_impl(CPUState* cpu, int native_wait_origin) {')
    old=(base.base.wait.HERE/'interrupt_seam.inc').read_text()
    text=v4.once(text,old,(HERE/'native_seam.inc').read_text())
    marker='/* Compatibility shim: the ape-flavored generated code calls\n'
    return v4.once(text,marker,(HERE/'native_irq.inc').read_text()+marker)
def patch_shard(text):
    text='#include "wait_runtime.h" /* SRW scoped native wait origin */\n'+text
    for pc in ['800FD058','800FD010']:
        text=v4.once(text,f'        psx_check_interrupts_at(cpu, 0x{pc}u);',
            f'        srw_visual_wait_check_native(cpu, 0x{pc}u); /* SRW native wait origin */')
    return text

def prepare(source,boot,generated):
    for name,digest in AUTHOR_PINS.items():v4.require(sha((HERE/name).read_bytes())==digest,'unapproved native wait dependency '+name)
    out=base.prepare(source,boot,generated)
    out['runtime/src/wait_runtime.cpp']=patch_runtime(out['runtime/src/wait_runtime.cpp'].decode()).encode()
    out['runtime/src/interrupts.c']=patch_interrupts(out['runtime/src/interrupts.c'].decode()).encode()
    text=out['runtime/include/wait_runtime.h'].decode()
    text=v4.once(text,'void srw_visual_wait_note(struct CPUState*, uint32_t resume_pc, int safe_boundary);',
        'void srw_visual_wait_note(struct CPUState*, uint32_t resume_pc, int safe_boundary, int native_origin);\n'
        'void srw_visual_wait_check_native(struct CPUState*, uint32_t resume_pc);')
    out['runtime/include/wait_runtime.h']=text.encode()
    # The base preparation already verifies the original shard172 hash and BOOT.
    out['generated/SLPS_025.30_full_172.c']=patch_shard((generated/'SLPS_025.30_full_172.c').read_text()).encode()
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
    manifest={'schema':'srw-visual-wait-v2-native-origin','authored_pins':AUTHOR_PINS,
        'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only,
        'changed_translation_units':['runtime/src/wait_runtime.cpp','runtime/src/interrupts.c','generated/SLPS_025.30_full_172.c']}
    (output/'visual-wait-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
if __name__=='__main__':main()
