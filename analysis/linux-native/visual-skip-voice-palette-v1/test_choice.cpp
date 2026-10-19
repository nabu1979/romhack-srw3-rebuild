#include <array>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "script_owner.hpp"
#include "expected_asset_data.hpp"
#include "palette_choice_private.hpp"
namespace a=srw::semantic_skip::assets;
#include "palette_choice.inc"
using namespace srw::semantic_skip;
static unsigned checks=0;
static void check(bool ok){++checks;if(!ok){std::fprintf(stderr,"check failed %u\n",checks);std::exit(2);}}
struct Mem {ScriptBytes image{};unsigned writes=0;};
bool rd(void* raw,const std::array<ReadSpan,2>& s) noexcept {
 auto& m=*static_cast<Mem*>(raw);
 if(s[0].address!=a::kMain154Address||s[1].address!=a::kMain57Address||s[0].size!=280||s[1].size!=322)return false;
 std::memcpy(s[0].bytes,m.image.first.data(),280);std::memcpy(s[1].bytes,m.image.second.data(),322);return true;
}
bool wr(void* raw,const std::array<WriteSpan,2>& s) noexcept {
 auto& m=*static_cast<Mem*>(raw);
 if(s[0].address!=a::kMain154Address||s[1].address!=a::kMain57Address||s[0].size!=280||s[1].size!=322)return false;
 std::memcpy(m.image.first.data(),s[0].bytes,280);std::memcpy(m.image.second.data(),s[1].bytes,322);++m.writes;return true;
}
bool same(const ScriptBytes& l,const ScriptBytes& r){return l.first==r.first&&l.second==r.second;}
int main(int argc,char** argv){
 check(argc==2);const bool on=std::strcmp(argv[1],"on")==0;errno=EDOM;
 check(palette4_requested()==on);check(errno==EDOM);
 const auto* first=&selected_first();const auto* second=&selected_second();
 check(first==(on?&srw::semantic_skip::palette4::kFirst:&a::kReplacementMain154));
 check(second==(on?&srw::semantic_skip::palette4::kSecond:&a::kReplacementMain57));
 check(::setenv("PSX_SRW_SEMANTIC_PALETTE4",on?"off":"fixture-v1",1)==0);
 check(palette4_requested()==on&&first==&selected_first()&&second==&selected_second());
 Mem mem{{a::kOriginalMain154,a::kOriginalMain57},0};const auto original=mem.image;
 Memory access{&mem,0x80000000,0x200000,rd,wr};Owner owner(9);InstallRequest request;
 request.token={9,1};request.addresses={a::kMain154Address,a::kMain57Address};request.original=original;
 request.replacement={selected_first(),selected_second()};
 check(owner.install(request,access).outcome==Outcome::refused&&mem.writes==0&&same(mem.image,original));
 request.proof={true,true,true,true,true,true,true,true};
 check(owner.install(request,access).outcome==Outcome::installed&&mem.writes==1);
 check(same(mem.image,request.replacement));
 check(owner.install(request,access).outcome==Outcome::duplicate&&mem.writes==1);
 PhaseProof phase{true,true,true,true,true,true,true};
 check(owner.phase(request.token,phase,access).outcome==Outcome::restored&&mem.writes==2&&same(mem.image,original));
 check(owner.phase(request.token,phase,access).outcome==Outcome::duplicate&&mem.writes==2);
 Owner other(9);check(other.install(request,access).outcome==Outcome::installed);
 mem.image.first[0]^=1;const auto tampered=mem.image;const auto writes=mem.writes;
 check(other.phase(request.token,phase,access).disposition==Disposition::stop_dispatch&&mem.writes==writes&&same(mem.image,tampered));
 check(other.change_timeline(10).outcome==Outcome::discarded&&mem.writes==writes);
 errno=EILSEQ;palette4_installed_notice();check(errno==EILSEQ);
 std::printf("PASS %u selector/original-owner checks (%s)\n",checks,on?"on":"off");
}
