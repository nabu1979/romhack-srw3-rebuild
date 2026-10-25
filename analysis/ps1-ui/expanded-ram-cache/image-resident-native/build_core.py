"""Private isolated32KiB image-resident core linker. No media mutation.
Derived original normalizer bytes stay private. Existing core/BOOT unchanged.
"""
from pathlib import Path
import argparse,json,hashlib,struct,zlib
import image_resident_pool as pool,normalizer_clone as clone,bridge
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
BASE=0x80200000;END=0x80208000;POOL_CODE=0x80203000;CLONE_CODE=0x80206400;BRIDGE_CODE=0x80206b00;STATE=0x80214000
ALLOC_CALLS=[0x80058680,0x80058bdc,0x80058e18,0x80058f4c,0x800591a0]
def sha(b):return hashlib.sha256(b).hexdigest()
def need(b,s):
 if not b:raise ValueError(s)
def build(boot,old,out):
 need('private' in out.resolve().parts and not out.exists(),'fresh private destination')
 raw=boot.read_bytes();need(sha(raw)==BOOT_SHA,'exact approved BOOT')
 before=(old/'core.bin').read_bytes();manifest=json.loads((old/'loader-input.json').read_text());prior=json.loads((old/'BUILD.json').read_text())
 need(len(before)==32768 and sha(before)==manifest['resident_sha256'],'base core/hash');need(manifest['resident_base']==BASE and manifest['resident_end']==END,'fixed core extent')
 source=lambda lo,hi:raw[lo-0x80010000+2048:hi-0x80010000+2048]
 def word(a):return struct.unpack('<I',source(a,a+4))[0]
 target=0x0c000000|((0x800585a0>>2)&0x3ffffff)
 actual=[0x80010000+i-2048 for i in range(2048,len(raw)-3,4) if struct.unpack_from('<I',raw,i)[0]==target]
 need(actual==ALLOC_CALLS,'known whole-BOOT direct allocator callers')
 po=pool.emit(POOL_CODE);dummy=clone.emit(source(clone.START,clone.END),CLONE_CODE,{k:BRIDGE_CODE for k in clone.POINTS});br=bridge.emit(BRIDGE_CODE,STATE,po['entries'],dummy['skips']);cl=clone.emit(source(clone.START,clone.END),CLONE_CODE,{k:br['entries'][k] for k in clone.POINTS})
 cursor=(BRIDGE_CODE+len(br['code'])+15)&~15;a=pool.m.Assembler(cursor);a.add('sp','sp',-24);a.sw('ra',20,'sp')
 if manifest.get('init_entry'):a.j(manifest['init_entry'],True);a.nop()
 a.j(po['entries']['init'],True);a.nop();a.li('t0',STATE);a.li('t1',bridge.STATE_BYTES//4);a.label('clear');a.sw('zero',0,'t0');a.add('t0','t0',4);a.add('t1','t1',-1);a.b(5,'t1','zero','clear');a.nop();a.lw('ra',20,'sp');a.nop();a.add('sp','sp',24);a.jr('ra');a.nop();init=a.finish()
 parts=list(prior['parts']);core=bytearray(before)
 def put(name,addr,data):
  need(BASE<=addr and addr+len(data)<=END,'32KiB code extent')
  need(all(addr+len(data)<=p['base'] or p['end']<=addr for p in parts),'nonoverlap '+name)
  core[addr-BASE:addr-BASE+len(data)]=data;parts.append({'name':name,'base':addr,'end':addr+len(data),'bytes':len(data),'sha256':sha(data)})
 for name,addr,data in [('image_pool',POOL_CODE,po['code']),('image_normalizer_private_clone',CLONE_CODE,cl['code']),('image_bridge',BRIDGE_CODE,br['code']),('image_init',cursor,init)]:put(name,addr,data)
 need(0x80208000<=0x80210000 and 0x80210000+pool.META_BYTES<=STATE and STATE+bridge.STATE_BYTES<=0x80300000,'extra metadata nonalias')
 patches=list(manifest['patches']);patch_receipts=[]
 def jal(address,expected,dest):
  oldword=word(address);need(oldword==0x0c000000|((expected>>2)&0x3ffffff),'JAL preimage '+hex(address));need(not any(p[0]==address for p in patches),'patch conflict')
  patches.append([address,oldword,0x0c000000|((dest>>2)&0x3ffffff)]);patch_receipts.append({'address':address,'original_callee':expected,'new_callee':dest,'delay_slot_unchanged':True,'delay_slot_sha256':sha(source(address+4,address+8))})
 for address in ALLOC_CALLS:jal(address,0x800585a0,br['entries']['allocated'])
 jal(0x800990d8,0x8006f434,br['entries']['load']);jal(0x80099064,0x8006f434,br['entries']['draw'])
 for address in [0x8006f5a4,0x8006f5f0]:jal(address,clone.START,CLONE_CODE)
 manifest.update({'resident_sha256':sha(core),'resident_crc32':zlib.crc32(core)&0xffffffff,'patches':sorted(patches),'init_entry':cursor,'image_resident_scope':'P_ROBOT known window stage0/stage1; start0/count1 PX/pX','image_resident_metadata':[0x80210000,0x80210000+pool.META_BYTES,STATE,STATE+bridge.STATE_BYTES],'image_resident_payload':[0x80300000,0x80800000]})
 need(boot.read_bytes()==raw and (old/'core.bin').read_bytes()==before,'originals unchanged')
 authored=['image_resident_pool.py','normalizer_clone.py','bridge.py','build_core.py']
 report={'schema':'srw-image-resident-core-v1','core_bytes':len(core),'core_sha256':sha(core),'parts':parts,'source_sha256':{f:sha(Path(__file__).with_name(f).read_bytes()) for f in authored},'normalizer_source_sha256':cl['source_sha256'],'actual_inverse_relocation_equal':cl['inverse_equal'],'hook_receipts':patch_receipts,'allocator_scope':'all five direct JAL sites in this BOOT; no claim about arbitrary external native code','metadata_zero_before_activation':True,'payload_cleared':False,'metadata_bytes':pool.META_BYTES+bridge.STATE_BYTES,'resident_payload_bytes':pool.PAYLOAD_BYTES,'originals_unchanged':True,'media_modified':False,'game_executed':False,'speed_measured':False,'limits':['only known P_ROBOT window pair; face remains original','initial normalizer decode stub tested, not actual asset inventory','ordinary successful original job required before publication','other source formats/callers remain original','expanded RAM required; 2MiB unsupported']}
 out.mkdir(parents=True)
 for name,data in [('core.bin',bytes(core)),('loader-input.json',(json.dumps(manifest,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  f=out/name;f.write_bytes(data);need(f.read_bytes()==data,'readback '+name)
 return {'output':str(out),'core_sha256':sha(core),'core_bytes':len(core),'code_end':hex(cursor+len(init)),'new_hooks':len(patch_receipts),'media_modified':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--boot',type=Path,required=True);p.add_argument('--base-core',type=Path,required=True);p.add_argument('--out',type=Path,required=True);n=p.parse_args();print(json.dumps(build(n.boot,n.base_core,n.out)))
