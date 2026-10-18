#include "gundam_rifle_source.hpp"
#include "test_support.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <array>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
namespace g=srw3::gundam_rifle_source;
namespace t=test_support;
unsigned checks=0U;
void check(bool yes,const char* label) { ++checks;if(!yes)throw std::runtime_error(label); }
std::vector<std::uint8_t> read(const char* path) {
    std::ifstream file(path,std::ios::binary);if(!file)throw std::runtime_error("Cannot read explicit source input");
    return {std::istreambuf_iterator<char>(file),std::istreambuf_iterator<char>()};
}
template<class T,class F> void unchanged(const T& seed,g::Error expected,F fn) {
    T out=seed;std::array<unsigned char,sizeof(T)> old{};std::memcpy(old.data(),&out,sizeof(T));
    check(fn(out)==expected,"unexpected rejection code");check(std::memcmp(old.data(),&out,sizeof(T))==0,"failure changed output");
}
int main(int argc,char** argv) {
    if(argc!=3) {std::cerr<<"Usage: verify-private ORIGINAL_SFC CURRENT_UI_BOOT\n";return 2;}
    try {
        const auto r=read(argv[1]),b=read(argv[2]);
        const auto rh=fixed_exchange::sha256(r),bh=fixed_exchange::sha256(b);
        check(rh==g::mapping::original_sfc_sha256 && bh==g::mapping::current_ui_ps1_sha256,"input identity");
        const auto req=t::request();g::SourceAudit source{};
        check(g::decode_sources(r,b,req,source)==g::Error::none,"source authentication and decode");
        check(source.enemy_initial_role.source_authenticated() && source.enemy_initial_role.policy_low_bits()==0U &&
              source.enemy_initial_role.critical_halving() && !source.enemy_initial_role.establishes_current_policy(),"bounded initial role");
        check(source.tile.exact_class_unresolved() && source.tile.hit_percent==100U && source.tile.damage_percent==100U,"space candidate consensus");
        // Explicitly hypothetical declarations for host verification, not read
        // from a save, guest, or current game. They cannot make battle ready.
        auto facts=t::facts();const auto now=t::moment();g::Qualification q{};
        check(g::qualify_subset(r,b,req,facts,now,q)==g::Error::none,"hypothetical declared subset");
        check(q.subset_checked() && !q.battle_ready() && !q.ordinary_attack_eligible() && !q.effective_response_resolved() && q.held_contracts()==63U,"held after success");
        const auto byte=[&](std::size_t at){return std::uint32_t{r.at(at)};};
        const auto independent_growth=[&](const auto& streams,const auto& raw,std::uint32_t sp,std::uint32_t level,const auto& grown) {
            const std::array<std::uint32_t,5> bases{{raw.attack,raw.piloting,raw.accuracy,raw.reaction,sp}};
            const std::array<std::uint32_t,5> values{{grown.pilot.attack,grown.pilot.piloting,grown.pilot.accuracy,grown.pilot.reaction,grown.sp}};
            for(std::size_t i=0U;i<5U;++i) {
                auto sum=bases[i];
                for(std::uint32_t j=0U;j<level;++j)sum+=(byte(streams[i].stream_file_offset+j/2U)>>(j%2U==0U?4U:0U))&15U;
                check(values[i]==std::min(sum,255U),"independent selected growth arithmetic");
            }
            check(grown.pilot.intuition==raw.intuition,"intuition unchanged");
        };
        independent_growth(source.player.growth,source.player.raw_pilot,source.player.raw_sp,8U,q.player_growth());
        independent_growth(source.enemy.growth,source.enemy.raw_pilot,source.enemy.raw_sp,4U,q.enemy_growth());
        for(const auto ammo:{1U,10U}) {facts.current_ammo=ammo;check(g::qualify_subset(r,b,req,facts,now,q)==g::Error::none && !q.battle_ready(),"finite ammo endpoints");}
        facts=t::facts();facts.current_ammo=255U;
        unchanged(q,g::Error::invalid_ammo,[&](auto& out){return g::qualify_subset(r,b,req,facts,now,out);});
        facts=t::facts();facts.claim.origin=g::FactOrigin::saved_snapshot;
        unchanged(q,g::Error::origin_not_current_declaration,[&](auto& out){return g::qualify_subset(r,b,req,facts,now,out);});
        facts=t::facts();facts.enemy_role_continuity=g::RoleContinuity::changed;
        unchanged(q,g::Error::unsupported_live_state,[&](auto& out){return g::qualify_subset(r,b,req,facts,now,out);});
        auto rq=req;rq.enemy.row=20U;
        unchanged(source,g::Error::unsupported_request,[&](auto& out){return g::decode_sources(r,b,rq,out);});
        rq=req;rq.attacker.sources.ps1=g::mapping::Ps1SourceRevision::original_slps02530_c15799c0;
        unchanged(source,g::Error::unsupported_request,[&](auto& out){return g::decode_sources(r,b,rq,out);});
        auto changed_r=r;changed_r.at(0x20e58U)^=1U;
        unchanged(source,g::Error::source_adapter_rejected,[&](auto& out){return g::decode_sources(changed_r,b,req,out);});
        auto changed_b=b;changed_b.at(0x1da39U)^=1U;
        unchanged(source,g::Error::source_adapter_rejected,[&](auto& out){return g::decode_sources(r,changed_b,req,out);});
        changed_r=r;changed_r.pop_back();
        unchanged(source,g::Error::source_adapter_rejected,[&](auto& out){return g::decode_sources(changed_r,b,req,out);});
        changed_b=b;changed_b.pop_back();
        unchanged(source,g::Error::source_adapter_rejected,[&](auto& out){return g::decode_sources(r,changed_b,req,out);});
        check(fixed_exchange::sha256(r)==rh && fixed_exchange::sha256(b)==bh,"input buffers unchanged");
        check(fixed_exchange::sha256(read(argv[1]))==rh && fixed_exchange::sha256(read(argv[2]))==bh,"input files unchanged");
        std::cout<<"{\"checks\":"<<checks<<",\"source_authenticated\":true,\"hypothetical_subset_checked\":true,\"battle_ready\":false,"
            <<"\"original_files_unchanged\":true,\"sfc_sha256\":\""<<rh<<"\",\"ui_sha256\":\""<<bh<<"\"}\n";
    } catch(const std::exception& e) {std::cerr<<"Verification failed: "<<e.what()<<'\n';return 1;}
}
