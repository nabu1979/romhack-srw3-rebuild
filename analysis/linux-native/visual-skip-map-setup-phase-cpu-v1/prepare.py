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
 return s.replace(anchor,anchor+'\n/* MAP SETUP PHASE CPU BEGIN */\n'+code+'\n/* MAP SETUP PHASE CPU END */\n')
def strip(s):return re.sub(r'\n/\* MAP SETUP PHASE CPU BEGIN \*/\n.*?\n/\* MAP SETUP PHASE CPU END \*/\n','',s,flags=re.S)
def transforms(header,decoder,bridge):
 h=insert(header,'#include "admission_counts.h"','#include "map_phase_cpu.h"')
 h=insert(h,'    virtual void admission_report(const AdmissionCounters&) noexcept {}',
 '''    virtual bool map_phase_enabled() noexcept {return false;}
    virtual bool map_phase_clock(std::uint64_t&) noexcept {return false;}
    virtual void map_phase_report(const MapSetupPhaseSummary&) noexcept {}''')
 h=insert(h,'    AdmissionCounters admission_;','    MapSetupPhaseCpu map_phase_;\n    std::uint64_t map_inner_call_{};bool map_inner_entered_{};')
 d=insert(decoder,'    stage_=Stage::closed;confirm_call_=0;',
 '''    MapSetupPhaseSummary phase_summary;
    if(map_phase_.finish(false,phase_summary))h.map_phase_report(phase_summary);''')
 d=insert(d,'        if(policy_.begin(lease,cap,{true,true,true})!=Result::ok){(void)h.cancel(lease);cancel(h);return;}',
 '        map_phase_.begin(h.map_phase_enabled());map_inner_call_=0;map_inner_entered_=false;')
 d=insert(d,'        call_=call;if(!call.valid){admission_.add(AdmissionDecision::vm_owner_reject);cancel(h);return;}',
 '''        // Original captured fields only; no eighth stack-word read.
        if(map_phase_.enabled()&&consumed_&&stage_==Stage::active){
            bool same=true;for(unsigned i=0;i<6;++i)same=same&&call.stack[i]==prefix_[i];
            auto clock=[&](std::uint64_t& t)noexcept{return h.map_phase_clock(t);};
            switch(call.operand){
            case 0x80011e62u:
                if(same&&call.op==5&&call.sub==0xfcu&&call.target==0x80069de0u&&call.depth==6)
                    map_phase_.boundary(MapSetupBoundary::initial_map,clock);
                else map_phase_.invalidate();
                break;
            case 0x8001385fu:
                if(same&&call.op==5&&call.sub==0x12u&&call.target==0x80069de0u&&
                   call.depth==7&&call.stack[6]==0x80011e64u&&map_phase_.markers()==1&&
                   !map_inner_call_&&!map_inner_entered_)map_inner_call_=call.serial;
                else map_phase_.invalidate();
                break;
            case 0x80013878u:
            case 0x80013899u:
            case 0x800138bdu:{
                const bool layout=call.operand==0x80013878u;
                const bool resource=call.operand==0x80013899u;
                if(same&&map_inner_entered_&&call.depth==8&&call.stack[6]==0x80011e64u&&
                   call.op==(layout?0x80u:0x81u)&&call.sub==(layout?1u:(resource?0x0du:0x1du))&&
                   call.target==(layout?0x8008550cu:0x800a44a4u))
                    map_phase_.boundary(layout?MapSetupBoundary::layout_setup:
                                        (resource?MapSetupBoundary::resource_sequence:MapSetupBoundary::final_map),clock);
                else map_phase_.invalidate();
                break;}
            case 0x80013862u:
                if(same&&map_inner_entered_&&call.op==0x80u&&call.sub==0x0cu&&
                   call.target==0x8008550cu&&call.depth==7&&call.stack[6]==0x80011e64u)
                    map_phase_.boundary(MapSetupBoundary::complete,clock);
                else map_phase_.invalidate();
                break;
            default:break;
            }
        }''')
 d=insert(d,'        if(!call.valid||g[29]!=call.sp||g[31]!=0x80069af4u||a!=g[2]){admission_.add(AdmissionDecision::vm_return_reject);cancel(h);return;}',
 '''        if(map_phase_.enabled()&&map_inner_call_&&call.serial==map_inner_call_){
            map_inner_call_=0;
            if(a==0xf000u&&map_phase_.markers()==1&&!map_inner_entered_)map_inner_entered_=true;
            else map_phase_.invalidate();
        }''')
 anchor='''        if(policy_.suppress_outputs()){
            if(policy_.normal_tail(lease_,{commit_.occurrence,g[29],a,g[2],true,true})!=Result::ok){cancel(h);return;}
            if(!h.end(lease_)){cancel(h);return;}
        }'''
 d=insert(d,anchor,'''        MapSetupPhaseSummary phase_summary;
        if(map_phase_.finish(true,phase_summary))h.map_phase_report(phase_summary);''')
 b=insert(bridge,'#include <cstring>','#include <cerrno>\n#include <ctime>\n#include <thread>\n#include <limits>')
 b=insert(b,'struct RuntimeHost final:Host {', '''    std::thread::id map_phase_owner_{};
    bool map_phase_enabled() noexcept override {
        const int saved=errno;
        static const bool enabled=[](){const char* value=std::getenv("PSX_SRW_MAP_SETUP_PHASE_CPU");return value&&std::strcmp(value,"1")==0;}();
        if(enabled)map_phase_owner_=std::this_thread::get_id();
        errno=saved;return enabled;
    }
    bool map_phase_clock(std::uint64_t& value) noexcept override {
        const int saved=errno;bool good=false;
        if(map_phase_owner_==std::this_thread::get_id()){
            timespec t{};
            if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t)==0&&t.tv_sec>=0&&t.tv_nsec>=0&&t.tv_nsec<1000000000){
                const auto n=static_cast<std::uint64_t>(t.tv_nsec),seconds=static_cast<std::uint64_t>(t.tv_sec);
                if(seconds<=(std::numeric_limits<std::uint64_t>::max()-n)/1000000000u){value=seconds*1000000000u+n;good=true;}
            }
        }
        errno=saved;return good;
    }
    void map_phase_report(const MapSetupPhaseSummary& s) noexcept override {
        const int saved=errno;
        std::fprintf(stderr,"[srw-map-setup-phase-cpu] initial_map_ns=%llu layout_setup_ns=%llu resource_sequence_ns=%llu final_map_ns=%llu clocks=%u valid=%u incomplete=%u error=%u\\n",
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
 for address,op,sub in [(0x80011e61,5,0xfc),(0x8001385e,5,0x12),(0x80013877,0x80,1),(0x80013898,0x81,0x0d),(0x800138bc,0x81,0x1d),(0x80013861,0x80,0x0c)]:req(at(address,2)==bytes([op,sub]),'original boundary command')
 for op,target in [(5,0x80069de0),(0x80,0x8008550c),(0x81,0x800a44a4)]:req(struct.unpack('<I',at(0x8011dc08+4*op,4))[0]==target,'original command table')
 req(0x80011e62+struct.unpack('<h',at(0x80011e62,2))[0]==0x8001385e,'original map setup caller')
 req(0x8001385f+struct.unpack('<h',at(0x8001385f,2))[0]==0x80013871,'original nested setup caller')
 paths=list(PINS);header,decoder,bridge=transforms((ROOT/paths[0]).read_text(),(ROOT/paths[1]).read_text(),(ROOT/paths[3]).read_text())
 protected={str(ROOT/p):h for p,h in PINS.items()};outputs={'title_decoder.h':header,'srw_visual_title_decoder.cpp':decoder,'srw_visual_runtime_bridge.cpp':bridge}
 support=ROOT/'private/visual-skip-semantic-voice-prepared-v1/game'
 for name in ['game_notifications.h','admission_counts.h','visual_skip_scope.h','srw_visual_skip_host.h']:
  p=support/name;protected[str(p)]=sha(p);outputs[name]=p.read_text()
 outputs['ordinary_secondary_result.h']=(ROOT/paths[2]).read_text()
 outputs['map_phase_cpu.h']=(HERE/'map_phase_cpu.h').read_text()
 for p in [HERE/'map_phase_cpu.h',Path(__file__)]:protected[str(p)]=sha(p)
 out.mkdir()
 for n,s in outputs.items():(out/n).write_text(s)
 manifest={'schema':'srw-map-setup-phase-cpu-source-v1','protected_inputs':protected,'outputs':{n:sha(out/n) for n in outputs},'exact_original_source_restoration':True,'new_guest_reads':False,'new_guest_hooks':False,'new_guest_writes':False,'category_count':4,'per_scope_clock_cap':5}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest),flush=True)
if __name__=='__main__':main()
