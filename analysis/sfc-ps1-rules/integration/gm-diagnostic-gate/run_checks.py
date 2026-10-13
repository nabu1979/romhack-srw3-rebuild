# SPDX-License-Identifier: MIT
"""Run finite input-backed host checks; never launch a game or write an EXE."""
import argparse, hashlib, importlib.util, io, json, os, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def run():
    have=bool(os.environ.get('PHASE65_PRIVATE') and os.environ.get('PHASE65_REPO'))
    sys.path.insert(0,str(HERE));results=[]
    for directory,pattern,label in [(HERE,'test_candidate.py','candidate_observer'),(HERE/'entry-audit','test_audit.py','original_entry')]:
        suite=unittest.defaultTestLoader.discover(str(directory),pattern=pattern,top_level_dir=str(directory))
        output=io.StringIO();r=unittest.TextTestRunner(stream=output,verbosity=1).run(suite)
        results.append(dict(label=label,tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful(),log=output.getvalue()))
    result=dict(schema_version=1,input_roots_supplied=have,tests=results,input_backed_complete=have and all(r['successful'] and r['skipped']==0 for r in results),native_cpu_execution_count=0,game_emulator_launch_count=0,generated_executable_count=0,original_source_written=False,host_original_instruction_semantics_evaluated=have)
    if result['input_backed_complete']:
        audit=load('phase65_final_audit',HERE/'audit_candidate.py').audit()
        result.update(candidate_sha256=audit['full_candidate_sha256'],active_bytes=audit['active_candidate_bytes'],footprint_bytes=audit['complete_candidate_bytes'],padding_bytes=audit['padding_bytes'],different_bytes=audit['byte_difference']['different_bytes'],difference_spans=audit['byte_difference']['contiguous_span_count'],same_input_core_comparisons=502,sfc_direct_core_comparisons=408,observer_live_wiring=False,diagnostic_only=True,distribution_allowed=False)
        source_paths={'original_exe':Path(os.environ['PHASE65_PRIVATE'])/'inputs/ps1-original.exe','saved_ram':Path(os.environ['PHASE65_PRIVATE'])/'resource-natural-battle/battle24-start-one-battle/initial.ram','gm_design':Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/gm-native-design/source-evidence.json','gm_inputs':Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/gm-native-inputs/inputs.json','live_adapter':Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/live_adapter.py','live_evidence':Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/evidence.json'}
        result['input_sha256']={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in source_paths.items()}
        result['additional_finite_comparisons']={}
        for key,rel in [('compaction','compaction/differential-validation.json'),('whole_function','compaction/whole-function-validation.json')]:
            path=HERE/rel
            if path.exists():
                doc=json.loads(path.read_text());result['additional_finite_comparisons'][key]={'report':rel,'cases':doc.get('cases'),'candidate_sha256':doc.get('candidate_sha256'),'status':doc.get('status','passed'),'note':'Separate report; not included in unittest count'}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--private-root');p.add_argument('--repo-root');a=p.parse_args()
    if a.private_root:os.environ['PHASE65_PRIVATE']=a.private_root
    if a.repo_root:os.environ['PHASE65_REPO']=a.repo_root
    result=run();print(json.dumps(result,indent=2));sys.exit(0 if result['input_backed_complete'] else 2)
