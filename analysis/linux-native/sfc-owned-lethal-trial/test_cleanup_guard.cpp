// Synthetic RAM and arithmetic only. This never loads a saved game or guest C.
#include "cleanup_guard.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
namespace m=srw3::sfc_owned_lethal_trial;
namespace c=m::cleanup;
namespace l=srw3::sfc_lethal_contract;
static unsigned checks=0;
#define CHECK(x) do {++checks;if(!(x)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
template<class T> auto bytes(const T& v){std::array<unsigned char,sizeof(T)> b{};std::memcpy(b.data(),&v,sizeof(v));return b;}
static m::Digest digest(unsigned x){m::Digest d{};d[0]=static_cast<unsigned char>(x);return d;}
struct Test {
    std::vector<std::uint8_t> ram=std::vector<std::uint8_t>(0x200000);
    std::array<std::uint32_t,32> g{};
    m::State owner{};c::State guard{};m::Token token{};
    c::Memory memory(){return {ram.data(),static_cast<std::uint32_t>(ram.size())};}
    void put(unsigned a,unsigned value,unsigned n=1){for(unsigned i=0;i<n;++i)ram[a-0x80000000+i]=static_cast<unsigned char>(value>>(8*i));}
    void pointer(unsigned p){put(0x8013bf78,p,4);}
    explicit Test(bool kill,bool reference=false,bool touch_fixed=false,bool arm_now=true){
        CHECK(m::initialize(owner,m::Policy::explicit_experimental_mixed_reference,
              {digest(1),digest(2),digest(3),digest(4)},{})==m::Error::none);
        m::Source src{};src.verified_source=digest(1);src.attributes={0x40,0x120};src.values.tile={100,100};
        for(unsigned i=0;i<2;++i){auto& a=src.values.actors[i];a.selected=fixed_exchange::selections[i];
            a.grown.pilot={i==0?20u:12u,0,0,i==0?59u:54u,0};a.unit={5,i==0?115u:105u};
            a.weapon={20,i==0?153u:145u};a.joint_percent=a.weapon_percent=a.size_percent=100;}
        m::Battle b{};b.actors=m::fixed_actors;b.occupied_rows_verified=b.ordinary_dispatch_verified=true;
        if(reference)b.actors={touch_fixed?m::fixed_actors[0]:m::ActorKey{5,5,200,300},m::ActorKey{6,6,201,301}};
        b.entry_sp=0x801ffe00;b.caller_ra=0x80093528;b.raw_identity=digest(5);
        m::LiveCapture live{};live.capture_epoch=1;live.hp=live.maximum_hp={800,900};live.morale={100,100};
        live.en={91,80};live.linked_target={255,255};live.gm_ammo=8;live.fixed_fields_verified=true;live.raw_snapshot=digest(6);
        if(kill){owner.owned_completed=1;owner.last_owned_ticket=1;owner.last_epoch=1;
            live.capture_epoch=2;live.hp={86,900};live.morale={101,101};live.gm_ammo=7;}
        CHECK(m::begin(owner,b,reference?nullptr:&src,reference?nullptr:&live,token)==m::Error::none);
        CHECK(reference||(owner.contract.final_hp[1]>0&&(owner.contract.final_hp[0]==0)==kill));
        g[28]=0x8013bcf0;g[29]=b.entry_sp;g[31]=b.caller_ra;put(g[29]+16,0x80069af4,4);
        pointer(0x80011e50);put(0x80011e4f,0x89);put(0x80011e50,4);
        put(0x80011e85,0x9d);put(0x80011e86,0);put(0x80011e87,5);put(0x80011e88,0x61);put(0x80011e89,0);
        put(0x80011e8a,0x89);put(0x80011e8b,0x0d);put(0x80011e94,8);put(0x80011ef0,0x85);
        put(0x80011f46,0x90);put(0x80011f47,7);put(0x80011f50,8);put(0x800173b1,0x82);
        put(0x8013bf98,6,4);for(unsigned i=0;i<6;++i)put(0x80150d08+4*i,i==5?0x800173b1:0x80011000+16*i,4);
        put(0x8013bd28,0x80160000,4);put(0x8013bd34,0x80161000,4);put(0x8013bd38,0x80162000,4);
        for(unsigned i=0;i<74;++i)put(0x80160000+16*i,255);
        const auto actor=[&](const m::ActorKey& k,unsigned hp,bool enemy){
            const auto u=0x80160000+16*k.slot,r=0x80161000+30*k.row,p=0x80162000+12*k.row;
            put(u,enemy?0x20000003:3,4);put(u+2,k.row);put(u+8,255);put(r,k.robot,2);put(r+16,k.row);
            put(r+22,hp,2);put(p,k.pilot,2);put(p+8,255);};
        for(unsigned i=0;i<2;++i)actor(m::fixed_actors[i],live.hp[i],i==0);
        for(unsigned i=0;i<2;++i)actor(b.actors[i],live.hp[i],i==0);
        CHECK(c::capture(memory(),g.data(),owner,guard)==c::Error::none);
        srw3::sfc_owned_packet::Packet packet{};
        if(!reference)for(unsigned i=0;i<2;++i){CHECK(m::evasion(owner,token)==m::Error::none);CHECK(m::barrier(owner,token)==m::Error::none);
            CHECK(m::publish(owner,token,i,packet)==m::Error::none);}
        const l::ResultRecords records=reference?l::ResultRecords{{1,0},{5,7}}:l::ResultRecords{owner.contract.commit_flags,
            {owner.contract.generated[0].arithmetic.damage_result,owner.contract.generated[1].arithmetic.damage_result}};
        const auto final_hp=reference?std::array<std::uint32_t,2>{793,895}:owner.contract.final_hp;
        CHECK(m::commit_enter(owner,token,records,live.hp)==m::Error::none);
        CHECK(m::commit_finish(owner,token,records,final_hp,
              {g[29],g[31],g[31],0x6001,true})==m::Error::none);
        for(unsigned i=0;i<2;++i)put(guard.robots[i]+22,final_hp[i],2);
        pointer(0x80011eef);g[2]=0x6001;
        // Original short call at11E87 pushes11E8A above the six admission words.
        put(0x8013bf98,7,4);put(0x80150d08+6*4,0x80011e8a,4);
        if(arm_now)CHECK(c::arm(memory(),g.data(),g[31],owner,guard)==c::Error::none);
    }
    void first_decode(){pointer(0x80011ef1);g[29]=guard.outer_sp;g[31]=0x80069af4;g[2]=0x80011ef1;g[3]=0x85;
        put(0x8013bf7c,g[3],4);
        m::CleanupWitness w{};bool made=true;CHECK(c::decoded(memory(),g.data(),owner,guard,w,made)==c::Error::none);CHECK(!made);}
    void scan_frame(){pointer(0x80011f47);g[29]=guard.outer_sp-24;g[31]=0x8008b74c;put(g[29]+16,0x80069af4,4);
        if(guard.enemy_death)put(guard.units[0]+4,0x10000000,4);}
    void perform_removal(){if(guard.enemy_death){put(guard.units[0],255);put(guard.robots[0],0,2);put(guard.pilots[0],0,2);}g[2]=0x6001;}
    void pop_frame(){pointer(0x80011f51);g[29]=guard.outer_sp;g[31]=0x80069af4;}
    void perform_pop(){put(0x8013bf98,6,4);pointer(0x80011e8a);g[2]=0xf000;}
    void outer_pop_frame(){pointer(0x80011e95);g[29]=guard.outer_sp;g[31]=0x80069af4;}
    void perform_outer_pop(){put(0x8013bf98,5,4);pointer(0x800173b1);g[2]=0xf000;}
    void decode_frame(unsigned operand,unsigned opcode){pointer(operand);g[29]=guard.outer_sp;g[31]=0x80069af4;
        g[2]=operand;g[3]=opcode;put(0x8013bf7c,opcode,4);}
};
template<class F>void rejected(Test& t,F f){const auto s=bytes(t.guard);CHECK(f()!=c::Error::none);CHECK(bytes(t.guard)==s);}
static void nested_pop(Test& t,c::Phase phase){
    t.pointer(0x80012238);t.g[29]=t.guard.outer_sp;t.g[31]=0x80069af4;
    CHECK(c::pop_enter(t.memory(),t.g.data(),t.owner,t.guard)==c::Error::none);CHECK(t.guard.phase==phase);
    CHECK(c::pop_finish(t.memory(),t.g.data(),t.g[31],t.owner,t.guard)==c::Error::none);CHECK(t.guard.phase==phase);
}
static void sequence(bool kill,bool reference=false,bool touch_fixed=false){
    Test t(kill,reference,touch_fixed);auto& s=t.guard;auto& o=t.owner;
    const auto rng_before=o.rng;const auto owned_before=o.owned_completed;
    // Decoding the final outer pointer is not sufficient without the causal scan/pop.
    m::CleanupWitness output{};bool made=false;const auto out_before=bytes(output);
    t.pointer(0x800173b2);t.g[2]=0x800173b2;t.g[3]=0x82;t.g[29]=s.outer_sp;t.g[31]=0x80069af4;
    rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,output,made);});CHECK(bytes(output)==out_before&&!made);
    t.first_decode();nested_pop(t,c::Phase::armed);
    t.outer_pop_frame();rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});
    t.scan_frame();
    if(kill){t.put(s.units[0]+4,0,4);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});t.put(s.units[0]+4,0x10000000,4);}
    // An additional dead enemy is outside this deliberately one-removal domain.
    t.put(0x80160000+16,0x20000001,4);t.put(0x80160000+20,0x10000000,4);
    rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});t.put(0x80160000+16,255);
    CHECK(c::scan_enter(t.memory(),t.g.data(),o,s)==c::Error::none);
    if(kill)rejected(t,[&]{return c::scan_finish(t.memory(),t.g.data(),t.g[31],o,s);});
    t.perform_removal();CHECK(c::scan_finish(t.memory(),t.g.data(),t.g[31],o,s)==c::Error::none);
    // Neither unrelated08 nor the outer08 can replace the exact inner return.
    nested_pop(t,c::Phase::scanned);
    t.outer_pop_frame();rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});
    t.pop_frame();CHECK(c::pop_enter(t.memory(),t.g.data(),o,s)==c::Error::none);
    rejected(t,[&]{return c::pop_finish(t.memory(),t.g.data(),t.g[31],o,s);});
    t.perform_pop();CHECK(c::pop_finish(t.memory(),t.g.data(),t.g[31],o,s)==c::Error::none);
    CHECK(s.phase==c::Phase::popped);
    // An arbitrary final decode cannot jump over the inner caller's decode.
    t.decode_frame(0x800173b2,0x82);
    rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,output,made);});CHECK(bytes(output)==out_before&&!made);
    t.outer_pop_frame();rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});
    t.decode_frame(0x80011e8b,0x89);
    t.put(0x80150d08,0x80011004,4);rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,output,made);});
    t.put(0x80150d08,0x80011000,4);
    CHECK(c::decoded(t.memory(),t.g.data(),o,s,output,made)==c::Error::none&&!made);
    CHECK(s.phase==c::Phase::resumed&&bytes(output)==out_before);
    CHECK(o.phase==m::Phase::awaiting_cleanup&&o.owned_completed==owned_before);
    // A final-looking decode without the outer causal pop still emits nothing.
    t.decode_frame(0x800173b2,0x82);
    CHECK(c::decoded(t.memory(),t.g.data(),o,s,output,made)==c::Error::none&&!made);
    CHECK(s.phase==c::Phase::resumed&&bytes(output)==out_before);
    nested_pop(t,c::Phase::resumed);
    t.outer_pop_frame();CHECK(c::pop_enter(t.memory(),t.g.data(),o,s)==c::Error::none);
    CHECK(s.phase==c::Phase::outer_popping);
    rejected(t,[&]{return c::pop_finish(t.memory(),t.g.data(),t.g[31],o,s);});
    t.perform_outer_pop();CHECK(c::pop_finish(t.memory(),t.g.data(),t.g[31],o,s)==c::Error::none);
    CHECK(s.phase==c::Phase::outer_popped);
    t.decode_frame(0x800173b2,0x82);
    t.put(0x80150d08,0x80011004,4);rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,output,made);});
    t.put(0x80150d08,0x80011000,4);
    CHECK(c::decoded(t.memory(),t.g.data(),o,s,output,made)==c::Error::none&&made);
    CHECK(output.dead_unit_cleanup_complete==kill&&output.fixed_pair_alive!=kill);
    CHECK(m::complete_cleanup(o,t.token,output)==m::Error::none);
    CHECK(o.phase==(kill?m::Phase::terminal:m::Phase::idle));
    CHECK(o.owned_completed==owned_before+(reference?0u:1u));
    CHECK(o.rng.words==rng_before.words&&o.rng.byte_pointer==rng_before.byte_pointer);
    rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,output,made);});
}
template<class F>static void reject_prefix_changes(Test& t,unsigned count,F f){
    for(unsigned i=0;i<count;++i){
        t.put(0x80150d08+4*i,t.guard.vm_stack[i]^4u,4);rejected(t,f);
        t.put(0x80150d08+4*i,t.guard.vm_stack[i],4);
    }
}
static void stack_rejections(){
    Test t(false,false,false,false);auto& o=t.owner;auto& s=t.guard;
    CHECK(s.phase==c::Phase::captured);
    const auto arm=[&]{return c::arm(t.memory(),t.g.data(),t.g[31],o,s);};
    // Admission depth is not the depth of the later cleanup subroutine call.
    t.put(0x8013bf98,6,4);rejected(t,arm);
    t.put(0x8013bf98,8,4);rejected(t,arm);t.put(0x8013bf98,7,4);
    t.put(0x80150d08+6*4,0x80011e8b,4);rejected(t,arm);t.put(0x80150d08+6*4,0x80011e8a,4);
    reject_prefix_changes(t,6,arm);CHECK(arm()==c::Error::none);
    t.first_decode();t.scan_frame();
    const auto scan_enter=[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);};
    t.put(0x8013bf98,6,4);rejected(t,scan_enter);t.put(0x8013bf98,7,4);
    t.put(0x80150d08+6*4,0x800173b1,4);rejected(t,scan_enter);t.put(0x80150d08+6*4,0x80011e8a,4);
    reject_prefix_changes(t,6,scan_enter);CHECK(scan_enter()==c::Error::none);
    t.perform_removal();
    const auto pop_finish=[&]{return c::pop_finish(t.memory(),t.g.data(),t.g[31],o,s);};
    const auto scan_finish=[&]{return c::scan_finish(t.memory(),t.g.data(),t.g[31],o,s);};
    reject_prefix_changes(t,6,scan_finish);CHECK(scan_finish()==c::Error::none);
    t.pop_frame();
    const auto pop_enter=[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);};
    t.put(0x8013bf98,6,4);rejected(t,pop_enter);t.put(0x8013bf98,7,4);
    t.put(0x80150d08+6*4,0x800173b1,4);rejected(t,pop_enter);t.put(0x80150d08+6*4,0x80011e8a,4);
    reject_prefix_changes(t,6,pop_enter);CHECK(pop_enter()==c::Error::none);
    // The old one-pop endpoint is explicitly rejected as the first return.
    t.perform_outer_pop();rejected(t,pop_finish);
    t.perform_pop();t.pointer(0x800173b1);rejected(t,pop_finish);t.pointer(0x80011e8a);
    reject_prefix_changes(t,6,pop_finish);CHECK(pop_finish()==c::Error::none);
    m::CleanupWitness out{};const auto before=bytes(out);bool made=false;
    const auto decoded=[&]{return c::decoded(t.memory(),t.g.data(),o,s,out,made);};
    t.decode_frame(0x80011e8b,0x82);rejected(t,decoded);
    t.decode_frame(0x80011e8b,0x89);t.put(0x80011e8a,0x82);rejected(t,decoded);t.put(0x80011e8a,0x89);
    reject_prefix_changes(t,6,decoded);CHECK(decoded()==c::Error::none&&!made);
    CHECK(s.phase==c::Phase::resumed&&bytes(out)==before);
    t.pop_frame();rejected(t,pop_enter);
    t.outer_pop_frame();t.put(0x8013bf98,7,4);rejected(t,pop_enter);t.put(0x8013bf98,6,4);
    t.put(0x80011e94,0x89);rejected(t,pop_enter);t.put(0x80011e94,8);
    reject_prefix_changes(t,6,pop_enter);CHECK(pop_enter()==c::Error::none);
    t.perform_pop();rejected(t,pop_finish);
    t.perform_outer_pop();t.pointer(0x80011e8a);rejected(t,pop_finish);t.pointer(0x800173b1);
    reject_prefix_changes(t,5,pop_finish);CHECK(pop_finish()==c::Error::none);
    t.decode_frame(0x80011e8b,0x89);rejected(t,decoded);
    t.decode_frame(0x800173b2,0x82);reject_prefix_changes(t,5,decoded);
    CHECK(bytes(out)==before&&!made);CHECK(decoded()==c::Error::none&&made);
    CHECK(s.phase==c::Phase::complete);
}
static void corruption(){
    Test t(false);auto& o=t.owner;auto& s=t.guard;
    const auto original=o;
    o.active.epoch++;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.last_epoch++;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.binding.cleanup_trace[0]^=1;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.admitted_input.attacks[0].core_damage++;
    CHECK(l::prepare(o.admitted_input,o.admission_rng,o.contract)==l::Error::none);
    o.rng=o.contract.after;
    rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.commit_finished_hp[0]--;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.commit_records.damage[0]++;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    t.pointer(0x80011ef1);t.g[29]=s.outer_sp;t.g[31]=0x80069af4;t.g[2]=0x80011ef1;t.g[3]=0x85;
    m::CleanupWitness out{};bool made=false;
    t.put(0x8013bf7c,0x82,4);
    rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,out,made);});CHECK(!made);
    t.put(0x8013bf7c,0x85,4);t.put(0x80011ef0,0x82);
    rejected(t,[&]{return c::decoded(t.memory(),t.g.data(),o,s,out,made);});CHECK(!made);
    t.put(0x80011ef0,0x85);t.first_decode();
    t.pop_frame();rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});
    CHECK(s.phase==c::Phase::armed);
}
static void reference_rejections(){
    Test t(false,true);auto& o=t.owner;auto& s=t.guard;const auto original=o;
    o.commit_records.flags[0]|=8;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.death_path=true;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    o.commit_finished_hp[0]=0;rejected(t,[&]{return c::pop_enter(t.memory(),t.g.data(),o,s);});o=original;
    t.first_decode();t.scan_frame();
    t.put(s.units[0]+8,0);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});t.put(s.units[0]+8,255);
    t.put(s.units[0]+4,4);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});t.put(s.units[0]+4,0);
    t.put(s.pilots[0]+8,1);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});t.put(s.pilots[0]+8,255);
    t.put(s.robots[0]+16,1);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});t.put(s.robots[0]+16,s.token.battle.actors[0].row);
    // Neither reference actor is fixed. A separate fixed-actor loss must still fail.
    const auto fixed_robot=s.roots[1]+30*m::fixed_actors[0].row;
    t.put(fixed_robot,0,2);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});
    t.put(fixed_robot,m::fixed_actors[0].robot,2);
    const auto fixed_unit=s.roots[0]+16*m::fixed_actors[1].slot;
    t.put(fixed_unit+4,0x10000000,4);rejected(t,[&]{return c::scan_enter(t.memory(),t.g.data(),o,s);});
    t.put(fixed_unit+4,0,4);
    CHECK(c::scan_enter(t.memory(),t.g.data(),o,s)==c::Error::none);
}
static void capture_rejections(bool reference){
    Test t(false,reference);auto& o=t.owner;const auto saved=t.guard;
    o.phase=m::Phase::admitted;o.rng=o.admission_rng;
    t.pointer(0x80011e50);t.g[29]=t.token.battle.entry_sp;t.g[31]=t.token.battle.caller_ra;
    for(unsigned i=0;i<2;++i)t.put(saved.robots[i]+22,saved.admitted_hp[i],2);
    t.guard={};t.put(0x8013bf98,6,4);
    t.put(saved.units[0]+8,0);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(saved.units[0]+8,255);
    t.put(saved.units[0]+4,4);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(saved.units[0]+4,0);
    t.put(saved.units[0]+4,0x10000000,4);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(saved.units[0]+4,0,4);
    t.put(saved.robots[0]+16,1);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(saved.robots[0]+16,t.token.battle.actors[0].row);
    t.put(saved.pilots[0]+8,1);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(saved.pilots[0]+8,255);
    t.put(saved.robots[0]+22,0,2);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(saved.robots[0]+22,saved.admitted_hp[0],2);
    t.put(0x8013bf98,7,4);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.put(0x8013bf98,6,4);
    t.pointer(0x80011e51);rejected(t,[&]{return c::capture(t.memory(),t.g.data(),o,t.guard);});t.pointer(0x80011e50);
    CHECK(c::capture(t.memory(),t.g.data(),o,t.guard)==c::Error::none);
}
int main(){sequence(false);sequence(true);sequence(false,true);sequence(false,true,true);stack_rejections();corruption();reference_rejections();
    capture_rejections(false);capture_rejections(true);
    std::printf("PASS %u causal cleanup guard checks; synthetic memory only\n",checks);}
