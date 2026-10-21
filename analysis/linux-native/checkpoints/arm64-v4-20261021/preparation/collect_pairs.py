"""Sanitized ARM same-fixture comparison; raw game states stay private."""
from pathlib import Path
import json,hashlib,importlib.util,re
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('compare',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def result(hp,mode):
 d=R/f'private/arm-hp{hp}-{mode}';name='stable-continued'if (d/'stable-continued.pst').exists()else'continued';p=d/(name+'.pst');v=m.metrics(m.ram(p),[0,1,6,8,9,10,58,59,60,61,62,63,64,65,66,67,68]);assert v==json.loads((d/(name+'.json')).read_text());log=(d/'runtime.log').read_text();launch=json.loads((d/'launch.json').read_text());end=json.loads((d/'trial-end.json').read_text());ex=json.loads((d/'exit.json').read_text());assert end['binary_unchanged']and end['launcher_exit']==ex['returncode']==0
 receipt=json.loads((d/'normal-control-receipts.json').read_text());assert sum(x['command']=='savestate'and x['arguments'].get('op')=='load'for x in receipt)==1
 return {'run':str(d.relative_to(R)),'selected_snapshot':name,'continued_pst_sha256':sha(p),'runtime_log_sha256':sha(d/'runtime.log'),'binary_sha256':launch['binary_sha256'],'metrics':v,'runtime_exit':ex['returncode'],'launcher_exit':end['launcher_exit'],'zero_roots':log.count('zero_hit_root_seen'),'number_roots':log.count('number_root_seen'),'pool_restores':log.count('task_pool_snapshot_restored'),'metadata_restores':log.count('metadata_restored'),'non_none_token_failures':sorted(set(x for x in re.findall(r'token_failure=(\S+)',log)if x!='none')),'last_audit':next((x for x in reversed(log.splitlines())if '[srw-native-skip]'in x),None),'load_count':1}
pairs={}
for hp in [10,11]:
 if not all((R/f'private/arm-hp{hp}-{mode}/trial-end.json').exists()for mode in ['normal','square']):continue
 a=result(hp,'normal');b=result(hp,'square');assert a['binary_sha256']==b['binary_sha256'];equal={k:a['metrics'][k]==b['metrics'][k]for k in a['metrics']};equal['result_flags_damage']=all(x[:2]==y[:2]for x,y in zip(a['metrics']['result_records'],b['metrics']['result_records']))
 pairs[str(hp)]={'normal':a,'square':b,'equal':equal,'result_scratch_difference_retained':not equal['result_records']}
report={'schema':'arm64-v4-bounded-pairs-v1','pairs':pairs,'physical_device_tested':False,'whole_ram_rng_equal_claimed':False,'audio_verified':False,'notes':['Same immutable input per HP; wall-clock/animation progression differs.','HP11 Square committed/continued names were early display/postlude snapshots; stable-continued is the selected MAP sample after unit-status cancel.', 'Initial source_reject/cancelled and normal sequence_reject counters are retained in audit, not globally zero.','Snapshot named final in HP10 Square was captured during display; only committed/continued used.','One quit may reply busy while actual process exits0; both receipts retained.']}
(C/'ARM_PAIRS.json').write_text(json.dumps(report,indent=2)+'\n');print({hp:x['equal']for hp,x in pairs.items()})
