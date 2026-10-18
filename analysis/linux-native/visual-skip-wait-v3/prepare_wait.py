#!/usr/bin/env python3
"""Idempotent host detector reset over frozen native-origin wait-v2."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wait_v2_prepare',HERE.parent/'visual-skip-wait-v2/prepare_wait.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
v4=base.v4;sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'reset_evidence.inc': '52ae0630667ad72ed75d49b42627347e59df2517967f82177778f3aac1339e38', '../visual-skip-wait-v2/prepare_wait.py': '59765d4b9dc5f9ba4dab617a83ab41c714c940218f7656b34449a11889b544a7'}
OLD='void reset_evidence() noexcept {planner.reset();native_evidence_valid=false;native_evidence_cpu=nullptr;}\n'
def prepare(source,boot,generated):
    for n,h in AUTHOR_PINS.items():v4.require(sha((HERE/n).read_bytes())==h,'unapproved reset dependency '+n)
    out=base.prepare(source,boot,generated)
    n='runtime/src/wait_runtime.cpp'
    out[n]=v4.once(out[n].decode(),OLD,(HERE/'reset_evidence.inc').read_text()).encode()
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
    manifest={'schema':'srw-visual-wait-v3-idempotent-reset','base':'wait-v2','authored_pins':AUTHOR_PINS,
        'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only,
        'changed_translation_units':['runtime/src/wait_runtime.cpp']}
    (output/'visual-wait-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
if __name__=='__main__':main()
