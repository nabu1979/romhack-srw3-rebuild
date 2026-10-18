#!/usr/bin/env python3
"""Add bounded classification at existing decoder decisions; exact inverse proof."""
from pathlib import Path
import argparse,hashlib,json,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PINS={
 'private/visual-game-admission-v3/title_decoder.h':'d568aef48764f776f13d38b49fdf340fe7daa05748f4a03332f5dfc7dfe72582',
 'private/visual-game-admission-v3/srw_visual_title_decoder.cpp':'9f1c8038b1ab1aa3eba08ed9cfde5f7c961360f46bbdc2312acf512304bb67d5',
 'private/visual-game-admission-v3/ordinary_secondary_result.h':'9facc359bb24beb4e60af27a035cfcb00134cc1ba98ddfe5e8a59fe70e2bcdaa',
 'private/visual-skip-semantic-prepared-v6/game/srw_visual_runtime_bridge.cpp':'d72ba43d9944b7e0f03a83a037bf7db1d0506e9ae953062624f6d386335926df'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,s):
 if not v:raise ValueError(s)
def insert(s,anchor,code):
 req(s.count(anchor)==1,'anchor cardinality')
 return s.replace(anchor,anchor+'\n/* POSTRESTORE COUNTS BEGIN */\n'+code+'\n/* POSTRESTORE COUNTS END */\n')
def strip(s):return re.sub(r'\n/\* POSTRESTORE COUNTS BEGIN \*/\n.*?\n/\* POSTRESTORE COUNTS END \*/\n','',s,flags=re.S)
def transforms(header,decoder,bridge):
 h=insert(header,'#include "admission_counts.h"','#include "postrestore_counts.h"')
 h=insert(h,'    virtual void admission_report(const AdmissionCounters&) noexcept {}',
 '''    virtual bool postrestore_counts_enabled() noexcept {return false;}
    virtual void postrestore_report(const PostrestoreSummary&) noexcept {}''')
 h=insert(h,'    AdmissionCounters admission_;','    PostrestoreCounts<> postrestore_;')
 d=insert(decoder,'    stage_=Stage::closed;confirm_call_=0;',
 '''    PostrestoreSummary summary;
    if(postrestore_.finish(false,summary))h.postrestore_report(summary);''')
 # This insertion follows successful host and policy admission, before the original state assignment.
 d=insert(d,'        if(policy_.begin(lease,cap,{true,true,true})!=Result::ok){(void)h.cancel(lease);cancel(h);return;}',
 '        postrestore_.begin(h.postrestore_counts_enabled());')
 d=insert(d,'        if(!call.valid||g[29]!=call.sp||g[31]!=0x80069af4u||a!=g[2]){admission_.add(AdmissionDecision::vm_return_reject);cancel(h);return;}',
 '''        // Only previously captured, validated fields. No additional guest read.
        if(postrestore_.enabled()&&consumed_&&stage_==Stage::active&&
           call.operand==0x80013869u&&call.op==0x70u&&call.sub==0x46u&&
           call.target==0x800d46d4u&&call.depth==7&&call.stack[6]==0x80011e64u){
            bool same=true;for(unsigned i=0;i<6;++i)same=same&&call.stack[i]==prefix_[i];
            if(same)postrestore_.observe(a);
        }''')
 d=insert(d,'            if(!h.end(lease_)){cancel(h);return;}','''        }
        PostrestoreSummary summary;
        if(postrestore_.finish(true,summary))h.postrestore_report(summary);
        {''')
 # The added empty block preserves the original closing brace exactly for inverse checking.
 b=insert(bridge,'#include <cstring>','#include <cerrno>')
 b=insert(b,'struct RuntimeHost final:Host {', '''    bool postrestore_counts_enabled() noexcept override {
        const int saved=errno;
        static const bool enabled=[](){const char* value=std::getenv("PSX_SRW_POSTRESTORE_COUNTS");return value&&std::strcmp(value,"1")==0;}();
        errno=saved;return enabled;
    }
    void postrestore_report(const PostrestoreSummary& s) noexcept override {
        const int saved=errno;
        std::fprintf(stderr,"[srw-postrestore-counts] immediate=%llu pending=%llu completion=%llu valid=%u incomplete=%u capped=%u\\n",
                     static_cast<unsigned long long>(s.immediate),static_cast<unsigned long long>(s.pending),
                     static_cast<unsigned long long>(s.completion),unsigned(s.valid),unsigned(s.incomplete),unsigned(s.capped));
        std::fflush(stderr);errno=saved;
    }''')
 for old,new in [(header,h),(decoder,d),(bridge,b)]:req(strip(new)==old,'exact original restoration')
 return h,d,b

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 req(ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'fresh private output')
 for p,h in PINS.items():req(sha(ROOT/p)==h,'input identity '+p)
 paths=list(PINS);header,decoder,bridge=transforms((ROOT/paths[0]).read_text(),(ROOT/paths[1]).read_text(),(ROOT/paths[3]).read_text())
 protected={str(ROOT/p):h for p,h in PINS.items()};outputs={'title_decoder.h':header,'srw_visual_title_decoder.cpp':decoder,'srw_visual_runtime_bridge.cpp':bridge}
 support=ROOT/'private/visual-skip-semantic-voice-prepared-v1/game'
 for name in ['game_notifications.h','admission_counts.h','visual_skip_scope.h','srw_visual_skip_host.h']:
  p=support/name;protected[str(p)]=sha(p);outputs[name]=p.read_text()
 outputs['ordinary_secondary_result.h']=(ROOT/paths[2]).read_text()
 outputs['postrestore_counts.h']=(HERE/'postrestore_counts.h').read_text()
 for p in [HERE/'postrestore_counts.h',Path(__file__)]:protected[str(p)]=sha(p)
 out.mkdir()
 for n,s in outputs.items():(out/n).write_text(s)
 manifest={'schema':'srw-postrestore-counts-source-v1','protected_inputs':protected,'outputs':{n:sha(out/n) for n in outputs},'exact_original_source_restoration':True,'new_guest_reads':False,'new_guest_hooks':False,'new_guest_writes':False,'category_count':3,'per_scope_increment_cap':1000000}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest),flush=True)
if __name__=='__main__':main()
