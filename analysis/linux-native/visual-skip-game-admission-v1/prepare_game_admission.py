#!/usr/bin/env python3
"""New private game-v6 copy with bounded existing-decision admission counters."""
from pathlib import Path
import argparse, hashlib, importlib.util, json
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('v6_prepare',HERE.parent/'visual-skip-game-recipe-v6/prepare_game.py')
v6=importlib.util.module_from_spec(spec);spec.loader.exec_module(v6)
sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'admission_counts.h': 'a437419b3ece5e9a70dd29031dcb772d232e30cbce459f8866872a04becbd939', 'bridge_report.inc': '9fd6daf93f310d7c8c7ba62fd75d02756509da07d6cfc6c44dff70bbebc0441c', '../visual-skip-game-recipe-v6/prepare_game.py': '89ad6ec9781f38e3db5e6d33cc7cb8da66206ea93dfd69a3cc2775ef803d4854'}
def once(text,old,new):
    v6.require(text.count(old)==1,'ambiguous admission anchor '+old[:90]);return text.replace(old,new,1)
def patch_header(s):
    s=once(s,'#include "game_notifications.h"\n','#include "game_notifications.h"\n#include "admission_counts.h"\n')
    s=once(s,'    virtual ~Host()=default;','    virtual ~Host()=default;\n    virtual void admission_report(const AdmissionCounters&) noexcept {}')
    s=once(s,'private:\n    struct Packet {','private:\n    AdmissionCounters admission_;\n    struct Packet {')
    return s

def patch_decoder(s):
    # All observations are existing branch outcomes; add no guest memory read.
    start='    if(!sync(h))return;\n'
    s=once(s,start,start+'''    struct ReportAtAnimation {
        bool enabled;Host& host;const AdmissionCounters& counters;
        ~ReportAtAnimation(){if(enabled)host.admission_report(counters);}
    } report{event==SRW_VISUAL_ANIMATION_BEGIN,h,admission_};
    if(report.enabled)admission_.add(AdmissionDecision::animation_hook);
''')
    s=once(s,'    if(!native_ok||!c.g||c.g[0]){cancel(h);return;}',
        '    if(!native_ok||!c.g||c.g[0]){admission_.add(AdmissionDecision::native_reject);cancel(h);return;}')
    s=once(s,'        if(event==SRW_VISUAL_INPUT_BEGIN){','        if(event==SRW_VISUAL_INPUT_BEGIN){\n            admission_.add(AdmissionDecision::input_begin);')
    s=once(s,'        if(!owner||port>1){packet_.valid=false;input_={};cancel(h);return;}',
        '        if(!owner||port>1){admission_.add(AdmissionDecision::input_owner_reject);packet_.valid=false;input_={};cancel(h);return;}')
    lo=s.index('    if(event>=SRW_VISUAL_INPUT_BEGIN');hi=s.index('    if(g[28]!=gp)',lo)
    body=s[lo:hi]
    # Add category to each already-taken invalid parser branch, excluding owner.
    body=body.replace('{packet_.valid=false;', '{admission_.add(AdmissionDecision::input_sequence_reject);packet_.valid=false;')
    s=s[:lo]+body+s[hi:]
    s=once(s,'                packet_=next;',
        '                admission_.add(next.valid?AdmissionDecision::publish_valid:AdmissionDecision::publish_invalid);\n                packet_=next;')
    s=once(s,'    if(event==SRW_VISUAL_VM_ROOT_RESET){cancel(h);',
        '    if(event==SRW_VISUAL_VM_ROOT_RESET){admission_.add(AdmissionDecision::root_reset);cancel(h);')
    s=once(s,'    if(g[28]!=gp){cancel(h);return;}',
        '    if(g[28]!=gp){admission_.add(AdmissionDecision::vm_owner_reject);cancel(h);return;}')
    s=once(s,'        if(call_.valid){cancel(h);call_={};}',
        '        if(call_.valid){admission_.add(AdmissionDecision::vm_reentrant_reject);cancel(h);call_={};}')
    s=once(s,'        if(!call.valid||g[29]!=call.sp||g[31]!=0x80069af4u||a!=g[2]){cancel(h);return;}',
        '        if(!call.valid||g[29]!=call.sp||g[31]!=0x80069af4u||a!=g[2]){admission_.add(AdmissionDecision::vm_return_reject);cancel(h);return;}')
    s=once(s,'        }else if(stage_==Stage::prompt&&call.operand==prompt&&a!=0){cancel(h);}',
        '        }else if(stage_==Stage::prompt&&call.operand==prompt&&a!=0){admission_.add(AdmissionDecision::prompt_return_exit);cancel(h);}')
    s=once(s,'           g[29]+24u!=call_.sp||r.u(g[29]+16u)!=0x80069af4u||!prefix(6)){cancel(h);return;}',
        '           g[29]+24u!=call_.sp||r.u(g[29]+16u)!=0x80069af4u||!prefix(6)){admission_.add(AdmissionDecision::confirm_entry_reject);cancel(h);return;}')
    s=once(s,'        call_=call;if(!call.valid){cancel(h);return;}',
        '        call_=call;if(!call.valid){admission_.add(AdmissionDecision::vm_owner_reject);cancel(h);return;}')
    s=once(s,'            prompt_floor_=generation_;stage_=Stage::prompt;',
        '            admission_.add(AdmissionDecision::prompt_open);\n            prompt_floor_=generation_;stage_=Stage::prompt;')
    s=once(s,'        if(stage_==Stage::prompt&&!is_prompt){cancel(h);return;}',
        '        if(stage_==Stage::prompt&&!is_prompt){admission_.add(AdmissionDecision::prompt_departure);cancel(h);return;}')
    for anchor in [
        'if(call.op!=0x61||call.sub!=4||call.target!=0x800dcce8u||!prefix(6)){cancel(h);return;}',
        'if(call.op!=6||call.sub!=0x8f||call.target!=0x80069e40u||!prefix(6)){cancel(h);return;}',
        'if(call.serial!=confirm_call_||call.operand!=prompt||a!=0x5002u||!prefix(6)){cancel(h);return;}',
        'if(call.op!=0x51||call.sub!=2||call.target!=0x8006a5ccu||a!=0x5001u||!prefix(6)||!menu(r)){cancel(h);return;}',
    ]:s=once(s,anchor,anchor.replace('{cancel(h);','{admission_.add(AdmissionDecision::route_transition_reject);cancel(h);'))
    s=once(s,'        if(stage_!=Stage::animation)return;',
        '        if(stage_!=Stage::animation){admission_.add(AdmissionDecision::animation_stage_reject);return;}')
    s=once(s,'        if(!route||!r.ok||policy_.can_begin(lease,cap,true,true)!=Result::ok){cancel(h);return;}',
        '        if(!route||!r.ok){admission_.add(AdmissionDecision::animation_route_reject);cancel(h);return;}\n'
        '        if(policy_.can_begin(lease,cap,true,true)!=Result::ok){admission_.add(AdmissionDecision::animation_policy_reject);cancel(h);return;}')
    s=once(s,'        if(!h.begin(lease))return; // Keep request unconsumed; original guest still runs.',
        '        if(!h.begin(lease)){admission_.add(AdmissionDecision::host_begin_refused);return;} // Keep request unconsumed; original guest still runs.')
    s=once(s,'    if(!sync(h))return false;\n',
        '    if(!sync(h))return false;\n    admission_.add(AdmissionDecision::confirm_hook);\n')
    s=once(s,'    if(!native_ok||!c.g||c.g[0]){cancel(h);return false;}',
        '    if(!native_ok||!c.g||c.g[0]){admission_.add(AdmissionDecision::native_reject);cancel(h);return false;}')
    s=once(s,'    if(stage_!=Stage::prompt)return false;',
        '    if(stage_!=Stage::prompt){admission_.add(AdmissionDecision::confirm_stage_wait);return false;}')
    s=once(s,'       g[2]!=synthetic||r.u(operand)!=prompt||r.u(depth)!=6){cancel(h);return false;}',
        '       g[2]!=synthetic||r.u(operand)!=prompt||r.u(depth)!=6){admission_.add(AdmissionDecision::confirm_owner_reject);cancel(h);return false;}')
    s=once(s,'    for(unsigned i=0;i<6;++i)if(r.u(stack+4*i)!=prefix_[i]){cancel(h);return false;}',
        '    for(unsigned i=0;i<6;++i)if(r.u(stack+4*i)!=prefix_[i]){admission_.add(AdmissionDecision::confirm_owner_reject);cancel(h);return false;}')
    s=once(s,'    if(packet_.generation<=prompt_floor_)return false;',
        '    if(packet_.generation<=prompt_floor_){admission_.add(AdmissionDecision::packet_floor_wait);return false;}')
    s=once(s,'    if(policy_.sample(s)!=Result::request_created)return false;',
        '''    const auto result=policy_.sample(s);
    if(result!=Result::request_created){
        admission_.add(result==Result::invalid_sample?AdmissionDecision::sample_invalid:
            result==Result::stale_sample?AdmissionDecision::sample_stale:AdmissionDecision::sample_wait);
        return false;
    }
    admission_.add(AdmissionDecision::request_created);''')
    return s

def patch_bridge(s):
    s=once(s,'#include "title_decoder.h"\n','#include "title_decoder.h"\n#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n')
    return once(s,'struct RuntimeHost final:Host {\n','struct RuntimeHost final:Host {\n'+(HERE/'bridge_report.inc').read_text())

def prepare(generated,boot):
    for name,digest in AUTHOR_PINS.items():v6.require(sha((HERE/name).read_bytes())==digest,'unapproved game admission dependency '+name)
    out,meta=v6.prepare(generated,boot)
    out['title_decoder.h']=patch_header(out['title_decoder.h'].decode()).encode()
    out['srw_visual_title_decoder.cpp']=patch_decoder(out['srw_visual_title_decoder.cpp'].decode()).encode()
    out['srw_visual_runtime_bridge.cpp']=patch_bridge(out['srw_visual_runtime_bridge.cpp'].decode()).encode()
    out['admission_counts.h']=(HERE/'admission_counts.h').read_bytes()
    meta.update(schema='srw-visual-game-admission-v1',authored_admission_pins=AUTHOR_PINS,
        outputs={n:sha(b) for n,b in out.items()},changed_translation_units=['srw_visual_title_decoder.cpp','srw_visual_runtime_bridge.cpp'])
    return out,meta

def materialize(generated,boot,output,private_root):
    generated=generated.resolve();output=output.resolve();private_root=private_root.resolve()
    v6.require(private_root in output.parents,'output must be under selected private root')
    v6.require(not output.exists() and generated!=output and generated not in output.parents and output not in generated.parents,'separate absent output required')
    out,meta=prepare(generated,boot)
    output.mkdir(parents=True)
    for name,data in out.items():(output/name).write_bytes(data)
    (output/'notification-manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['generated','boot','output','private-root']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(materialize(a.generated,a.boot,a.output,a.private_root),indent=2))
if __name__=='__main__':main()
