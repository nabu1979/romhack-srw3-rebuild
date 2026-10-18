#!/usr/bin/env python3
"""Create a separate wait-v1 runtime with opt-in host admission diagnostics."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wait_v1_prepare',HERE.parent/'visual-skip-wait-v1/prepare_wait.py')
wait=importlib.util.module_from_spec(spec);spec.loader.exec_module(wait)
v4=wait.v4
sha=lambda b:hashlib.sha256(b).hexdigest()
AUTHOR_PINS={'admission.inc': '45a10a5c953d6a568752100acc8487edfe7d46f4df2ebf83754f8c73ef7d0a46', 'input_capability.inc': '943b5bfbc216565e4bcab84e128249a52f0668bc2b3eff9d4ec6b16c16309f81', 'begin.inc': '0ecfd128e94ee85206c7a2bcde6696bb1e18d23e463ae363c1844b79a9d122da', '../visual-skip-wait-v1/prepare_wait.py': '1fe65eb3babda302171364ff195bf77951b7aa1a5f9a08fb97ac1ce875c32df4', '../visual-skip-runtime-v4/test_runtime_host.cpp': 'b287fb210a525cf23fccb1cca345e9674c6246e6ac1e26ea5214107625e9535b'}

def patch_host(original):
    text=original.decode()
    text=v4.once(text,'static srw_visual_title_health_fn s_srw_visual_title_health = nullptr;\n',
        (HERE/'admission.inc').read_text()+'\nstatic srw_visual_title_health_fn s_srw_visual_title_health = nullptr;\n')
    text=v4.once(text,'    s_srw_visual_title_health = callback;\n    return 1;\n',
        '    s_srw_visual_title_health = callback;\n    srw_visual_admission_record(SrwVisualAdmission::ready);\n    return 1;\n')
    text=v4.once(text,'static srw3::visual_skip::Capability srw_visual_skip_capability(void) {',
        'static srw3::visual_skip::Capability srw_visual_skip_capability(SrwVisualAdmission* input_reason = nullptr) {\n    (void)input_reason;')
    start=text.index('    c.input_supported = sdl_window')
    end=text.index('    c.render_thread =',start)
    text=v4.once(text,text[start:end],(HERE/'input_capability.inc').read_text())
    text=v4.once(text,'    c.input_supported = c.input_supported && !debug_server_input_override_pending();',
        '    if (c.input_supported && debug_server_input_override_pending()) {\n'
        '        c.input_supported = false;\n'
        '        if (input_reason) *input_reason = SrwVisualAdmission::debug_override;\n'
        '    }')
    start=text.index('extern "C" int srw_visual_skip_host_begin(')
    end=text.index('extern "C" int srw_visual_skip_host_end(',start)
    text=v4.once(text,text[start:end],(HERE/'begin.inc').read_text())
    return text.encode()

def prepare(source,boot,generated):
    for name,digest in AUTHOR_PINS.items():v4.require(sha((HERE/name).read_bytes())==digest,'unapproved admission dependency '+name)
    out=wait.prepare(source,boot,generated)
    name='runtime/src/srw_visual_skip_runtime_host.inc'
    out[name]=patch_host(out[name])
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
    manifest={'schema':'srw-visual-admission-v1','base':'wait-v1','authored_pins':AUTHOR_PINS,
        'outputs':{n:sha(b) for n,b in out.items()},'full_copy':not overlay_only,
        'changed_translation_units':['runtime/src/main.cpp']}
    (output/'visual-admission-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true');a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root,a.overlay_only),indent=2))
if __name__=='__main__':main()
