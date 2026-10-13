#!/usr/bin/env python3
"""Self-authored, no-disc Redux API fixtures. All writes confined to this directory."""
import argparse, hashlib, json, os, resource, struct, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
PRIVATE=HERE.parents[1]
APP=PRIVATE/'redux-396/squashfs-root'
PINS={APP/'AppRun':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec', APP/'usr/share/pcsx-redux/resources/openbios.bin':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'}
BASE=0x80010000; TARGET=0x0015d974; N=832; MARK=0x20000

def require(v,msg):
 if not v:raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def lua(x):
 if x is None:return 'nil'
 if isinstance(x,bool):return str(x).lower()
 if isinstance(x,int):return str(x)
 if isinstance(x,str):return json.dumps(x)
 if isinstance(x,list):return '{'+','.join(lua(a) for a in x)+'}'
 if isinstance(x,dict):return '{'+','.join('['+lua(k)+']='+lua(v) for k,v in x.items())+'}'
 raise TypeError(x)
def ins(op,rs,rt,imm):return op<<26|rs<<21|rt<<16|(imm&65535)
def li(r,v):return [ins(15,0,r,v>>16),ins(13,r,r,v)]
def sw(rt,rs,off=0):return ins(43,rs,rt,off)
def fixture(mode):
 words=[0]; start=None
 if mode in ('chcr_pre_pause','otc_native_pause'):
  words+=li(8,0x1f8010e0)+li(9,TARGET+N-4)+[sw(9,8)]+li(9,N//4)+[sw(9,8,4)]
  words+=li(10,0x1f8010f0)+li(9,0x08000000)+[sw(9,10)]+li(9,0x11000002)
  start=BASE+len(words)*4; words+=[sw(9,8,8)]
 elif mode=='gpu_native_pause':
  words+=li(8,0x1f8010a0)+li(9,TARGET)+[sw(9,8)]+li(9,0x00010003)+[sw(9,8,4)]
  words+=li(10,0x1f8010f0)+li(9,0x00000800)+[sw(9,10)]+li(9,0x01000201)
  start=BASE+len(words)*4;words+=[sw(9,8,8)]
 elif mode=='events':return {'mode':mode,'code':[0],'base':BASE,'target':TARGET,'length':N,'marker':MARK}
 elif mode in ('range_data','range_exec'):
  rows=[];negatives=[]
  aliases=[segment+mirror*0x200000 for segment in (0,0x80000000,0xa0000000) for mirror in range(4)]
  if mode=='range_data':
   for alias in aliases:
    words+=li(8,alias+TARGET)
    for kind,op,width in [('Read',36,1),('Read',37,2),('Read',35,4),('Write',40,1),('Write',41,2),('Write',43,4)]:
     for off in range(0,N,width):
      rows.append({'pc':BASE+len(words)*4,'kind':kind,'address':alias+TARGET+off,'width':width})
      words.append(ins(op,8,9,off))
     for off in (-width,N):
      negatives.append({'pc':BASE+len(words)*4,'kind':kind,'address':alias+TARGET+off,'width':width})
      words.append(ins(op,8,9,off))
    for kind,op in [('Read',34),('Read',38),('Write',42),('Write',46)]:
     for off in range(4):
      rows.append({'pc':BASE+len(words)*4,'kind':kind,'address':alias+TARGET,'width':4,'unaligned_position':off})
      words.append(ins(op,8,9,off))
  else:
   for alias in aliases:
    returnpc=BASE+(len(words)+6)*4
    words+=li(16,returnpc)+li(8,alias+TARGET-4)+[8<<21|8,0]
    for off in range(0,N,4):rows.append({'pc':alias+TARGET+off,'kind':'Exec','address':alias+TARGET+off,'width':4})
  end=BASE+len(words)*4;words+=[0x08000000|((end>>2)&0x03ffffff),0]
  return {'mode':mode,'code':words,'base':BASE,'target':TARGET,'length':N,'marker':MARK,'end_pc':end,'expected':rows,'negative':negatives,'aliases':aliases}
 else:raise ValueError(mode)
 words+=li(11,0x80000000+MARK)+li(12,0x12345678)+[sw(12,11),0]
 end=BASE+len(words)*4;words+=[0x08000000|((end>>2)&0x03ffffff),0]
 return {'mode':mode,'base':BASE,'target':TARGET,'length':N,'marker':MARK,'code':words,'start_pc':start,'end_pc':end}

def limits():
 resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));os.nice(10)
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})

def run(mode,root):
 cfg=fixture(mode);root.mkdir();(root/'config.lua').write_text('return '+lua(cfg)+'\n');dump(root/'input.json',cfg)
 (root/'self-authored-mips.bin').write_bytes(struct.pack('<'+'I'*len(cfg['code']),*cfg['code']))
 env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),XDG_CACHE_HOME=str(root/'cache'),XDG_DATA_HOME=str(root/'data'),FIXTURE_RUN=str(root),LD_LIBRARY_PATH=str(APP/'usr/lib'),MALLOC_ARENA_MAX='2')
 for k in ('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME'):Path(env[k]).mkdir()
 cmd=[str(APP/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(root),'-memcard1',str(root/'new-card1.mcd'),'-memcard2',str(root/'new-card2.mcd'),'-bios',str(APP/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec','dofile('+json.dumps(str(HERE/'fixture.lua'))+')']
 dump(root/'command.json',{'argv':cmd,'launch_paused':True,'env_overrides':{k:env[k] for k in ('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME','FIXTURE_RUN','LD_LIBRARY_PATH')}})
 t=time.monotonic();timeout=False
 with(root/'runtime.log').open('xb') as f:
  proc=subprocess.Popen(cmd,cwd=root,env=env,stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,preexec_fn=limits)
  try:rc=proc.wait(timeout=20)
  except subprocess.TimeoutExpired:
   timeout=True;proc.terminate()
   try:rc=proc.wait(timeout=2)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
  finally:proc.stdin.close()
 result={'mode':mode,'returncode':rc,'timeout':timeout,'wall_seconds':time.monotonic()-t,'mips_sha256':sha(root/'self-authored-mips.bin')}
 if (root/'result.json').exists():result['evidence']=json.loads((root/'result.json').read_text())
 dump(root/'process.json',result);print(json.dumps(result),flush=True);return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--mode',nargs='+',choices=['chcr_pre_pause','otc_native_pause','gpu_native_pause','events','range_data','range_exec'],default=['chcr_pre_pause','otc_native_pause','gpu_native_pause','events','range_data','range_exec']);a=p.parse_args()
 output=(HERE/a.output).resolve();require(output.is_relative_to(HERE) and not output.exists(),'Fresh output inside fixture directory required');output.mkdir()
 before={str(p):sha(p) for p in PINS};require(before=={str(p):v for p,v in PINS.items()},'Official binary/BIOS pin mismatch')
 before.update({str(p):sha(p) for p in PRIVATE.rglob('*.mcd') if not p.is_relative_to(HERE)})
 dump(output/'protected-before.json',before)
 results=[run(mode,output/mode) for mode in a.mode]
 after={p:sha(p) for p in before};dump(output/'protected-after.json',after)
 completed=all(r['returncode']==0 and not r['timeout'] and 'evidence'in r for r in results)
 summary={'all_processes_completed':completed,'protected_unchanged':before==after,'source_sha256':{p.name:sha(p) for p in (HERE/'run_fixtures.py',HERE/'fixture.lua')},'no_game_media_opened':True,'game_instruction_runs':0,'results':results}
 dump(output/'summary.json',summary)
 require(before==after,'Protected files changed')
 require(completed,'One or more fixture processes failed or omitted evidence')
if __name__=='__main__':main()
