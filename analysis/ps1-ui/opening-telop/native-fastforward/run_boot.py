#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One copied-disc cold boot; no snapshot or external executable injection."""
import argparse,hashlib,json,os,resource,shutil,subprocess,time
from pathlib import Path
from contract import *
from build_hook import generate,START as CODE_START,END as CODE_END
from run_probe import lua,file_sha,fresh_output
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
COPIED_DISC_SHA='9e0205243a6fc54beafe5a08969b74739d1bd82ee8b484de7b566532a2151a1d'
COPIED_EXE_SHA='0fa3f38378764051d11dc105381bda3ad2836ee1e7699693a14262d65ecf2c30'
COPIED_SCE_SHA='64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5'
def run(label,timeout=480):
 require(label and all(c.isalnum()or c in '-_'for c in label),'Unsafe label');require(1<=timeout<=600,'Bounded timeout')
 app=ROOT/'private/tools/redux/squashfs-root/AppRun';bios=app.parent/'usr/share/pcsx-redux/resources/openbios.bin'
 discroot=HERE.parent/'native-disc-patch/private/disc-copy-v3';copyroot=HERE/'private/candidate-copy-v3'
 inputs={'original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','original_sce':ROOT/'private/inputs/ps1-extracted/3_SCE.BIN','original_disc':ROOT/'private/inputs/disc/srw3.bin','original_snapshot':HERE.parent/'prototype-minimal/private/bootstrap/entry.snapshot','copied_disc':discroot/'srw3.bin','cue':discroot/'srw3.cue','copied_exe':copyroot/'boot.exe','copied_sce':copyroot/'3_SCE.BIN','disc_manifest':discroot/'patch-manifest.json','bios':bios,'app':app,'runner':Path(__file__),'observer':HERE/'observe_boot.lua','contract':HERE/'contract.py','builder':HERE/'build_hook.py','runner_helpers':HERE/'run_probe.py','card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd'}
 for p in inputs.values():require(p.is_file(),'Missing fixed input')
 before={k:file_sha(v)for k,v in inputs.items()}
 for k,v in [('original_exe',EXE_SHA),('original_sce',SCE_SHA),('original_disc',DISC_SHA),('copied_exe',COPIED_EXE_SHA),('copied_sce',COPIED_SCE_SHA),('copied_disc',COPIED_DISC_SHA),('bios',BIOS_SHA),('app',APP_SHA),('cue','461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0')]:require(before[k]==v,'Input identity '+k)
 version=json.loads((app.parent/'usr/share/pcsx-redux/resources/version.json').read_text());require(version['changeset']=='9272f4405b38affe1cf0a866691f43e628cb4a99','Redux commit')
 ex=inputs['copied_exe'].read_bytes();sc=inputs['copied_sce'].read_bytes();native,rows,labels=generate();require(ex[CODE_START-0x8000f800:CODE_END-0x8000f800]==native,'Copied callback identity')
 # Established archive's selector1 block boundaries are table-relative offsets.
 block_begin=8+struct.unpack_from('<I',sc,8)[0];block_end=12+struct.unpack_from('<I',sc,12)[0];require((block_begin,block_end)==(0x23bc,0x4e3c),'Scenario block bounds')
 work=fresh_output(HERE/'private'/label,inputs.values());work.mkdir()
 for n in (1,2):shutil.copyfile(inputs['card'+str(n)],work/('card'+str(n)+'.mcd'))
 actions=[{'frame':f,'button':b,'down':d}for f,b,d in [(3900,'START',True),(3930,'START',False),(4500,'START',True),(4530,'START',False),(5400,'CIRCLE',True),(5430,'CIRCLE',False)]]
 cfg={'mode':'candidate','frames':14000,'actions':actions,'action_basis':'frame','case':'cold-boot-r1','labels':labels,'gates':GATES,'expected':list(sc[BEGIN:END]),'base':BASE,'begin':BEGIN,'native_code':list(native),'code_start':CODE_START,'exe_payload_bytes':len(ex)-0x800,'scene_block_begin':block_begin,'scene_block_length':block_end-block_begin}
 (work/'config.lua').write_text('return '+lua(cfg)+'\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_TELOP_ROOT=str(work),MALLOC_ARENA_MAX='2')
 command=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(bios),'-iso',str(inputs['cue']),'-exec','dofile('+json.dumps(str(HERE/'observe_boot.lua'))+')','-run']
 require('-loadexe'not in command and not any('snapshot'in v or 'loadSaveState'in v for v in command),'No injected startup permitted')
 def limits():
  os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 started=time.monotonic();rc=None;timed=False
 try:
  with (work/'runtime.log').open('xb')as log:
   proc=subprocess.Popen(command,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
   try:rc=proc.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;proc.terminate()
    try:rc=proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 finally:
  after={k:file_sha(v)for k,v in inputs.items()}
  result={'label':label,'mode':'candidate','case':'cold-boot-r1','start_method':'natural_disc_boot','cpu_register_control':'none','ram_installation':'none','snapshot_loaded':False,'external_exe_loaded':False,'returncode':rc,'timed_out':timed,'wall_seconds':time.monotonic()-started,'input_sha256':before,'inputs_unchanged':before==after,'native_sha256':sha(native),'native_labels':labels,'expected_loaded_exe_payload_sha256':sha(ex[0x800:]),'expected_loaded_scene_block_sha256':sha(sc[block_begin:block_end]),'actions':actions,'r1_schedule':'hold from opening callback30 until first Vsync after task15 clear','redux_commit':version['changeset'],'launch_arguments':command[1:],'output_sha256':{p.name:file_sha(p)for p in work.iterdir()if p.is_file()and p.name not in('runtime.log','config.lua')}}
  (work/'run.json').write_text(json.dumps(result,indent=2)+'\n');require(before==after,'Protected input changed')
 print(json.dumps({k:v for k,v in result.items()if k not in('input_sha256','output_sha256','launch_arguments')},indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--timeout',type=int,default=480);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
