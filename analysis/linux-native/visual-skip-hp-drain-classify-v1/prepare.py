#!/usr/bin/env python3
"""Prepare a new host-only bounded-classification companion; no execution."""
from pathlib import Path
import argparse,hashlib,json,re
H=Path(__file__).resolve().parent;R=H.parents[1]
CORE=R/'public/visual-skip-hp-drain-v1/drain_core.hpp'
RUNTIME=R/'private/visual-skip-hp-drain-prepared-v2/runtime/semantic_runtime.cpp'
PINS={str(CORE):'0c6e1d192181f7a9f9d3120e2762b87cb6c2f4cbfc1fb357cd50e3179ad4a1de'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def replace(s,a,b):
 req(s.count(a)==1,'single anchor');return s.replace(a,b)
def transform_core(old):
 s=replace(old,'enum class Decision { original, replay, stop };','enum class Decision { original, replay, stop };\nenum class Reason { context, queue, publication, display, accepted };')
 s=replace(s,' View expected_{};',' std::array<unsigned,5> classifications_{};unsigned classified_mask_{};\n View expected_{};')
 s=replace(s,'static bool first(const View&v,unsigned side) noexcept {','static bool first(const View&v,unsigned side,Reason&reason) noexcept {')
 # Constant-true comma operands preserve every old Boolean operand and its
 # short-circuit order. Only a host enum is assigned between existing groups.
 for a,name in [('return v.supported','context'),('v.queue==std::array<std::uint16_t,3>','queue'),('v.done==std::array<std::uint8_t,3>','publication'),('v.hp==std::array<std::uint16_t,2>','display')]:
  prefix='return 'if a.startswith('return ')else'';body=a[len(prefix):]
  s=replace(s,a,prefix+'(reason=Reason::'+name+',true)&&'+body)
 s=replace(s,' bool armed()const noexcept{return armed_;}',' const std::array<unsigned,5>& classifications()const noexcept{return classifications_;}\n bool armed()const noexcept{return armed_;}')
 s=replace(s,'   if(!first(v,side))return Decision::original;','''   Reason reason=Reason::context;const bool eligible=first(v,side,reason);
   if(v.queue[0]&&!(classified_mask_&(1u<<side))){
    classified_mask_|=1u<<side;
    ++classifications_[static_cast<unsigned>(eligible?Reason::accepted:reason)];
   }
   if(!eligible)return Decision::original;''')
 # Verify source-level old predicate recovery, including operand sequence.
 a=s.index('  return ');b=s.index('\n }',a)
 a0=old.index('  return ');b0=old.index('\n }',a0)
 req(re.sub(r'\(reason=Reason::\w+,true\)&&','',s[a:b])==old[a0:b0],'identical original predicate after erasing true assignments')
 return s
def transform_runtime(old):
 s=replace(old,'srw_drain_v1::Core drain_core;','srw_drain_v1::Core drain_core;\nbool drain_host_unavailable=false;')
 s=replace(s,'void drain_reset()noexcept {drain_core.reset();}','void drain_reset()noexcept {drain_core.reset();drain_host_unavailable=false;}')
 s=replace(s,'unsigned drain_unsupported(unsigned target)noexcept {','unsigned drain_unsupported(unsigned target)noexcept {if(owner.state()==State::installed)drain_host_unavailable=true;')
 anchor=' std::fprintf(stderr,"[srw-semantic-hp-drain] added=%u completed_sides=%u\\n",drain_core.added(),drain_core.completed_sides());std::fflush(stderr);errno=saved;'
 addition='''
 const auto* opt=std::getenv("PSX_SRW_SEMANTIC_HP_CLASSIFY");
 if(opt&&std::strcmp(opt,"1")==0){
  const auto& c=drain_core.classifications();
  std::fprintf(stderr,"[srw-hp-classify] context=%u queue=%u publication=%u display=%u accepted=%u host_unavailable=%u\\n",c[0],c[1],c[2],c[3],c[4],unsigned(drain_host_unavailable));
  std::fflush(stderr);
 }
 errno=saved;'''
 s=replace(s,anchor,anchor+addition)
 # Existing guest reads/calls and return/stop expressions remain the same.
 for token in ['u(', 'srw_visual_wait_plain_word(', 'srw_semantic_health(', 'srw_visual_skip_host_active(', 'memory_get_ram_ptr(', 'memory_get_ram_bytes(', 'psx_get_in_exception(', 'srw_semantic_no_frame_hooks(']:req(s.count(token)==old.count(token),'unchanged existing query count '+token)
 return s
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);out=p.parse_args().output.absolute()
 req(out==out.resolve()and R/'private'in out.parents and not out.exists(),'fresh private output')
 m=json.loads((R/'private/visual-skip-hp-drain-prepared-v2/manifest.json').read_text());expected=m['outputs']['runtime/semantic_runtime.cpp']
 req(sha(RUNTIME)==expected,'frozen runtime output identity')
 for path,h in PINS.items():req(sha(path)==h,'frozen core identity')
 c=transform_core(CORE.read_text());s=transform_runtime(RUNTIME.read_text())
 out.mkdir();(out/'runtime').mkdir();(out/'runtime/drain_core.hpp').write_text(c);(out/'runtime/semantic_runtime.cpp').write_text(s)
 paths=[CORE,RUNTIME,R/'private/visual-skip-hp-drain-prepared-v2/manifest.json',H/'prepare.py']
 result={'schema':'srw-hp-classify-prepare-v1','protected_inputs':{str(p):sha(p)for p in paths},'outputs':{str(p.relative_to(out)):sha(p)for p in sorted((out/'runtime').iterdir())},'original_predicate_erasure_identical':True,'existing_guest_query_counts_unchanged':True,'maximum_first_nonzero_classifications':2,'maximum_host_ineligible_bits':1,'new_guest_read_or_value_logging':False}
 (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');print('prepared',out)
if __name__=='__main__':main()
