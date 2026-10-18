#include "gundam_rifle_source.hpp"
#include <algorithm>
#include "../sfc-fixed-exchange/sha256.hpp"
#ifdef GUNDAM_RIFLE_SOURCE_TESTING
#include "gundam_rifle_test_seam.hpp"
#include "scene1_source_adapter_test_seam.hpp"
#endif
namespace srw3::gundam_rifle_source {
namespace {
struct Failure { Error code; };
void need(bool ok, Error e) { if (!ok) throw Failure{e}; }
class Reader {
public:
    explicit Reader(const std::vector<std::uint8_t>& b): b_(b) {}
    const std::uint8_t* span(std::size_t p, std::size_t n) const {
        need(p <= b_.size() && n <= b_.size()-p, Error::bounds);
        return n == 0U ? nullptr : b_.data()+p;
    }
    std::uint32_t u8(std::size_t p) const { return *span(p,1U); }
    std::uint32_t u16(std::size_t p) const { const auto s=span(p,2U); return s[0]|(std::uint32_t{s[1]}<<8U); }
    std::uint32_t u32(std::size_t p) const {
        const auto s=span(p,4U); return s[0]|(std::uint32_t{s[1]}<<8U)|(std::uint32_t{s[2]}<<16U)|(std::uint32_t{s[3]}<<24U);
    }
    std::size_t sfc(std::size_t at) const {
        const auto w=u16(at); need(w>=0x8000U,Error::invalid_sfc_pointer);
        const auto p=std::size_t{0x20000U}+(w&0x7fffU); (void)span(p,1U); return p;
    }
    static std::size_t cpu(std::uint32_t p) {
        need(p>=0x80010000U && p<0x80200000U,Error::invalid_relative_pointer);
        return std::size_t{p-0x80010000U}+0x800U;
    }
    std::size_t relative(std::uint32_t root, std::uint32_t id, std::size_t width) const {
        const auto base=cpu(u32(cpu(root))); const auto first=u32(base);
        need(first>=4U && first%4U==0U && first/4U<=4096U && id<first/4U,
             Error::invalid_relative_table);
        (void)span(base,first);
        const auto entry=base+4U*std::size_t{id}; const auto delta=u32(entry);
        need(delta<=b_.size()-entry,Error::invalid_relative_pointer);
        const auto p=entry+delta;
        need(p>=base+first,Error::invalid_relative_pointer);
        (void)span(p,width); return p;
    }
private: const std::vector<std::uint8_t>& b_;
};
bool key(const ActorKey& a,const ActorKey& b) {
    return a.map_slot==b.map_slot && a.row==b.row && a.robot==b.robot && a.pilot==b.pilot;
}
bool request_ok(const Request& q) {
    const auto& a=q.attacker.actor;
    return q.attacker.sources.ps1==mapping::Ps1SourceRevision::ui_integrated_2c8fb04e &&
        q.attacker.sources.sfc==mapping::SfcSourceRevision::original_1edfef0c &&
        a.scene.value()==1U && a.robot.value()==1U && a.pilot.value()==181U &&
        a.weapon.value()==2U && a.mount_slot.value()==1U &&
        key(q.player,{10U,0U,1U,181U}) && key(q.enemy,{62U,22U,224U,322U});
}
SpaceMetadata space(const Reader& r,std::size_t p,std::size_t u) {
    const auto pr=(r.u16(p+7U)>>3U)&7U, ur=(r.u16(u+8U)>>3U)&7U;
    return {pr,ur,r.u8(0x1b98U+pr+ur),r.u16(0x1c5eU+((r.u16(u+4U)&0x30U)>>3U)),r.u8(u+7U)};
}
struct Mounts { std::array<MountRange,32> entries{}; std::size_t count=0U; };
Mounts mounts(const Reader& r,std::size_t u,bool ps1) {
    Mounts out{}; const auto bound=ps1?32U:24U;
    for(std::uint32_t i=0U;i<bound;++i) {
        const auto at=u+(ps1?0x30U:0x16U)+(ps1?4U:2U)*i;
        const auto word=r.u16(at); if(word==0U) return out;
        const auto flags=ps1?r.u8(at+2U):word;
        need((flags&(ps1?0xc0U:0x8000U))==0U,Error::conditional_mount);
        const auto id=word&(ps1?0x7ffU:0x3ffU);
        const auto slot=ps1?word>>11U:i, group=ps1?flags&0x3fU:(word>>10U)&15U;
        need(slot<(ps1?18U:24U),Error::unexpected_mount);
        for(std::size_t j=0U;j<out.count;++j)
            need(out.entries[j].weapon!=id && out.entries[j].slot!=slot,Error::duplicate_mount);
        std::size_t w=0U;
        if(ps1) w=r.relative(0x8002bd58U,id,17U);
        else { need(id<368U,Error::unexpected_mount); w=r.sfc(0x22f21U+2U*id); (void)r.span(w,12U); }
        out.entries[out.count++]={id,slot,group,r.u8(w+(ps1?10U:4U)),w};
    }
    throw Failure{Error::missing_terminator};
}
MountRange selected(const Mounts& m,std::uint32_t id,std::uint32_t slot) {
    for(std::size_t i=0U;i<m.count;++i) if(m.entries[i].weapon==id && m.entries[i].slot==slot) return m.entries[i];
    throw Failure{Error::unexpected_mount};
}
std::array<adapter::GrowthSelection,5> enemy_growth(const Reader& r,std::uint32_t descriptor) {
    const std::array<std::uint32_t,5> groups{{2U,0U,1U,3U,4U}};
    const std::array<unsigned,5> shifts{{6U,12U,9U,3U,0U}};
    const std::array<std::size_t,5> slots{{0x22ad7U,0x22ab7U,0x22ad1U,0x22ae7U,0x22af7U}};
    const std::array<std::size_t,5> starts{{0x22d91U,0x22b07U,0x22d5fU,0x22b07U,0x22e8bU}};
    std::array<std::size_t,40> all{};
    for(std::size_t i=0U;i<all.size();++i) {
        all[i]=r.sfc(0x22ab7U+2U*i);
        need(all[i]>=0x22b07U && all[i]<0x22f21U,Error::invalid_growth_extent);
    }
    std::array<adapter::GrowthSelection,5> out{};
    for(std::size_t i=0U;i<out.size();++i) {
        const auto pattern=(descriptor>>shifts[i])&7U;
        const auto slot=0x22ab7U+2U*(groups[i]*8U+pattern); const auto start=r.sfc(slot);
        need(slot==slots[i] && start==starts[i],Error::unexpected_growth);
        std::size_t end=0x22f21U;
        for(const auto next:all) if(next>start && next<end) end=next;
        need(end-start==50U,Error::invalid_growth_extent); (void)r.span(start,50U);
        out[i]={groups[i],pattern,slot,start,50U};
    }
    return out;
}
SourceAudit decode_extra(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,
                         const adapter::DecodedSources& player) {
    const Reader r(rom), b(boot); SourceAudit out{}; out.player=player;
    const auto p=r.sfc(0x20000U+2U*161U);
    need(p==r.sfc(0x20000U+2U*169U),Error::alias_mismatch);
    const auto u=r.sfc(0x20fc2U+2U*135U);
    need(p==0x20e58U && u==0x22197U,Error::unexpected_record);
    auto& e=out.enemy; e.pilot_aliases={{161U,169U}}; e.unit=135U; e.pilot_record=p; e.unit_record=u;
    e.raw_pilot={r.u8(p+15U),r.u8(p+13U),r.u8(p+14U),r.u8(p+16U),r.u8(p+10U)};
    e.raw_sp=r.u8(p+17U); e.growth_descriptor=r.u16(p+11U); e.raw_unit={r.u8(u+17U),r.u8(u+18U)};
    e.growth=enemy_growth(r,e.growth_descriptor); e.space=space(r,p,u);
    out.player_space=space(r,player.offsets.pilot_record,player.offsets.unit_record);
    const auto sm=mounts(r,u,false);
    const auto pu=b.relative(0x80021458U,1U,0x30U), eu=b.relative(0x80021458U,224U,0x30U);
    need(pu==0x122f2U && eu==0x15bdcU,Error::unexpected_record);
    const auto pm=mounts(b,pu,true), em=mounts(b,eu,true);
    need(sm.count==2U && em.count==2U,Error::unexpected_mount);
    e.sfc_mounts={{selected(sm,51U,0U),selected(sm,61U,1U)}};
    e.ps1_mounts={{selected(em,826U,0U),selected(em,825U,1U)}};
    need(e.sfc_mounts[0].record_offset==0x23479U && e.sfc_mounts[1].record_offset==0x234f1U &&
         e.ps1_mounts[0].record_offset==0x210f1U && e.ps1_mounts[1].record_offset==0x210e0U,Error::unexpected_record);
    for(const auto& m:e.sfc_mounts) need(m.range_upper==1U,Error::static_profile_mismatch);
    for(const auto& m:e.ps1_mounts) need(m.range_upper==1U && b.u8(m.record_offset+9U)==1U,Error::static_profile_mismatch);
    const auto player_sfc=mounts(r,player.offsets.unit_record,false);
    const auto sr=selected(player_sfc,56U,1U), pr=selected(pm,2U,1U);
    const auto w=player.offsets.weapon_record, pw=pr.record_offset;
    need(sr.record_offset==w && pw==0x1da39U,Error::unexpected_record);
    const auto wr=(r.u16(w+10U)>>3U)&7U;
    out.rifle={r.u16(w),r.u8(w+4U),r.u8(w+7U),r.u8(w+8U),r.u8(w+9U),
        sr.group,pr.group,pr.group==0U?255U:pr.group-1U,b.u8(pw+9U),b.u8(pw+10U),
        b.u8(pw+12U),b.u16(pw+13U),b.u8(pw+16U),wr,r.u8(0x1cc9U+wr),pw};
    out.tile={0U,2U,0U,0U,{{24U,36U,37U,38U}}};
    bool first_tile=true;
    for(const auto c:out.tile.candidate_classes) {
        const auto hit=r.u8(0x1e1bU+2U*c), damage=r.u8(0x1e1cU+2U*c);
        need(hit<=100U && damage<=100U,Error::static_profile_mismatch);
        if(first_tile) {out.tile.hit_percent=hit;out.tile.damage_percent=damage;first_tile=false;}
        else need(hit==out.tile.hit_percent && damage==out.tile.damage_percent,Error::tile_candidates_disagree);
    }
    const auto& f=out.rifle;
    need(f.attributes==0x120U && f.range_upper==4U && f.max_ammo==10U && f.base_en==0U && f.threshold==0U &&
        f.sfc_group==0U && f.ps1_group==1U && f.ps1_mapped_index==0U && f.ps1_range_lower==1U && f.ps1_range_upper==4U &&
        f.ps1_max_ammo==10U && f.ps1_base_en==0U && f.ps1_qualification==0U && f.space_rank==7U &&
        e.space.pilot_rank==6U && e.space.unit_rank==7U && out.player_space.pilot_rank==7U &&
        out.player_space.unit_rank==7U && e.space.capability==0U && out.player_space.capability==0U,
        Error::static_profile_mismatch);
    return out;
}
struct RoleDecoded { std::uint32_t policy; bool critical_halving; };
RoleDecoded initial_role(const Reader& r) {
    RoleDecoded out{}; bool first=true;
    for(const auto at:{0x302c0U,0x302c8U}) {
        need(r.u8(at+2U)==161U && r.u8(at+3U)==4U && r.u8(at+4U)==135U,
             Error::initial_role_mismatch);
        const auto flags=r.u16(at+6U);
        const RoleDecoded candidate{flags&0xc0U,((((flags>>4U)&0x1c0U)|(flags&0x3fU))&0x100U)!=0U};
        if(first) {out=candidate;first=false;}
        else need(out.policy==candidate.policy && out.critical_halving==candidate.critical_halving,Error::initial_role_mismatch);
    }
    need(out.policy==0U && out.critical_halving,Error::initial_role_mismatch);
    return out;
}
void verify_role_spans(const Reader& r) {
    struct Pin {std::size_t at,size; const char* sha;};
    const std::array<Pin,5> pins{{
        {0x302c0U,8U,"47bfce8f9b258ded3e9e5d24791853610d6c3d72f89e00454621a202c27ad9fa"},
        {0x302c8U,8U,"8137f2c21f3894915d4ca91dd3318e2e23650abd21e742f7dbb74fdde981ecd2"},
        {0x2768U,8U,"ddc4c5d0d77586f056734bc9a75823ababe2eff840f4c09085a81c3479eb3e50"},
        {0x2811U,8U,"7d8c83e06276ea26dab6946acee13160df556cd8d1f0fce0901ca26af2805c16"},
        {0x1babU,9U,"490ea0f58683cd00690229e2fa3053dc5ac442550a0a75b067dd7d93af778521"}}};
    for(const auto& p:pins) {
        const auto* bytes=r.span(p.at,p.size);
        const std::vector<std::uint8_t> selected(bytes,bytes+p.size);
        need(fixed_exchange::sha256(selected)==p.sha,Error::role_source_hash_mismatch);
    }
}
bool position_equal(Position a,Position b) { return a.x==b.x && a.y==b.y; }
std::uint32_t difference(std::uint32_t a,std::uint32_t b) { return a>b?a-b:b-a; }
Error check_facts(const SourceAudit& s,const Request& q,const LiveFacts& f,const AdmissionMoment& now) {
    if(!request_ok(q)) return Error::unsupported_request;
    if(f.claim.origin!=FactOrigin::caller_current_capture) return Error::origin_not_current_declaration;
    if(f.claim.session==0U || f.claim.generation==0U || f.claim.capture==0U || f.claim.tick==0U ||
       f.claim.session!=now.session || f.claim.generation!=now.generation ||
       f.claim.capture!=now.capture || f.claim.tick!=now.tick) return Error::invalid_capture_contract;
    if(!key(f.player.key,q.player) || !key(f.enemy.key,q.enemy)) return Error::wrong_live_identity;
    if(f.scenario_selector!=1U || f.map_selector!=1U || f.selected_attacker!=10U || f.selected_target!=62U ||
        f.selected_weapon!=2U || f.selected_slot!=1U || f.player_action!=1U || f.enemy_action!=0xfbU)
        return Error::wrong_context;
    if(!position_equal(f.player.current,f.player.action_origin)) return Error::moved;
    if(f.player.current.x>=64U || f.player.current.y>=64U || f.enemy.current.x>=64U || f.enemy.current.y>=64U ||
       difference(f.player.current.x,f.enemy.current.x)+difference(f.player.current.y,f.enemy.current.y)!=4U ||
       f.distance_map_value!=4U) return Error::wrong_distance;
    if(f.enemy_role_continuity!=RoleContinuity::declared_initial_role_preserved) return Error::unsupported_live_state;
    if(f.player.level!=8U || f.enemy.level!=4U || f.player.morale!=100U || f.enemy.morale!=100U)
        return Error::outside_profile_level_or_morale;
    for(const auto* a:{&f.player,&f.enemy}) {
        if(a->pilot_state!=adapter::NeutralState::explicitly_neutral || a->unit_state!=adapter::NeutralState::explicitly_neutral ||
           a->parts!=adapter::PartsState::explicitly_absent || a->unsupported_status!=0U || a->part_count!=0U ||
           a->linked_actor!=255U || a->embarked!=0U || a->special_action!=0U) return Error::unsupported_live_state;
        for(const auto stage:a->machine_stages) if(stage!=0U) return Error::unsupported_stage;
        if(a->hp==0U || a->hp>a->max_hp || a->max_hp>65535U || a->en>a->max_en || a->max_en>255U)
            return Error::invalid_hp_or_en;
    }
    if(f.rifle_stage!=0U) return Error::unsupported_stage;
    if(f.current_ammo==0U || f.current_ammo>s.rifle.max_ammo || f.current_ammo==255U) return Error::invalid_ammo;
    if(!key(f.ammo_owner,q.player) || f.ammo_weapon_slot!=1U || f.ammo_map_index!=s.rifle.ps1_mapped_index)
        return Error::wrong_resource_binding;
    if(f.environment_mode!=9U || f.player_movement_environment!=1U || f.enemy_movement_environment!=1U ||
       f.player_tile!=24U || f.enemy_tile!=24U) return Error::wrong_space;
    // These are only the source conditions actually closed: no inferred lower
    // SFC range, no target relation-mask/bit4000 naming, and no counter-AI filter.
    if(s.rifle.range_upper<4U || (s.rifle.attributes&0x80U)!=0U || s.rifle.threshold!=0U || s.rifle.base_en!=0U ||
       s.rifle.space_rank==0U) return Error::static_profile_mismatch;
    for(const auto& m:s.enemy.sfc_mounts) if(m.range_upper>=4U) return Error::static_profile_mismatch;
    for(const auto& m:s.enemy.ps1_mounts) if(m.range_upper>=4U) return Error::static_profile_mismatch;
    return Error::none;
}
Error grow_enemy(const Reader& r,const EnemySource& e,std::uint32_t level,sfc_growth_input::GrownPilotValues& out) {
    std::array<sfc_growth_input::PackedGrowthSpan,5> g{};
    for(std::size_t i=0U;i<g.size();++i) g[i]={r.span(e.growth[i].stream_file_offset,e.growth[i].verified_stream_size),e.growth[i].verified_stream_size};
    const sfc_growth_input::NeutralGrowthInput in{sfc_growth_input::Profile::observed_neutral_sfc_growth,0U,level,
        e.raw_pilot,e.raw_sp,{g[0],g[1],g[2],g[3],g[4]}};
    return sfc_growth_input::build_grown_pilot(in,out)==sfc_growth_input::GrowthError::none?Error::none:Error::arithmetic_rejected;
}
}
Error decode_sources(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,const Request& q,SourceAudit& output) {
    if(!request_ok(q)) return Error::unsupported_request;
    adapter::DecodedSources player{};
    if(adapter::decode_scene1_sources(rom,boot,q.attacker,player)!=adapter::Error::none) return Error::source_adapter_rejected;
    try {
        auto result=decode_extra(rom,boot,player);
        const Reader r(rom); verify_role_spans(r); const auto role=initial_role(r);
        result.enemy_initial_role=InitialRoleMetadata(role.policy,role.critical_halving);
        output=result;
    }
    catch(const Failure& f) { return f.code; }
    return Error::none;
}
Error qualify_subset(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,const Request& q,
                     const LiveFacts& facts,const AdmissionMoment& now,Qualification& output) {
    SourceAudit source{}; auto error=decode_sources(rom,boot,q,source); if(error!=Error::none) return error;
    error=check_facts(source,q,facts,now); if(error!=Error::none) return error;
    const adapter::ArithmeticDeclarations declarations{facts.player.pilot_state,facts.player.unit_state,facts.player.parts,
        adapter::StageSemantics::explicitly_sfc_armor_limit,0U,facts.player.level,0U,0U};
    adapter::ActorValues player{};
    if(adapter::build_scene1_actor(rom,boot,q.attacker,declarations,player)!=adapter::Error::none) return Error::arithmetic_rejected;
    Qualification result{};
    try { error=grow_enemy(Reader(rom),source.enemy,facts.enemy.level,result.enemy_); }
    catch(const Failure& f) { return f.code; }
    if(error!=Error::none) return error;
    result.player_=player.grown; result.facts_=facts; result.checked_=true; output=result;
    return Error::none;
}
#ifdef GUNDAM_RIFLE_SOURCE_TESTING
namespace test_only {
Error inspect_role_synthetic(const std::vector<std::uint8_t>& rom, std::uint32_t& policy) {
    try { const auto result=initial_role(Reader(rom)); policy=result.policy; }
    catch(const Failure& f) {return f.code;}
    return Error::none;
}
Error parse_synthetic(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,const Request& q,SyntheticAudit& output) {
    if(!request_ok(q)) return Error::unsupported_request;
    adapter::DecodedSources player{};
    if(adapter::test_only::decode_unverified(rom,q.attacker,player)!=adapter::Error::none) return Error::source_adapter_rejected;
    try { const SyntheticAudit out{decode_extra(rom,boot,player)}; output=out; }
    catch(const Failure& f) { return f.code; }
    return Error::none;
}
Error check_declared_subset(const SyntheticAudit& source,const Request& q,const LiveFacts& f,const AdmissionMoment& now) {
    return check_facts(source.values,q,f,now);
}
}
#endif
} // namespace srw3::gundam_rifle_source
