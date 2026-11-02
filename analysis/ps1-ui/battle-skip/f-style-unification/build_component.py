# SPDX-License-Identifier: MIT
"""Pinned v1.1 overlay. Retain all adopted core/cache hooks; add F display lease.
Private media/metadata inputs never belong in the repository.
"""
import argparse, hashlib, importlib.util, json, struct, sys, zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
UI=HERE.parents[1]
RES=HERE.parent/'chd-native-resumption/resident'
PINS={'SLPS_025.30':'1793dbf71adb27fbe32539751b606d69c4c3e0e12777c456edf7bde4424ba6cf',
 'SRW3MOD.EXE':'0cddd330874c87ee1ba089c2d479397b17e59291c608e1f52fea43659d9faca1',
 'SKIP.BIN':'5b14df47bac8dbd9bd2390243a5a9ba983d3da7621dcbf692a57b43405817be7'}
BASE,END=0x80200000,0x80210000
STATE,PAYLOAD,CODE=0x80220000,0x80204000,0x80200000
INIT=0x80201B00
OLD_INIT=0x8020EB00

def need(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m

def authenticate(files):
 blobs={n:(files/n).read_bytes() for n in PINS}
 need({n:sha(b) for n,b in blobs.items()}==PINS,'Exact accepted v1.1 inputs')
 boot,wrapper,core=(blobs[n] for n in PINS)
 l=module(UI/'resident-chunk-loader/media/resident_loader.py','fstyle_loader')
 fields=struct.pack('<10I',*[struct.unpack_from('<I',boot,o)[0] for o in range(0x10,0x38,4)])
 start=wrapper.find(fields);need(start>=0 and wrapper.find(fields,start+1)<0,'Unique original header')
 patches=[struct.unpack_from('<III',wrapper,start+40+12*i) for i in range(30)]
 old=l.make_contract(boot,PINS['SLPS_025.30'],core,patches,BASE,BASE+len(core),OLD_INIT)
 need(l.generate(old,target_name='SLPS_025.30;1')['exe']==wrapper,'Byte-identical accepted wrapper')
 return blobs,l,old

def build(files,metadata=None,out=None):
 files=Path(files)
 blobs,l,old=authenticate(files)
 # F palette/descriptor normalization: same SRW3 original atlas, no pixel upload.
 orig=blobs['SKIP.BIN'][0x6000:0x6000+782]
 need(sha(orig)=='35108aea52ca9ae99c2370d015049d341ebd58cd51b4329d6feca28071b01296','Original SRW3 metadata provenance')
 expected=bytearray(orig)
 for off in range(2,157,14):
  need(expected[off]==16,'Original numeric palette');expected[off]=13
 for off in (658,690,722):
  need(expected[off:off+2]==bytes.fromhex('bdff'),'Original gauge white');expected[off]=255
 met=bytes(expected)
 need(sha(met)==F_METADATA_SHA,'Exact independently compared F metadata')
 if metadata is not None:need(Path(metadata).read_bytes()==met,'Optional private F extraction agrees')
 sys.path.insert(0,str(RES))
 import d0_admission,commit_wrapper,window_wrapper
 d=module(HERE/'native_display.py','fstyle_display').emit(CODE,STATE,PAYLOAD)
 need(d['state_bytes']<=0x3000 and len(d['code'])<=INIT-CODE,'Declared display bounds')
 # Existing explicit owners; high RAM is not allocated merely because it is zero.
 owners=[(0x80202000,0x80204000),(0x80205100,0x80210000),(0x80210000,0x80210820),(0x80214000,0x80214080),
 (0x80218000,0x80218C20),(0x8021A000,0x8021A080),(0x8021B000,0x8021B100),
 (0x8021C000,0x8021C010),(0x8021C100,0x8021C180),(0x8021D000,0x8021D050),
 (0x8021E000,0x8021E060),(0x80300000,0x80800000)]
 new=[(STATE,STATE+d['state_bytes']),(PAYLOAD,PAYLOAD+len(met)),(CODE,CODE+len(d['code']))]
 need(all(hi<=a or b<=lo for lo,hi in new for a,b in owners),'Disjoint existing owners')
 need(all(x[1]<=y[0] or y[1]<=x[0] for i,x in enumerate(new) for y in new[i+1:]),'Disjoint new owners')
 core=bytearray(END-BASE);core[:len(blobs['SKIP.BIN'])]=blobs['SKIP.BIN']
 core[PAYLOAD-BASE:PAYLOAD-BASE+len(met)]=met;core[CODE-BASE:CODE-BASE+len(d['code'])]=d['code']
 entries=json.loads((HERE/'BASELINE_ENTRIES.json').read_text())
 changed=[(0,len(d['code'])),(PAYLOAD-BASE,PAYLOAD-BASE+len(met))]
 # New state is not loaded from media; clear it before any hook publication.
 a=d0_admission.m.Assembler(INIT)
 a.add('sp','sp',-24);a.sw('ra',20,'sp');a.j(OLD_INIT,True);a.nop()
 a.li('t0',STATE);a.li('t1',STATE+d['state_bytes']);a.label('clear')
 a.sw('zero',0,'t0');a.add('t0','t0',4);a.b(5,'t0','t1','clear');a.nop()
 a.lw('ra',20,'sp');a.nop();a.add('sp','sp',24);a.jr('ra');a.nop()
 init=a.finish();need(INIT+len(init)<=BASE+0x2000,'Initialization fits old display reservation')
 need(not any(core[INIT-BASE:INIT-BASE+len(init)]),'Previously unused init extent')
 core[INIT-BASE:INIT-BASE+len(init)]=init;changed.append((INIT-BASE,INIT-BASE+len(init)))
 for name,emitter,addr,target,oldtarget in [
 ('admission',d0_admission.emit,0x80202570,d['entries']['prepare'],entries['prepare']),
 ('commit',commit_wrapper.emit,0x80202780,d['entries']['step'],entries['step']),
 ('window',window_wrapper.emit,0x80202930,d['entries']['window_template'],entries['window_template'])]:
  args=() if name=='window' else (0x80205100,)
  before=emitter(addr,*args,oldtarget)[0];after=emitter(addr,*args,target)[0]
  off=addr-BASE
  need(core[off:off+len(before)]==before,'Exact adopted '+name+' adapter')
  need(len(after)==len(before),'Fixed adapter extent')
  core[off:off+len(after)]=after;changed.append((off,off+len(after)))
 for i,(a,b) in enumerate(zip(blobs['SKIP.BIN'],core)):
  need(a==b or any(lo<=i<hi for lo,hi in changed),'Unrelated adopted core preserved')
 c=l.make_contract(blobs['SLPS_025.30'],PINS['SLPS_025.30'],bytes(core),old['patches'],BASE,END,INIT)
 wrapper=l.generate(c,target_name='SLPS_025.30;1')['exe']
 need(len(wrapper)==len(blobs['SRW3MOD.EXE']),'Existing wrapper extent preserved')
 report=dict(schema='srw3-f-style-component-v1',input_sha256=PINS,wrapper_reproduced=True,
 core_sha256=sha(core),wrapper_sha256=sha(wrapper),metadata_sha256=sha(met),
 core_bytes=len(core),display_code_bytes=len(d['code']),display_state_bytes=d['state_bytes'],
 display_entries={k:d['entries'][k] for k in ('step','prepare','window_template')},
 new_owners=new,existing_owners=owners,changed_adapters=changed,
 all_30_hooks_preserved=c['patches']==old['patches'],unrelated_core_preserved=True,
 game_runtime_verified=False,original_calculation_and_commit_unchanged=True)
 if out is not None:
  out=Path(out);need('private' in out.resolve().parts and not out.exists(),'Fresh private output')
  out.mkdir(parents=True)
  for n,data in [('SKIP.BIN',bytes(core)),('SRW3MOD.EXE',wrapper),('contract.json',(json.dumps(c,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
   (out/n).write_bytes(data);need((out/n).read_bytes()==data,'Full output readback')
 need(all((files/n).read_bytes()==v for n,v in blobs.items()),'Accepted input preservation')
 return report

# Populated from independently decoded current F EFFECT chunk 179 metadata.
F_METADATA_SHA='97cf3ed6c712958f6ec3ed1126f54d04b218e93f7cbd5b5baa8b285b8893ab7b'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--files',type=Path,required=True);p.add_argument('--metadata',type=Path);p.add_argument('--out',type=Path)
 a=p.parse_args();print(json.dumps(build(a.files,a.metadata,a.out),indent=2))
