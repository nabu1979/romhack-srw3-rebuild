#include "cleanup_guard.hpp"

namespace srw3::sfc_owned_lethal_trial::cleanup {
namespace {
using Owner = sfc_owned_lethal_trial::State;
struct Rejected { Error error; };
void need(bool yes, Error error) { if(!yes)throw Rejected{error}; }
struct Read {
    Memory m;
    explicit Read(Memory v):m(v) { need(m.bytes&&m.size==0x200000u,Error::memory); }
    std::uint32_t u(std::uint32_t address,unsigned n=1)const {
        need((n==1||n==2||n==4)&&address>=0x80000000u&&
             address<=0x80200000u-n&&address%n==0,Error::memory);
        const auto p=address-0x80000000u;std::uint32_t v=0;
        for(unsigned k=0;k<n;++k)v|=std::uint32_t(m.bytes[p+k])<<(8*k);
        return v;
    }
};
constexpr std::array<std::uint32_t,3> root_words{{0x8013bd28u,0x8013bd34u,0x8013bd38u}};
bool same(const Binding& a,const Binding& b) {
    return a.source==b.source&&a.rules==b.rules&&a.mapping==b.mapping&&a.cleanup_trace==b.cleanup_trace;
}
bool same(const resolution::RngState& a,const resolution::RngState& b) {
    return a.words==b.words&&a.byte_pointer==b.byte_pointer;
}
void active(const Owner& owner,const Token& token) {
    Route route=Route::none,classified=Route::none;
    need(hook_route(owner,token,route)==sfc_owned_lethal_trial::Error::none,Error::token);
    need(classify(token.battle,classified)==sfc_owned_lethal_trial::Error::none&&route==classified,
         Error::token);
}
void fixed_pair_status(const Read& r,const State& s,const Owner& o);
void context(const Read& r,const std::uint32_t* g,const Owner& owner,const State& s) {
    need(g&&g[0]==0,Error::frame);
    need(s.phase!=Phase::absent&&s.phase!=Phase::complete,Error::phase);
    need(equal(s.token,owner.active),Error::token);active(owner,s.token);
    need(owner.phase==sfc_owned_lethal_trial::Phase::awaiting_cleanup,Error::phase);
    need(same(s.binding,owner.binding)&&same(s.admission_rng,owner.admission_rng),Error::contract);
    if(s.token.route==Route::owned){
        need(lethal::validate_against(s.admitted_contract,owner.admitted_input,s.admission_rng)==lethal::Error::none&&
             lethal::equal(s.admitted_contract,owner.contract),Error::contract);
        need(owner.contract.outcome!=lethal::Outcome::first_kill,Error::unsupported);
        need(s.enemy_death==(owner.contract.final_hp[0]==0)&&owner.contract.final_hp[1]>0&&
             owner.commit_finished_hp==owner.contract.final_hp&&owner.death_path==s.enemy_death&&
             lethal::check_result_records(s.admitted_contract,owner.commit_records)==lethal::Error::none,Error::contract);
    }else{
        need(!s.enemy_death&&!owner.death_path&&
             !(owner.commit_records.flags[0]&8u)&&!(owner.commit_records.flags[1]&8u),Error::unsupported);
        for(unsigned i=0;i<2;++i)
            need(owner.commit_records.flags[i]<=65535u&&owner.commit_records.damage[i]<=65535u&&
                 owner.commit_finished_hp[i]>0&&owner.commit_finished_hp[i]<=s.admitted_hp[i],Error::endpoint);
    }
    need(owner.commit_entry_hp==s.admitted_hp,Error::endpoint);
    if(s.phase!=Phase::captured)
        need(owner.commit_finished_hp==s.finished_hp&&owner.commit_records.flags==s.committed_records.flags&&
             owner.commit_records.damage==s.committed_records.damage,Error::contract);
    need(g[28]==0x8013bcf0u,Error::frame);
    for(unsigned i=0;i<3;++i)need(r.u(root_words[i],4)==s.roots[i],Error::identity);
    // The one post-death reference rechecks its retained receipt and live GM
    // even on decode/pop hooks that are waiting for the canonical return.
    if(s.token.post_death_reference)fixed_pair_status(r,s,owner);
}
void stack(const Read& r,const State& s,unsigned depth) {
    need(depth>=5&&depth<=7,Error::script);
    need(r.u(0x8013bf98u,4)==depth,Error::script);
    for(unsigned i=0;i<(depth<6?depth:6);++i)
        need(r.u(0x80150d08u+4*i,4)==s.vm_stack[i],Error::script);
    // Original05 at11E87 pushes this exact return above the admission prefix.
    // Never replace the captured prefix with arbitrary live stack contents.
    if(depth==7)need(r.u(0x80150d20u,4)==0x80011e8au,Error::script);
}
void retired_enemy_preserved(const Read& r,const State& s,const Owner& o) {
    const auto& p=s.retired;
    need(p.present&&p.token.route==Route::owned&&!p.token.post_death_reference&&
         s.token.post_death_reference&&s.token.route==Route::reference&&
         o.policy==Policy::explicit_experimental_post_enemy_reference_once&&
         o.terminal==Terminal::owned_death&&o.owned_enemy_retired&&!o.post_death_reference_completed,Error::contract);
    Route prior_route=Route::none;
    need(classify(p.token.battle,prior_route)==sfc_owned_lethal_trial::Error::none&&prior_route==Route::owned&&
         p.token.epoch<o.last_epoch&&p.token.epoch==o.last_epoch-1&&
         p.token.owned_ticket==o.last_owned_ticket&&same(p.binding,o.binding)&&
         same(p.after_rng,o.rng)&&p.roots==s.roots,Error::contract);
    const auto& key=fixed_actors[0];
    need(p.unit==p.roots[0]+16*key.slot&&p.robot==p.roots[1]+30*key.row&&p.pilot==p.roots[2]+12*key.row,
         Error::identity);
    for(unsigned i=0;i<3;++i)need(r.u(root_words[i],4)==p.roots[i],Error::identity);
    need(r.u(p.unit)==255&&r.u(p.unit+2)==key.row&&r.u(p.unit+8)==255&&!(r.u(p.unit+4)&4u)&&
         r.u(p.robot,2)==0&&r.u(p.robot+16)==key.row&&r.u(p.robot+22,2)==0&&
         r.u(p.pilot,2)==0&&r.u(p.pilot+8)==255,Error::identity);
}
void fixed_pair_status(const Read& r,const State& s,const Owner& o) {
    // A nonlethal unrelated encounter alone does not prove these actors still
    // exist. Observe both fixed actors before emitting fixed_pair_alive=true.
    if(s.token.post_death_reference)retired_enemy_preserved(r,s,o);
    for(unsigned i=s.token.post_death_reference?1u:0u;i<fixed_actors.size();++i){
        const auto& key=fixed_actors[i];
        const auto u=s.roots[0]+16*key.slot,robot=s.roots[1]+30*key.row,p=s.roots[2]+12*key.row;
        need(r.u(u)!=255&&!(r.u(u+4,4)&0x10000000u)&&r.u(u+2)==key.row&&r.u(robot,2)==key.robot&&
             r.u(robot+16)==key.row&&r.u(p,2)==key.pilot&&r.u(robot+22,2)>0,Error::identity);
    }
}
void identities(const Read& r,const State& s,const Owner& o,bool removed=false) {
    for(unsigned i=0;i<2;++i){
        const auto& key=s.token.battle.actors[i];
        need(s.units[i]==s.roots[0]+16*key.slot&&s.robots[i]==s.roots[1]+30*key.row&&
             s.pilots[i]==s.roots[2]+12*key.row,Error::identity);
        need(r.u(s.units[i]+2)==key.row&&r.u(s.robots[i]+16)==key.row&&
             r.u(s.pilots[i]+8)==255&&r.u(s.units[i]+8)==255&&
             !(r.u(s.units[i]+4)&4u),Error::identity);
        const bool dead=i==0&&s.enemy_death&&removed;
        need(dead?r.u(s.units[i])==255:r.u(s.units[i])!=255,Error::identity);
        if(!(i==0&&s.enemy_death))need(!(r.u(s.units[i]+4,4)&0x10000000u),Error::identity);
        need(r.u(s.robots[i],2)==(dead?0u:key.robot)&&
             r.u(s.pilots[i],2)==(dead?0u:key.pilot),Error::identity);
        need(r.u(s.robots[i]+22,2)==o.commit_finished_hp[i],Error::endpoint);
    }
    if(s.token.route==Route::reference)fixed_pair_status(r,s,o);
}
void removal_set(const Read& r,const State& s,bool before) {
    unsigned count=0;
    for(unsigned slot=0;slot<74;++slot){
        const auto p=s.roots[0]+slot*16;
        if(r.u(p)!=255&&(r.u(p+4,4)&0x10000000u)&&(r.u(p,4)&0x60000000u)){
            ++count;need(before&&s.enemy_death&&slot==fixed_actors[0].slot,Error::removal_set);
        }
    }
    need(count==(before&&s.enemy_death?1u:0u),Error::removal_set);
}
void scan_frame(const Read& r,const std::uint32_t* g,const State& s) {
    need(r.u(0x8013bf78u,4)==0x80011f47u&&r.u(0x80011f46u)==0x90&&
         r.u(0x80011f47u)==7,Error::script);
    need(g[29]==s.outer_sp-0x18u&&g[31]==0x8008b74cu&&
         r.u(g[29]+0x10,4)==0x80069af4u,Error::frame);
    stack(r,s,7);
}
template<class F> Error checked(F f) noexcept {
    try {f();return Error::none;}catch(const Rejected& e){return e.error;}catch(...){return Error::memory;}
}
}
Error capture(Memory mem,const std::uint32_t* g,const Owner& owner,State& output,const RetiredEnemy* prior) noexcept {
    return checked([&]{
        Read r(mem);need(g&&g[0]==0&&g[28]==0x8013bcf0u,Error::frame);
        need(output.phase==Phase::absent&&owner.phase==sfc_owned_lethal_trial::Phase::admitted,Error::phase);
        active(owner,owner.active);
        if(owner.active.route==Route::owned){
            need(owner.contract.outcome!=lethal::Outcome::first_kill,Error::unsupported);
            need(lethal::validate_against(owner.contract,owner.admitted_input,owner.admission_rng)==lethal::Error::none,
                 Error::contract);
        }
        State next{};next.token=owner.active;next.binding=owner.binding;next.admission_rng=owner.admission_rng;
        if(next.token.post_death_reference){need(prior&&prior->present,Error::contract);next.retired=*prior;}
        else need(!prior||!prior->present,Error::contract);
        next.admitted_contract=owner.contract;next.outer_sp=g[29]+0x18u;
        need(g[29]==owner.active.battle.entry_sp&&g[29]<=0x801fffe4u&&
             g[31]==0x80093528u&&r.u(g[29]+0x10,4)==0x80069af4u,Error::frame);
        need(r.u(0x8013bf78u,4)==0x80011e50u&&r.u(0x80011e4fu)==0x89&&
             r.u(0x80011e50u)==4&&r.u(0x8013bf98u,4)==6,Error::script);
        for(unsigned i=0;i<6;++i){next.vm_stack[i]=r.u(0x80150d08u+4*i,4);(void)r.u(next.vm_stack[i]);}
        need(next.vm_stack[5]==0x800173b1u,Error::script);
        for(unsigned i=0;i<3;++i){next.roots[i]=r.u(root_words[i],4);(void)r.u(next.roots[i],4);}
        for(unsigned i=0;i<2;++i){
            const auto& key=next.token.battle.actors[i];
            need(key.slot<74&&key.row<255&&key.robot>0&&key.pilot>0,Error::unsupported);
            next.units[i]=next.roots[0]+16*key.slot;next.robots[i]=next.roots[1]+30*key.row;
            next.pilots[i]=next.roots[2]+12*key.row;
            need(r.u(next.units[i])!=255&&r.u(next.units[i]+2)==key.row&&
                 r.u(next.robots[i],2)==key.robot&&r.u(next.robots[i]+16)==key.row&&
                 r.u(next.pilots[i],2)==key.pilot&&r.u(next.pilots[i]+8)==255&&
                 r.u(next.units[i]+8)==255&&!(r.u(next.units[i]+4)&4u),Error::identity);
            need(!(r.u(next.units[i]+4,4)&0x10000000u),Error::identity);
            next.admitted_hp[i]=r.u(next.robots[i]+22,2);need(next.admitted_hp[i]>0,Error::endpoint);
            if(next.token.route==Route::owned)
                need(next.admitted_hp[i]==owner.live.hp[i]&&next.admitted_hp[i]==owner.admitted_input.current_hp[i],Error::endpoint);
        }
        if(next.token.route==Route::reference)fixed_pair_status(r,next,owner);
        next.enemy_death=next.token.route==Route::owned&&owner.contract.final_hp[0]==0;
        next.phase=Phase::captured;output=next;
    });
}
Error retain_removed_enemy(const Owner& completed,const State& finished,RetiredEnemy& output) noexcept {
    return checked([&]{
        need(!output.present&&finished.phase==Phase::complete&&finished.enemy_death&&finished.first_decode_seen&&
             finished.token.route==Route::owned&&!finished.token.post_death_reference,Error::phase);
        need(completed.phase==sfc_owned_lethal_trial::Phase::terminal&&completed.terminal==Terminal::owned_death&&
             completed.policy==Policy::explicit_experimental_post_enemy_reference_once&&
             completed.owned_enemy_retired&&!completed.post_death_reference_completed&&completed.active.route==Route::none&&
             completed.last_epoch==finished.token.epoch&&completed.last_owned_ticket==finished.token.owned_ticket&&
             completed.owned_completed>0&&same(completed.binding,finished.binding),Error::contract);
        need(lethal::validate(finished.admitted_contract)==lethal::Error::none&&
             finished.admitted_contract.outcome==lethal::Outcome::counter_kill&&
             finished.finished_hp==finished.admitted_contract.final_hp&&finished.finished_hp[0]==0&&finished.finished_hp[1]>0&&
             same(completed.rng,finished.admitted_contract.after)&&
             lethal::check_result_records(finished.admitted_contract,finished.committed_records)==lethal::Error::none,Error::contract);
        Route prior_route=Route::none;
        need(classify(finished.token.battle,prior_route)==sfc_owned_lethal_trial::Error::none&&prior_route==Route::owned,Error::identity);
        RetiredEnemy next{};next.present=true;next.token=finished.token;next.binding=finished.binding;
        next.after_rng=completed.rng;next.roots=finished.roots;next.unit=finished.units[0];next.robot=finished.robots[0];next.pilot=finished.pilots[0];
        output=next;
    });
}
Error arm(Memory mem,const std::uint32_t* g,std::uint32_t ret,const Owner& o,State& s) noexcept {
    return checked([&]{Read r(mem);context(r,g,o,s);need(s.phase==Phase::captured,Error::phase);
        need(g[29]+0x18u==s.outer_sp&&g[31]==0x80093528u&&ret==g[31]&&g[2]==0x6001u,Error::frame);
        need(r.u(0x8013bf78u,4)==0x80011eefu,Error::script);stack(r,s,7);identities(r,s,o);
        s.finished_hp=o.commit_finished_hp;s.committed_records=o.commit_records;s.phase=Phase::armed;});
}
Error scan_enter(Memory mem,const std::uint32_t* g,const Owner& o,State& s) noexcept {
    return checked([&]{Read r(mem);context(r,g,o,s);need(s.phase==Phase::armed&&s.first_decode_seen,Error::phase);
        scan_frame(r,g,s);identities(r,s,o);removal_set(r,s,true);s.phase=Phase::scanning;});
}
Error scan_finish(Memory mem,const std::uint32_t* g,std::uint32_t ret,const Owner& o,State& s) noexcept {
    return checked([&]{Read r(mem);context(r,g,o,s);need(s.phase==Phase::scanning,Error::phase);
        scan_frame(r,g,s);need(ret==0x8008b74cu&&g[2]==0x6001u,Error::frame);
        identities(r,s,o,true);removal_set(r,s,false);s.phase=Phase::scanned;});
}
Error pop_enter(Memory mem,const std::uint32_t* g,const Owner& o,State& s) noexcept {
    return checked([&]{Read r(mem);context(r,g,o,s);
        const unsigned operand=r.u(0x8013bf78u,4);
        const bool inner=operand==0x80011f51u,outer=operand==0x80011e95u;
        if(!inner&&!outer){need(s.phase==Phase::armed||s.phase==Phase::scanned||s.phase==Phase::resumed,Error::phase);return;}
        need(inner?(s.phase==Phase::scanned&&r.u(0x80011f50u)==8):
                   (s.phase==Phase::resumed&&r.u(0x80011e94u)==8),Error::phase);
        need(g[29]==s.outer_sp&&g[31]==0x80069af4u,Error::frame);
        stack(r,s,inner?7u:6u);identities(r,s,o,true);
        s.phase=inner?Phase::popping:Phase::outer_popping;});
}
Error pop_finish(Memory mem,const std::uint32_t* g,std::uint32_t ret,const Owner& o,State& s) noexcept {
    return checked([&]{Read r(mem);context(r,g,o,s);
        const bool inner=s.phase==Phase::popping,outer=s.phase==Phase::outer_popping;
        if(!inner&&!outer){need(s.phase==Phase::armed||s.phase==Phase::scanned||s.phase==Phase::resumed,Error::phase);return;}
        need(g[29]==s.outer_sp&&g[31]==0x80069af4u&&ret==g[31]&&g[2]==0xf000u,Error::frame);
        stack(r,s,inner?6u:5u);
        need(r.u(0x8013bf78u,4)==(inner?0x80011e8au:s.vm_stack[5]),Error::script);
        identities(r,s,o,true);s.phase=inner?Phase::popped:Phase::outer_popped;});
}
Error decoded(Memory mem,const std::uint32_t* g,const Owner& o,State& s,CleanupWitness& out,bool& produced) noexcept {
    return checked([&]{Read r(mem);context(r,g,o,s);
        need(s.phase==Phase::armed||s.phase==Phase::scanned||s.phase==Phase::popped||
             s.phase==Phase::resumed||s.phase==Phase::outer_popped,Error::phase);
        if(!s.first_decode_seen){
            need(s.phase==Phase::armed&&g[29]==s.outer_sp&&g[31]==0x80069af4u,Error::frame);
            need(r.u(0x8013bf78u,4)==0x80011ef1u&&g[2]==0x80011ef1u&&g[3]==0x85u&&
                 r.u(0x8013bf7cu,4)==g[3]&&r.u(0x80011ef0u)==g[3],Error::script);
            stack(r,s,7);s.first_decode_seen=true;produced=false;return;
        }
        if(s.phase==Phase::popped){
            need(g[29]==s.outer_sp&&g[31]==0x80069af4u,Error::frame);stack(r,s,6);
            need(r.u(0x8013bf78u,4)==0x80011e8bu&&g[2]==0x80011e8bu&&g[3]==0x89u&&
                 r.u(0x8013bf7cu,4)==g[3]&&r.u(0x80011e8au)==0x89u,Error::script);
            identities(r,s,o,true);removal_set(r,s,false);
            s.phase=Phase::resumed;produced=false;return;
        }
        if(s.phase!=Phase::outer_popped){produced=false;return;}
        need(g[29]==s.outer_sp&&g[31]==0x80069af4u,Error::frame);stack(r,s,5);
        need(r.u(0x8013bf78u,4)==0x800173b2u&&g[2]==0x800173b2u&&g[3]==0x82u&&
             r.u(0x8013bf7cu,4)==g[3]&&r.u(0x800173b1u)==0x82u,Error::script);
        identities(r,s,o,true);removal_set(r,s,false);
        CleanupWitness w{};w.token=s.token;w.reviewed_trace=s.binding.cleanup_trace;
        w.subdispatcher_restored=w.vm_class6_dispatched=w.title_extension_returned=w.normal_script_resumed=true;
        w.dead_unit_cleanup_complete=s.enemy_death;w.fixed_pair_alive=!s.enemy_death&&!s.token.post_death_reference;
        w.retired_enemy_preserved=s.token.post_death_reference;
        w.disposition=s.enemy_death?DeathDisposition::side0_enemy_removed:DeathDisposition::none;
        s.phase=Phase::complete;out=w;produced=true;
    });
}
} // namespace srw3::sfc_owned_lethal_trial::cleanup
