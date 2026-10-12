# SPDX-License-Identifier: MIT
"""Prepare/review/explicitly launch one bounded native reach or one-battle branch.

Preparation never starts Redux. Launch requires the exact reviewed launch-plan
SHA. This switch records a parent's already-given authorization; it is not a
request or a substitute for that authorization. No launch is authorized by merely
running prepare. All artifacts and fresh memory cards stay in runtime-prep/private.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import time
from prepare_plan import ROOT, HERE, OUT, lua, need
from prepare_host import prepare,normalize_address_maps,validate_owner

APP=ROOT/'private/tools/redux/squashfs-root/AppRun'
BIOS=APP.parent/'usr/share/pcsx-redux/resources/openbios.bin'
APP_SHA='bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec'
BIOS_SHA='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'
RANGES=[('scenario',0x8019141c,0x80194594),('unit',0x8019a218,0x8019a6b8),('pilot',0x8019a6b8,0x8019ac28),('raw_robot',0x8019ac28,0x8019b9c0),('state',0x8019b9c0,0x8019c000),('results',0x8013c108,0x8013c118),('display_queue',0x80157428,0x80157434),('sound_slots',0x80156a10,0x80156a34)]

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb')as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

def write_json(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')
def read_json(path):return json.loads(Path(path).read_text())
def within(path):
    path=Path(path).resolve();need(path.is_relative_to(OUT.resolve()),'Only runtime-prep/private output or evidence');return path

def setup_source(directory):
    # -run is acted on only after this -exec chunk; any setup error _exits.
    body=('dofile('+json.dumps(str(HERE/'host.lua'))+');'
          'assert(type(_G.NATIVE_SKIP_OBSERVER)=="table","Missing persistent observer root");'
          'collectgarbage("collect");collectgarbage("collect");'
          '_G.NATIVE_SKIP_OBSERVER.driver_gc_collections=2;'
          '_G.NATIVE_SKIP_OBSERVER.runtime_after_return()')
    return ('local ffi=require("ffi");ffi.cdef[[void _exit(int);]];'
            'local ok,err=xpcall(function()'+body+' end,debug.traceback);'
            'if not ok then local f=io.open('+json.dumps(str(directory/'setup-error.txt'))+',"w");'
            'if f then f:write(tostring(err));f:close()end;io.stdout:flush();io.stderr:flush();ffi.C._exit(3)end')

def command_for(directory,cfg):
    runtime=directory/'runtime'
    return [str(APP),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate',
            '-softgpu','-2mb','-no-fastboot','-portable',str(runtime),'-memcard1',str(runtime/'card1.mcd'),
            '-memcard2',str(runtime/'card2.mcd'),'-bios',str(BIOS),'-iso',cfg['media_cue_path'],
            '-exec',setup_source(directory),'-run']

def owner_from_ram(ram,core):
    B,E,N=validate_owner(core);need(len(ram)==0x200000,'Complete private RAM evidence')
    return ram[B-0x80000000:E-0x80000000]

def verify_lineage(source,media_sha,manifest_sha,core=None,payload=None):
    source=within(source);evidence=read_json(source/'coldboot-lineage.json')
    need(evidence['schema']=='native-square-new-coldboot-lineage-v1'and evidence['natural_coldboot']and evidence['snapshot_restores']==0,'Only successful new native coldboot lineage')
    need(evidence['disc_sha256']==media_sha and evidence['media_manifest_sha256']==manifest_sha,'Same reviewed native medium')
    for name,digest in evidence['outputs'].items():
        need('/'not in name and '..'not in name,'Flat private lineage outputs');need(sha(source/name)==digest,'Coldboot output unchanged: '+name)
    run=read_json(source/'run.json');status=read_json(source/'host-status.json')
    need(run['passed']and run['protected_inputs_unchanged']and status['passed']and status['execution_mode']=='reach'and status['snapshot_restores']==0,'Successful protected-input reach run')
    need(status['reason']=='fresh native coldboot reached known neutral counter prompt','Exact reach terminal reason')
    events=[json.loads(line)for line in(source/'events.jsonl').read_text().splitlines()]
    need(any(e['kind']=='wrapper_entered'for e in events)and any(e['kind']=='input_clock_anchor'for e in events),'Natural wrapper/target execution evidence')
    summaries=[e for e in events if e['kind']=='native_observer_summary'];need(summaries and summaries[-1]['abi_complete'],'No unresolved native ABI issue in lineage')
    info=read_json(source/'prompt-native.json');need(info['native_coldboot']and info['pc']==0x8006a72c and info['detail']['neutral_observations']>=2,'Fresh neutral input-entry capture')
    ram=(source/'prompt-native.ram').read_bytes();need(len(ram)==0x200000,'Complete private prompt RAM evidence')
    source_cfg=read_json(source/'config.json');core=core or source_cfg['core'];payload=payload if payload is not None else(source/'expected-core.bin').read_bytes()
    need(source_cfg['core']==core and hashlib.sha256(payload).hexdigest()==core['payload_sha256'],'Same core manifest and expected payload as source lineage')
    need(evidence['native_owner']==core['owner'] and evidence['core_payload_sha256']==core['payload_sha256'],'Manifest owner and payload pinned by new lineage')
    B,E,N=validate_owner(core);S=core['state']['begin'];CE=core['code']['end_exclusive']
    owner=owner_from_ram(ram,core);need(owner==(source/'prompt-native.owner').read_bytes(),'Captured owner agrees with same capture RAM')
    need(info['owner_range']==core['owner'],'Capture metadata uses same native owner')
    need(owner[:CE-B]==payload[:CE-B]and owner[CE-B:S-B]==bytes(S-CE),'Frozen immutable code and padding in natural prompt')
    values=struct.unpack('<16I',owner[-64:]);need(values[0]==0x53514b31 and values[1]==1 and values[2]==1 and values[3]>0 and values[4]==values[3]and values[5]==0 and values[12:15]==(0,0,0)and values[15]==0x51cafe51,'Fresh, armed, token-free native prompt state')
    return source,evidence,info,owner

def prepare_runtime(destination,manifest,mode='reach',case=None,source=None,wall_seconds=1800,core_manifest=None,core_payload=None):
    destination=within(destination);manifest=Path(manifest).resolve()
    need(mode in('reach','branch'),'Bounded supported modes');need(1<=wall_seconds<=3600,'At most one hour host budget')
    if mode=='branch':need(case in('circle','square')and source is not None,'Only circle/square from supplied native reach evidence')
    else:need(case is None and source is None,'Reach never restores a snapshot')
    prepare(destination,manifest,core_manifest,core_payload);cfg=normalize_address_maps(read_json(destination/'config.json'));media=read_json(manifest)
    disc=manifest.parent/'srw3.bin';cue=manifest.parent/'srw3.cue'
    need(sha(APP)==APP_SHA and sha(BIOS)==BIOS_SHA,'Fixed approved Redux/BIOS')
    need(sha(disc)==media['candidate_disc_sha256']and sha(cue)==media['cue_sha256'],'Actual reviewed medium and cue bytes')
    cfg.update(preflight=False,execution_mode=mode,case=case or'reach-prompt',frames=3600 if mode=='branch'else 42000,
        media_disc_path=str(disc),media_cue_path=str(cue),media_cue_sha256=media['cue_sha256'],no_game_launch_authorized=True)
    if mode=='branch':
        src,evidence,info,owner=verify_lineage(source,cfg['actual_candidate_disc_sha256'],cfg['actual_media_manifest_sha256'],cfg['core'],(destination/'expected-core.bin').read_bytes())
        shutil.copyfile(src/'prompt-native.snapshot',destination/'native-prompt.snapshot');(destination/'expected-prompt-owner.bin').write_bytes(owner)
        cfg['snapshot']=str(destination/'native-prompt.snapshot')
        cfg['lineage']=dict(snapshot_sha256=sha(destination/'native-prompt.snapshot'),coldboot_evidence_sha256=sha(src/'coldboot-lineage.json'),
            disc_sha256=cfg['actual_candidate_disc_sha256'],media_manifest_sha256=cfg['actual_media_manifest_sha256'],
            native_owner=cfg['core']['owner'],core_payload_sha256=cfg['core']['payload_sha256'],owner_ranges=[dict(name=n,begin=a,bytes=b-a)for n,a,b in RANGES],
            owner_pointers={k:info['state'][k]for k in('scenario_pointer','unit_pointer','raw_pointer','state_pointer')},
            source_directory=str(src),source_observer_sha256=evidence['source_observer_sha256'],natural_coldboot_reexecuted_here=False)
        cfg['expected_inputs']['expected-prompt-owner.bin']=sha(destination/'expected-prompt-owner.bin')
    cfg['runtime_authorization_token']=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest()
    write_json(destination/'config.json',cfg);(destination/'config.lua').write_text('return '+lua(cfg)+'\n')
    protected=[APP,BIOS,manifest,Path(cfg['core_manifest_path']),Path(cfg['core_payload_path']),disc,cue,*sorted(HERE.glob('*.lua')),*sorted(HERE.glob('*.py')),destination/'config.json',destination/'config.lua',destination/'observe_integrated.lua',*sorted(destination.glob('expected-*'))]
    if mode=='branch':protected.append(destination/'native-prompt.snapshot')
    pins={str(p):sha(p)for p in protected}
    plan=dict(schema='native-square-explicit-runtime-launch-v1',execution_mode=mode,case=cfg['case'],directory=str(destination),
        command=command_for(destination,cfg),protected_inputs=pins,wall_seconds=wall_seconds,memory_limit_bytes=2*1024**3,
        guest_frame_limit=cfg['frames'],game_started=False,requires_parent_authorization=True,host_ram_or_register_writes=0,
        snapshot_restore_allowed=mode=='branch',snapshot_restores_allowed=1 if mode=='branch'else 0,
        clock_policy='Original frame f becomes new target-entry frame E plus (f-1031); no input before target entry',
        setup_policy='dofile returns; two forced GC; actual enabled query for all handles; strongly rooted listeners; any failure _exit before -run')
    write_json(destination/'launch-plan.json',plan)
    return dict(prepared=True,game_started=False,launch_plan_sha256=sha(destination/'launch-plan.json'),directory=str(destination),mode=mode,case=cfg['case'])

def launch(directory,approved_plan_sha):
    directory=within(directory);plan_path=directory/'launch-plan.json'
    need(sha(plan_path)==approved_plan_sha,'Exact externally reviewed launch-plan SHA required');plan=read_json(plan_path);cfg=read_json(directory/'config.json')
    need(not(directory/'launch-once.json').exists(),'A prepared run is single-use; failed runs stay preserved')
    need(plan['command']==command_for(directory,cfg),'Frozen actual command matches reviewed plan')
    for path,digest in plan['protected_inputs'].items():need(sha(path)==digest,'Protected input changed before launch: '+path)
    runtime=directory/'runtime';runtime.mkdir()
    env=os.environ.copy();env.update(HOME=str(runtime/'home'),XDG_CONFIG_HOME=str(runtime/'config'),XDG_CACHE_HOME=str(runtime/'cache'),
        XDG_DATA_HOME=str(runtime/'data'),XDG_STATE_HOME=str(runtime/'state'),PS1_NATIVE_SKIP_RUN=str(directory),
        PS1_NATIVE_SKIP_RUNTIME_AUTHORIZATION=cfg['runtime_authorization_token'],MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='dummy',SDL_AUDIODRIVER='dummy')
    write_json(directory/'launch-once.json',dict(approved_plan_sha256=approved_plan_sha,command=plan['command'],mode=cfg['execution_mode']))
    def limits():
        os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(plan['memory_limit_bytes'],plan['memory_limit_bytes']))
    start=time.monotonic();timed=False
    with(directory/'runtime.log').open('xb')as log:
        p=subprocess.Popen(plan['command'],cwd=runtime,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
        try:rc=p.wait(timeout=plan['wall_seconds'])
        except subprocess.TimeoutExpired:
            timed=True;p.terminate()
            try:rc=p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();rc=p.wait(timeout=5)
        finally:p.stdin.close()
    changed=[path for path,digest in plan['protected_inputs'].items()if not Path(path).is_file()or sha(path)!=digest]
    status=read_json(directory/'host-status.json')if(directory/'host-status.json').exists()else None
    ready=read_json(directory/'runtime-setup-ready.json')if(directory/'runtime-setup-ready.json').exists()else None
    passed=rc==0 and not timed and not changed and status is not None and status['passed']and ready is not None and ready['passed']
    if passed:
        passed=status['execution_mode']==cfg['execution_mode']and status['snapshot_restores']==(cfg['execution_mode']=='branch')and status['frame']<cfg['frames']
        passed=passed and all((directory/name).is_file()for name in(['prompt-native.snapshot','prompt-native.ram','prompt-native.owner','prompt-native.json']if cfg['execution_mode']=='reach'else['completed-battle.ram','completed-battle.owner','completed-battle.json']))
    result=dict(schema='native-square-bounded-runtime-result-v1',passed=bool(passed),returncode=rc,timed_out=timed,wall_seconds=time.monotonic()-start,
        protected_inputs_unchanged=not changed,changed_inputs=changed,execution_mode=cfg['execution_mode'],case=cfg['case'],status=status,setup=ready,
        launch_plan_sha256=approved_plan_sha,game_correctness_certified=False)
    write_json(directory/'run.json',result)
    if passed and cfg['execution_mode']=='reach':
        names=['run.json','host-status.json','runtime-setup-ready.json','events.jsonl','prompt-native.snapshot','prompt-native.ram','prompt-native.owner','prompt-native.json','launch-plan.json','config.json']
        evidence=dict(schema='native-square-new-coldboot-lineage-v1',natural_coldboot=True,snapshot_restores=0,
            disc_sha256=cfg['actual_candidate_disc_sha256'],media_manifest_sha256=cfg['actual_media_manifest_sha256'],
            native_owner=cfg['core']['owner'],core_payload_sha256=cfg['core']['payload_sha256'],
            source_observer_sha256=plan['protected_inputs'][str(HERE/'host.lua')],outputs={n:sha(directory/n)for n in names})
        write_json(directory/'coldboot-lineage.json',evidence)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();subs=parser.add_subparsers(dest='action',required=True)
    p=subs.add_parser('prepare');p.add_argument('--destination',required=True,type=Path);p.add_argument('--media-manifest',required=True,type=Path);p.add_argument('--mode',choices=['reach','branch'],default='reach');p.add_argument('--case',choices=['circle','square']);p.add_argument('--native-reach',type=Path);p.add_argument('--wall-seconds',type=int,default=1800);p.add_argument('--core-manifest',type=Path);p.add_argument('--core-payload',type=Path)
    p=subs.add_parser('launch');p.add_argument('--directory',required=True,type=Path);p.add_argument('--approved-plan-sha256',required=True)
    a=parser.parse_args()
    if a.action=='prepare':result=prepare_runtime(a.destination,a.media_manifest,a.mode,a.case,a.native_reach,a.wall_seconds,a.core_manifest,a.core_payload)
    else:result=launch(a.directory,a.approved_plan_sha256)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result.get('prepared')or result.get('passed')else 1)
