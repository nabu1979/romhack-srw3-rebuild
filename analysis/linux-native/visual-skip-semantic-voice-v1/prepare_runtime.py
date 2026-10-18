#!/usr/bin/env python3
"""Separate explicit original-XA qualification over the frozen timer-only v10."""
from pathlib import Path
import argparse,hashlib,json,shutil,types
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE=ROOT/'private/visual-skip-semantic-prepared-v9'
BASE_MANIFEST='9fe6108b62e0947f8141104b19f20934d29b73fbabf6676cbe596b23c7dcca0e'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(x,s):
 if not x:raise ValueError(s)
def replace(s,a,b):
 require(s.count(a)==1,'source anchor cardinality');return s.replace(a,b)
def audio_header(s):
 s=replace(s,'    bool original_cleanup_and_terminal_placement = false;','    bool original_cleanup_and_terminal_placement = false;\n    // Additional source-closed original voice producer, group metadata, SDK\n    // identities and retained 61/09 completion. Default remains timer-only.\n    bool original_xa_voice_and_waits = false;')
 return replace(s,'text streams with timer-only records; original configured 5-by-1 pool;',
  'text streams; voice records require the additional explicit proof; 5-by-1 pool;')
def audio_source(s):
 return replace(s,'if (!(config162&2) && !(speaker==303 && !(config20&0x80)))',
  'if (!(config162&2) && !(speaker==303 && !(config20&0x80)) &&\n                    !p.original_xa_voice_and_waits)')
def adapter_source(s):
 s=replace(s,'#include "audio_guard.hpp"','#include "audio_guard.hpp"\n#include "voice_guard.hpp"')
 s=replace(s,'return semantic_metadata::dispatch_matches(context.ram)&&','return semantic_metadata::voice_dispatch_matches(context.ram)&&semantic_metadata::dispatch_matches(context.ram)&&')
 s=replace(s,'bool original_assets()noexcept {',
  'bool voice_reference(const void* v,std::uint32_t addr,std::size_t n)noexcept {\n'
  ' const auto* c=static_cast<const Context*>(v);\n'
  ' return c&&semantic_metadata::matches(c->ram,addr,n);\n}\n'
  'const char* voice_refusal(srw_voice_v1::Reject r)noexcept {\n'
  ' switch(r){\n'
  ' case srw_voice_v1::Reject::none:return "refused-voice-none";\n'
  ' case srw_voice_v1::Reject::unreadable:return "refused-voice-unreadable";\n'
  ' case srw_voice_v1::Reject::text_stream:return "refused-voice-text-stream";\n'
  ' case srw_voice_v1::Reject::missing_reference:return "refused-voice-missing-reference";\n'
  ' case srw_voice_v1::Reject::source_identity:return "refused-voice-source-identity";\n'
  ' case srw_voice_v1::Reject::voice_count:return "refused-voice-count";\n'
  ' case srw_voice_v1::Reject::voice_id:return "refused-voice-id";\n'
  ' case srw_voice_v1::Reject::voice_bounds:return "refused-voice-bounds";\n'
  ' case srw_voice_v1::Reject::voice_selector:return "refused-voice-selector";\n'
  ' case srw_voice_v1::Reject::voice_duration:return "refused-voice-duration";\n'
  ' case srw_voice_v1::Reject::voice_endpoint:return "refused-voice-endpoint";\n'
  ' case srw_voice_v1::Reject::sdk_identity:return "refused-voice-sdk-identity";\n'
  ' }return "refused-voice-invalid-category";\n}\n'
  'bool original_assets()noexcept {')
 anchor=' const srw_audio_v1::Proofs proof{true,true,true,true,true,true,true,true,true,true,true};'
 s=replace(s,anchor,
  ' // The original producer has at most 12 pre-start + 4*12 restarted text\n'
  ' // records and two retained reload commands: 62 enqueues into the empty\n'
  ' // 63-capacity ring. Original frame/CD/renderer waits remain unchanged.\n'
  ' // This extra proof is never inferred from a changed voice setting.\n'
  ' const auto voice=srw_voice_v1::qualify({&context,rawread},{&context,voice_reference});\n'
  ' if(!voice){refused_gate=voice_refusal(voice.reason);return false;}\n'
  ' const srw_audio_v1::Proofs proof{true,true,true,true,true,true,true,true,true,true,true,voice.has_voice};')
 return s
def prepare(out):
 out=out.absolute();require(out==out.resolve() and ROOT/'private' in out.parents and not out.exists(),'fresh private output')
 require(sha(BASE/'manifest.json')==BASE_MANIFEST,'frozen v10 source manifest')
 old=json.loads((BASE/'manifest.json').read_text());protected=dict(old['protected_inputs'])
 protected[str(BASE/'manifest.json')]=BASE_MANIFEST
 for name,h in old['outputs'].items():protected[str(BASE/name)]=h
 for name in ['voice_guard.hpp','voice_guard.cpp','prepare_runtime.py','verify_sources.py']:
  protected[str(HERE/name)]=sha(HERE/name)
 for name in ['voice-text-source-review.md','voice-resource-source-review.md','voice-runtime-source-review.md','voice-runtime-source-validation.json']:
  p=ROOT/'public/visual-skip-semantic-runtime-v1'/name;protected[str(p)]=sha(p)
 for p,h in protected.items():require(sha(p)==h,'source mismatch '+p)
 verifier=types.ModuleType('_voice_source_check');verifier.__file__=str(HERE/'verify_sources.py');exec(compile((HERE/'verify_sources.py').read_bytes(),str(HERE/'verify_sources.py'),'exec'),verifier.__dict__);verifier.verify()
 shutil.copytree(BASE,out)
 changes={'runtime/audio_guard.hpp':audio_header,'runtime/audio_guard.cpp':audio_source,'runtime/semantic_runtime.cpp':adapter_source}
 for name,fn in changes.items():(out/name).write_text(fn((BASE/name).read_text()))
 for name in ['voice_guard.hpp','voice_guard.cpp']:shutil.copy2(HERE/name,out/'runtime'/name)
 # Source-defined service jump tables lie below the existing metadata image.
 # Preserve that image byte-for-byte and append only these three private spans.
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 h='\nnamespace semantic_metadata {\n'
 spans=[(0x800102b4,52),(0x800102ec,52),(0x80010324,24)]
 for i,(addr,n) in enumerate(spans):
  start=addr-0x80010000+0x800;data=boot[start:start+n];require(len(data)==n,'service table source interval')
  h+='inline constexpr unsigned char voice_dispatch%d[]={%s};\n'%(i,','.join('0x%02x'%b for b in data))
 h+='inline bool voice_dispatch_matches(const unsigned char* ram)noexcept {return ram'
 for i,(addr,n) in enumerate(spans):h+='&&std::memcmp(ram+%du,voice_dispatch%d,%du)==0'%(addr-0x80000000,i,n)
 h+=';}\n}\n'
 (out/'runtime/expected_metadata.hpp').write_text((BASE/'runtime/expected_metadata.hpp').read_text()+h)
 outputs={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'manifest.json'}
 require(set(outputs)==set(old['outputs'])|{'runtime/voice_guard.hpp','runtime/voice_guard.cpp'},'exact added files')
 require({n for n in old['outputs'] if old['outputs'][n]!=outputs[n]}==set(changes)|{'runtime/expected_metadata.hpp'},'exact changed files')
 manifest={'schema':'srw-semantic-original-xa-source-v1','protected_inputs':protected,'outputs':outputs,'base_manifest_sha256':BASE_MANIFEST,'changed_original_files':sorted(set(changes)|{'runtime/expected_metadata.hpp'}),'added_files':['runtime/voice_guard.hpp','runtime/voice_guard.cpp'],'original_shards_unchanged':True,'new_guest_logging':False,'original_voice_settings_preserved':True,'private_game_bytes':True}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 for p,h in protected.items():require(sha(p)==h,'source changed '+p)
 return manifest
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();m=prepare(a.output)
 print(json.dumps({'outputs':len(m['outputs']),'source_inputs':len(m['protected_inputs']),'changed':m['changed_original_files'],'added':m['added_files']}))
