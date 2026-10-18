#include "runtime_owner.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <limits>
#include <vector>

namespace srw_lethal_runtime {
namespace {
constexpr unsigned ram_bytes=0x200000u;
constexpr std::array<unsigned,5> root_words{{0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu}};
constexpr std::array<unsigned,4> descriptors{{0x8015a428u,0x801557c0u,0x8015d948u,0x80156278u}};
constexpr std::array<unsigned,2> result_addresses{{0x8013c110u,0x8013c108u}};
constexpr unsigned fixed_hp[2]={800,900},fixed_max_en[2]={100,80},fixed_ws[2]={1,2},weapons[2]={825,784};
struct Rejected { Error error; };
void need(bool yes,Error error) { if(!yes)throw Rejected{error}; }
struct Read {
    Memory m;
    explicit Read(Memory memory):m(memory){need(m.bytes&&m.size==ram_bytes,Error::memory);}
    void range(unsigned address,unsigned size,unsigned alignment=1)const {
        need(size&&size<=ram_bytes&&address>=0x80000000u&&address<=0x80200000u-size&&
             address%alignment==0,Error::memory);
    }
    unsigned u(unsigned address,unsigned width=1)const {
        need(width==1||width==2||width==4,Error::memory);range(address,width,width);
        unsigned value=0;for(unsigned k=0;k<width;++k)value|=unsigned(m.bytes[address-0x80000000u+k])<<(8*k);
        return value;
    }
};
void add(Snapshot& s,const Read& r,unsigned address,unsigned width=1){
    need(s.count<s.fields.size(),Error::memory);s.fields[s.count++]={address,r.u(address,width),width};
}
model::Digest digest(const Snapshot& snapshot){
    need(snapshot.count<=snapshot.fields.size(),Error::state);
    std::vector<unsigned char> bytes;bytes.reserve(snapshot.count*12u);
    for(unsigned k=0;k<snapshot.count;++k)for(unsigned value:{snapshot.fields[k].address,snapshot.fields[k].value,snapshot.fields[k].width})
        for(unsigned n=0;n<4;++n)bytes.push_back(static_cast<unsigned char>(value>>(8*n)));
    const auto hash=fixed_exchange::sha256(bytes);model::Digest out{};
    auto nib=[](char c){return unsigned(c>='a'?c-'a'+10:c-'0');};
    for(unsigned k=0;k<32;++k)out[k]=static_cast<unsigned char>((nib(hash[2*k])<<4)|nib(hash[2*k+1]));
    return out;
}
bool same_rng(const resolution::RngState& a,const resolution::RngState& b){return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
bool same_binding(const model::Binding& a,const model::Binding& b){
    return a.source==b.source&&a.rules==b.rules&&a.mapping==b.mapping&&a.cleanup_trace==b.cleanup_trace;
}
std::array<unsigned,5> roots(const Read& r){
    std::array<unsigned,5> out{};
    for(unsigned k=0;k<5;++k){out[k]=r.u(root_words[k],4);r.range(out[k],k<3?0x1000u:0x2000u,4);}
    return out;
}
void ordinary_script(const Read& r,unsigned operand,unsigned value){
    need(r.u(0x8013bf78u,4)==operand,Error::raw_script_pointer);
    need(r.u(operand-1)==0x89&&r.u(operand)==value,Error::raw_script_opcode);
    need(r.u(0x8011de2cu,4)==0x800934f4u&&r.u(0x80122770u,4)==0x8009426cu&&
         r.u(0x80122774u,4)==0x800957a8u,Error::raw_script_dispatch);
}
model::Battle classify(const Read& r,const unsigned* g){
    need(g&&g[0]==0&&g[28]==0x8013bcf0u,Error::frame);
    need(g[29]>=0x800009b8u&&g[29]<=0x801fffe4u&&g[31]==0x80093528u,Error::frame);
    r.range(g[29]-0x9b8u,0x9d0u,4);need(r.u(g[29]+0x10,4)==0x80069af4u,Error::frame);
    ordinary_script(r,0x80011e50u,4);
    const auto base=roots(r);Snapshot identity{};model::Battle battle{};
    for(unsigned k=0;k<3;++k)add(identity,r,root_words[k],4);
    for(unsigned i=0;i<2;++i){
        const auto slot=r.u(0x8013bffcu+i);need(slot<74,Error::raw_actor_slot);
        const auto unit=base[0]+16*slot;need(r.u(unit)!=255,Error::raw_actor_occupied);
        const auto row=r.u(unit+2);need(row<128,Error::raw_actor_row);
        const auto robot=base[1]+30*row,pilot=base[2]+12*row;
        r.range(robot,30,2);r.range(pilot,12,2);
        need(r.u(robot,2)!=0&&r.u(pilot,2)!=0&&r.u(robot+16)==row,Error::raw_actor_record);
        battle.actors[i]={slot,row,r.u(robot,2),r.u(pilot,2)};
        add(identity,r,0x8013bffcu+i);add(identity,r,unit,4);add(identity,r,robot,2);
        add(identity,r,robot+16);add(identity,r,pilot,2);
    }
    battle.entry_sp=g[29];battle.caller_ra=g[31];battle.raw_identity=digest(identity);
    battle.occupied_rows_verified=battle.ordinary_dispatch_verified=true;
    model::Route route{};need(model::classify(battle,route)==model::Error::none,Error::raw_actor_pair);
    return battle;
}
Snapshot capture_raw(const Read& r,const model::Battle& battle,bool owned,unsigned owned_index,
                     model::LiveCapture& live,std::array<unsigned,2>& selected){
    Snapshot raw{};const auto base=roots(r);
    for(unsigned address:root_words)add(raw,r,address,4);
    const unsigned initial_words[2]={0x2b161303u,0x0f091403u};
    for(unsigned i=0;i<2;++i){
        const auto& key=battle.actors[i];const unsigned unit=base[0]+16*key.slot,robot=base[1]+30*key.row,pilot=base[2]+12*key.row;
        selected[i]=r.u(0x8013c0acu+i);
        need(selected[i]>=1&&selected[i]<=15,Error::unsupported);
        need(r.u(unit)!=255&&r.u(unit+2)==key.row&&(r.u(unit+4)&5u)==0&&r.u(unit+8)==255&&
             r.u(pilot+8)==255&&r.u(robot+16)==key.row,Error::unsupported);
        // Unsupported status/special paths are rejected before original calculation.
        need((r.u(robot+2,2)&0xfe00u)==0&&r.u(robot+4,2)==0&&(r.u(robot+6,2)&1u)==0,Error::unsupported);
        if(owned){
            need(selected[i]==fixed_ws[i],Error::raw_selected_weapon);
            need(r.u(unit+8,4)==65535u,Error::raw_unit_linkword);
            // Only original script88/0A's readiness/palette bit26 may differ on
            // the second owned encounter. Row/faction/environment/other flags
            // stay exact; capture the accepted value instead of changing it.
            const unsigned header=r.u(unit,4)&0xffff0000u,initial_header=initial_words[i]&0xffff0000u;
            need(header==initial_header||(owned_index==2&&header==(initial_header^0x04000000u)),Error::raw_unit_header);
            if(owned_index==1)need(r.u(unit,4)==initial_words[i],Error::raw_initial_position);
            need(r.u(pilot+2)==(i==0?4u:2u),Error::raw_pilot_level);
            for(unsigned k=0;k<4;++k)need(r.u(robot+18+k)==0,Error::raw_unit_upgrade);
            need(((r.u(robot+7+selected[i]/2)>>(selected[i]%2?0:4))&15u)==(i==0?3u:0u),Error::raw_weapon_upgrade);
            live.hp[i]=r.u(robot+22,2);live.maximum_hp[i]=fixed_hp[i];live.en[i]=r.u(robot+24,2);
            live.morale[i]=r.u(pilot+9);live.map_flags[i]=r.u(unit+4);live.linked_target[i]=r.u(unit+8);
        }else need(r.u(robot+22,2)>0,Error::raw_reference_hp);
        const unsigned tile_index=64*r.u(unit+1)+r.u(unit);need(r.u(unit)<64&&tile_index<0x2000u,Error::raw_tile_coordinate);
        const unsigned tile=base[3]+tile_index;if(owned)need(r.u(tile)==24,Error::raw_terrain);add(raw,r,tile);
        for(unsigned k=0;k<16;++k)add(raw,r,unit+k);
        for(unsigned k=0;k<30;++k)add(raw,r,robot+k);
        for(unsigned k=0;k<12;++k)add(raw,r,pilot+k);
        add(raw,r,0x8013bffcu+i);add(raw,r,0x8013c0acu+i);
        for(unsigned k=0;k<18;++k)add(raw,r,base[4]+0x10a+18*key.slot+k);
    }
    if(owned){need((r.u(0x80150391u)&15u)==9,Error::raw_scenario_nibble);add(raw,r,0x80150391u);
        live.gm_ammo=r.u(base[4]+0x10a+18*7+1);
        const unsigned table_roots[3]={0x80021458u,0x80027e6cu,0x8002bd58u},tables[3]={0x8002145cu,0x80027e70u,0x8002bd5cu};
        for(unsigned k=0;k<3;++k){need(r.u(table_roots[k],4)==tables[k],Error::raw_table_root);add(raw,r,table_roots[k],4);}
        const unsigned entries[6]={0x800217dcu,0x80028378u,0x8002ca40u,0x800217a8u,0x80028118u,0x8002c99cu};
        const unsigned rels[6]={0x3c00,0x3041,0x3ea0,0x38ee,0x1ecf,0x3c8b};
        for(unsigned k=0;k<6;++k){need(r.u(entries[k],4)==rels[k],Error::raw_table_entry);add(raw,r,entries[k],4);}
        const unsigned mounts[2]={0x80025410u,0x800250ceu};
        for(unsigned i=0;i<2;++i){need(r.u(mounts[i],2)==((fixed_ws[i]<<11)|weapons[i])&&(r.u(mounts[i]+2)&0xc0u)==0,Error::raw_mount);
            add(raw,r,mounts[i],2);add(raw,r,mounts[i]+2);add(raw,r,mounts[i]+3);}
    }
    for(unsigned k=0;k<4;++k){need(r.u(0x80052818u+4*k,4)==descriptors[k],Error::raw_descriptor);r.range(descriptors[k],0x20,4);add(raw,r,0x80052818u+4*k,4);}
    for(unsigned result:result_addresses)need((r.u(result,2)&0x8000u)==0,Error::flags);
    live.raw_snapshot=digest(raw);live.fixed_fields_verified=owned;return raw;
}
model::Route route(const State& s){model::Route value{};need(model::hook_route(s.model,s.model.active,value)==model::Error::none,Error::state);return value;}
void unchanged(const Read& r,const State& s){
    (void)route(s);need(digest(s.raw)==s.raw_seal,Error::state);
    if(s.model.active.route==model::Route::owned)need(s.raw_seal==s.model.active.admitted_snapshot,Error::state);
    for(unsigned k=0;k<s.raw.count;++k){const auto& field=s.raw.fields[k];need(r.u(field.address,field.width)==field.value,Error::raw_profile);}
}
unsigned caller(const Read& r,const unsigned* g,const State& s){
    need(g&&g[0]==0&&g[28]==0x8013bcf0u,Error::frame);unchanged(r,s);
    const unsigned c=s.model.active.battle.entry_sp-0x7c0u;
    need(r.u(c+0x7bc,4)==s.model.active.battle.caller_ra,Error::frame);
    for(unsigned k=0;k<4;++k)need(r.u(c+0x778+4*k,4)==descriptors[k],Error::frame);
    for(unsigned i=0;i<2;++i)need(r.u(c+0x770+4*i,4)==result_addresses[i]&&r.u(c+0x788+i)==255,Error::frame);
    return c;
}
void prepared(const Read& r,unsigned c,unsigned direction,const State& s){
    for(unsigned n=0;n<2;++n){const unsigned i=n?1-direction:direction,robot=c+(n?0x380:0x1d0),pilot=c+(n?0x710:0x6e0),weapon=robot+20*fixed_ws[i];
        need(r.u(robot+0x16,2)==s.model.live.hp[i]&&r.u(robot+0x1a,2)==fixed_hp[i]&&
             r.u(robot+0x18,2)==s.model.live.en[i]&&r.u(robot+0x1c,2)==fixed_max_en[i]&&r.u(pilot+9)==s.model.live.morale[i],Error::prepared);
        need(r.u(weapon+0x2c,2)==weapons[i]&&r.u(weapon+0x30,2)==(i==0?500u:420u)&&
             ((r.u(weapon+0x32,2)>>8)&1u)==i&&r.u(weapon+0x36,2)==0&&r.u(weapon+0x39)==(i==0?1u:0u),Error::prepared);
        const unsigned other=c+(n?0x1d0:0x380);
        need(!((r.u(weapon+0x32,2)&0x200u)&&(r.u(other+0x1a4,4)&0x20u))&&
             !(r.u(weapon+0x3e)>=2&&(r.u(other+0x1a4,4)&0x80u)),Error::prepared);
    }
}
unsigned admitted_value(const State& s,unsigned address,unsigned width){
    need(s.raw.count<=s.raw.fields.size(),Error::state);
    for(unsigned k=0;k<s.raw.count;++k){const auto& f=s.raw.fields[k];if(f.address==address&&f.width==width)return f.value;}
    throw Rejected{Error::commit_identity};
}
model::lethal::ResultRecords records(const Read& r){model::lethal::ResultRecords out{};
    for(unsigned i=0;i<2;++i){out.flags[i]=r.u(result_addresses[i],2);out.damage[i]=r.u(result_addresses[i]+2,2);}return out;}
std::array<unsigned,2> actors(const Read& r,const State& s,const CommitProof& p,bool finished){
    need(model::equal(p.token,s.model.active)&&same_binding(p.binding,s.model.binding)&&same_rng(p.rng,s.model.rng),Error::state);
    for(unsigned k=0;k<5;++k)need(p.roots[k]==admitted_value(s,root_words[k],4)&&r.u(root_words[k],4)==p.roots[k],Error::commit_identity);
    std::array<unsigned,2> hp{};
    for(unsigned i=0;i<2;++i){const auto& key=p.token.battle.actors[i];
        need(p.units[i]==p.roots[0]+16*key.slot&&p.robots[i]==p.roots[1]+30*key.row&&p.pilots[i]==p.roots[2]+12*key.row&&
             p.results[i]==result_addresses[i]&&p.descriptors[i]==descriptors[2*i],Error::commit_identity);
        need(r.u(0x8013bffcu+i)==key.slot&&r.u(0x8013c0acu+i)==s.selected_ws[i]&&r.u(p.units[i]+2)==key.row&&
             r.u(p.units[i]+8)==255&&(r.u(p.units[i]+4)&4u)==0&&r.u(p.robots[i],2)==key.robot&&
             r.u(p.robots[i]+16)==key.row&&r.u(p.pilots[i],2)==key.pilot&&r.u(p.pilots[i]+8)==255&&
             r.u(0x80052818u+8*i,4)==p.descriptors[i],Error::commit_identity);
        hp[i]=r.u(p.robots[i]+22,2);
        if(p.token.route==model::Route::owned)need(r.u(p.robots[i]+24,2)==s.model.live.en[i]&&r.u(p.descriptors[i]+0x16,2)==0&&
             r.u(p.descriptors[i]+0x18,2)==0&&r.u(p.descriptors[i]+0x1a)==0,Error::commit_endpoint);
        else need(hp[i]>0,Error::unsupported);
        if(finished)need((r.u(p.units[i]+4,4)&0x20000000u)!=0,Error::commit_endpoint);
    }return hp;
}
void commit_script(const Read& r,const CommitProof& p){
    ordinary_script(r,0x80011eefu,5);
    need(p.operand==0x80011eefu&&p.outer_return==0x80069af4u&&r.u(p.entry_sp+0x10,4)==p.outer_return,Error::frame);
}
Error arm_error(cleanup::Error e){
    switch(e){
    case cleanup::Error::none:return Error::none;
    case cleanup::Error::memory:return Error::cleanup_arm_memory;
    case cleanup::Error::phase:return Error::cleanup_arm_phase;
    case cleanup::Error::token:return Error::cleanup_arm_token;
    case cleanup::Error::contract:return Error::cleanup_arm_contract;
    case cleanup::Error::unsupported:return Error::cleanup_arm_unsupported;
    case cleanup::Error::frame:return Error::cleanup_arm_frame;
    case cleanup::Error::script:return Error::cleanup_arm_script;
    case cleanup::Error::identity:return Error::cleanup_arm_identity;
    case cleanup::Error::removal_set:return Error::cleanup_arm_removal_set;
    case cleanup::Error::endpoint:return Error::cleanup_arm_endpoint;}
    return Error::cleanup_rejected;
}
template<class F>Error checked(F f)noexcept{try{f();return Error::none;}catch(const Rejected& e){return e.error;}catch(...){return Error::state;}}
}

Error initialize(State& out,const model::Binding& binding,const resolution::RngState& rng,model::Policy policy)noexcept{
    return checked([&]{need(out.model.phase==model::Phase::absent&&out.cleanup.phase==cleanup::Phase::absent&&!out.commit.active,Error::state);
        State next{};need(model::initialize(next.model,policy,binding,rng)==model::Error::none,Error::model_rejected);out=next;});
}
Error admit(Memory memory,const unsigned* g,const Source& source,State& out)noexcept{
    return checked([&]{Read r(memory);need(g,Error::memory);
        const bool continuation=out.model.phase==model::Phase::terminal&&out.model.terminal==model::Terminal::owned_death&&
            out.model.policy==model::Policy::explicit_experimental_post_enemy_reference_once&&out.model.owned_enemy_retired&&!out.model.post_death_reference_completed;
        need((out.model.phase==model::Phase::idle||continuation)&&!out.commit.active,Error::sequence);
        const auto battle=classify(r,g);model::Route selected{};need(model::classify(battle,selected)==model::Error::none,Error::raw_actor_pair);
        State next=out;next.cleanup={};next.commit={};model::LiveCapture live{};
        need(out.model.last_epoch!=std::numeric_limits<std::uint64_t>::max(),Error::state);live.capture_epoch=out.model.last_epoch+1;
        next.raw=capture_raw(r,battle,selected==model::Route::owned,out.model.owned_completed+1,live,next.selected_ws);
        if(continuation){
            need(next.retired_enemy.present,Error::cleanup_retirement);
            for(unsigned k=0;k<16;++k)add(next.raw,r,next.retired_enemy.unit+k);
            for(unsigned k=0;k<30;++k)add(next.raw,r,next.retired_enemy.robot+k);
            for(unsigned k=0;k<12;++k)add(next.raw,r,next.retired_enemy.pilot+k);
        }
        next.raw_seal=digest(next.raw);
        model::Token token{};const auto admitted=model::begin(next.model,battle,selected==model::Route::owned?&source:nullptr,
            selected==model::Route::owned?&live:nullptr,token);
        need(admitted==model::Error::none,admitted==model::Error::live_domain?Error::admit_live_domain:Error::model_rejected);
        if(selected==model::Route::owned)need(next.model.contract.outcome!=model::lethal::Outcome::first_kill,Error::unsupported);
        need(cleanup::capture(memory,g,next.model,next.cleanup,next.retired_enemy.present?&next.retired_enemy:nullptr)==cleanup::Error::none,Error::cleanup_rejected);out=next;});
}
Error evasion(Memory memory,const unsigned* g,State& out)noexcept{
    return checked([&]{Read r(memory);const unsigned c=caller(r,g,out);const auto selected=route(out);
        unsigned i=g[19];need(i<2&&g[29]==c&&g[31]==0x80094624u&&g[4]==c+0x380&&g[5]==c+0x710&&g[20]==1-i,Error::frame);
        if(selected==model::Route::reference){need(out.model.phase==model::Phase::admitted,Error::sequence);return;}
        need((i==0&&out.model.phase==model::Phase::admitted)||(i==1&&out.model.phase==model::Phase::published0),Error::sequence);
        prepared(r,c,i,out);State next=out;need(model::evasion(next.model,next.model.active)==model::Error::none,Error::model_rejected);out=next;});
}
Error barrier(Memory memory,const unsigned* g,State& out)noexcept{
    return checked([&]{Read r(memory);const unsigned c=caller(r,g,out);const auto selected=route(out);const unsigned i=g[20];
        need(i<2&&g[29]==c-0x38&&g[31]==0x80094d40u&&r.u(g[29]+0x30,4)==0x800947dcu&&g[18]==descriptors[2*i]&&
             g[4]==c+0x1d0&&g[5]==out.selected_ws[i]&&g[6]==c+0x10&&g[7]==out.selected_ws[1-i]&&r.u(g[29]+0x10,4)==0,Error::frame);
        if(selected==model::Route::reference){need(out.model.phase==model::Phase::admitted,Error::sequence);return;}
        need((i==0&&out.model.phase==model::Phase::evasion0)||(i==1&&out.model.phase==model::Phase::evasion1),Error::sequence);
        prepared(r,c,i,out);State next=out;need(model::barrier(next.model,next.model.active)==model::Error::none,Error::model_rejected);out=next;});
}
Error prepare_publication(Memory memory,const unsigned* g,const State& s,State& out,Publication& pub)noexcept{
    return checked([&]{Read r(memory);const unsigned c=caller(r,g,s);need(route(s)==model::Route::owned,Error::unsupported);
        const unsigned i=s.model.phase==model::Phase::barrier0?0u:1u;need(s.model.phase==model::Phase::barrier0||s.model.phase==model::Phase::barrier1,Error::sequence);
        const unsigned u=c-0x1f8u;need(g[29]==u&&g[21]==i&&g[23]==1-i&&g[19]==result_addresses[i]&&r.u(u+0x1f4,4)==0x80094a00u,Error::frame);
        need(r.u(u+0x1fc,4)==descriptors[2*(1-i)]&&r.u(u+0x208,4)==c+0x1d0&&r.u(u+0x20c,4)==c+0x6e0&&
             r.u(u+0x210,4)==c+0x380&&g[30]==c+0x380&&r.u(u+0x214,4)==c+0x710&&r.u(u+0x1c8)==255&&r.u(u+0x218,4)==255,Error::frame);
        prepared(r,c,i,s);need(r.u(result_addresses[i],2)==(i==0?1u:0u),Error::flags);
        for(unsigned descriptor:descriptors)need(r.u(descriptor+0x16,2)==0&&r.u(descriptor+0x18,2)==0&&r.u(descriptor+0x1a)==0,Error::prepared);
        State next=s;model::packet::Packet packet{};need(model::publish(next.model,next.model.active,i,packet)==model::Error::none,Error::model_rejected);
        Publication publication{result_addresses[i],packet.ps1_flags,packet.arithmetic.damage_result,i};out=next;pub=publication;});
}
Error commit_enter(Memory memory,const unsigned* g,State& out)noexcept{
    return checked([&]{Read r(memory);need(g&&g[0]==0&&g[28]==0x8013bcf0u,Error::frame);unchanged(r,out);need(!out.commit.active,Error::sequence);
        const auto& token=out.model.active;need(g[29]==token.battle.entry_sp&&g[31]==token.battle.caller_ra&&g[31]==0x80093528u&&
             g[2]==0x800957a8u&&g[3]==0x80122760u,Error::frame);r.range(g[29]-0x208u,0x220u,4);
        CommitProof p{};p.active=true;p.token=token;p.binding=out.model.binding;p.rng=out.model.rng;p.entry_sp=g[29];p.return_pc=g[31];
        p.outer_return=0x80069af4u;p.operand=0x80011eefu;p.roots=roots(r);
        for(unsigned k=0;k<8;++k)p.saved[k]=g[16+k];
        p.saved[8]=g[30];
        for(unsigned i=0;i<2;++i){const auto& key=token.battle.actors[i];p.units[i]=p.roots[0]+16*key.slot;p.robots[i]=p.roots[1]+30*key.row;
            p.pilots[i]=p.roots[2]+12*key.row;p.results[i]=result_addresses[i];p.descriptors[i]=descriptors[2*i];}
        if(token.post_death_reference){
            // GM may be outside this reference pair; require it still alive
            // before original commit without freezing its prior HP or morale.
            const auto& key=model::fixed_actors[1];
            const auto u=p.roots[0]+16*key.slot,robot=p.roots[1]+30*key.row,pilot=p.roots[2]+12*key.row;
            need(r.u(u)!=255&&!(r.u(u+4,4)&0x10000000u)&&r.u(u+2)==key.row&&
                 r.u(robot,2)==key.robot&&r.u(robot+16)==key.row&&r.u(pilot,2)==key.pilot&&
                 r.u(robot+22,2)>0,Error::commit_identity);
        }
        commit_script(r,p);const auto hp=actors(r,out,p,false);const auto actual=records(r);
        if(token.route==model::Route::reference)for(unsigned i=0;i<2;++i)
            need((actual.flags[i]&~7u)==0&&(actual.flags[i]&1u)==(i==0?1u:0u),Error::unsupported);
        State next=out;need(model::commit_enter(next.model,token,actual,hp)==model::Error::none,Error::model_rejected);next.commit=p;out=next;});
}
Error commit_finish(Memory memory,const unsigned* g,unsigned latched,State& out)noexcept{
    return checked([&]{Read r(memory);need(g&&g[0]==0&&g[28]==0x8013bcf0u,Error::frame);(void)route(out);
        need(out.commit.active&&out.model.phase==model::Phase::committing,Error::sequence);const auto& p=out.commit;
        need(digest(out.raw)==out.raw_seal,Error::state);
        need(g[29]==p.entry_sp&&p.entry_sp==p.token.battle.entry_sp&&g[31]==p.return_pc&&latched==p.return_pc&&p.return_pc==0x80093528u&&g[2]==0x6001u,Error::frame);
        for(unsigned k=0;k<8;++k)need(g[16+k]==p.saved[k]&&r.u(p.entry_sp-0x28+4*k,4)==p.saved[k],Error::frame);
        need(g[30]==p.saved[8]&&r.u(p.entry_sp-8,4)==p.saved[8]&&r.u(p.entry_sp-4,4)==p.return_pc,Error::frame);
        commit_script(r,p);const auto hp=actors(r,out,p,true);const auto actual=records(r);
        State next=out;const model::CommitTail tail{g[29],g[31],latched,g[2],true};
        need(model::commit_finish(next.model,next.model.active,actual,hp,tail)==model::Error::none,Error::model_rejected);
        const auto armed=arm_error(cleanup::arm(memory,g,latched,next.model,next.cleanup));
        need(armed==Error::none,armed);
        next.commit.active=false;out=next;});
}
Error complete_cleanup(const model::CleanupWitness& witness,State& out)noexcept{
    return checked([&]{
        need(out.cleanup.phase==cleanup::Phase::complete&&model::equal(witness.token,out.cleanup.token)&&
             model::equal(witness.token,out.model.active)&&!out.commit.active,Error::sequence);
        State next=out;
        need(model::complete_cleanup(next.model,next.model.active,witness)==model::Error::none,Error::model_rejected);
        if(out.cleanup.enemy_death&&next.model.policy==model::Policy::explicit_experimental_post_enemy_reference_once)
            need(cleanup::retain_removed_enemy(next.model,out.cleanup,next.retired_enemy)==cleanup::Error::none,Error::cleanup_retirement);
        next.cleanup={};out=next;
    });
}
const char* error_name(Error e)noexcept{
    switch(e){case Error::none:return "none";case Error::memory:return "memory";case Error::source:return "source";
    case Error::raw_profile:return "raw-profile";case Error::state:return "state";case Error::sequence:return "sequence";
    case Error::frame:return "frame";case Error::prepared:return "prepared";case Error::flags:return "flags";
    case Error::model_rejected:return "model-rejected";case Error::unsupported:return "unsupported";
    case Error::commit_identity:return "commit-identity";case Error::commit_result:return "commit-result";
    case Error::commit_endpoint:return "commit-endpoint";case Error::cleanup_rejected:return "cleanup-rejected";
    case Error::cleanup_arm_memory:return "cleanup-arm-memory";
    case Error::cleanup_arm_phase:return "cleanup-arm-phase";
    case Error::cleanup_arm_token:return "cleanup-arm-token";
    case Error::cleanup_arm_contract:return "cleanup-arm-contract";
    case Error::cleanup_arm_unsupported:return "cleanup-arm-unsupported";
    case Error::cleanup_arm_frame:return "cleanup-arm-frame";
    case Error::cleanup_arm_script:return "cleanup-arm-script";
    case Error::cleanup_arm_identity:return "cleanup-arm-identity";
    case Error::cleanup_arm_removal_set:return "cleanup-arm-removal-set";
    case Error::cleanup_arm_endpoint:return "cleanup-arm-endpoint";
    case Error::cleanup_retirement:return "cleanup-retirement";
    case Error::raw_script_pointer:return "raw-script-pointer";
    case Error::raw_script_opcode:return "raw-script-opcode";
    case Error::raw_script_dispatch:return "raw-script-dispatch";
    case Error::raw_actor_slot:return "raw-actor-slot";
    case Error::raw_actor_occupied:return "raw-actor-occupied";
    case Error::raw_actor_row:return "raw-actor-row";
    case Error::raw_actor_record:return "raw-actor-record";
    case Error::raw_actor_pair:return "raw-actor-pair";
    case Error::raw_selected_weapon:return "raw-selected-weapon";
    case Error::raw_unit_linkword:return "raw-unit-linkword";
    case Error::raw_unit_header:return "raw-unit-header";
    case Error::raw_initial_position:return "raw-initial-position";
    case Error::raw_pilot_level:return "raw-pilot-level";
    case Error::raw_unit_upgrade:return "raw-unit-upgrade";
    case Error::raw_weapon_upgrade:return "raw-weapon-upgrade";
    case Error::raw_reference_hp:return "raw-reference-hp";
    case Error::raw_tile_coordinate:return "raw-tile-coordinate";
    case Error::raw_terrain:return "raw-terrain";
    case Error::raw_scenario_nibble:return "raw-scenario-nibble";
    case Error::raw_table_root:return "raw-table-root";
    case Error::raw_table_entry:return "raw-table-entry";
    case Error::raw_mount:return "raw-mount";
    case Error::raw_descriptor:return "raw-descriptor";
    case Error::admit_live_domain:return "admit-live-domain";
    }return "unknown";
}
} // namespace srw_lethal_runtime
