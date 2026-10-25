"""Append music semantic residency to the immutable shared-image base; private output only."""
from pathlib import Path
import argparse,hashlib,json,struct,zlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'face-resident-native'))
import component as face
import music_bridge as bridge
BASE=0x80200000
FROZEN='0fa1f2e948592d487fa994341e44830577714a1a8c384741ee52cbd071f7c109'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def build(old,boot,out):
 need(not out.exists() and 'private' in out.resolve().parts,'fresh private output')
 original=(old/'core.bin').read_bytes();raw=boot.read_bytes()
 manifest=json.loads((old/'loader-input.json').read_text());prior=json.loads((old/'BUILD.json').read_text())
 need(len(original)==65536 and sha(original)==FROZEN==manifest['resident_sha256']==prior['core_sha256'],'frozen shared image core')
 need(sha(raw)==manifest['base_boot_sha256']=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','exact original UI')
 core=bytearray(original);parts=list(prior['parts'])
 for p in parts:need(sha(original[p['base']-BASE:p['end']-BASE])==p['sha256'],'prior part integrity')
 def put(name,base,data):
  end=base+len(data);need(BASE<=base<end<=BASE+65536,'core bound')
  need(all(end<=p['base'] or p['end']<=base for p in parts),'code/state overlap')
  need(not any(core[base-BASE:end-BASE]),'unused base bytes')
  core[base-BASE:end-BASE]=data;parts.append(dict(name=name,base=base,end=end,bytes=len(data),sha256=sha(data)))
 fc=face.emit(raw,prior['pool_entries']);need(fc['clone_inverse_equal'],'face clone inverse')
 for name,base,data in fc['parts']:put(name,base,data)
 state=0x8021b000;b=bridge.emit(0x8020b000,state,prior['pool_entries']);put('music_bridge',0x8020b000,b['code'])
 initbase=(0x8020b000+len(b['code'])+15)&~15;a=bridge.m.Assembler(initbase)
 a.add('sp','sp',-24);a.sw('ra',20,'sp');a.j(manifest['init_entry'],True);a.nop()
 a.j(fc['init_call'],True);a.nop()
 for i,(addr,length) in enumerate([(state,b['state_bytes'])]+fc['zero_regions']):
  a.li('t0',addr);a.li('t1',addr+length);a.label('zero'+str(i));a.sw('zero',0,'t0');a.add('t0','t0',4);a.b(5,'t0','t1','zero'+str(i));a.nop()
 a.lw('ra',20,'sp');a.nop();a.add('sp','sp',24);a.jr('ra');a.nop();put('music_combined_init',initbase,a.finish())
 external=[('legacy_image_metadata',0x80210000,0x80210820),('image_bridge_state',0x80214000,0x80214080),('shared_pool_metadata',*manifest['shared_pool_metadata']),('image_adapter_state',*manifest['image_adapter_state']),('music_state',state,state+b['state_bytes']),('shared_payload',*manifest['shared_payload'])]+fc['external_regions']
 for i,(name,lo,hi) in enumerate(external):
  need(BASE+65536<=lo<hi<=0x80800000,'external state bound')
  need(all(hi<=l or h<=lo for _,l,h in external[:i]),'external state overlap')
 def word(pc):return struct.unpack_from('<I',raw,pc-0x80010000+2048)[0]
 def jal(pc):return 0x0c000000|((pc>>2)&0x3ffffff)
 for pc,oldtarget,name in [(0x8005730c,0x8005865c,'read'),(0x80055734,0x8005ae74,'poll'),(0x8005583c,0x80054c6c,'copy'),(0x800557cc,0x800f1808,'close'),(0x8005534c,0x800f1808,'close'),(0x80055ff0,0x800f1808,'close'),(0x80055cd0,0x800f1e6c,'open')]:
  need(word(pc)==jal(oldtarget),'call preimage '+name);need(all(p[0]!=pc for p in manifest['patches']),'patch collision');manifest['patches'].append([pc,word(pc),jal(b['entries'][name])])
 pc=0x8011d038;need(word(pc)==0x800556bc,'music callback preimage');need(all(p[0]!=pc for p in manifest['patches']),'callback collision');manifest['patches'].append([pc,word(pc),b['entries']['step']])
 # Worker successful raw-read completion: displaced two original instructions
 # are reproduced by the observer before the unchanged 5A900 continuation.
 for pc,expected,replacement in [(0x8005a8f8,0x2403008a,0x08000000|((b['entries']['completed']>>2)&0x3ffffff)),(0x8005a8fc,0xac430000,0)]:
  need(word(pc)==expected,'worker success seam preimage');manifest['patches'].append([pc,expected,replacement])
 manifest['patches'].extend(fc['patches'])
 need(len({p[0] for p in manifest['patches']})==len(manifest['patches']),'duplicate patch')
 manifest.update(resident_sha256=sha(core),resident_crc32=zlib.crc32(core)&0xffffffff,init_entry=initbase,music_state=[state,state+b['state_bytes']],face_state_regions=fc['external_regions'],music_scope='on-demand immutable music record; direct sequence while pinned; original mutable bank copy/SPU lifecycle')
 report=dict(schema='shared-face-image-music-core-v3-receipt',core_bytes=len(core),core_sha256=sha(core),parts=parts,external_regions=[dict(name=n,base=l,end=h) for n,l,h in external],pool_entries=prior['pool_entries'],music_entries=b['entries'],patch_count=len(manifest['patches']),source_sha256={n:sha(Path(__file__).with_name(n).read_bytes()) for n in ['music_bridge.py','contract.py','build_core.py','test_music_bridge.py']},base_core_unchanged=(old/'core.bin').read_bytes()==original,boot_unchanged=boot.read_bytes()==raw,init_order=['original image init (legacy metadata only)','shared pool init','image adapter init','face adapter init','music and face bridge state zero'],face_component_sha256=sha(Path(face.__file__).read_bytes()),face_clone_inverse_equal=fc['clone_inverse_equal'],game_executed=False,actual_DMA_or_SPU_tested=False,media_modified=False,speed_measured=False)
 need(report['base_core_unchanged'] and report['boot_unchanged'],'preservation')
 out.mkdir(parents=True)
 for name,data in [('core.bin',bytes(core)),('loader-input.json',(json.dumps(manifest,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  (out/name).write_bytes(data);need((out/name).read_bytes()==data,'readback')
 return dict(output=str(out),core_sha256=sha(core),core_bytes=len(core),code_end=hex(parts[-1]['end']),patch_count=len(manifest['patches']))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base-core',type=Path,required=True);p.add_argument('--boot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);n=p.parse_args();print(json.dumps(build(n.base_core,n.boot,n.out)))
