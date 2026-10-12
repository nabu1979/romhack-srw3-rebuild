#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One bounded native-media cold boot; six geometry bytes and scoped fade RAM prototype."""
import argparse,json,os,re,resource,shutil,subprocess,sys,time
from pathlib import Path
from preview_contract import HERE,ROOT,PRIVATE,BASE,digest,need,fresh,load,at,word

def run(label,timeout=540):
 need(label and all(c.isalnum()or c in '-_'for c in label),'Label');need(1<=timeout<=600,'Timeout bound')
 app=ROOT/'private/tools/redux/squashfs-root/AppRun';build=BASE;art=ROOT/'frames/asset-capacity/private/generated-normal'
 paths={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin','cue':build/'srw3.cue','disc':build/'srw3.bin','exe':build/'boot.exe','job':build/'MAP_EFF.BIN','sce':build/'3_SCE.BIN','build':build/'build.json','original_disc':ROOT/'private/inputs/disc/srw3.bin','original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','base_disc':ROOT/'ui-integrated/opening-frames/private/build-01/srw3.bin','card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd','atlas':art/'replace_bank7_atlas.decoded','observer':HERE/'observe_native.lua','entry_observer':HERE/'observe_entry.lua','opening_observer':ROOT/'ui-integrated/opening-frames/public/observe_opening.lua','runner':Path(__file__),'opening_serializer':ROOT/'opening-telop/native-fastforward/run_probe.py','opening_contract':ROOT/'opening-telop/native-fastforward/contract.py','opening_hook':ROOT/'opening-telop/native-fastforward/build_hook.py','decoder':ROOT/'ui-review/title-frames/review_boundaries.py'}
 before={k:digest(p)for k,p in paths.items()};m=json.loads(paths['build'].read_text());old=json.loads((ROOT/'ui-integrated/opening-frames/private/integrated-01/run.json').read_text())
 for k in ['app','bios','card1','card2','original_disc','original_exe']:need(before[k]==old['input_sha256'][k],'Pinned run input '+k)
 need(before['atlas']==old['input_sha256']['candidate_atlas'],'Atlas identity')
 need(before['disc']==m['disc_verification']['output_sha256']and before['exe']==m['output_exe_sha256']and before['job']==m['output_job_sha256']and before['sce']==m['output_sce_sha256'],'Verified build')
 need(before['base_disc']==m['input_sha256']['base_disc'],'Protected integrated base')
 for k in ['entry_observer','opening_observer']:
  s=paths[k].read_text();need(all(x not in s for x in ['writeU8','writeU16','writeU32','loadSaveState','loadExe','regs.pc=']),'Read-only observer '+k);need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',s),'Register assignment')
 work=fresh(PRIVATE/label);work.mkdir()
 for n in [1,2]:shutil.copyfile(paths['card'+str(n)],work/('card'+str(n)+'.mcd'))
 ex=paths['exe'].read_bytes();(work/'expected-exe.payload').write_bytes(ex[2048:]);shutil.copyfile(paths['job'],work/'expected-job.bin');shutil.copyfile(paths['atlas'],work/'expected-atlas.bin')
 review=load(paths['decoder'],'native_title_expectations','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e');records={}
 for i in range(71):
  a=0x80036ea8+i*4;t=a+word(ex,a)
  if t not in records:
   filename='expected-map-'+str(i)+'.bin';raw,n=review.decode_lz(at(ex,t+4,8192));(work/filename).write_bytes(raw);records[t]=filename
 (work/'config.lua').write_text('return {mode="native",frames=18000,job_base=0x801c0000,records={'+','.join('['+str(k)+']={file='+json.dumps(v)+'}'for k,v in records.items())+'}}\n')
 opening=work/'opening';opening.mkdir();sys.path.insert(0,str(ROOT/'opening-telop/native-fastforward'))
 import contract as oc
 from build_hook import generate,START,END
 from run_probe import lua
 import struct
 sc=paths['sce'].read_bytes();native,rows,labels=generate();begin=8+struct.unpack_from('<I',sc,8)[0];end=12+struct.unpack_from('<I',sc,12)[0];need((begin,end)==(0x23bc,0x4e3c),'Opening scene block')
 cfg={'mode':'candidate','frames':18000,'actions':[],'action_basis':'frame','case':'native-title-integrated-r1-start','labels':labels,'gates':oc.GATES,'expected':list(sc[oc.BEGIN:oc.END]),'base':oc.BASE,'begin':oc.BEGIN,'native_code':list(native),'code_start':START,'exe_payload_bytes':len(ex)-2048,'scene_block_begin':begin,'scene_block_length':end-begin}
 (opening/'config.lua').write_text('return '+lua(cfg)+'\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_NATIVE_TITLE_RUN=str(work),PS1_TELOP_ROOT=str(opening),PS1_TITLE_SOURCE=str(HERE),PS1_OPENING_OBSERVER=str(paths['opening_observer']),MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='disk',SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'))
 # Avoid inheriting audio-related host settings beyond this controlled disk output.
 env.pop('SDL_AUDIODRIVER',None)
 # END A/V ENV
 dummy=dict(MALLOC_ARENA_MAX='2')
 cmd=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['cue']),'-exec','dofile('+json.dumps(str(paths['entry_observer']))+')','-run']
 def limits():
  os.nice(10);cores=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cores[min(2,len(cores)-1)]});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();rc=None;timed=False
 try:
  with(work/'runtime.log').open('xb')as f:
   proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,preexec_fn=limits)
   try:rc=proc.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;proc.terminate()
    try:rc=proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 finally:
  after={k:digest(v)for k,v in paths.items()};r={'mode':'native','start':'natural native-media cold boot; six sprite-geometry RAM writes at title job entry','returncode':rc,'timed_out':timed,'wall_seconds':time.monotonic()-start,'input_sha256':before,'after_sha256':after,'inputs_unchanged':before==after,'ram_injection':True,'ram_write_bytes':6,'native_media_unchanged':True,'prototype_only':True,'pc_or_register_writes':0,'snapshot_restore':False,'external_executable':False,'emulator_launch_count':1,'frame_bound':18000,'title_video_sampling_vsyncs':2,'video_playback_assumption_hz':None,'continuous_capture_vsync_stride':2,'continuous_capture_start_vsync':9000,'audio_backend':'SDL disk','audio_format':'f32le','audio_rate':44100,'audio_channels':2,'audio_period_frames':441,'audio_speed_setting_default':1,'audio_nullsync_default':False,'audio_pcm_offset_per_capture':True,'audio_sync_claim':'Observed flushed output sample offset, not sample-exact emulated sound synchronization','opening_r1_intervals':[[6200,6260],[8400,8450]],'opening_start_interval':[8430,8445],'circle_policy':'After frame8700, held at frame%80=30 through39, released at40; cleared at first loop setup','stop':'First map-loop setup plus one VSync; no battle'}
  (work/'run.json').write_text(json.dumps(r,indent=2)+'\n');need(r['inputs_unchanged'],'Protected input changed')
 r.update(start='Natural native-media cold boot; six geometry bytes plus scoped reversible fade-instruction RAM prototype',fade_runtime_patch=True,fade_instruction_word_addresses=5,fade_instruction_byte_address_range=20,fade_actual_changed_byte_addresses=10,fade_expected_word_write_operations=44,fade_expected_changed_byte_operations=80,fade_exact_vm_arguments=['0x80010c7e','0x801c182f','0x80010c90'],fade_restore='Every original handler return, also abort cleanup; original instructions at all other times',ram_write_bytes=182,ram_write_bytes_meaning='Expected write operations: six one-byte geometry writes plus 44 four-byte patch/restore writes; not unique changed bytes',permanent_exe_patch=False)
 (work/'run.json').write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(r,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--timeout',type=int,default=540);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
