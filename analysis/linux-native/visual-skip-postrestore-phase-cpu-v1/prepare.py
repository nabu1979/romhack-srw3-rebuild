#!/usr/bin/env python3
"""Add five-clock timing at existing qualified VM decisions; exact inverse proof."""
from pathlib import Path
import argparse,hashlib,json,re,struct
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PINS={
 'private/visual-game-admission-v3/title_decoder.h':'d568aef48764f776f13d38b49fdf340fe7daa05748f4a03332f5dfc7dfe72582',
 'private/visual-game-admission-v3/srw_visual_title_decoder.cpp':'9f1c8038b1ab1aa3eba08ed9cfde5f7c961360f46bbdc2312acf512304bb67d5',
 'private/visual-game-admission-v3/ordinary_secondary_result.h':'9facc359bb24beb4e60af27a035cfcb00134cc1ba98ddfe5e8a59fe70e2bcdaa',
 'private/visual-skip-semantic-prepared-v6/game/srw_visual_runtime_bridge.cpp':'d72ba43d9944b7e0f03a83a037bf7db1d0506e9ae953062624f6d386335926df',
 'private/project/disc/SLPS_025.30':'2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,s):
 if not v:raise ValueError(s)
def insert(s,anchor,code):
 req(s.count(anchor)==1,'anchor cardinality')
 return s.replace(anchor,anchor+'\n/* POSTRESTORE PHASE CPU BEGIN */\n'+code+'\n/* POSTRESTORE PHASE CPU END */\n')
def strip(s):return re.sub(r'\n/\* POSTRESTORE PHASE CPU BEGIN \*/\n.*?\n/\* POSTRESTORE PHASE CPU END \*/\n','',s,flags=re.S)
def transforms(header,decoder,bridge):
 h=insert(header,'#include "admission_counts.h"','#include "phase_cpu.h"')
 h=insert(h,'    virtual void admission_report(const AdmissionCounters&) noexcept {}',
 '''    virtual bool postrestore_phase_enabled() noexcept {return false;}
    virtual bool postrestore_phase_clock(std::uint64_t&) noexcept {return false;}
    virtual void postrestore_phase_report(const PostrestorePhaseSummary&) noexcept {}''')
 h=insert(h,'    AdmissionCounters admission_;','    PostrestorePhaseCpu postrestore_phase_;')
 d=insert(decoder,'    stage_=Stage::closed;confirm_call_=0;',
 '''    PostrestorePhaseSummary phase_summary;
    if(postrestore_phase_.finish(false,[&](std::uint64_t& t)noexcept{return h.postrestore_phase_clock(t);},phase_summary))h.postrestore_phase_report(phase_summary);''')
 d=insert(d,'        if(policy_.begin(lease,cap,{true,true,true})!=Result::ok){(void)h.cancel(lease);cancel(h);return;}',
 '        postrestore_phase_.begin(h.postrestore_phase_enabled());')
 d=insert(d,'        call_=call;if(!call.valid){admission_.add(AdmissionDecision::vm_owner_reject);cancel(h);return;}',
 '''        // Original captured fields only; diagnostic regions are not guest branches.
        if(postrestore_phase_.enabled()&&consumed_&&stage_==Stage::active){
            bool same=true;for(unsigned i=0;i<6;++i)same=same&&call.stack[i]==prefix_[i];
            auto clock=[&](std::uint64_t& t)noexcept{return h.postrestore_phase_clock(t);};
            if(same&&call.operand==0x80018461u&&call.op==0x70u&&call.sub==0x0fu&&
               call.target==0x800d46d4u&&call.depth==7&&call.stack[6]==0x80011e61u)
                postrestore_phase_.boundary(PostrestoreBoundary::shutdown,clock);
            else if(same&&call.operand==0x80011e62u&&call.op==5&&call.sub==0xfcu&&
                    call.target==0x80069de0u&&call.depth==6)
                postrestore_phase_.boundary(PostrestoreBoundary::map_setup,clock);
            else if(same&&call.operand==0x80013862u&&call.op==0x80u&&call.sub==0x0cu&&
                    call.target==0x8008550cu&&call.depth==7&&call.stack[6]==0x80011e64u)
                postrestore_phase_.boundary(PostrestoreBoundary::map_publish,clock);
        }''')
 d=insert(d,'        if(!call.valid||g[29]!=call.sp||g[31]!=0x80069af4u||a!=g[2]){admission_.add(AdmissionDecision::vm_return_reject);cancel(h);return;}',
 '''        if(postrestore_phase_.enabled()&&consumed_&&stage_==Stage::active&&
           call.operand==0x80013869u&&call.op==0x70u&&call.sub==0x46u&&
           call.target==0x800d46d4u&&call.depth==7&&call.stack[6]==0x80011e64u&&a==0x6002u){
            bool same=true;for(unsigned i=0;i<6;++i)same=same&&call.stack[i]==prefix_[i];
            if(same)postrestore_phase_.boundary(PostrestoreBoundary::post_map_cleanup,
                [&](std::uint64_t& t)noexcept{return h.postrestore_phase_clock(t);});
        }''')
 anchor='''        if(policy_.suppress_outputs()){
            if(policy_.normal_tail(lease_,{commit_.occurrence,g[29],a,g[2],true,true})!=Result::ok){cancel(h);return;}
            if(!h.end(lease_)){cancel(h);return;}
        }'''
 d=insert(d,anchor,'''        PostrestorePhaseSummary phase_summary;
        if(postrestore_phase_.finish(true,[&](std::uint64_t& t)noexcept{return h.postrestore_phase_clock(t);},phase_summary))h.postrestore_phase_report(phase_summary);''')
 b=insert(bridge,'#include <cstring>','#include <cerrno>\n#include <ctime>\n#include <thread>\n#include <limits>')
 b=insert(b,'struct RuntimeHost final:Host {', '''    std::thread::id postrestore_owner_{};
    bool postrestore_phase_enabled() noexcept override {
        const int saved=errno;
        static const bool enabled=[](){const char* value=std::getenv("PSX_SRW_POSTRESTORE_PHASE_CPU");return value&&std::strcmp(value,"1")==0;}();
        if(enabled)postrestore_owner_=std::this_thread::get_id();
        errno=saved;return enabled;
    }
    bool postrestore_phase_clock(std::uint64_t& value) noexcept override {
        const int saved=errno;bool good=false;
        if(postrestore_owner_==std::this_thread::get_id()){
            timespec t{};
            if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t)==0&&t.tv_sec>=0&&t.tv_nsec>=0&&t.tv_nsec<1000000000){
                const auto n=static_cast<std::uint64_t>(t.tv_nsec),seconds=static_cast<std::uint64_t>(t.tv_sec);
                if(seconds<=(std::numeric_limits<std::uint64_t>::max()-n)/1000000000u){value=seconds*1000000000u+n;good=true;}
            }
        }
        errno=saved;return good;
    }
    void postrestore_phase_report(const PostrestorePhaseSummary& s) noexcept override {
        const int saved=errno;
        std::fprintf(stderr,"[srw-postrestore-phase-cpu] shutdown_ns=%llu map_setup_ns=%llu map_publish_ns=%llu post_map_cleanup_ns=%llu clocks=%u valid=%u incomplete=%u error=%u\\n",
                     static_cast<unsigned long long>(s.cpu_ns[0]),static_cast<unsigned long long>(s.cpu_ns[1]),
                     static_cast<unsigned long long>(s.cpu_ns[2]),static_cast<unsigned long long>(s.cpu_ns[3]),
                     s.clock_reads,unsigned(s.valid),unsigned(s.incomplete),unsigned(s.error));
        std::fflush(stderr);errno=saved;
    }''')
 for old,new in [(header,h),(decoder,d),(bridge,b)]:req(strip(new)==old,'exact original restoration')
 return h,d,b

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 req(ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'fresh private output')
 for p,h in PINS.items():req(sha(ROOT/p)==h,'input identity '+p)
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 def at(address,n):return boot[address-0x80010000+0x800:address-0x80010000+0x800+n]
 for address,op,sub in [(0x80018460,0x70,0x0f),(0x80011e61,5,0xfc),(0x80013861,0x80,0x0c),(0x80013868,0x70,0x46)]:req(at(address,2)==bytes([op,sub]),'original boundary command')
 for op,target in [(5,0x80069de0),(0x70,0x800d46d4),(0x80,0x8008550c)]:req(struct.unpack('<I',at(0x8011dc08+4*op,4))[0]==target,'original command table')
 req(0x80011e62+struct.unpack('<h',at(0x80011e62,2))[0]==0x8001385e,'original map setup caller')
 paths=list(PINS);header,decoder,bridge=transforms((ROOT/paths[0]).read_text(),(ROOT/paths[1]).read_text(),(ROOT/paths[3]).read_text())
 protected={str(ROOT/p):h for p,h in PINS.items()};outputs={'title_decoder.h':header,'srw_visual_title_decoder.cpp':decoder,'srw_visual_runtime_bridge.cpp':bridge}
 support=ROOT/'private/visual-skip-semantic-voice-prepared-v1/game'
 for name in ['game_notifications.h','admission_counts.h','visual_skip_scope.h','srw_visual_skip_host.h']:
  p=support/name;protected[str(p)]=sha(p);outputs[name]=p.read_text()
 outputs['ordinary_secondary_result.h']=(ROOT/paths[2]).read_text()
 outputs['phase_cpu.h']=(HERE/'phase_cpu.h').read_text()
 for p in [HERE/'phase_cpu.h',Path(__file__)]:protected[str(p)]=sha(p)
 out.mkdir()
 for n,s in outputs.items():(out/n).write_text(s)
 manifest={'schema':'srw-postrestore-phase-cpu-source-v1','protected_inputs':protected,'outputs':{n:sha(out/n) for n in outputs},'exact_original_source_restoration':True,'new_guest_reads':False,'new_guest_hooks':False,'new_guest_writes':False,'category_count':4,'per_scope_clock_cap':5}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest),flush=True)
if __name__=='__main__':main()
