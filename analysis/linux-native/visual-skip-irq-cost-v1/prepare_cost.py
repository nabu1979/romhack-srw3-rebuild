#!/usr/bin/env python3
"""Private terminal host IRQ-counter summary over frozen wait-v3."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wait_v3_cost_base',HERE.parent/'visual-skip-wait-v3/prepare_wait.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
v4=base.v4;sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'irq_cost_core.h': 'db8ee5a8970bbc3060181205fce9277ff8cc10184e97691b80197c2b66d28927', 'visual_irq_cost.h': '3604f633ffd5d6f738860584f7844e67310af96d9c1737289263bbe5fe114279', 'visual_irq_cost.cpp': '4f76a81438cd6ca0aba6a13f020fc6b62e815669cfc031b3dedba6ce9879d7fb', '../visual-skip-wait-v3/prepare_wait.py': '649af6c3c2845a377dfe6230a7f090d93e893d415fc80f49725639da86a838f5'}
def prepare(source,boot,generated):
    for n,h in AUTHOR_PINS.items():v4.require(sha((HERE/n).read_bytes())==h,'unapproved cost dependency '+n)
    out=base.prepare(source,boot,generated)
    out['runtime/src/main.cpp']=b'#include "visual_irq_cost.h" /* terminal host-only IRQ cost */\n'+out['runtime/src/main.cpp']
    h=out['runtime/src/srw_visual_skip_runtime_host.inc'].decode()
    h=v4.once(h,'static void srw_visual_skip_record(SrwVisualTransition transition) {\n',
        'static void srw_visual_skip_record(SrwVisualTransition transition) {\n'
        '    if (transition != SrwVisualTransition::begin)\n'
        '        srw_visual_irq_cost_finish(transition == SrwVisualTransition::normal_end ? 1 : 0);\n')
    h=v4.once(h,'    void quiet(bool value) noexcept {\n',
        '    void quiet(bool value) noexcept {\n        if (!value) srw_visual_irq_cost_boundary(0);\n')
    h=v4.once(h,'        s_srw_visual_audio_quiet.store(value ? 1 : 0, std::memory_order_release);\n',
        '        s_srw_visual_audio_quiet.store(value ? 1 : 0, std::memory_order_release);\n'
        '        if (value) srw_visual_irq_cost_boundary(1);\n')
    out['runtime/src/srw_visual_skip_runtime_host.inc']=h.encode()
    for n in ('irq_cost_core.h','visual_irq_cost.h'):out['runtime/include/'+n]=(HERE/n).read_bytes()
    out['runtime/src/visual_irq_cost.cpp']=(HERE/'visual_irq_cost.cpp').read_bytes()
    out['runtime/runtime.cmake']=v4.once(out['runtime/runtime.cmake'].decode(),
        '    ${PSXRECOMP_ROOT}/runtime/src/wait_runtime.cpp\n',
        '    ${PSXRECOMP_ROOT}/runtime/src/wait_runtime.cpp\n    ${PSXRECOMP_ROOT}/runtime/src/visual_irq_cost.cpp\n').encode()
    return out

def materialize(source,boot,generated,output,private_root,overlay_only):
    source=source.resolve();output=output.resolve();private_root=private_root.resolve()
    v4.require(private_root in output.parents,'private output required')
    v4.require(not output.exists() and source!=output and source not in output.parents and output not in source.parents,'separate absent output required')
    out=prepare(source,boot,generated)
    if overlay_only:output.mkdir(parents=True)
    else:shutil.copytree(source,output,ignore=shutil.ignore_patterns('.git','build','.build','__pycache__'))
    for n,b in out.items():p=output/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    manifest={'schema':'srw-visual-irq-cost-v1','base':'wait-v3','authored_pins':AUTHOR_PINS,'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only,'changed_translation_units':['runtime/src/main.cpp','runtime/src/visual_irq_cost.cpp']}
    (output/'visual-irq-cost-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','boot','generated','output-root','private-root'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args();print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
