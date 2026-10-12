# SPDX-License-Identifier: MIT
"""Create fresh private, bounded native-cache media from immutable title baseline."""
import argparse,hashlib,importlib.util,json,os,struct,sys
from pathlib import Path
from native_cache import generate,need,ARENA,HELPER,CARRIER
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];PRIVATE=HERE.parent/'private'
BASE=ROOT/'episode-title/native-map-overlay/private/build-01'
PIN={'exe':'02c0839a5ba8fdc6ff7526a8300d379c70161d5b35efd6258418b5fcf46c321d','disc':'b22afca1d2488c4bcb5d76084729f1ef28b1904b04a3233da4b723488ad61c6a','cue':'461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def module(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def paths():return {'exe':BASE/'boot.exe','disc':BASE/'srw3.bin','cue':BASE/'srw3.cue'}
def patch_exe(old,x):
 plan=module(ROOT/'episode-title/index-cache-native-plan/public/inspect_native_plan.py','native_plan')
 for a,w in plan.GATES.items():need(struct.unpack_from('<I',old,a-0x8000f800)[0]==w,'Original instruction gate '+hex(a))
 need(len(old)==1230848 and struct.unpack_from('<I',old,0x18)[0]==0x80010000,'Original loaded geometry')
 patches={0x800542c8:0x2484e170,0x80054308:0x08000000|(x['labels']['init_entry']>>2&0x3ffffff),0x8005430c:0,
 0x80058dfc:0x08000000|(x['labels']['async_entry']>>2&0x3ffffff),0x80058e00:0x8c700000,
 0x80059044:0x08000000|(x['labels']['sync_entry']>>2&0x3ffffff),0x80059048:0x8c680000,
 0x800589bc:0x08000000|(x['labels']['fill_entry']>>2&0x3ffffff),0x800589c0:0,
 0x80069d30:0x08000000|(x['labels']['scope_entry']>>2&0x3ffffff),0x80069d34:0x90430000}
 new=bytearray(old);allowed=set(range(0x10,0x14))|set(range(0x1c,0x20))
 for a,w in patches.items():o=a-0x8000f800;struct.pack_into('<I',new,o,w);allowed.update(range(o,o+4))
 struct.pack_into('<I',new,0x10,CARRIER);struct.pack_into('<I',new,0x1c,0x12c800)
 changed=[i for i,(a,b)in enumerate(zip(old,new))if a!=b];need(set(changed)<=allowed,'EXE bounded byte diff')
 new.extend(x['carrier']);need(len(new)==1232896 and len(x['carrier'])==2048,'One sector growth')
 return bytes(new),patches,changed

def build(label,audit,model):
 need(label and all(c.isalnum()or c in '-_'for c in label),'Label');out=PRIVATE/label
 need(not os.path.lexists(out)and out.resolve()==out,'Fresh unaliased output')
 ar=json.loads(audit.read_text());need(ar.get('bounded_relocation_supported')is True,'Media audit must support bounded relocation')
 ps=paths();before={k:digest(p)for k,p in ps.items()};need(before==PIN,'Pinned accepted title media')
 x=generate();mr=json.loads(model.read_text());need(mr.get('passed') is True and mr.get('tests_passed') is True and mr.get('normal_optimized_equivalent') is True,'Model gates passed in normal/optimized modes');need(mr['native_source_sha256']==digest(HERE/'native_cache.py') and mr['helper_sha256']==sha(x['helper']) and mr['bootstrap_sha256']==sha(x['bootstrap']),'Model matches exact source/code');old=ps['exe'].read_bytes();new,patchwords,changed=patch_exe(old,x)
 d=module(ROOT/'opening-telop/native-disc-patch/patch_disc.py','patch_disc');r=module(ROOT/'opening-telop/native-disc-patch/test_patch_disc.py','native_ecc_reference')
 plan=module(ROOT/'episode-title/index-cache-native-plan/public/inspect_native_plan.py','native_iso')
 sectors={};raw_bounds={}
 with ps['disc'].open('rb')as f:
  entries,volume=plan.iso_entries(f);need(volume==246255 and len(entries)==25,'Pinned inventory')
  need((entries['SLPS_025.30']['lba'],entries['SLPS_025.30']['size'])==(230042,len(old)),'BOOT old extent')
  need((entries['SYSTEM.CNF']['lba'],entries['SYSTEM.CNF']['size'])==(230643,61),'SYSTEM old extent')
  need(d.payload(f,230042,len(old))==old,'Embedded original BOOT')
  oldsys=d.read_sector(f,230643);d.validate_sector(oldsys,230643);sysdata=oldsys[24:2072];need(not any(sysdata[61:])and oldsys[18]==0x89,'SYSTEM contents and padding')
  tail=d.read_sector(f,232455);need(tail==r.reference_sector(232455,bytes(2048),0),'Specific zero padding source format/parity')
  for name,e in entries.items():need(not(e['lba']<=232455<e['lba']+(e['size']+2047)//2048),'Target sector ownership')
  def put(lba,payload,submode=None):
   src=d.read_sector(f,lba);b=bytearray(src);need(len(payload)==2048,'Sector payload size');b[24:2072]=payload
   if submode is not None:b[18]=b[22]=submode
   b=d.regenerated(b);need(b==r.reference_sector(lba,payload,b[18]),'Independent EDC/P/Q output')
   need(b[:18]==src[:18]and b[19:22]==src[19:22]and b[23:24]==src[23:24],'Only admitted submode header changes')
   d.validate_sector(b,lba);sectors[lba]=b;raw_bounds[lba]=[i for i,(u,v)in enumerate(zip(src,b))if u!=v]
  for off in range(0,len(new),2048):
   lba=230042+off//2048;payload=new[off:off+2048]
   if off>=len(old)or payload!=old[off:off+2048]or lba==230642:
    put(lba,payload,8 if lba==230642 else 0x89 if lba==230643 else None)
  put(232455,sysdata,0x89)
  root=bytearray(d.read_sector(f,22)[24:2072]);pos=0;done=set()
  while pos<len(root)and root[pos]:
   n=root[pos];name=bytes(root[pos+33:pos+33+root[pos+32]])
   if name in (b'SLPS_025.30;1',b'SYSTEM.CNF;1'):
    off,value=(10,len(new))if name==b'SLPS_025.30;1'else(2,232455)
    root[pos+off:pos+off+8]=value.to_bytes(4,'little')+value.to_bytes(4,'big');done.add(name)
   pos+=n
  need(len(done)==2,'Exact two root records');put(22,bytes(root))
  out.mkdir()
  for name,data in [('boot.exe',new),('srw3.cue',ps['cue'].read_bytes()),('helper.bin',x['helper']),('carrier.bin',x['carrier'])]:
   with(out/name).open('xb')as g:g.write(data)
  with(out/'srw3.bin').open('xb')as g:
   f.seek(0)
   for lba in range(d.IMAGE_SIZE//2352):
    src=f.read(2352);need(len(src)==2352,'Full original media');g.write(sectors.get(lba,src))
  with(out/'srw3.bin').open('rb')as g:
   f.seek(0);g.seek(0);actual=[]
   for lba in range(d.IMAGE_SIZE//2352):
    u,v=f.read(2352),g.read(2352)
    if u!=v:actual.append(lba);need(lba in sectors and v==sectors[lba],'Unexpected sector diff')
   need(actual==sorted(sectors),'Exact sector diff set')
   after_entries,after_volume=plan.iso_entries(g);need(after_volume==volume,'Volume unchanged')
   for name,e in entries.items():
    n=after_entries[name]
    if name=='SLPS_025.30':need(n==dict(e,size=len(new)),'Only BOOT size changed');need(d.payload(g,n['lba'],n['size'])==new,'Embedded candidate BOOT')
    elif name=='SYSTEM.CNF':need(n==dict(e,lba=232455),'Only SYSTEM LBA changed');need(d.payload(g,n['lba'],n['size'])==sysdata[:61],'Unchanged SYSTEM61B')
    else:need(n==e,'Other directory record unchanged')
   # Every other file's raw sectors are untouched by exact diff set. Directory
   # extent is special: only the two root fields above change.
   for name,e in entries.items():
    if name not in ['SLPS_025.30','SYSTEM.CNF']:
     need(not(set(range(e['lba'],e['lba']+(e['size']+2047)//2048))&set(sectors)),'Other file sectors unchanged')
 need({k:digest(p)for k,p in ps.items()}==before,'Protected sources unchanged')
 candidate={k:str(out/('boot.exe'if k=='exe'else'srw3.'+k))for k in ['exe','disc','cue']}
 candidate['disc']=str(out/'srw3.bin');candidate['sha256']={k:digest(Path(candidate[k]))for k in ['exe','disc','cue']}
 control={**{k:str(v)for k,v in ps.items()},'sha256':before}
 observer={'labels':x['labels'],'access_policy':x['access_policy'],'functions':x['functions'],'metadata':x['metadata']}
 m={'schema':'srw3-native-index-build-v1','control':control,'candidate':candidate,'input_sha256':before,'inputs_unchanged':True,
 'helper':{'address':HELPER,'bytes':len(x['helper']),'copy_bytes':1920,'sha256':sha(x['helper']),'copied_sha256':sha(x['helper'].ljust(1920,b'\0')),'carrier_offset':128},'bootstrap':{'address':CARRIER,'bytes':len(x['bootstrap']),'sha256':sha(x['bootstrap'])},'observer':observer,'patch_words':patchwords,'gates':{'static_model_pass':True,'media_integrity_pass':True},'model_evidence_sha256':digest(model),
 'exe_changed_bytes_before_append':len(changed),'exe_changed_offsets':changed,'raw_changed_sectors':sorted(sectors),'raw_changed_byte_offsets':raw_bounds,
 'system_cnf_bytes':61,'system_cnf_sha256':sha(sysdata[:61]),'relocated_system_lba':232455,'unchanged_other_file_count':len(entries)-2,'unchanged_volume_sectors':volume,'unchanged_cue':True,'unchanged_pregap_audio':True,'media_audit_sha256':digest(audit),'builder_sha256':digest(Path(__file__)),'native_source_sha256':digest(HERE/'native_cache.py')}
 (out/'build.json').write_text(json.dumps(m,indent=2)+'\n');return m
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('label');p.add_argument('--audit',type=Path,required=True);p.add_argument('--model',type=Path,required=True);a=p.parse_args();m=build(a.label,a.audit,a.model);print(json.dumps({k:m[k]for k in ['helper','bootstrap','raw_changed_sectors','exe_changed_bytes_before_append','inputs_unchanged']},indent=2))
