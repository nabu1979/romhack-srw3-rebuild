# SPDX-License-Identifier: MIT
"""Publish bounded numeric observations only; private game bytes are never copied."""
import argparse,hashlib,json,os
from pathlib import Path
from battle_contract import require
TARGETS=[0x8019ad4c,0x8019aed2]
DESCRIPTORS=[0x8015a428,0x801557c0,0x8015d948,0x80156278]
FIELDS=[(0x8013c108,16),(0x80157428,2),(0x8015742e,1),(0x80157431,1)]+[(p+14,4) for p in DESCRIPTORS]+[(p,2) for p in TARGETS]
GPRS=['a0','a1','a2','a3','s0','s2','s3','sp','v0','v1']
POINTS={'descriptor_initial_hp_copy','descriptor_initial_maxhp_copy','calculation_store','normal_enqueue_entry','normal_enqueue_return','normal_queue_add','raw_hp_store','raw_index_read','commit_damage_read','absorption_enqueue','kill_hp_zero'}

def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def intersects(address,width,start,length):
    a=address&0x1fffff;b=start&0x1fffff
    return a<b+length and b<a+width

def ram_sample(b):
    require(len(b)==0x200000,'Need exact private RAM sample')
    return {hex(a):int.from_bytes(b[a&0x1fffff:(a&0x1fffff)+2],'little') for a in TARGETS}

def filtered(events):
    ids=set();out=[]
    for e in events:
        if e['kind']=='write' and any(intersects(e['address'],e['width'],a,n) for a,n in FIELDS):ids.add(e['seq'])
    for e in events:
        kind=e['kind']
        keep=(kind=='write' and e['seq'] in ids) or (kind=='post_store' and e['write_seq'] in ids) or (kind=='point' and e['label'] in POINTS)
        if not keep:continue
        x={k:v for k,v in e.items() if k not in ['gpr','instruction','previous_instruction']}
        if 'gpr' in e:x['gpr']={k:e['gpr'][k] for k in GPRS}
        out.append(x)
    return out

def summarize(directory):
    root=Path(directory);runs=sorted(root.glob('battle[0-9][0-9]-*'));require(len(runs)==31,'Expected bounded 31-slice capture')
    rows=[];outputs={};snapshots=[];ram_links=[];previous=None
    for d in runs:
        run=read(d/'run.json');raw=(d/'events.jsonl').read_bytes();events=[json.loads(v) for v in raw.splitlines()]
        require(run['returncode']==0 and not run['timed_out'] and run['inputs_unchanged'],'Run or input failure')
        require([e['seq'] for e in events]==list(range(1,len(events)+1)),'Broken local sequence')
        require(events[-1]['kind']=='slice_complete' and events[-1]['pending_after']=={},'Incomplete observation or unpaired store')
        require(events[-1]['writes']<=20000 and all(n<=20000 for n in events[-1]['point_counts'].values()),'Observation cap reached')
        require(not any(e['kind']=='observation_limit' for e in events),'Observation cap')
        initial=(d/'initial.ram').read_bytes();final=(d/'final.ram').read_bytes();snapshot=(d/'final.snapshot').read_bytes()
        if previous:
            require(previous['snapshot']==run['input_sha256']['snapshot'],'Snapshot chain differs')
            require(previous['ram']==sha(initial),'Full RAM restoration differs')
            snapshots.append({'from':previous['label'],'to':d.name,'sha256':previous['snapshot']})
            ram_links.append({'from':previous['label'],'to':d.name,'sha256':previous['ram'],'bytes':0x200000})
        previous={'label':d.name,'snapshot':sha(snapshot),'ram':sha(final)}
        row={'label':d.name,'frames':run['frames_bound'],'actions':run['actions'],'returncode':0,'timed_out':False,'inputs_unchanged':True,
             'input_sha256':run['input_sha256'],'app_sha256':run['app_sha256'],'observer_sha256':run['observer_sha256'],
             'private_events_sha256':sha(raw),'private_events_bytes':len(raw),'event_count':len(events),
             'initial_ram_sha256':sha(initial),'final_ram_sha256':sha(final),'ram_bytes':len(final),'final_snapshot_sha256':sha(snapshot),
             'initial_target_hp':ram_sample(initial),'final_target_hp':ram_sample(final),
             'final_pixel_sha256':sha((d/'final.pixels').read_bytes()),'point_counts':events[-1]['point_counts'],
             'write_notifications':events[-1]['writes'],'final_state':events[-1]['state'],
             'card_outputs_sha256':{f'card{n}':sha((d/f'new-card{n}.mcd').read_bytes()) for n in [1,2]}}
        require(all(row['card_outputs_sha256'][k]==run['input_sha256'][k] for k in ['card1','card2']),'Battle unexpectedly changed card')
        selected=filtered(events)
        filename=d.name+'.json';outputs[filename]={'label':d.name,'events':selected,'private_events_sha256':sha(raw)}
        row['selected_events_file']='observations/'+filename;row['selected_event_count']=len(selected);rows.append(row)
    common={x['observer_sha256'] for x in rows};require(len(common)==1,'Observer changed across battle sequence')
    require(not any(x['point_counts'].get('calculation_store',0) for x in rows[:23]),'Battle before selected action')
    require(sum(x['point_counts'].get('calculation_store',0) for x in rows)==2,'Expected action and counteraction only')
    require(sum(x['point_counts'].get('raw_hp_store',0) for x in rows)==2,'Expected one pair of raw commits')
    manifest={'schema':1,'source_commit':'ba771dc098e5ee60c559ec47cbc9b45c66f49dcb','scope':'One natural battle with action and counteraction; preceding controller navigation is retained',
      'runs':rows,'snapshot_links':snapshots,'full_ram_links':ram_links,
      'observed_target_hp_addresses':[hex(x) for x in TARGETS],
      'point_counts_are_entries_not_independent_battles':True,'first_battle_run':'battle24-start-one-battle',
      'last_run':'battle31-map-return','new_bounded_fixture_cases':0,'original_or_user_save_changed':False}
    return manifest,outputs

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('private_directory',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    src=a.private_directory.resolve(strict=True);out=a.output.resolve()
    require(not os.path.lexists(a.output),'Output must be a new directory')
    require(src!=out and src not in out.parents and out not in src.parents,'Output overlaps private inputs')
    files=[p for d in src.glob('battle[0-9][0-9]-*') for p in d.iterdir() if p.is_file()];before={str(p):sha(p.read_bytes()) for p in files}
    manifest,outputs=summarize(src)
    require(all(sha(Path(p).read_bytes())==h for p,h in before.items()),'Input changed during summary')
    a.output.mkdir(parents=False,exist_ok=False);(a.output/'observations').mkdir()
    for name,d in outputs.items():(a.output/'observations'/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    for row in manifest['runs']:row['selected_events_sha256']=sha((a.output/row['selected_events_file']).read_bytes())
    (a.output/'runtime-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print('PASS: 31 slices, 30 full-RAM/snapshot boundaries, one battle; only numeric/hash evidence written')
if __name__=='__main__':main()
