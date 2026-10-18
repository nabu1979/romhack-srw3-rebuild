#!/usr/bin/env python3
"""Preserve wait-v1 decisions and add only fixed opt-in host decision counts."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('host_admission_prepare',HERE.parent/'visual-skip-admission-v1/prepare_admission.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
v4=base.v4;sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'audit.inc': 'aa509f4822ed8c9aee1a02c1ca5e5aed9f1ef5c7a9a68dd94908bfb972ffa62e', 'usable.inc': '8eefa7279f60dc926f87eaff39f8c184a791e0097fa41e7280af0d044bcbf840', 'wait_plan.cpp': '2661e4a427e7f42af5f3a3748fb09e2d7dfbbbacd2e98655cbf2b23175d8e988', 'wait_decisions.h': '1a7826c59346917a5f5638cfc91f2853dbca7c46a36da117c366a7f1cff3761c', '../visual-skip-admission-v1/prepare_admission.py': '5e5f41f2727b3e062c3364de2b10d55d11eb93bc49d7067a2f5ad13f784c42ea'}
def patch_header(original):
    text=v4.once(original,'#include <cstdint>','#include <cstdint>\n#include "wait_decisions.h"')
    return v4.once(text,'Plan observe(const Observation&) noexcept;','Plan observe(const Observation&, Decision* decision=nullptr) noexcept;')
def patch_runtime(original):
    text=v4.once(original,'bool busy=false;\n','bool busy=false;\n'+(HERE/'audit.inc').read_text())
    start=text.index('bool usable(CPUState* cpu,int safe) noexcept {')
    end=text.index('\n}\n}',start)+2
    text=v4.once(text,text[start:end],(HERE/'usable.inc').read_text().rstrip())
    text=v4.once(text,'    planner.reset();\n    applications=0;',
        '''    if(g_srw_visual_wait_active&&!active)report_wait_decisions();
    wait_counts={};plan_counts={};
    const char* reason_audit=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
    audit_enabled=active&&reason_audit&&std::strcmp(reason_audit,"1")==0;
    planner.reset();
    applications=0;''')
    text=v4.once(text,'    if(busy){planner.reset();return;}\n    if((pc!=anchor&&pc!=inner)||!usable(cpu,safe)){planner.reset();return;}',
        '''    record(WaitDecision::boundaries);
    if(busy){record(WaitDecision::busy);planner.reset();return;}
    if(pc!=anchor&&pc!=inner){record(WaitDecision::other_edge);planner.reset();return;}
    record(pc==anchor?WaitDecision::anchor_seen:WaitDecision::inner_seen);
    if(!usable(cpu,safe)){planner.reset();return;}''')
    text=v4.once(text,'    if((sp&3u)||sp<0x8013c800u||sp>0x801fffe0u||!srw_visual_wait_plain_word(cpu,sp+16u)){planner.reset();return;}',
        '''    if((sp&3u)||sp<0x8013c800u||sp>0x801fffe0u){record(WaitDecision::stack);planner.reset();return;}
    if(!srw_visual_wait_plain_word(cpu,sp+16u)){record(WaitDecision::plain_word);planner.reset();return;}''')
    text=v4.once(text,'    if(!ram||!native_wait(ram)||!cache_warm()){planner.reset();return;}',
        '''    if(!ram){record(WaitDecision::missing_ram);planner.reset();return;}
    if(!native_wait(ram)){record(WaitDecision::native_code);planner.reset();return;}
    if(!cache_warm()){record(WaitDecision::instruction_cache);planner.reset();return;}''')
    text=v4.once(text,'    const auto plan=planner.observe(observation);\n    if(!plan)return;',
        '''    Decision decision=Decision::invalid_observation;
    const auto plan=planner.observe(observation,&decision);
    if(audit_enabled)increment(plan_counts[static_cast<unsigned>(decision)]);
    if(!plan){record(WaitDecision::planner_wait);return;}
    record(WaitDecision::plan_ready);''')
    return v4.once(text,'       srw_visual_wait_internal_distance()<=plan.cycles)return;',
        '       srw_visual_wait_internal_distance()<=plan.cycles){record(WaitDecision::revalidation);return;}')
def prepare(source,boot,generated):
    for name,digest in AUTHOR_PINS.items():v4.require(sha((HERE/name).read_bytes())==digest,'unapproved wait decision dependency '+name)
    out=base.prepare(source,boot,generated)
    out['runtime/src/wait_runtime.cpp']=patch_runtime(out['runtime/src/wait_runtime.cpp'].decode()).encode()
    out['runtime/include/wait_plan.h']=patch_header(out['runtime/include/wait_plan.h'].decode()).encode()
    out['runtime/src/wait_plan.cpp']=(HERE/'wait_plan.cpp').read_bytes()
    out['runtime/include/wait_decisions.h']=(HERE/'wait_decisions.h').read_bytes()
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
    manifest={'schema':'srw-visual-wait-admission-v1','authored_pins':AUTHOR_PINS,
        'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only,
        'changed_translation_units':['runtime/src/wait_plan.cpp','runtime/src/wait_runtime.cpp']}
    (output/'visual-wait-admission-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
if __name__=='__main__':main()
