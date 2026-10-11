"""Bounded audit CLI/gate/output tests. Writes only a temporary audit subdirectory."""
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, tempfile
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe', type=Path)
    p.add_argument('--analysis-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a=p.parse_args()
    source=Path(__file__).with_name('audit_observation_points.py').resolve()
    spec=importlib.util.spec_from_file_location('battle_audit',source)
    audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
    protected=[a.exe,source,Path(__file__)]
    audit.reject_input_alias(a.output,protected)
    original=a.exe.read_bytes(); before=hashlib.sha256(original).hexdigest()
    original_dependencies={q:hashlib.sha256(q.read_bytes()).hexdigest() for q in
        (a.analysis_root/'result-boundary').glob('*.py')}
    rows=[]
    with tempfile.TemporaryDirectory(prefix='.test-battle-audit-',dir=source.parent) as td:
        root=Path(td)
        # Exercise the published layout and default dependency-root discovery too.
        test_ps1=root/'ps1'; deps=test_ps1/'result-boundary'; deps.mkdir(parents=True)
        script_dir=test_ps1/'battle-handoff'; script_dir.mkdir()
        script=script_dir/source.name; shutil.copyfile(source,script)
        for name in ('inspect_result_boundary.py','effective_address.py','audit_result_addresses.py'):
            shutil.copyfile(a.analysis_root/'result-boundary'/name,deps/name)
        outputs=[]
        for optimized in (False,True):
            py=[sys.executable]+(['-O'] if optimized else [])
            mode='optimized' if optimized else 'normal'
            def run(args, success, expected_error=None, code=False):
                command=py+(['-c',args] if code else [str(script),*map(str,args)])
                r=subprocess.run(command,capture_output=True,text=True)
                check((r.returncode==0)==success, f'{mode} unexpected exit: {r.stderr}')
                if expected_error: check(expected_error in r.stderr,f'{mode} wrong rejection: {r.stderr}')
                return r
            def record(name): rows.append({'mode':mode,'check':name,'passed':True})
            out=root/(mode+'.json')
            # Default published layout, no --analysis-root needed.
            run([a.exe,'--output',out],True)
            outputs.append(out.read_bytes()); record('published_layout_default_root')
            explicit=root/(mode+'-explicit.json')
            run([a.exe,'--analysis-root',test_ps1,'--output',explicit],True)
            check(explicit.read_bytes()==out.read_bytes(),'Explicit/default root results differ')
            record('explicit_analysis_root_same_result')
            run([a.exe],False,'--output'); record('output_is_required')
            for label,offset in [('header',0),('instruction',0x80064668-0x80010000+0x800),('pointer',0x8013bd34-0x80010000+0x800)]:
                mutant=root/(mode+'-'+label+'.exe')
                data=bytearray(original); data[offset]^=1; mutant.write_bytes(data)
                target=root/(mode+'-'+label+'.json'); target.write_text('existing-output')
                run([mutant,'--output',target],False,'Input hash differs')
                check(target.read_text()=='existing-output','Rejected input modified output')
                check(mutant.read_bytes()==data,'Rejected input modified input')
                record('mutated_'+label+'_rejected_without_changes')
            dummy=root/(mode+'-input.bin'); dummy.write_bytes(b'protected-input')
            aliases=[('same_path',dummy),('symlink',root/(mode+'-sym')),('hardlink',root/(mode+'-hard'))]
            aliases[1][1].symlink_to(dummy)
            os.link(dummy,aliases[2][1])
            for label,target in aliases:
                run([dummy,'--output',target],False,'protected input')
                check(dummy.read_bytes()==b'protected-input','Alias test modified protected input')
                record('output_'+label+'_rejected')
            run([a.exe,'--output',script],False,'protected input')
            check(script.read_bytes()==source.read_bytes(),'Self-source alias changed source')
            record('script_source_output_alias_rejected')
            dependency=deps/'effective_address.py'; saved=dependency.read_bytes()
            run([a.exe,'--output',dependency],False,'protected input')
            check(dependency.read_bytes()==saved,'Dependency alias changed dependency')
            record('dependency_output_alias_rejected')
            # Test local instruction/structure gates independently of the input SHA gate.
            prelude=f"import sys; sys.dont_write_bytecode=True; sys.path.insert(0,{str(script_dir)!r}); import audit_observation_points as m; from pathlib import Path; m.load_dependencies(Path({str(test_ps1)!r})); b=bytearray(Path({str(a.exe)!r}).read_bytes()); "
            for label,pc,error in [('instruction',0x80064668,'Instruction gate failed'),('tail',0x8006cb80,'Tail-copy instruction gate failed'),('extent',0x8013bd34,'Raw table extent gate failed'),('alignment_dispatch',0x8006caf0,'Save-copy instruction gate failed'),('unaligned_exit',0x8006cb48,'Save-copy instruction gate failed'),('aligned_exit',0x8006cb78,'Save-copy instruction gate failed')]:
                run(prelude+f'b[{pc-0x80010000+0x800}] ^= 1; m.verify_local_gates(bytes(b))',False,error,code=True)
                record('independent_'+label+'_gate_active')
            # Replace failure must preserve old output and remove the temporary file.
            atomic=root/(mode+'-atomic.json'); atomic.write_text('old-output')
            code=prelude+f"\nfrom unittest.mock import patch\nout=Path({str(atomic)!r})\nwith patch.object(m.os,'replace',side_effect=OSError('simulated atomic replace failure')):\n try: m.write_json_atomic(out,{{'new':True}},[Path({str(a.exe)!r})])\n except OSError: pass\n else: raise ValueError('Expected atomic failure')\nif out.read_text()!='old-output': raise ValueError('Failed replace changed output')\nif list(out.parent.glob('.battle-audit-*.tmp')): raise ValueError('Temporary output leaked')\n"
            run(code,True,code=True); record('atomic_replace_failure_preserves_output_and_cleans_temp')
            code=prelude+f"\nout=Path({str(atomic)!r})\ntry: m.write_json_atomic(out,{{'unsupported':object()}},[Path({str(a.exe)!r})])\nexcept TypeError: pass\nelse: raise ValueError('Expected JSON failure')\nif out.read_text()!='old-output': raise ValueError('Failed serialization changed output')\nif list(out.parent.glob('.battle-audit-*.tmp')): raise ValueError('Temporary output leaked')\n"
            run(code,True,code=True); record('serialization_failure_preserves_output_and_cleans_temp')
        check(outputs[0]==outputs[1],'Normal and optimized evidence differ')
        rows.append({'mode':'comparison','check':'normal_and_optimized_json_byte_identical','passed':True})
    check(hashlib.sha256(a.exe.read_bytes()).hexdigest()==before,'Original input changed')
    check(all(hashlib.sha256(q.read_bytes()).hexdigest()==h for q,h in original_dependencies.items()),'Repository dependency source changed')
    summary={'all_passed':True,'test_count':len(rows),'tests':rows,'input_sha256':before,'original_input_unchanged':True,'repository_dependency_sources_unchanged':True,'normal_and_optimized_output_byte_identical':True,'temporary_game_copies_removed':True,'game_execution':False}
    audit.write_json_atomic(a.output,summary,protected)
    print(json.dumps({'all_passed':True,'test_count':len(rows),'normal_and_optimized_output_byte_identical':True}))


if __name__=='__main__': main()
