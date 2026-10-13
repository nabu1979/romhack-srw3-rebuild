#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One bounded ordinary-controller slice; fail-stop on any new actual combat.
No guest RAM/register/result writes. Explicit --execute required.
"""
import argparse,hashlib,importlib.util,json,os,resource,shutil,struct,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
PRIVATE=HERE.parent
SOURCE=PRIVATE/'phase66-gm-native-diagnostic/run-01/battle31-map-return'
MEDIA=PRIVATE/'phase66-gm-native-diagnostic/generated-media'
APP=PRIVATE/'redux-396/squashfs-root'
FUNCTION_SHA='8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1'
PINS={'snapshot':'52d2dcbfe163350b0d1a71249e35efc60ae953a504761f5a9d46b45df523e30e','card1':'e57d3c36f43cb5ddec8d43177e57c0a3becaefc9f0679a3a78a8a4bcc2cce6d4','card2':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5','app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','candidate_bin':'7782f7ae5ca257ff119b72b2e06e736ddf7d21604fa49423487deef81b23552b','candidate_exe':'d898f9eb960dcba5192920f44ecec85c96966d0399a29d3f16cbbfd910738a34','candidate_cue':'839b9929e95c6795a2121ac6b05e39d9b97d4794e2189faef34f2cd0eb60a85f','original_bin':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7','original_exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','original_cue':'20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090'}
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def lua(x):
 if x is None:return 'nil'
 if type(x)is bool:return str(x).lower()
 if type(x)is int:return str(x)
 if type(x)is str:return json.dumps(x,ensure_ascii=True)
 if isinstance(x,list):return '{'+','.join(lua(v)for v in x)+'}'
 if isinstance(x,dict):return '{'+','.join('['+lua(k)+']='+lua(v)for k,v in x.items())+'}'
 raise ValueError('Unsupported Lua config type')
def protected():
 p={'snapshot':SOURCE/'final.snapshot','card1':SOURCE/'new-card1.mcd','card2':SOURCE/'new-card2.mcd','app':APP/'AppRun','bios':APP/'usr/share/pcsx-redux/resources/openbios.bin'}
 for ext in ['bin','exe','cue']:
  p['candidate_'+ext]=MEDIA/('phase66-gm-diagnostic.'+ext);p['original_'+ext]=PRIVATE/('inputs/ps1-original.'+ext)
 return p

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);p.add_argument('--from-slice');p.add_argument('--cold',action='store_true');p.add_argument('--frames',type=int,required=True);p.add_argument('--actions',default='[]');p.add_argument('--execute',action='store_true');a=p.parse_args()
 require(a.label.replace('-','').isalnum(),'safe label required');require(0<a.frames<=6600,'finite frame budget')
 paths=protected();before={k:sha(v)for k,v in paths.items()};require(before==PINS,'source/tool/media pin mismatch')
 manifest=json.loads((MEDIA/'media-manifest.json').read_text());require(manifest['function']['candidate_sha256']==FUNCTION_SHA,'manifest function mismatch');require(manifest['whole_bin_verification']['output_sha256']==PINS['candidate_bin'],'manifest media mismatch')
 src=HERE/a.from_slice if a.from_slice else SOURCE
 require(src.resolve().is_relative_to(HERE)or src==SOURCE,'continuity must remain local and new')
 actions=json.loads(a.actions);require(isinstance(actions,list),'actions list required')
 for x in actions:require(set(x)=={'frame','button','down'} and type(x['frame'])is int and 1<=x['frame']<=a.frames and x['button']in ['CROSS','CIRCLE','UP','DOWN','LEFT','RIGHT','START'] and type(x['down'])is bool,'invalid controller action')
 exedata=paths['candidate_exe'].read_bytes();load=struct.unpack_from('<I',exedata,24)[0];off=2048+0x8007B598-load
 require(hashlib.sha256(exedata[off:off+1652]).hexdigest()==FUNCTION_SHA,'function bytes mismatch')
 words={pc:struct.unpack_from('<I',exedata,2048+pc-load)[0]for pc in range(0x8007B598,0x8007BC0C,4)}
 for pc in [0x800957A8,0x800688D0,0x8006C9C0,0x8006C1BC,0x8006C5A4]:words[pc]=struct.unpack_from('<I',exedata,2048+pc-load)[0]
 if not a.execute:print(json.dumps({'prepared':True,'execution':False,'frames':a.frames,'actions':actions}));return
 work=HERE/a.label;require(not work.exists(),'fresh output required');work.mkdir()
 source_files={f'card{n}':src/f'new-card{n}.mcd'for n in (1,2)}
 if not a.cold:source_files['snapshot']=src/'final.snapshot'
 continuity={k:{'path':str(v),'sha256':sha(v)}for k,v in source_files.items()}
 for n in (1,2):shutil.copyfile(source_files[f'card{n}'],work/f'new-card{n}.mcd')
 cfg={'natural':a.cold,'frames':a.frames,'actions':actions,'code_words':words,'base_observer':str(PRIVATE/'phase66-gm-native-diagnostic/base_phase.lua')}
 if not a.cold:
  shutil.copyfile(source_files['snapshot'],work/'input.snapshot');cfg['snapshot']=str(work/'input.snapshot')
 (work/'config.lua').write_text('return '+lua(cfg)+'\n')
 observer_sources={str(x):sha(x)for x in [HERE/'observer.lua',Path(cfg['base_observer']),Path(__file__)]}
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_PHASE_RUN=str(work),MALLOC_ARENA_MAX='2',LD_LIBRARY_PATH=str(APP/'usr/lib'))
 cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'new-card1.mcd'),'-memcard2',str(work/'new-card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['candidate_cue']),'-exec','dofile('+json.dumps(str(HERE/'observer.lua'))+')','-run']
 def limits():
  os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 dump(work/'provenance.json',{'source':continuity,'cold_boot':a.cold,'source_pins':before,'source_code':observer_sources,'actions':actions,'frames':a.frames,'command':cmd})
 t=time.monotonic();timed=False
 with(work/'runtime.log').open('xb')as log:
  proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
  try:rc=proc.wait(timeout=300)
  except subprocess.TimeoutExpired:
   timed=True;proc.terminate()
   try:rc=proc.wait(timeout=3)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
  finally:proc.stdin.close()
 record={'label':a.label,'returncode':rc,'timed_out':timed,'wall_seconds':time.monotonic()-t,'cold_boot':a.cold,'snapshot_loaded':not a.cold,'protected_inputs_unchanged':before=={k:sha(v)for k,v in paths.items()},'continuity_inputs_unchanged':all(sha(source_files[k])==v['sha256']for k,v in continuity.items()),'source_code_unchanged':all(sha(k)==v for k,v in observer_sources.items()),'card_sha256':{str(n):sha(work/f'new-card{n}.mcd')for n in (1,2)}}
 for name in ['stop.json','final-resources.json']:
  if(work/name).exists():record[name]=json.loads((work/name).read_text())
 dump(work/'run.json',record);print(json.dumps(record,indent=2));require(record['protected_inputs_unchanged']and record['continuity_inputs_unchanged']and record['source_code_unchanged'],'protected inputs changed');require(rc==0 and not timed and not(work/'stop.json').exists(),'diagnostic stopped; do not resume past scope boundary')
if __name__=='__main__':main()
