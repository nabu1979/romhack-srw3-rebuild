# SPDX-License-Identifier: MIT
"""Verify saved text evidence only. Does not execute a game or certify a patch."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent

def require(ok,message):
    if not ok: raise ValueError(message)

def verify_manifest(root,rows):
    require(type(rows)is list and bool(rows),'Empty file manifest')
    seen=set()
    for row in rows:
        require(type(row)is dict,'Invalid manifest row')
        name=row['path'];require(type(name)is str,'Invalid path type');p=Path(name)
        require(type(name)is str and not p.is_absolute() and '..'not in p.parts and name not in seen,'Unsafe or duplicate path')
        require(type(row['bytes'])is int and row['bytes']>=0,'Invalid byte length')
        seen.add(name);f=root/p
        require(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root.resolve()),'Missing, outside-root or symlink input')
        data=f.read_bytes();data.decode('utf-8')
        require(len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'],'File changed: '+name)
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__'not in p.parts}
    require(actual==seen|{'publication_manifest.json','SHA256SUMS'},'Unlisted or absent file')

def facts(root):
    def read(p):return json.loads((root/p).read_text())
    opening=read('opening-telop/initial-inspection/evidence.json')
    title=read('episode-title/initial-inspection/evidence.json')
    f=read('episode-title/f-reference/evidence.json')
    frame=read('frames/initial-inspection/frame-evidence.json')
    square=read('battle-skip/initial-inspection/input-probe.json')
    return {'opening':opening,'title':title,'f':f,'frame':frame,'square':square}

def validate_facts(d):
    o,t,f,w,s=[d[k]for k in ('opening','title','f','frame','square')]
    require(o['original_inputs_unchanged'] is True and o['new_emulator_runs']==0,'Opening scope')
    require(o['existing_early_exit']['mask']=='0x0820' and o['existing_early_exit']['completion_signal']==7,'Opening exit')
    require([x['clip']for x in o['audio']['voice_clips']]==list(range(1,7)),'Voice cases')
    b=t['resume']['boundary_checks']
    require(b['shared_idle_frame']==223 and b['shared_idle_predicate']=={'sound_queue_count':0,'cd_pending':0,'cd_state':2},'Shared idle boundary')
    require(b['original_vm_return']['frame']==301 and b['terminal_complete_frame']==900,'Title return')
    require(t['resume']['run']['inputs_unchanged'] is True and t['resume']['run']['actions']==[],'Title scope')
    n=f['observation_totals']
    require((n['natural_lineage_frames'],n['checkpoint_replay_frames'],n['all_frames'])==(10800,1404,12204),'F observation totals')
    require(type(f['scenario']['selector'])is int and f['scenario']['selector']==1 and f['scenario']['roster_records_before_title']==9,'F representative placement')
    require(f['replay_matches']=={'title_pixels':True,'map_loop_vm_prefix':True},'F replay')
    c=w['comparison'];v=w['existing_capture_validation']
    require(c['f_referenced_tile_count']==c['same_index_different_tiles']==23 and c['different_used_opaque_palette_entries']==15,'Frame differences')
    require(c['map_only_transplant_recreates_f_frame'] is False and v['map_cells_equal']==320,'Frame scope')
    require(v['frame_pixel_comparison']['matched_opaque_pixels']==5888 and v['frame_pixel_comparison']['mismatched_opaque_pixels']==0,'Frame witness')
    require(s['new_dynamic_runs']==2 and s['frames_per_run']==120 and s['full_ram_difference_bytes']==2,'Square scope')
    for key in ('same_initial_state','same_observed_final_state','same_final_capture_pixels','original_inputs_and_source_snapshot_cards_unchanged'):
        require(s[key] is True,'Square equality: '+key)
    require(s['modified_game_state_artificially'] is False,'No artificial modification')


def main():
    manifest=json.loads((ROOT/'publication_manifest.json').read_text())
    verify_manifest(ROOT,manifest['files']);validate_facts(facts(ROOT))
    expected={x['path']:x['sha256'] for x in manifest['files']}
    expected['publication_manifest.json']=hashlib.sha256((ROOT/'publication_manifest.json').read_bytes()).hexdigest()
    seen={}
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        sha,name=line.split('  ',1);p=Path(name)
        require(not p.is_absolute() and '..'not in p.parts and not(ROOT/p).is_symlink(),'Unsafe SHA path')
        require(name not in seen,'Duplicate SHA path');seen[name]=sha
        require(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha,'SHA mismatch: '+name)
    require(seen==expected,'SHA file set differs from manifest')
    print('PASS: aggregate saved UI file integrity and initial comparison facts; use native child validators for later opening-only implementation; no all-game claim')

if __name__=='__main__':main()
