# SPDX-License-Identifier: MIT
"""Approved fixed-Redux Lua syntax/arming/capture only: no guest run or media.

Creates one fresh private profile and preserves every failed attempt. A prepared
game manifest supplies addresses, but no disc/BIOS argument is passed to Redux.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from prepare_plan import ROOT, HERE, OUT, need, sha, lua
from prepare_host import prepare,normalize_address_maps
from run_runtime import setup_source


def run(destination,manifest,execution_mode='reach',force_event_cap=None,core_manifest=None,core_payload=None):
    destination=Path(destination).resolve();prepare(destination,manifest,core_manifest,core_payload)
    need(execution_mode in('reach','branch'),'Known preflight mode')
    cfg=normalize_address_maps(json.loads((destination/'config.json').read_text()));cfg['execution_mode']=execution_mode
    cfg['case']='square'if execution_mode=='branch'else'reach-prompt'
    need(force_event_cap in(None,2),'Only explicit two-event host cap control')
    if force_event_cap is not None:cfg['event_limit']=force_event_cap
    (destination/'config.json').write_text(json.dumps(cfg,indent=2)+'\n');(destination/'config.lua').write_text('return '+lua(cfg)+'\n')
    app=ROOT/'private/tools/redux/squashfs-root/AppRun'
    bios=ROOT/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin'
    need(sha(app.read_bytes())=='bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','Fixed approved Redux')
    need(sha(bios.read_bytes())=='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','Fixed bundled BIOS identity, not loaded as an argument')
    inputs=[app,bios,Path(manifest),*sorted(HERE.glob('*.lua')),destination/'observe_integrated.lua',destination/'config.lua']
    before={str(p):sha(p.read_bytes())for p in inputs}
    profile=destination/'profile';profile.mkdir()
    env=os.environ.copy();env.update(HOME=str(profile/'home'),XDG_CONFIG_HOME=str(profile/'config'),
        XDG_CACHE_HOME=str(profile/'cache'),XDG_DATA_HOME=str(profile/'data'),XDG_STATE_HOME=str(profile/'state'),
        SDL_AUDIO_DRIVER='dummy',SDL_AUDIODRIVER='dummy',MALLOC_ARENA_MAX='2',PS1_NATIVE_SKIP_RUN=str(destination))
    # Finish the entire registration chunk before collecting. A check made from
    # inside dofile would leave its locals live and miss the early-return bug.
    script=('local cfg=dofile('+json.dumps(str(destination/'config.lua'))+');'
        'assert(loadstring('+json.dumps(setup_source(destination))+'));'
        'local checks=dofile('+json.dumps(str(HERE/'test_module_contracts.lua'))+')(cfg);'
        'local f=assert(io.open('+json.dumps(str(destination/'module-test-passed.txt'))+',"w"));f:write("module callback-order/fill tests passed at zero cycles\\n");f:close();'
        'dofile('+json.dumps(str(HERE/'host.lua'))+');'
        "collectgarbage('collect');collectgarbage('collect');"
        'assert(_G.NATIVE_SKIP_OBSERVER).driver_gc_collections=2;'
        '_G.NATIVE_SKIP_OBSERVER.module_contract_checks=checks;'
        '_G.NATIVE_SKIP_OBSERVER.host_preflight_after_return()')
    command=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate',
        '-softgpu','-2mb','-no-fastboot','-portable',str(profile),'-exec',script]
    need(not any(x in command for x in ['-run','-iso','-bios','-loadexe','-loadstate']),'No guest launch or media arguments')
    (destination/'launch-once.json').write_text(json.dumps({'command':command,'source_sha256':before,'guest_run_requested':False},indent=2)+'\n')
    timed=False
    with (destination/'runtime.log').open('xb')as log:
        p=subprocess.Popen(command,cwd=profile,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT)
        try:rc=p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            timed=True;p.terminate();rc=p.wait(timeout=5)
        finally:p.stdin.close()
    after={str(p):sha(p.read_bytes())for p in inputs}
    status=json.loads((destination/'host-status.json').read_text())if(destination/'host-status.json').exists()else None
    api=json.loads((destination/'host-api-check.json').read_text())if(destination/'host-api-check.json').exists()else None
    cap_expected=force_event_cap is not None
    status_ok=status is not None and(status.get('passed')if not cap_expected else status.get('code')==2 and status.get('reason')=='finite host event budget exhausted'and status.get('direct_terminal_no_logging_reentry')is True)
    event_rows=[json.loads(x)for x in(destination/'events.jsonl').read_text().splitlines()]if(destination/'events.jsonl').exists()else[]
    direct_terminal_count=sum(e['kind']=='host_terminal_direct'for e in event_rows)
    result=dict(schema='native-square-fixed-redux-host-preflight-v1',returncode=rc,timed_out=timed,
        passed=rc==(2 if cap_expected else 0) and not timed and status_ok and status.get('cycles')==0 and api is not None and api.get('guest_cycles_after')==0 and api.get('after_dofile_return') is True and api.get('forced_gc_collections')==2 and api.get('registration_after_return_and_gc')==api.get('registration_before_return') and before==after and direct_terminal_count==1,
        expected_cap_rejection=cap_expected,direct_terminal_count=direct_terminal_count,regular_host_preflight=not cap_expected,
        guest_cycles_before=api.get('guest_cycles_before')if api else None,guest_cycles_after=api.get('guest_cycles_after')if api else None,
        host_processes=1,game_runs=0,media_arguments=False,bios_argument=False,guest_run_argument=False,new_software=False,
        inputs_unchanged=before==after,source_sha256=before,status=status,api=api,
        capture_files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in destination.glob('host-zero-capture.*')})
    (destination/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--destination',required=True,type=Path);p.add_argument('--media-manifest',required=True,type=Path);p.add_argument('--execution-mode',choices=['reach','branch'],default='reach');p.add_argument('--force-event-cap',type=int,choices=[2]);p.add_argument('--core-manifest',type=Path);p.add_argument('--core-payload',type=Path);a=p.parse_args()
    result=run(a.destination,a.media_manifest,a.execution_mode,a.force_event_cap,a.core_manifest,a.core_payload);print(json.dumps(result,indent=2));raise SystemExit(not result['passed'])
