"""Fresh64KiB integration of shared pool and unchanged image bridge semantics.
No media mutation. Existing image core remains immutable; final music linker appends.
"""
from pathlib import Path
import importlib.util,json,hashlib,zlib,argparse
import shared_pool as pool,image_adapter as adapter
IMAGE=Path(__file__).resolve().parents[2]/'image-resident-native'
def module(name):
 s=importlib.util.spec_from_file_location('shared_'+name,IMAGE/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
bridge=module('bridge');clone=module('normalizer_clone')
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def build(old,boot,out):
 need(not out.exists() and 'private' in out.resolve().parts,'fresh private destination')
 raw=boot.read_bytes();need(sha(raw)=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','approved BOOT')
 original=(old/'core.bin').read_bytes();manifest=json.loads((old/'loader-input.json').read_text());prior=json.loads((old/'BUILD.json').read_text())
 need(len(original)==32768 and sha(original)==manifest['resident_sha256']==prior['core_sha256'],'base integrity')
 need(sha(original)=='f079bc7770680db0f553eb873f295b548ade83c46be7872ef12568d4261cca5c','frozen image v2')
 core=bytearray(original)+bytearray(32768);parts=list(prior['parts'])
 po=pool.emit();ad=adapter.emit(po['entries'])
 source=raw[clone.START-0x80010000+2048:clone.END-0x80010000+2048]
 dummy=clone.emit(source,0x80206400,{k:0x80206b00 for k in clone.POINTS});br=bridge.emit(0x80206b00,0x80214000,ad['entries'],dummy['skips'])
 oldpart=next(p for p in parts if p['name']=='image_bridge');need(len(br['code'])==oldpart['bytes'],'unchanged bridge layout')
 need(sha(original[0x6b00:0x6b00+oldpart['bytes']])==oldpart['sha256'],'old bridge exact')
 # Only original pool-target JAL words may differ; no source control-flow rewrite.
 oldpool=module('image_resident_pool').emit()['entries'];mapping={oldpool[k]:ad['entries'][k] for k in ['lookup','release','publish']}
 import struct
 for off in range(0,len(br['code']),4):
  before=struct.unpack_from('<I',original,0x6b00+off)[0];after=struct.unpack_from('<I',br['code'],off)[0]
  if before!=after:
   target=0x80000000|((before&0x3ffffff)<<2)
   need(before>>26==3 and target in mapping and after==(0x0c000000|((mapping[target]>>2)&0x3ffffff)),'only pool call target changes')
 core[0x6b00:0x6b00+len(br['code'])]=br['code'];oldpart.update(sha256=sha(br['code']),name='image_bridge_shared_adapter')
 def put(name,base,data):
  end=base+len(data);need(0x80208000<=base<end<=0x80210000,'expanded core code bound')
  need(all(end<=p['base'] or p['end']<=base for p in parts),'part overlap')
  core[base-0x80200000:end-0x80200000]=data;parts.append(dict(name=name,base=base,end=end,bytes=len(data),sha256=sha(data)))
 put('shared_pool',0x80209000,po['code']);put('image_pool_adapter',0x8020a000,ad['code'])
 initbase=0x8020a400;a=pool.m.Assembler(initbase);a.add('sp','sp',-24);a.sw('ra',20,'sp')
 for target in [manifest['init_entry'],po['entries']['init'],ad['entries']['init']]:a.j(target,True);a.nop()
 a.lw('ra',20,'sp');a.nop();a.add('sp','sp',24);a.jr('ra');a.nop();init=a.finish();put('shared_pool_init',initbase,init)
 manifest.update(resident_end=0x80210000,resident_sha256=sha(core),resident_crc32=zlib.crc32(core)&0xffffffff,init_entry=initbase,shared_pool_metadata=[0x80218000,0x80218000+po['meta_bytes']],image_adapter_state=[ad['state'],ad['state']+ad['state_bytes']],shared_payload=[0x80300000,0x80800000])
 report={'schema':'shared-pool-image-core-v1','core_bytes':len(core),'core_sha256':sha(core),'parts':parts,'source_sha256':{n:sha(Path(__file__).with_name(n).read_bytes()) for n in ['shared_pool.py','image_adapter.py','build_shared_image_core.py']},'old_image_core_unchanged':(old/'core.bin').read_bytes()==original,'boot_unchanged':boot.read_bytes()==raw,'media_modified':False,'game_executed':False,'speed_measured':False,'image_bridge_changes':'only lookup/release/publish JAL destinations; original normalizer clone unchanged','music_bridge_present':False,'pool_entries':po['entries'],'image_adapter_entries':ad['entries']}
 need(report['old_image_core_unchanged'] and report['boot_unchanged'],'source preservation')
 out.mkdir(parents=True)
 for name,data in [('core.bin',bytes(core)),('loader-input.json',(json.dumps(manifest,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  (out/name).write_bytes(data);need((out/name).read_bytes()==data,'readback')
 return dict(output=str(out),core_sha256=sha(core),core_bytes=len(core),code_end=hex(initbase+len(init)),music_bridge_present=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base-core',type=Path,required=True);p.add_argument('--boot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);n=p.parse_args();print(json.dumps(build(n.base_core,n.boot,n.out)))
