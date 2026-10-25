"""Fresh private core only; diagnostic base and original media are immutable."""
from pathlib import Path
import sys,argparse,hashlib,json,struct,zlib
import chunk_bridge as b
sys.path.insert(0,str(Path(__file__).parent.parent/'music-resident-native/shared_pool'))
import shared_pool
BASE=0x80200000;CODE=0x8020e400;STATE=0x8021d000
FROZEN='a5c20284c3ecb68c14ee3f6392732df5bc8d7a577e9501710b80a71f5b77a7fd'
MANIFEST='3db3a8d19bee1cb475443e877596936cfe90130882f61af7c772221b52fcea20'
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,s):
 if not x:raise ValueError(s)
def build(source,boot,out):
 need(not out.exists() and 'private' in out.resolve().parts,'fresh private output')
 old=(source/'core.bin').read_bytes();mb=(source/'loader-input.json').read_bytes();raw=boot.read_bytes();mf=json.loads(mb)
 need(len(old)==65536 and sha(old)==FROZEN==mf['resident_sha256'],'exact diagnostic core')
 need(sha(mb)==MANIFEST and len(mf['patches'])==27,'exact diagnostic manifest')
 need(sha(raw)==mf['base_boot_sha256']=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','original UI')
 need(zlib.crc32(old)&0xffffffff==mf['resident_crc32'],'old CRC')
 def word(pc):return struct.unpack_from('<I',raw,pc-0x80010000+2048)[0]
 def jal(pc):return 0x0c000000|((pc>>2)&0x3ffffff)
 for pc,pre,new in mf['patches']:need(word(pc)==pre,'base preimage')
 pool=shared_pool.emit();need(old[0x9000:0x9000+len(pool['code'])]==pool['code'],'frozen shared pool bytes')
 bridge=b.emit(CODE,STATE,pool['entries']);ib=(CODE+len(bridge['code'])+15)&~15
 a=b.m.Assembler(ib);a.add('sp','sp',-24);a.sw('ra',20,'sp');a.j(mf['init_entry'],True);a.nop()
 a.li('t0',STATE);a.li('t1',STATE+b.STATE_BYTES);a.label('zero');a.sw('zero',0,'t0');a.add('t0','t0',4);a.b(5,'t0','t1','zero');a.nop()
 a.lw('ra',20,'sp');a.nop();a.add('sp','sp',24);a.jr('ra');a.nop();init=a.finish()
 need(ib+len(init)<=0x80210000,'64KiB core bound')
 need(not any(old[CODE-BASE:ib+len(init)-BASE]),'new code region unused')
 # Existing external state and immutable shared payload cannot alias new state.
 existing=[mf['music_state'],mf['shared_pool_metadata'],mf['image_adapter_state'],mf['shared_payload'],[0x80210000,0x80210820],[0x80214000,0x80214080]]
 existing += [[x[1],x[2]] for x in mf['face_state_regions']]
 need(all(STATE+b.STATE_BYTES<=lo or hi<=STATE for lo,hi in existing),'new state disjoint')
 core=bytearray(old);core[CODE-BASE:CODE-BASE+len(bridge['code'])]=bridge['code'];core[ib-BASE:ib-BASE+len(init)]=init
 added=[]
 for pc in (0x8005730c,0x80055a04):
  need(word(pc)==jal(0x8005865c),'original read call');added.append([pc,word(pc),jal(bridge['entries']['read'])])
 for pc,pre,new in [(0x8005a8f8,0x2403008a,0x08000000|((bridge['entries']['completed']>>2)&0x3ffffff)),(0x8005a8fc,0xac430000,0)]:
  need(word(pc)==pre,'original successful completion');added.append([pc,pre,new])
 prior=list(mf['patches']);mf['patches']=prior+added
 need(len({x[0] for x in mf['patches']})==31,'no duplicate patch')
 # Never restore the former copy/poll/open/close/callback adaptations.
 forbidden={0x80055734,0x8005583c,0x800557cc,0x8005534c,0x80055ff0,0x80055cd0,0x8011d038}
 need(not forbidden.intersection(x[0] for x in mf['patches']),'original music consumer instructions')
 for pc,pre,new in mf['patches']:
  target=0x80000000|((new&0x03ffffff)<<2) if new>>26 in (2,3) else new
  need(not 0x8020b000<=target<0x8020be20,'no former music code hook')
 need(core[:CODE-BASE]==old[:CODE-BASE] and core[ib+len(init)-BASE:]==old[ib+len(init)-BASE:],'all old code and init preserved')
 mf.update(resident_sha256=sha(core),resident_crc32=zlib.crc32(core)&0xffffffff,init_entry=ib,diagnostic_only=False,music_hooks_enabled=False,music_chunk_cache_enabled=True,music_chunk_state=[STATE,STATE+b.STATE_BYTES],music_scope='two original low-RAM chunk reads only; original copy/SDK/SPU/close/poll and callback unmodified')
 report=dict(schema='music-original-low-RAM-chunk-cache-v1',core_bytes=len(core),core_sha256=sha(core),patch_count=31,base_patch_count=27,added_patch_words=4,base_patch_words_identical=mf['patches'][:27]==prior,original_music_SDK_paths_preserved=True,prior_music_direct_pointer_hooks_absent=True,base_core_preserved=True,old_init_code_and_entry_call_preserved=True,code_region=[CODE,ib+len(init)],bridge_bytes=len(bridge['code']),state_region=[STATE,STATE+b.STATE_BYTES],shared_pool_source_unchanged=True,namespace=4,cache_pin_lifetime='CPU copy only; no DMA or SDK ownership of high RAM',game_execution=False,audio_verified=False,physical_CD_DMA_tested=False,source_sha256={n:sha(Path(__file__).with_name(n).read_bytes()) for n in ['chunk_bridge.py','test_chunk_bridge.py','build_core.py','README.md']})
 out.mkdir(parents=True)
 for n,data in [('core.bin',bytes(core)),('loader-input.json',(json.dumps(mf,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  (out/n).write_bytes(data);need((out/n).read_bytes()==data,'output readback')
 need((source/'core.bin').read_bytes()==old and (source/'loader-input.json').read_bytes()==mb and boot.read_bytes()==raw,'input preservation')
 Path(__file__).with_name('BUILD_SUMMARY.json').write_text(json.dumps(report,indent=2)+'\n')
 return dict(output=str(out),core_sha256=sha(core),manifest_sha256=sha((out/'loader-input.json').read_bytes()),patch_count=31)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--boot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);n=p.parse_args();print(json.dumps(build(n.source,n.boot,n.out),indent=2))
