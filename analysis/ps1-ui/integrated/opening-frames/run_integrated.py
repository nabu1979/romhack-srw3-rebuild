#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One bounded cold boot from a verified integrated opening and frames disc copy, read-only Lua."""
import argparse,json,os,re,resource,shutil,struct,subprocess,sys,time
from pathlib import Path
from build_integrated import ROOT,PRIVATE,HERE,digest,need,fresh,load,read_at,word

def digest_bytes(b):
 import hashlib
 return hashlib.sha256(b).hexdigest()

def run(label,timeout=540):
 need(label and all(c.isalnum() or c in '-_' for c in label),'Label');need(1<=timeout<=600,'Timeout')
 app=ROOT/'private/tools/redux/squashfs-root/AppRun';build=PRIVATE/'build-01';art=ROOT/'frames/asset-capacity/private/generated-normal'
 paths={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin','cue':build/'srw3.cue','disc':build/'srw3.bin','exe':build/'boot.exe','original_disc':ROOT/'private/inputs/disc/srw3.bin','original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd','original_atlas':art/'original_atlas.decoded','candidate_atlas':art/'replace_bank7_atlas.decoded','original_map':art/'original_map.decoded','candidate_map':art/'remap_bank7_map.decoded','observer':HERE/'observe_frames.lua','opening_observer':HERE/'observe_opening.lua','entry_observer':HERE/'observe_integrated.lua','opening_sce':build/'3_SCE.BIN','runner':Path(__file__),'build':build/'build.json'}
 before={k:digest(p) for k,p in paths.items()};manifest=json.loads(paths['build'].read_text());oldrun=json.loads((ROOT/'frames/runtime-prototype/private/baseline-02/run.json').read_text())
 for k in ('app','bios','card1','card2','original_atlas','candidate_atlas','original_map','candidate_map'):need(before[k]==oldrun['input_sha256'][k],'Pinned baseline input '+k)
 need(before['original_disc']==manifest['input_sha256']['original_disc'] and before['original_exe']==manifest['input_sha256']['original_exe'],'Protected originals')
 need(before['disc']==manifest['disc_verification']['output_sha256'] and before['exe']==manifest['output_exe_sha256'] and before['cue']==manifest['input_sha256']['cue'],'Verified private native build')
 source=paths['observer'].read_text();need(all(x not in source for x in ('writeU8','writeU16','writeU32','loadState','loadExe','regs.pc=')),'Observer mutator denied');need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',source),'Register assignment denied')
 work=fresh(PRIVATE/label);work.mkdir()
 for n in (1,2):shutil.copyfile(paths['card'+str(n)],work/('card'+str(n)+'.mcd'))
 for k in ('original_atlas','candidate_atlas','original_map','candidate_map'):shutil.copyfile(paths[k],work/(k+'.bin'))
 ex=paths['exe'].read_bytes();(work/'expected-exe.payload').write_bytes(ex[2048:]);review=load(ROOT/'ui-review/title-frames/review_boundaries.py','native_expectations','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e')
 records={}
 for i in range(71):
  a=0x80036ea8+i*4;t=a+word(ex,a)
  if t not in records:
   filename='expected-map-'+str(i)+'.bin';raw,n=review.decode_lz(read_at(ex,t+4,8192));(work/filename).write_bytes(raw);records[t]=filename
 config='return {mode="native",frames=12000,records={'+','.join('['+str(k)+']={file='+json.dumps(v)+'}' for k,v in records.items())+'}}\n';(work/'config.lua').write_text(config)
 opening=work/'opening';opening.mkdir()
 sys.path.insert(0,str(ROOT/'opening-telop/native-fastforward'))
 import contract as oc
 from build_hook import generate,START,END
 from run_probe import lua
 sc=paths['opening_sce'].read_bytes();native,rows,labels=generate()
 begin=8+struct.unpack_from('<I',sc,8)[0];end=12+struct.unpack_from('<I',sc,12)[0]
 need((begin,end)==(0x23bc,0x4e3c),'SCE block')
 cfg={'mode':'candidate','frames':12000,'actions':[],'action_basis':'frame','case':'integrated-r1-toggle-start','labels':labels,'gates':oc.GATES,'expected':list(sc[oc.BEGIN:oc.END]),'base':oc.BASE,'begin':oc.BEGIN,'native_code':list(native),'code_start':START,'exe_payload_bytes':len(ex)-2048,'scene_block_begin':begin,'scene_block_length':end-begin}
 (opening/'config.lua').write_text('return '+lua(cfg)+'\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_FRAME_RUN=str(work),PS1_TELOP_ROOT=str(opening),PS1_OBSERVER_SOURCE=str(HERE),MALLOC_ARENA_MAX='2')
 cmd=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['cue']),'-exec','dofile('+json.dumps(str(paths['entry_observer']))+')','-run']
 def limits():
  os.nice(10);cores=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cores[min(1,len(cores)-1)]});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();rc=None;timed=False
 try:
  with (work/'runtime.log').open('xb') as f:
   proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,preexec_fn=limits)
   try:rc=proc.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;proc.terminate()
    try:rc=proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 finally:
  result=dict(mode='native',start='natural integrated opening and frames private-disc cold boot',returncode=rc,timed_out=timed,wall_seconds=time.monotonic()-start,input_sha256=before,inputs_unchanged=before=={k:digest(v) for k,v in paths.items()},ram_injection=False,disc_patch=True,pc_or_register_writes=0,snapshot_restore=False,external_executable=False,emulator_launch_count=1,expected_scene_block_sha256=digest_bytes(sc[begin:end]),r1_intervals=[[6200,6260],[8400,8450]],existing_start_interval=[8430,8445])
  (work/'run.json').write_text(json.dumps(result,indent=2)+'\n');need(result['inputs_unchanged'],'Protected input changed')
 print(json.dumps(result,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--timeout',type=int,default=540);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
