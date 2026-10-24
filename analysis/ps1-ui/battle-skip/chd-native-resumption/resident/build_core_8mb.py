"""Link the authored native core for explicitly selected DuckStation 8MB RAM.
Writes a new PRIVATE core+manifest only; no BOOT/media mutations or emulation.
The loader MUST perform a restoring nonalias capability test before reading core
into extended RAM, verify full payload CRC/hash and FlushCache BEFORE hook writes.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,zlib
import input_pair_native,calculation_wrapper,d0_admission,d0_gate_compact,commit_wrapper,root_reset,window_wrapper,source_contract
from d0_gate import need
HERE=Path(__file__).resolve().parent
BASE,END=0x80200000,0x80208000
DISPLAY_STATE,OWNER_STATE,PAYLOAD=0x80204000,0x80205100,0x80206000
META_SHA='35108aea52ca9ae99c2370d015049d341ebd58cd51b4329d6feca28071b01296'
def sha(b):return hashlib.sha256(b).hexdigest()
def build(boot,metadata,out):
 need('private' in out.resolve().parts and not out.exists(),'Fresh private output')
 proof=source_contract.verify(boot);original=boot.read_bytes();met=metadata.read_bytes();need(len(met)==782 and sha(met)==META_SHA,'Exact approved private metadata')
 p=HERE.parent/'display/native_display.py';spec=importlib.util.spec_from_file_location('native_display_link',p);display=importlib.util.module_from_spec(spec);spec.loader.exec_module(display)
 sources={x.name:sha(x.read_bytes()) for x in [HERE/'input_pair_native.py',HERE/'calculation_wrapper.py',HERE/'d0_admission.py',HERE/'d0_gate_compact.py',HERE/'commit_wrapper.py',HERE/'root_reset.py',HERE/'window_wrapper.py',HERE/'source_contract.py',HERE/'d0_gate.py',p]}
 core=bytearray(END-BASE);parts=[]
 def put(name,addr,data):
  need(BASE<=addr and addr+len(data)<=END,'Core bounds '+name)
  need(all(addr+len(data)<=x['base'] or x['end']<=addr for x in parts),'Nonalias '+name)
  core[addr-BASE:addr-BASE+len(data)]=data;parts.append({'name':name,'base':addr,'end':addr+len(data),'bytes':len(data),'sha256':sha(data)})
 d=display.emit(BASE,DISPLAY_STATE,PAYLOAD);need(len(d['code'])<=0x2000 and d['state_bytes']==4224,'Display stable layout');put('display',BASE,d['code'])
 cursor=BASE+0x2000;entries={}
 def add(name,emitter,*args):
  nonlocal cursor
  cursor=(cursor+15)&~15;r=emitter(cursor,*args);put(name,cursor,r[0]);entries[name]=cursor
  if name=='input':entries['player']=r[2]['player'];entries['enemy']=r[2]['enemy']
  cursor+=len(r[0]);return r
 add('input',input_pair_native.emit,OWNER_STATE)
 add('calculation',calculation_wrapper.emit,OWNER_STATE)
 add('admission',d0_admission.emit,OWNER_STATE,d['entries']['prepare'])
 add('d0',d0_gate_compact.emit,OWNER_STATE)
 add('commit',commit_wrapper.emit,OWNER_STATE,d['entries']['step'])
 add('root',root_reset.emit,OWNER_STATE)
 add('window',window_wrapper.emit,d['entries']['window_template'])
 need(cursor<=DISPLAY_STATE,'All code before state')
 put('display_state',DISPLAY_STATE,bytes(d['state_bytes']));put('owner_state',OWNER_STATE,bytes(32));put('metadata',PAYLOAD,met)
 patches=[]
 def word(addr):
  offset=addr-0x80010000+2048;need(2048<=offset<=len(original)-4,'BOOT hook range');return struct.unpack_from('<I',original,offset)[0]
 def patch(addr,before,after):need(word(addr)==before,'Hook preimage '+hex(addr));patches.append([addr,before,after])
 def jump(addr,target,before,delay):
  need(((addr+4)^target)&0xf0000000==0,'Jump region');patch(addr,before,0x08000000|((target>>2)&0x03ffffff));patch(addr+4,delay,0)
 jump(0x8006b6b4,entries['player'],0x3c028014,0x8c42bf78)
 jump(0x8006a7a8,entries['enemy'],0x02628025,0x32020020)
 patch(0x80122770,0x8009426c,entries['calculation'])
 patch(0x80122b68,0x800b9ed4,entries['admission'])
 jump(0x800b9efc,entries['d0'],0x10400005,0)
 patch(0x80122774,0x800957a8,entries['commit'])
 jump(0x80069850,entries['root'],0x3c028001,0x8c420614)
 jump(0x8007152c,entries['window'],0x00009821,0x001e1080)
 need(len({p[0] for p in patches})==len(patches),'Unique patch words')
 need(boot.read_bytes()==original and metadata.read_bytes()==met,'Original inputs unchanged')
 for x in [HERE/'input_pair_native.py',HERE/'calculation_wrapper.py',HERE/'d0_admission.py',HERE/'d0_gate_compact.py',HERE/'commit_wrapper.py',HERE/'root_reset.py',HERE/'window_wrapper.py',HERE/'source_contract.py',HERE/'d0_gate.py',p]:need(sha(x.read_bytes())==sources[x.name],'Source changed during link')
 manifest={'schema':'srw-chd-resident-loader-input-v1','base_boot_sha256':source_contract.BOOT_SHA256,'resident_base':BASE,'resident_end':END,'resident_sha256':sha(core),'resident_crc32':zlib.crc32(core)&0xffffffff,'patches':sorted(patches),'heap_unchanged':True,'layout_reviewed':True,'init_entry':None,'required_environment':'DuckStation Enable8MBRAM','capability_gate_required_before_core_read':True,'no_runtime_claim':True}
 report={'schema':'srw-chd-native-8mb-core-v1','core_bytes':len(core),'core_sha256':sha(core),'parts':parts,'entries':entries,'display_entries':{k:d['entries'][k] for k in ['prepare','step','window_template']},'source_sha256':sources,'source_proof':proof,'original_inputs_unchanged':True,'global_vm_dispatch_unchanged':True,'heap_unchanged':True,'game_executed':False,'media_modified':False,'limits':['8MB restoring nonalias probe must pass before loader reads core','wrapper CRC/cacheflush/hook publication not executed here','native runtime verification belongs to user','unexpected active display owner change holds instead of fabricated success']}
 out.mkdir(parents=True)
 for name,data in [('core.bin',bytes(core)),('loader-input.json',(json.dumps(manifest,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  f=out/name
  with f.open('xb') as stream:stream.write(data)
  need(f.read_bytes()==data,'Complete readback '+name)
 return {'directory':str(out),'sha256':sha(core),'bytes':len(core),'patch_words':len(patches),'code_end':hex(cursor),'media_modified':False}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--boot',type=Path,required=True);a.add_argument('--metadata',type=Path,required=True);a.add_argument('--out',type=Path,required=True);n=a.parse_args();print(json.dumps(build(n.boot,n.metadata,n.out)))
