"""Read private test artifacts, publish only bounded metrics/hashes and authored control receipts."""
from pathlib import Path
import json,hashlib,importlib.util
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('m',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
runs={k:R/f'private/run{n}-v4-ingame-{k}'for k,n in [('save',145),('cold',146)]}
files={'saved':runs['save']/'after-save.pst','cold':runs['cold']/'cold-map.pst','continued':runs['cold']/'cold-continued.pst'}
actors=[0,1,6,8,9,10,58,59,60,61,62,63,64,65,66,67,68]
v={k:m.metrics(m.ram(p),actors)for k,p in files.items()}
for k,p in files.items():assert v[k]==json.loads(p.with_suffix('.json').read_text())
checks={k:v['saved'][k]==v['cold'][k]for k in ['action_resource_byte','money','money_aggregate','experience_aggregate']}
checks['actor_persistent_fields_except_ammo']={i:all(a==v['cold']['actors'][i][k]for k,a in row.items()if k!='ammo_resource_row_sha256')for i,row in v['saved']['actors'].items()}
checks['ammo_rows']={i:row['ammo_resource_row_sha256']==v['cold']['actors'][i]['ammo_resource_row_sha256']for i,row in v['saved']['actors'].items()}
records={}
for k,r in runs.items():
 rec=json.loads((r/'normal-control-receipts.json').read_text());loads=[q for q in rec if q['command']=='savestate'and q['arguments'].get('op')=='load'];launch=json.loads((r/'launch.json').read_text());assert json.loads((r/'exit.json').read_text())['returncode']==0
 records[k]={'runtime_exit':0,'harness_exit':0,'load_requests':loads,'control_receipts':rec,'launch_command':launch['command'],'runtime_log_sha256':sha(r/'runtime.log'),'card1_sha256':sha(r/'saves/card1.mcd')}
assert not records['cold']['load_requests']
assert records['save']['card1_sha256']==json.loads((runs['cold']/'seed-card.json').read_text())['sha256']
originals={}
for p in [R/'private/run144-zero-full-phase-v4/player-map-continued.pst',R/'private/run144-zero-full-phase-v4/saves/card1.mcd',R/'private/run144-zero-full-phase-v4/saves/card2.mcd',R/'build/runtime-v8-restored/SRW3_UI_b9_continuation_v4_candidate',R/'public/recovery-build-20261019/control.py']:
 originals[str(p.relative_to(R))]=sha(p)
assert originals['build/runtime-v8-restored/SRW3_UI_b9_continuation_v4_candidate']=='7b34ae0cb8df86cc007b91279670af626aa0814daad6f07561e114f46fa2401d'
assert originals['private/run144-zero-full-phase-v4/saves/card1.mcd']==originals['private/run144-zero-full-phase-v4/saves/card2.mcd'] =='7706c7d43edaf8cb7618e574f03457105153e3bdc196db803a600ad96a8f58e8'
out={'schema':'bounded-ingame-suspend-cold-continue-v1','status':'cold_continue_and_map_controls_pass_with_withdrawn_ammo_difference','classification':'MAP Save creates suspend data in system file; title Continue restores it. Normal Load slots were empty; ordinary numbered scenario save not tested.','state_sha256':{k:sha(p)for k,p in files.items()},'metrics':v,'equal':checks,'runs':records,'original_hashes':originals,'turn_ui_before_after':7,'ui':['Save confirmation','Create system data','Save completed; continue game?','coldboot title Load slots empty','title Continue','same MAP','cursor right','phase menu turn7 funds1000','cancel to MAP'], 'limits':['Withdrawn actors1/8/9 ammo row hashes differ; no blanket resource/fullRAM equality','Battle participants/actions/result scratch differ and are not claimed persistent','Single normal quit response emu busy or frozen, but runtime and harness both exit0; no duplicate quit','No candidate source change or new full host suite; existing v4 binary tested','No whole campaign, physical audio, ARM64, ordinary numbered save or secondzero claim']}
out['withdrawn_ammo_explanation']={'status': 'source_consistent_not_dynamic_last_writer_proof', 'actors': [1, 8, 9], 'saved_and_cold_word4': '30FFFF10', 'save': '8006CD3C..CDE8 skips actor byte0==FF or word+4 bit10000000, emits FF terminator instead of ammo row', 'load': '8006C888..C89C clears data+10A length534 hex; C8B4..C8F8 FF skips destination18 leaving zero', 'differences': {'1': '04 04 04 -> zero', '8': '05 08 -> zero', '9': '05 08 -> zero'}, 'raw_ammo_equal': False}
(C/'b9-continuation-v4/V4_SAVE_COLD.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(checks,indent=2))
