if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
from pathlib import Path
import hashlib,json,re,sys
root=Path(__file__).resolve().parent
plan=json.loads((root/'incremental-plan.json').read_text())
mode=sys.argv[1] if len(sys.argv)>1 else 'plan'
log=root/'logs'/('build-getter-dry-run.log' if mode=='plan' else 'build-getter.log')
text=log.read_text();objects=re.findall(r'^(?:g\+\+|gcc) -c -o (\S+) ',text,re.M)
if len(objects)!=len(set(objects)):raise RuntimeError('Duplicate compile commands require inspection')
expected=set(plan['expected_rebuilt_objects']);actual=set(objects)
if expected!=actual:raise RuntimeError(f'Rebuild set differs: missing={sorted(expected-actual)} extra={sorted(actual-expected)}')
result={'mode':mode,'status':'pass','expected_rebuilt_objects':sorted(expected),'observed_compile_objects':sorted(actual),'expected_shared_objects':plan['expected_shared_objects']}
if mode=='actual':
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 shared=[]
 for path in plan['expected_shared_objects']:
  expectedhash=plan['copied_object_hashes'][path];actualhash=sha(root/'getter-source'/path)
  if expectedhash!=actualhash:raise RuntimeError(f'Shared object hash changed: {path}')
  shared.append({'path':path,'sha256':actualhash})
 for path in plan['expected_rebuilt_objects']:
  if not (root/'getter-source'/path).is_file():raise RuntimeError(f'Expected rebuilt object missing: {path}')
 result['shared_object_hashes']=shared
 result['control_binary_sha256']=sha(root/'binaries/pcsx-redux-control')
 result['getter_binary_sha256']=sha(root/'binaries/pcsx-redux-getter')
(root/f'incremental-{mode}-verification.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS',mode,'recompiled',len(actual),'shared',len(plan['expected_shared_objects']))
