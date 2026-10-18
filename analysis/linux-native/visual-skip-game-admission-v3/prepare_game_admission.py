#!/usr/bin/env python3
"""Admit the three source-backed ordinary secondary results, retaining all owner guards."""
from pathlib import Path
import argparse, hashlib, importlib.util, json
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('admission_v2_prepare',HERE.parent/'visual-skip-game-admission-v2/prepare_game_admission.py')
v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
v1=v2.v1;v6=v2.v6
sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'ordinary_secondary_result.h': '9facc359bb24beb4e60af27a035cfcb00134cc1ba98ddfe5e8a59fe70e2bcdaa', '../visual-skip-game-admission-v2/prepare_game_admission.py': '5b8c357d0a712a3fadd4e486f6e6415fef7dd0499f246f766dc9c65c3d25eb4c'}
def patch_decoder(original):
    text=v2.patch_decoder(original)
    text=v1.once(text,'#include <limits>','#include <limits>\n#include "ordinary_secondary_result.h"')
    return v1.once(text,'r.u(0x8013c108u,2)==2, animation_secondary_flag_reject',
        'ordinary_secondary_result(r.u(0x8013c108u,2)), animation_secondary_flag_reject')
def prepare(generated,boot):
    for name,digest in AUTHOR_PINS.items():v6.require(sha((HERE/name).read_bytes())==digest,'unapproved secondary result dependency '+name)
    out,meta=v2.prepare(generated,boot)
    original=(HERE.parent/'visual-skip-game-recipe-v6/title_decoder.cpp').read_text()
    out['srw_visual_title_decoder.cpp']=patch_decoder(original).encode()
    out['ordinary_secondary_result.h']=(HERE/'ordinary_secondary_result.h').read_bytes()
    meta.update(schema='srw-visual-game-admission-v3',secondary_result_pins=AUTHOR_PINS,
        secondary_result_allowlist=[0,2,6],primary_result_required=3,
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
