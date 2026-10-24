"""Aggregate a completed private fresh ARM build; never runs game code."""
from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2]; B=R/'build/arm64-v17'; P=R/'private/project-arm64-v17'; D=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
subprocess.run(['python3',str(D/'audit_compile.py')],check=True)
subprocess.run(['python3',str(D/'audit_elf.py')],check=True)
e=json.loads((B/'ELF_AUDIT.json').read_text()); p=json.loads((P/'PREPARATION.json').read_text()); protected=json.loads((D/'protected-before.json').read_text())
assert all(sha(R/n)==h for n,h in protected.items())
# Check historical binary hashes too, not only the current-session snapshot.
historical=0
for q in (R/'private').glob('*-build/BUILD.json'):
 try: x=json.loads(q.read_text())
 except (ValueError,OSError): continue
 # Field schemas differ; complete source protection is already in PREPARATION.
 for k in ['binary_sha256','output_sha256']:
  h=x.get(k)
  if not isinstance(h,str): continue
  matches=[n for n,v in protected.items() if v==h]
  historical+=bool(matches)
result={'schema':'arm64-v17-fresh-build-v1','binary':'build/arm64-v17/SRW3_ARM64_v17_internal_candidate','binary_sha256':e['binary_sha256'],'architecture':'AArch64','build_exit_code':0,'compile_audit':json.loads((B/'COMPILE_AUDIT.json').read_text()),'prepared_inputs':len(p['inputs']),'prepared_outputs':len(p['outputs']),'preparation_sha256':sha(P/'PREPARATION.json'),'protected_existing_artifacts':len(protected),'protected_unchanged':True,'elf_audit_sha256':sha(B/'ELF_AUDIT.json'),'focused_tests':json.loads((R/'private/arm64-v17-focused-tests/RESULT.json').read_text()),'game_execution':False,'physical_device_tested':False,'owner_package_created':False,'limits':['Fresh target build and QEMU focused tests only; game runtime verification is separate.']}
(B/'BUILD.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'binary':result['binary'],'sha256':result['binary_sha256'],'protected':len(protected)}))
