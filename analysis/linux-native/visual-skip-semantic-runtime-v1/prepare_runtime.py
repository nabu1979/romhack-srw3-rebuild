#!/usr/bin/env python3
"""Hashchecked isolated sources. No original edits, runtime, or public game data."""
from pathlib import Path
import argparse,hashlib,json,shutil,os,types,struct
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PINS={
'private/psxrecomp-visual-wait-admission-v1/runtime/src/main.cpp':'f6b255e9542074814fc6d070ecb82145a1346692db0fb86671c34163304e1213',
'private/psxrecomp-visual-wait-admission-v1/runtime/src/srw_visual_skip_runtime_host.inc':'7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a',
'private/visual-game-admission-v3/srw_visual_runtime_bridge.cpp':'a411643e1c693630f8c83d547fea8e4015a341568a5187e9ab0d12409db5c841',
'private/owned-visual-reproduction-v1/public/sfc-owned-trial/runtime_bridge.cpp':'69d13eafe602ddc639881d14524a6fd3f50006bc9b1becaef8cb6b4c14285e4e',
'private/project/disc/SLPS_025.30':'2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def replace(s,a,b):require(s.count(a)==1,'anchor cardinality');return s.replace(a,b)
def prepare(out,assets):
 require(out==out.resolve() and not out.exists() and ROOT/'private' in out.parents,'fresh private output')
 protected={str(ROOT/p):h for p,h in PINS.items()}
 for p,h in protected.items():require(sha(p)==h,'source mismatch '+p)
 require(ROOT/'private' in assets.resolve().parents,'private assets')
 am=json.loads((assets/'manifest.json').read_text())
 require(sha(assets/'expected_asset_data.hpp')=='c76cbaa30b533067001111b1675a1de6d1968d8d08bd677bb8ca0ab56bdf0615' and am['outputs']['expected_asset_data.hpp']['sha256']==sha(assets/'expected_asset_data.hpp'),'expected camera/palette asset header')
 require(am['source_pins']['public/visual-skip-semantic-script-v1/tape.py']=='9019f77ddf88ba3cb906054522902718ce24585b47b4c4447a9c880f0dc324d1','expected tape revision')
 for relative,h in am['source_pins'].items():
  require(sha(ROOT/relative)==h,'asset source mismatch '+relative);protected[str(ROOT/relative)]=h
 # Whole prepared private header and source preparation manifest are sealed
 # here and rechecked before/after compilation; the preparer itself verifies
 # original disc/BOOT/tape inputs without any hash override.
 protected[str(assets/'manifest.json')]=sha(assets/'manifest.json')
 protected[str(assets/'expected_asset_data.hpp')]=sha(assets/'expected_asset_data.hpp')
 source={p:(ROOT/p).read_text() for p in PINS if p.endswith(('.cpp','.inc'))}
 main=source[next(p for p in source if p.endswith('/main.cpp'))]
 anchor='static void mod_call_frame_hooks() {'
 main=replace(main,anchor,'extern "C" int srw_semantic_no_frame_hooks(void) { return mod_frame_hooks().empty() ? 1 : 0; }\n\n'+anchor)
 bridge=source['private/visual-game-admission-v3/srw_visual_runtime_bridge.cpp']
 bridge=replace(bridge,'#include "title_decoder.h"','#include "title_decoder.h"\n#include "semantic_runtime.h"')
 bridge=replace(bridge,'int title_health() {return native_ok()?1:0;}','int title_health() {return srw_semantic_health()&&native_ok()?1:0;}')
 bridge=replace(bridge,'    if(busy){reentered=true;return;}','    if(busy){srw_semantic_reentered();reentered=true;return;}')
 bridge=replace(bridge,'    if(busy){reentered=true;return 0;}','    if(busy){srw_semantic_reentered();reentered=true;return 0;}')
 needle='    decoder.note({cpu?cpu->gpr:nullptr},memory(),event,a,b,srw_visual_skip_host_register_title_health(title_health)==1&&native_ok(),host);'
 bridge=replace(bridge,needle,needle+'\n    const auto status=decoder.status();\n    srw_semantic_note(cpu,event,status.epoch,status.battle,status.output_active,status.terminal);')
 sfc=source['private/owned-visual-reproduction-v1/public/sfc-owned-trial/runtime_bridge.cpp']
 sfc+='\n// Read-only owner qualification. No fixture load or admission is performed.\nextern "C" int srw_sfc_owned_semantic_ready(void) noexcept { return ready && state.stage==7 ? 1 : 0; }\n'
 out.mkdir();(out/'runtime').mkdir();(out/'game').mkdir()
 (out/'runtime/main.cpp').write_text(main)
 host=source['private/psxrecomp-visual-wait-admission-v1/runtime/src/srw_visual_skip_runtime_host.inc']
 host='#include "semantic_runtime.h"\n'+host
 host=replace(host,'static void srw_visual_skip_cancel_host(bool new_timeline) {','static void srw_visual_skip_cancel_host(bool new_timeline) {\n    if (!new_timeline) srw_semantic_host_cancel(0);')
 host=replace(host,'    s_srw_visual_scope.cancel(host, new_timeline);','    s_srw_visual_scope.cancel(host, new_timeline);\n    if (new_timeline) srw_semantic_host_cancel(1);')
 # Only exact-token end/cancel attempts notify semantic ownership. Invalid
 # token calls preserve the original no-op contract.
 split='extern "C" int srw_visual_skip_host_cancel('
 before,after=host.split(split)
 needle='    if (!s_srw_visual_scope.end({{epoch, battle, prompt}, serial}, host)) return 0;'
 check='    const srw3::visual_skip::Lease requested{{epoch,battle,prompt},serial};\n    if (!s_srw_visual_scope.active() || requested != s_srw_visual_scope.lease()) return 0;\n'
 before=replace(before,needle,check+'    srw_semantic_host_end();\n'+needle)
 after=replace(after,needle,check+'    srw_semantic_host_cancel(0);\n'+needle)
 host=before+split+after
 (out/'runtime/srw_visual_skip_runtime_host.inc').write_text(host)
 shutil.copytree(ROOT/'private/owned-visual-reproduction-v1/public',out/'owned-public')
 (out/'owned-public/sfc-owned-trial/runtime_bridge.cpp').write_text(sfc)
 for p in (ROOT/'private/owned-visual-reproduction-v1/public').rglob('*'):
  if p.is_file():protected[str(p)]=sha(p)
 (out/'game/srw_visual_runtime_bridge.cpp').write_text(bridge)
 for n in ['title_decoder.h','game_notifications.h','admission_counts.h','visual_skip_scope.h','srw_visual_skip_host.h']:
  p=ROOT/'private/visual-game-admission-v3'/n;protected[str(p)]=sha(p);shutil.copy2(p,out/'game'/n)
 for directory,names in {
  'visual-skip-semantic-owner-v1':['script_owner.hpp','script_owner.cpp'],
  'visual-skip-semantic-audio-v1':['audio_guard.hpp','audio_guard.cpp','resource_guard.cpp'],
  'visual-skip-semantic-tasks-v2':['task_guard.hpp','task_guard.cpp'],
  'visual-skip-semantic-runtime-v1':['semantic_runtime.h','semantic_runtime.cpp','field_guard.hpp','field_guard.cpp'],
 }.items():
  for n in names:
   p=ROOT/'public'/directory/n;protected[str(p)]=sha(p);shutil.copy2(p,out/'runtime'/n)
 task_verifier=HERE/'verify_task_relations.py'
 task_module=types.ModuleType('_semantic_task_source');task_module.__file__=str(task_verifier)
 exec(compile(task_verifier.read_bytes(),str(task_verifier),'exec'),task_module.__dict__)
 task_module.verify(ROOT)
 protected[str(task_verifier)]=sha(task_verifier)
 for relative,digest in task_module.PINS.items():protected[str(ROOT/relative)]=digest
 task_pins=ROOT/'public/visual-skip-semantic-tasks-v2/source-pins.json'
 protected[str(task_pins)]=sha(task_pins)
 for relative,digest in json.loads(task_pins.read_text()).items():
  require(sha(ROOT/relative)==digest,'task source identity');protected[str(ROOT/relative)]=digest
 shutil.copy2(assets/'expected_asset_data.hpp',out/'runtime')
 for n in ['resource_catalog.hpp','resource-catalog.json','build_catalog.py']:
  q=ROOT/'private/visual-skip-semantic-audio-v1'/n
  wanted={'resource_catalog.hpp':'b99ce4cc743e28fa6ae72132df1b694ebe47643240c7ab107d0203515f3e1f3e','resource-catalog.json':'3b9de381870a35d5aa2b1ac3823bbaeb9443d60bc9115fcd46da0a42c02bdb9d','build_catalog.py':'5e52cccc39860b4dff693c17bc7a1cb07f7e83a6ace40c110dd2656d9a341e8a'}[n]
  require(sha(q)==wanted,'audio catalogue source mismatch');protected[str(q)]=wanted
  if n.endswith('.hpp'):shutil.copy2(q,out/'runtime')
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes();start=0x8010c304;end=0x8013c800;b=boot[start-0x80010000+0x800:end-0x80010000+0x800]
 h='// Private generated source identity bytes. Do not publish.\n#pragma once\n#include <cstdint>\n#include <cstddef>\n#include <cstring>\nnamespace semantic_metadata {\ninline constexpr unsigned char bytes[]={\n'
 h+='\n'.join(','.join('0x%02x'%v for v in b[i:i+32])+',' for i in range(0,len(b),32))
 h+='\n};\ninline bool matches(const unsigned char* ram,std::uint32_t a,std::size_t n)noexcept { return ram && n && a>=0x8010c304u && a<=0x8013c800u && n<=0x8013c800u-a && std::memcmp(ram+a-0x80000000u,bytes+a-0x8010c304u,n)==0; }\n}\n'
 copied=boot[0x12c880:0x12c880+1920]
 require(hashlib.sha256(copied).hexdigest()=='9a964ed5d91c2c0caabd509897135b154c899f1b7b9846a96f004549ce3b9039','copied VM helper source')
 h+='namespace semantic_metadata {\ninline constexpr unsigned char copied_helper[]={'+','.join('0x%02x'%v for v in copied)+'};\ninline bool copied_helper_matches(const unsigned char* ram)noexcept {return ram&&std::memcmp(ram+0x15d9b4,copied_helper,sizeof(copied_helper))==0;}\n}\n'
 h+='namespace semantic_metadata {\n'
 dispatch_spans=[(0x80123584,32),(0x801235b4,32),(0x801236a8,12),(0x80052fd0,28),(0x8011d034,64)]
 for i,(address,n) in enumerate(dispatch_spans):
  data=boot[address-0x80010000+0x800:address-0x80010000+0x800+n]
  require(len(data)==n,'dispatch span bound')
  h+='inline constexpr unsigned char dispatch%d[]={%s};\n'%(i,','.join('0x%02x'%v for v in data))
 h+='inline bool dispatch_matches(const unsigned char* ram)noexcept {return ram'
 for i,(address,n) in enumerate(dispatch_spans):h+='&&std::memcmp(ram+%du,dispatch%d,%du)==0'%(address-0x80000000,i,n)
 h+=';}\n}\n'
 verifier=HERE/'verify_sdk_patch.py'
 module=types.ModuleType('_semantic_sdk_source');module.__file__=str(verifier)
 exec(compile(verifier.read_bytes(),str(verifier),'exec'),module.__dict__)
 patches=module.verify(ROOT)
 require([(a,len(b)) for a,b in patches]==[(0x8010a61c,16),(0x8010be28,16),(0x8010bea0,16)],'SDK source transforms')
 protected[str(verifier)]=sha(verifier)
 for relative,digest in module.PINS.items():protected[str(ROOT/relative)]=digest
 h+='namespace semantic_metadata {\n'
 for i,(address,data) in enumerate(patches):h+='inline constexpr unsigned char sdk%d[]={%s};\n'%(i,','.join('0x%02x'%v for v in data))
 h+='inline bool sdk_patches_match(const unsigned char* ram)noexcept {return ram'
 for i,(address,data) in enumerate(patches):h+='&&std::memcmp(ram+%du,sdk%d,%du)==0'%(address-0x80000000,i,len(data))
 h+=';}\n}\n'
 (out/'runtime/expected_metadata.hpp').write_text(h)
 reader=ROOT/'public/visual-skip-loaded-script-review/analysis/static_inputs.py'
 require(sha(reader)=='80035cbe1d12c2419c6237286f4ee986ad1332fdb1355102b6ef5e9d78510b45','saved reader identity')
 saved=ROOT/'private/run014/saves/openbios/state_8013C000_slot07.pst'
 protected[str(saved)]='e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421'
 require(sha(saved)==protected[str(saved)],'original saved fixture identity')
 saved_env={k:os.environ.get(k) for k in ['SRW_STATIC_ROOT','SRW_STATIC_OUTPUT']}
 os.environ.update(SRW_STATIC_ROOT=str(ROOT),SRW_STATIC_OUTPUT=str(out))
 try:
  module=types.ModuleType('_semantic_static_reader');exec(compile(reader.read_bytes(),str(reader),'exec',optimize=0),module.__dict__);ram=module.saved_ram()
 finally:
  for k,v in saved_env.items():
   if v is None:os.environ.pop(k,None)
   else:os.environ[k]=v
 bios=ROOT/'private/visual-cd-wait-native-o2-v3/bios/openbios.bin'
 protected[str(bios)]='fabe498fbf224e4721f12f31b6f5fe0659205e341dc4e5c5f91b9bd1a1011c57'
 require(sha(bios)==protected[str(bios)],'original BIOS image')
 code=bios.read_bytes();require(len(code)==524288,'BIOS size');checksum=sum(struct.unpack('<131072I',code))&0xffffffff
 h='// Private expected BIOS bindings from pinned source/fixture.\n#pragma once\n#include <cstdint>\n#include <cstring>\nnamespace semantic_bios {\n'
 spans=[(0xa0,16),(0xb0,16),(0x2610,0xd4),(0x2a80,0x40),(0x49e8,0x1c),(0x2a8,4),(0x4a28,4),(0x29cc,0xb4)]
 for i,(start,n) in enumerate(spans):h+='inline constexpr unsigned char region%d[]={%s};\n'%(i,','.join('0x%02x'%v for v in ram[start:start+n]))
 h+='inline constexpr unsigned checksum=%du;\ninline bool matches(const unsigned char* ram)noexcept {return ram'%checksum
 for i,(start,n) in enumerate(spans):h+=' && std::memcmp(ram+%du,region%d,%du)==0'%(start,i,n)
 h+=';}\n}\n';(out/'runtime/expected_bios.hpp').write_text(h)

 outputs={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()}
 manifest={'schema':'srw-semantic-scheduler-source-v1','protected_inputs':protected,'outputs':outputs,'original_shards_unchanged':True,'new_guest_logging':False,'private_game_bytes':True,'asset_manifest_sha256':sha(assets/'manifest.json')}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 for p,h in protected.items():require(sha(p)==h,'source changed '+p)
 return manifest
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--assets',type=Path,required=True);a=ap.parse_args();m=prepare(a.output.absolute(),a.assets.resolve());print(json.dumps({'outputs':len(m['outputs']),'source_inputs':len(m['protected_inputs'])}))
