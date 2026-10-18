#!/usr/bin/env python3
"""Refine the unchanged animation route guard into fixed rejection categories."""
from pathlib import Path
import argparse, hashlib, importlib.util, json
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('admission_v1_prepare',HERE.parent/'visual-skip-game-admission-v1/prepare_game_admission.py')
v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
v6=v1.v6
sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'route_predicate.inc': '22d72b2c0ea9fe23040bc8691d6e9f0deb35b31cb8fe39c9be5757d996355890', '../visual-skip-game-admission-v1/prepare_game_admission.py': '85897c6284a76152585b699f96661b011a624e66783a036c7875adcfcc153eca'}
EXTRA=['animation_call_reject','animation_ra_reject','animation_sp_reject','animation_saved_ra_reject',
       'animation_prefix_reject','animation_return_reject','animation_root_reject','animation_mapping_reject',
       'animation_primary_flag_reject','animation_secondary_flag_reject']
def patch_decoder(original):
    text=v1.patch_decoder(original)
    start=text.index('        const bool route=call_.valid&&call_.operand==animation')
    end=text.index('        const auto cap=',start)
    return v1.once(text,text[start:end],(HERE/'route_predicate.inc').read_text())
def patch_counts(original):
    text=v1.once(original,'animation_policy_reject, host_begin_refused, count',
        'animation_policy_reject, host_begin_refused,\n    '+', '.join(EXTRA)+', count')
    return v1.once(text,'    "animation_policy_reject","host_begin_refused"',
        '    "animation_policy_reject","host_begin_refused",\n    '+','.join('"'+n+'"' for n in EXTRA))
def prepare(generated,boot):
    for name,digest in AUTHOR_PINS.items():v6.require(sha((HERE/name).read_bytes())==digest,'unapproved route admission dependency '+name)
    out,meta=v1.prepare(generated,boot)
    original=(v1.HERE.parent/'visual-skip-game-recipe-v6/title_decoder.cpp').read_text()
    out['srw_visual_title_decoder.cpp']=patch_decoder(original).encode()
    out['admission_counts.h']=patch_counts(out['admission_counts.h'].decode()).encode()
    meta.update(schema='srw-visual-game-admission-v2',route_admission_pins=AUTHOR_PINS,
        outputs={n:sha(b) for n,b in out.items()})
    return out,meta

def materialize(generated,boot,output,private_root):
    generated=generated.resolve();output=output.resolve();private_root=private_root.resolve()
    v6.require(private_root in output.parents,'output must be under selected private root')
    v6.require(not output.exists() and generated!=output and generated not in output.parents and output not in generated.parents,'separate absent output required')
    out,meta=prepare(generated,boot);output.mkdir(parents=True)
    for name,data in out.items():(output/name).write_bytes(data)
    (output/'notification-manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['generated','boot','output','private-root']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(materialize(a.generated,a.boot,a.output,a.private_root),indent=2))
if __name__=='__main__':main()
