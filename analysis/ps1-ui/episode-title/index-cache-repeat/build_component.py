# SPDX-License-Identifier: MIT
"""Authenticate retained SRW3 inputs, link the scoped component, preserve baseline.

Only fresh private output; no game assets/source bytes are written to Git.
The accepted wrapper must reproduce byte-for-byte before it may be changed.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import native_cache as n

HERE=Path(__file__).resolve().parent
UI=HERE.parents[1]
PINS={
 'SLPS_025.30':'1793dbf71adb27fbe32539751b606d69c4c3e0e12777c456edf7bde4424ba6cf',
 'WRAP.EXE':'8b8854849307c97b22f0644d9e7fb99f9ec1d638b4111f9453db6aca4478e90a',
 'SKIP.BIN':'6ee961670fe72d86e027fb097b7c94c6b95754f056e7aad360c6cc678710a15e',
 'EFFECT.BIN.header2048':'f9760fd7f08570039812e0b5c528e98964f17148f14c7c0d62893f2f169dc879'}
ROOT_TARGET,INIT_TARGET,FRAME_DELTA=0x80202900,0x8020E9C0,0x90
BOOT_NAME='SRW3MOD.EXE'
CHD_NAME='SRW3_MOD_v1.1.chd'

def need(v,msg):
 if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s)
 sys.modules[name]=m;s.loader.exec_module(m);return m

def loader():return module(UI/'resident-chunk-loader/media/resident_loader.py','repeat_resident_loader')
def word(b,pc):
 o=pc-0x8000F800;need(2048<=o<=len(b)-4,'Bounded BOOT address');return struct.unpack_from('<I',b,o)[0]
def bytes_at(b,pc,size):
 o=pc-0x8000F800;need(2048<=o<=len(b)-size,'Bounded BOOT span');return b[o:o+size]

def authenticate(files):
 blobs={name:(files/name).read_bytes() for name in PINS}
 need({name:sha(data) for name,data in blobs.items()}==PINS,'Exact retained accepted inputs')
 boot,wrapper,core,header=(blobs[name] for name in PINS)
 l=loader();fields=struct.pack('<10I',*[struct.unpack_from('<I',boot,o)[0] for o in range(0x10,0x38,4)])
 start=wrapper.find(fields);need(start>=0 and wrapper.find(fields,start+1)==-1,'Unique original header fields')
 patches=[struct.unpack_from('<III',wrapper,start+40+12*i) for i in range(22)]
 old=l.make_contract(boot,PINS['SLPS_025.30'],core,patches,0x80200000,0x80210000,INIT_TARGET)
 oldgen=l.generate(old,target_name='SLPS_025.30;1')
 need(oldgen['exe']==wrapper,'Byte-identical accepted wrapper reconstruction')
 need(oldgen['labels']['patches']-l.BASE+0x8000+2048==start+40,'Authenticated patch-table location')
 root=[p for p in patches if p[0]==0x80069850]
 need(root==[(0x80069850,0x3C028001,0x08000000|(ROOT_TARGET>>2&0x3FFFFFF))],'Existing root hook target')
 need((0x80069854,0x8C420614,0) in patches,'Existing root delay word')
 # Authenticate old root adapter; chain preserves skip invalidation and replay.
 a=n.m.Assembler(ROOT_TARGET);a.add('sp','sp',-8);a.sw('t0',0,'sp');a.li('t0',0x80205100)
 a.sw('zero',0,'t0');a.lw('t0',0,'sp');a.add('sp','sp',8)
 a.i(15,'v0','zero',0x8001,'lui');a.lw('v0',0x614,'v0');a.j(0x80069858);a.nop()
 rootcode=a.finish();need(core[ROOT_TARGET-0x80200000:ROOT_TARGET-0x80200000+len(rootcode)]==rootcode,'Existing root adapter exact bytes')
 gates={0x80010614:n.ROOT_VALUE,0x80058FE8:0x27BDFFD8,
        0x80059140:0x0C0161C9,0x80058724:0x27BDFF70,
        0x800589B4:0x0C04036B,0x800589B8:0x02202821,
        0x800858FC:0x0C0163FA}
 for pc,w in gates.items():need(word(boot,pc)==w,'SRW3 native binding '+hex(pc))
 need(bytes_at(boot,n.START,3)==bytes((0x80,0,1)),'Original shared start opcode')
 for i,pc in enumerate(n.ISSUERS):
  need(bytes_at(boot,pc-1,12)==bytes((0x81,0x0D,i,179+i,0x7A,1,0x81,0x0D,0x80+i,179+i,0x7B,5+i)),
       'Straight-line native read/wait/consume '+str(i))
 need(bytes_at(boot,n.END,3)==bytes((0x81,0x1D,1)),'End before next VM subroutine')
 # Signed operand-relative VM jump reaches the shared preamble again.
 jump=bytes_at(boot,0x80010ED7,3)
 need(jump[0]==3 and 0x80010ED8+struct.unpack('<h',jump[1:])[0]==0x80010BCF,'Original script re-entry')
 pairs=tuple(struct.unpack_from('<II',header,179*8+i*8) for i in range(3))
 # The retained low-RAM helper is still present; do not resize or rewrite it.
 baseline=n.m.generate();need(boot[-1920:]==baseline['helper'].ljust(1920,b'\0'),'Retained original index helper carrier')
 expected={0x80058DFC:('async_entry',0x8C700000),0x80059044:('sync_entry',0x8C680000),
           0x800589BC:('fill_entry',0),0x80069D30:('scope_entry',0x90430000)}
 for pc,(label,delay) in expected.items():
  need(word(boot,pc)==0x08000000|(baseline['labels'][label]>>2&0x3FFFFFF),'Old index hook '+hex(pc))
  need(word(boot,pc+4)==delay,'Old index delay '+hex(pc))
 need(len(core)==65536 and not any(core[n.BASE-0x80200000:]),'Explicit unused core-tail ownership')
 # All retained external metadata precedes 0x8021D050; shared payload starts at
 # 0x80300000. These declared reservations were independently checked against
 # pinned core-building sources; this is not an arbitrary zero-RAM allocation.
 existing=[(0x80210000,0x80210820),(0x80214000,0x80214080),
           (0x80218000,0x80218C20),(0x8021A000,0x8021A080),
           (0x8021B000,0x8021B100),(0x8021C000,0x8021C010),
           (0x8021C100,0x8021C180),(0x8021D000,0x8021D050),(0x80300000,0x80800000)]
 need(all(n.STATE+n.STATE_BYTES<=lo or hi<=n.STATE for lo,hi in existing),'Disjoint index metadata owner')
 return blobs,old,pairs,dict(input_sha256=PINS,wrapper_reproduced=True,
  old_root_adapter_exact=True,script_reentry_target='0x80010bcf',
  first_header_vm_operand=hex(n.HEADER_ISSUER),read_vm_operands=list(map(hex,n.ISSUERS)),
  scope_end=hex(n.END),header_frame_delta=FRAME_DELTA,
  later_map_runtime_verified=False,original_helper_preserved=True)

def build(files,out=None):
 blobs,old,pairs,proof=authenticate(Path(files));g=n.emit(pairs,root_target=ROOT_TARGET,init_target=INIT_TARGET,header_frame_delta=FRAME_DELTA)
 before=blobs['SKIP.BIN'];core=bytearray(before);lo=n.BASE-0x80200000;hi=lo+len(g['code']);core[lo:hi]=g['code']
 need(core[:lo]==before[:lo] and core[hi:]==before[hi:],'All retained core bytes preserved')
 patches=[]
 for pc,pre,new in old['patches']:
  if pc==0x80069850:new=0x08000000|(g['labels']['root']>>2&0x3FFFFFF)
  patches.append((pc,pre,new))
 boot=blobs['SLPS_025.30']
 for pc,name,delay in [(0x80058DFC,'async',0x8C700000),(0x80059044,'sync',0x8C680000),
                      (0x800589BC,'header',0),(0x80069D30,'scope',0x90430000)]:
  patches.extend([(pc,word(boot,pc),0x08000000|(g['labels'][name]>>2&0x3FFFFFF)),(pc+4,word(boot,pc+4),delay)])
 need(len(patches)==30 and len({p[0] for p in patches})==30,'Bounded unique patch set')
 need([p for p in patches[:22] if p[0]!=0x80069850]==[p for p in old['patches'] if p[0]!=0x80069850],
      'All unrelated published hooks preserved')
 l=loader();c=l.make_contract(boot,PINS['SLPS_025.30'],bytes(core),patches,0x80200000,0x80210000,g['labels']['init'])
 wrapper=l.generate(c,target_name='SLPS_025.30;1')['exe']
 need(len(wrapper)==len(blobs['WRAP.EXE']),'Fixed wrapper extent')
 report=dict(schema='srw3-map-index-repeat-v1',source_only=False,game_runtime_verified=False,
  performance_measured=False,input_proof=proof,code_bytes=len(g['code']),code_range=[n.BASE,n.BASE+len(g['code'])],
  metadata_range=[n.STATE,n.STATE+n.STATE_BYTES],immutable_pairs=g['pairs'],
  core_sha256=sha(core),wrapper_sha256=sha(wrapper),baseline_core_sha256=sha(before),
  original_boot_sha256=sha(boot),unrelated_core_bytes_preserved=True,unrelated_hooks_preserved=True,
  image_hooks_remain_disabled=True,patch_count=len(patches),boot_name=BOOT_NAME,chd_name=CHD_NAME,
  source_sha256={name:sha((HERE/name).read_bytes()) for name in ('native_cache.py','build_component.py')})
 if out is not None:
  out=Path(out);need('private' in out.resolve().parts and not out.exists(),'Fresh private output')
  out.mkdir(parents=True)
  for name,data in [('SKIP.BIN',bytes(core)),(BOOT_NAME,wrapper),('contract.json',(json.dumps(c,indent=2)+'\n').encode()),
                    ('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
   with (out/name).open('xb') as f:f.write(data)
   need((out/name).read_bytes()==data,'Complete output readback')
 need(all((Path(files)/name).read_bytes()==data for name,data in blobs.items()),'All baseline inputs unchanged')
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--files',type=Path,required=True);p.add_argument('--out',type=Path)
 a=p.parse_args();print(json.dumps(build(a.files,a.out),indent=2))
