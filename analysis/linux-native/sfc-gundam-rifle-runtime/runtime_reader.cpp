#include "runtime_reader.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <limits>
namespace srw3::rifle_runtime {
namespace {
struct Reject {Error code;};
void need(bool x,Error e){if(!x)throw Reject{e};}
struct Reader {
    Memory m;
    explicit Reader(Memory v):m(v){need(m.bytes&&m.size==0x200000,Error::memory);}
    void range(unsigned a,unsigned n,unsigned align=1)const{
        need(n&&n<=0x200000&&a>=0x80000000&&a<=0x80200000-n&&a%align==0,Error::memory);
    }
    unsigned u(unsigned a,unsigned n=1)const{
        need(n==1||n==2||n==4,Error::memory);range(a,n,n);unsigned v=0;
        for(unsigned i=0;i<n;++i)v|=unsigned(m.bytes[a-0x80000000+i])<<(8*i);
        return v;
    }
};
constexpr unsigned root_words[]={0x8013bd28,0x8013bd34,0x8013bd38,0x80150cf0,0x8013bd3c};
constexpr unsigned root_sizes[]={74*16,116*30,116*12,64*64,0x10a+74*18};
constexpr unsigned slots[]={10,62},rows[]={0,22},robots[]={1,224},pilots[]={181,322};
constexpr unsigned descriptors[]={0x8015a428,0x801557c0,0x8015d948,0x80156278};
constexpr unsigned results[]={0x8013c110,0x8013c108};
constexpr unsigned headers[]={0x0f001406,0x2f161303};
void add(Snapshot& s,const Reader& r,unsigned p,unsigned n=1){
    need(s.count<s.fields.size(),Error::memory);s.fields[s.count++]={p,r.u(p,n),n};
}
model::Digest digest(const Snapshot& s){
    std::vector<std::uint8_t> bytes;
    for(std::size_t i=0;i<s.count;++i)for(auto v:{s.fields[i].address,s.fields[i].value,s.fields[i].width})
        for(unsigned n=0;n<4;++n)bytes.push_back(static_cast<std::uint8_t>(v>>(8*n)));
    const auto hex=fixed_exchange::sha256(bytes);model::Digest d{};
    auto nib=[](char c){return static_cast<unsigned>(c>='a'?c-'a'+10:c-'0');};
    for(unsigned i=0;i<32;++i)d[i]=static_cast<std::uint8_t>((nib(hex[2*i])<<4)|nib(hex[2*i+1]));
    return d;
}
bool overlap(unsigned a,unsigned n,unsigned b,unsigned z){return a<b+z&&b<a+n;}
std::array<unsigned,5> get_roots(const Reader& r,unsigned sp){
    std::array<unsigned,5> b{};
    for(unsigned i=0;i<5;++i){b[i]=r.u(root_words[i],4);r.range(b[i],root_sizes[i],4);
        need(b[i]>=0x8013c800,Error::alias);
        if(sp)need(!overlap(b[i],root_sizes[i],sp-0x9b8,0x9d0),Error::alias);
        for(unsigned j=0;j<i;++j)need(!overlap(b[i],root_sizes[i],b[j],root_sizes[j]),Error::alias);
        for(auto d:descriptors)need(!overlap(b[i],root_sizes[i],d,0x20),Error::alias);
    }return b;
}
model::Vm vm(const Reader& r){
    model::Vm v{};v.operand=r.u(0x8013bf78,4);v.depth=r.u(0x8013bf98,4);
    need(v.depth<=32,Error::script);
    for(unsigned i=0;i<2&&i<v.depth;++i)v.stack[i]=r.u(0x80150d08+4*i,4);
    return v;
}
void exact_vm(const Reader& r,unsigned operand,unsigned depth){
    const auto v=vm(r);need(v.operand==operand&&v.depth==depth,Error::script);
    if(depth)need(v.stack[0]==0x80011375,Error::script);
    if(depth==2)need(v.stack[1]==0x80011e8a,Error::script);
}
void dispatch(const Reader& r){
    need(r.u(0x8011de2c,4)==0x800934f4&&r.u(0x80122770,4)==0x8009426c&&
        r.u(0x80122774,4)==0x800957a8,Error::script);
    for(unsigned i=0;i<4;++i)need(r.u(0x80052818+4*i,4)==descriptors[i],Error::identity);
}
void actor_keys(const Reader& r,const std::array<unsigned,5>& b,bool action_completed=false){
    need(r.u(b[4]+0x12)==1&&r.u(b[4]+0x10)==1&&(r.u(0x80150391)&15u)==9,Error::identity);
    need((r.u(b[4]+0xa0)&8u)==0,Error::neutral);
    for(unsigned i=0;i<2;++i){const auto u=b[0]+16*slots[i],m=b[1]+30*rows[i],p=b[2]+12*rows[i];
        const auto header=headers[i]&((action_completed&&i==0)?0xfbffffffu:0xffffffffu);
        need(r.u(u,4)==header&&r.u(m,2)==robots[i]&&r.u(m+16)==rows[i]&&r.u(p,2)==pilots[i],Error::identity);
        need(r.u(0x8013bffc+i)==slots[i]&&r.u(0x8013c0ac+i)==(i?0xfb:1),Error::identity);
        need(r.u(u+8,4)==0xffff&&r.u(p+8)==255&&(r.u(u+4,4)&0x10000005u)==0,Error::neutral);
        if(i==0)need((r.u(u+4,4)&0x04000000u)==0,Error::neutral);
        need((r.u(m+2,2)&0xfe00u)==0&&r.u(m+4,2)==0&&(r.u(m+6,2)&1u)==0,Error::neutral);
        need(r.u(b[3]+64*r.u(u+1)+r.u(u))==24,Error::identity);
    }
}
void graph(const Reader& r,const std::array<unsigned,5>& b){
    for(unsigned slot=0;slot<74;++slot){const auto u=b[0]+16*slot;if(r.u(u)==255)continue;
        const auto flags=r.u(u+4,4);
        if(slot!=10&&slot!=62)need(r.u(u+2)!=0&&r.u(u+2)!=22,Error::graph);
        if(!(flags&0x10000000u)&&(flags&4u))need(r.u(u+6)!=10&&r.u(u+6)!=62,Error::graph);
    }
}
void removal_set(const Reader& r,const std::array<unsigned,5>& b){
    for(unsigned slot=0;slot<74;++slot){const auto u=b[0]+16*slot;
        need(!(r.u(u)!=255&&(r.u(u+4,4)&0x10000000u)&&(r.u(u,4)&0x60000000u)),Error::cleanup);
    }
}
model::Mutable raw(const Reader& r,const std::array<unsigned,5>& b){
    model::Mutable x{};for(unsigned i=0;i<2;++i){
        x.hp[i]=r.u(b[1]+30*rows[i]+22,2);x.en[i]=r.u(b[1]+30*rows[i]+24,2);
        x.morale[i]=r.u(b[2]+12*rows[i]+9);x.map_flags[i]=r.u(b[0]+16*slots[i]+4,4);
        for(unsigned k=0;k<18;++k)x.ammo[i][k]=static_cast<std::uint8_t>(r.u(b[4]+0x10a+18*slots[i]+k));
    }return x;
}
Snapshot snapshot(const Reader& r,const std::array<unsigned,5>& b){
    Snapshot s{};for(auto a:root_words)add(s,r,a,4);
    add(s,r,b[4]+0x10);add(s,r,b[4]+0x12);add(s,r,b[4]+0xa0);add(s,r,0x80150391);
    for(unsigned i=0;i<2;++i){const auto u=b[0]+16*slots[i],m=b[1]+30*rows[i],p=b[2]+12*rows[i];
        add(s,r,u,4);add(s,r,u+8,4);
        for(unsigned k=0;k<30;++k)if(k<22||k>25)add(s,r,m+k);
        for(unsigned k=0;k<12;++k)if(k!=9)add(s,r,p+k);
        add(s,r,0x8013bffc+i);add(s,r,0x8013c0ac+i);add(s,r,b[3]+64*r.u(u+1)+r.u(u));
    }return s;
}
model::Frame frame(const std::uint32_t* g){
    need(g&&g[0]==0&&g[28]==0x8013bcf0,Error::frame);model::Frame f{};
    f.sp=g[29];f.ra=g[31];f.v0=g[2];for(unsigned i=0;i<8;++i)f.saved[i]=g[16+i];f.saved[8]=g[30];return f;
}
model::Records records(const Reader& r){return {r.u(results[0],2),r.u(results[0]+2,2),r.u(results[0]+4,2),
    r.u(results[1],2),r.u(results[1]+2,2),r.u(results[1]+4,2)};}
model::Costs costs(const Reader& r){model::Costs c{};for(unsigned i=0;i<4;++i){
    c.en16[i]=r.u(descriptors[i]+0x16,2);c.en18[i]=r.u(descriptors[i]+0x18,2);
    c.en1a[i]=r.u(descriptors[i]+0x1a);c.special1b[i]=r.u(descriptors[i]+0x1b);
}return c;}
model::Boundary boundary(const Reader& r,const Authority& a,State& s,bool pre){
    need(a.native_verified&&a.generation==s.generation&&a.generation&&a.tick,Error::fixture);
    need(s.capture<std::numeric_limits<std::uint64_t>::max(),Error::sequence);
    need(get_roots(r,s.admission.frame.sp)==s.roots,Error::identity);dispatch(r);actor_keys(r,s.roots,s.action_cleanup_step>=2);graph(r,s.roots);
    need(digest(s.immutable)==s.seal,Error::identity);
    if(pre)for(std::size_t i=0;i<s.immutable.count;++i){const auto& f=s.immutable.fields[i];need(r.u(f.address,f.width)==f.value,Error::identity);}
    model::Boundary b{};b.moment={1,a.generation,++s.capture,a.tick};b.immutable_identity=s.seal;
    b.raw=raw(r,s.roots);b.current_reader_verified=b.native_contract_verified=true;return b;
}
unsigned caller(const Reader& r,const std::uint32_t* g,const State& s){
    (void)frame(g);const auto c=s.admission.frame.sp-0x7c0;
    need(r.u(c+0x7bc,4)==0x80093528,Error::frame);
    for(unsigned i=0;i<4;++i)need(r.u(c+0x778+4*i,4)==descriptors[i],Error::frame);
    for(unsigned i=0;i<2;++i)need(r.u(c+0x770+4*i,4)==results[i]&&r.u(c+0x788+i)==255,Error::frame);
    return c;
}
void prepared(const Reader& r,unsigned c,unsigned direction,const State& s){
    need(direction<2,Error::frame);
    for(unsigned n=0;n<2;++n){const unsigned i=n?1-direction:direction,m=c+(n?0x380:0x1d0),p=c+(n?0x710:0x6e0);
        need(r.u(m+0x16,2)==s.admission.at.raw.hp[i]&&r.u(m+0x1a,2)==(i?800u:1500u)&&
            r.u(m+0x18,2)==s.admission.at.raw.en[i]&&r.u(m+0x1c,2)==100&&r.u(p+9)==100,Error::prepared);
        if(i==0){const auto w=m+20;
            const auto& src=s.rifle_source;const auto attributes=r.u(w+0x32,2);
            need(r.u(w+0x2c,2)==2&&(attributes&3u)==src.context_low2&&
                ((attributes>>8)&1u)==src.selector_bit8&&((attributes>>9)&1u)==src.absorption_bit9&&
                r.u(w+0x36,2)==src.base_en&&r.u(w+0x39)==src.source_byte2_low6&&
                r.u(w+0x3d)==src.range_lower&&r.u(w+0x3e)==src.range_upper,Error::prepared);
            const auto other=c+(n?0x1d0:0x380);
            // Original special/absorption consumers remain guest-owned. FB
            // supplies no weapon; inspect only the player's actual rifle.
            need(!((r.u(w+0x32,2)&0x200u)&&(r.u(other+0x1a4,4)&0x20u))&&
                 !(r.u(w+0x3e)>=2&&(r.u(other+0x1a4,4)&0x80u)),Error::prepared);
        }
    }
}
template<class F>Error checked(F f)noexcept{try{f();return Error::none;}catch(const Reject&e){return e.code;}catch(...){return Error::model;}}
void ok(model::Error e){need(e==model::Error::none,Error::model);}
}
source::Request request() noexcept {
    namespace m=scene1_actor_mapping;
    return {{{m::Ps1SourceRevision::ui_integrated_2c8fb04e,m::SfcSourceRevision::original_1edfef0c},
        {m::Ps1SceneSelector{1u},m::Ps1RobotStatId{1u},m::Ps1PilotStatId{181u},m::Ps1WeaponStatId{2u},m::Ps1MountSlot{1u}}},
        {10,0,1,181},{62,22,224,322}};
}
bool confirmation_checkpoint(Memory m) noexcept {return checked([&]{Reader r(m);exact_vm(r,0x80011dcb,1);
    need(r.u(0x80011dca)==0x52&&r.u(0x80011dcb)==0&&r.u(0x80011dcc)==0,Error::script);
    dispatch(r);auto b=get_roots(r,0);actor_keys(r,b);graph(r,b);
})==Error::none;}
Error admit(Memory m,const std::uint32_t* g,const Authority& authority,const SourceProof& proof,
    const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,State& output) noexcept {
    return checked([&]{Reader r(m);need(authority.exact_fixture_starting&&authority.native_verified&&authority.generation&&authority.tick&&proof.verified(),Error::fixture);
        State s=output;need(s.owner.phase()==model::Phase::idle&&s.capture==0,Error::sequence);
        s.rifle_source=proof.prepared_rifle();
        const auto fr=frame(g);need(fr.sp>=0x8013d1b8&&fr.sp<=0x801fffecu&&(fr.sp&3u)==0,Error::frame);
        exact_vm(r,0x80011e50,1);need(r.u(0x80011e4f)==0x89&&r.u(0x80011e50)==4,Error::script);dispatch(r);
        s.roots=get_roots(r,fr.sp);actor_keys(r,s.roots);graph(r,s.roots);removal_set(r,s.roots);
        s.immutable=snapshot(r,s.roots);s.seal=digest(s.immutable);s.generation=authority.generation;
        auto& a=s.admission;a.frame=fr;a.vm=vm(r);a.outer_ra=r.u(fr.sp+0x10,4);
        a.calculation_target=r.u(0x80122770,4);a.commit_target=r.u(0x80122774,4);a.retained=records(r);
        a.at=boundary(r,authority,s,true);
        source::LiveFacts f{};f.claim={source::FactOrigin::caller_current_capture,1,s.generation,s.capture,authority.tick};
        f.enemy_role_continuity=source::RoleContinuity::declared_initial_role_preserved;
        f.player.key=request().player;f.enemy.key=request().enemy;
        for(unsigned i=0;i<2;++i){auto& v=i?f.enemy:f.player;const auto u=s.roots[0]+16*slots[i],rob=s.roots[1]+30*rows[i],p=s.roots[2]+12*rows[i];
            v.current={r.u(u),r.u(u+1)};v.action_origin=v.current;
            // action_origin equality is permitted only by the authenticated
            // phase-bounded fixture receipt above, never by this position read.
            v.level=r.u(p+2);v.morale=a.at.raw.morale[i];v.hp=a.at.raw.hp[i];v.max_hp=i?800:1500;
            v.en=a.at.raw.en[i];v.max_en=100;v.linked_actor=r.u(u+8);
            v.pilot_state=v.unit_state=scene1_source_adapter::NeutralState::explicitly_neutral;
            v.parts=scene1_source_adapter::PartsState::explicitly_absent;
            for(unsigned k=0;k<4;++k)v.machine_stages[k]=r.u(rob+18+k);
        }
        f.scenario_selector=r.u(s.roots[4]+0x12);f.map_selector=r.u(s.roots[4]+0x10);f.environment_mode=r.u(0x80150391)&15u;
        f.player_movement_environment=(r.u(s.roots[0]+16*10,4)>>27)&3u;
        f.enemy_movement_environment=(r.u(s.roots[0]+16*62,4)>>27)&3u;
        f.player_tile=r.u(s.roots[3]+64*f.player.current.y+f.player.current.x);
        f.enemy_tile=r.u(s.roots[3]+64*f.enemy.current.y+f.enemy.current.x);
        f.selected_attacker=r.u(0x8013bffc);f.selected_target=r.u(0x8013bffd);f.player_action=r.u(0x8013c0ac);f.enemy_action=r.u(0x8013c0ad);
        f.selected_weapon=2;f.selected_slot=1;f.rifle_stage=r.u(s.roots[1]+7)&15u;
        f.current_ammo=a.at.raw.ammo[0][0];f.ammo_owner=f.player.key;f.ammo_weapon_slot=1;f.ammo_map_index=0;
        const auto diff=[](unsigned x,unsigned y){return x>y?x-y:y-x;};
        f.distance_map_value=diff(f.player.current.x,f.enemy.current.x)+diff(f.player.current.y,f.enemy.current.y);
        a.ordinary_stationary_action_verified=a.neutral_modifiers_and_response_verified=true;
        a.direct_single_pilot_graph_closed=a.roots_rows_resources_nonaliasing_verified=true;
        const model::arithmetic::ResolutionDeclarations declarations{proof.initial_player_critical_bit_absent(),proof.working_hit_unchanged_if_current_neutral()};
        ok(s.owner.begin(rom,boot,request(),f,a.at.moment,declarations,a,s.token));s.outer_sp=fr.sp+0x18;output=s;
    });
}
Error evasion(Memory m,const std::uint32_t* g,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    const auto c=caller(r,g,s);prepared(r,c,g[19],s);model::Evasion e{};e.at=boundary(r,a,s,true);e.at.source_prepared_consistent=true;
    e.frame=frame(g);e.direction=g[19];e.other=g[20];e.saved_caller_ra=r.u(c+0x7bc,4);e.robot_argument=g[4];e.pilot_argument=g[5];
    ok(s.owner.evasion(s.token,e));out=s;});}
Error barrier(Memory m,const std::uint32_t* g,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    const auto c=caller(r,g,s);prepared(r,c,g[20],s);model::Barrier b{};b.at=boundary(r,a,s,true);b.at.source_prepared_consistent=true;
    b.frame=frame(g);b.direction=g[20];b.descriptor=g[18];b.builder_saved_ra=r.u(g[29]+0x30,4);b.caller_saved_ra=r.u(c+0x7bc,4);
    b.robot_argument=g[4];b.action_argument=g[5];b.receiver_copy=g[6];b.other_action=g[7];b.extra=r.u(g[29]+0x10,4);
    ok(s.owner.barrier(s.token,b));out=s;});}
Error publication(Memory m,const std::uint32_t* g,const Authority& a,const State& before,State& out,model::Publication& pub)noexcept{return checked([&]{Reader r(m);State s=before;
    const auto c=caller(r,g,s),u=g[29];prepared(r,c,g[21],s);model::PublicationSite p{};p.at=boundary(r,a,s,true);p.at.source_prepared_consistent=true;
    p.frame=frame(g);p.costs=costs(r);p.direction=g[21];p.other=g[23];p.result=g[19];p.saved_ra=r.u(u+0x1f4,4);p.caller_saved_ra=r.u(c+0x7bc,4);
    p.defender_descriptor=r.u(u+0x1fc,4);p.attacker_robot=r.u(u+0x208,4);p.attacker_pilot=r.u(u+0x20c,4);
    p.defender_robot=r.u(u+0x210,4);p.defender_pilot=r.u(u+0x214,4);p.fp_defender_robot=g[30];p.support_byte=r.u(u+0x1c8);p.support_word=r.u(u+0x218,4);p.prefix_flags=r.u(results[0],2);
    model::Owner next{};model::Publication value{};ok(s.owner.prepare_publication(s.token,p,next,value));s.owner=next;out=s;pub=value;});}
Error producer_finish(Memory m,const std::uint32_t* g,unsigned ret,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    model::ProducerTail t{};t.at=boundary(r,a,s,true);t.frame=frame(g);t.vm=vm(r);t.records=records(r);t.costs=costs(r);t.latched_return=ret;
    ok(s.owner.producer_finish(s.token,t));out=s;});}
Error commit_enter(Memory m,const std::uint32_t* g,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    model::CommitEntry t{};t.at=boundary(r,a,s,true);t.frame=frame(g);t.vm=vm(r);t.records=records(r);t.costs=costs(r);
    t.outer_ra=r.u(g[29]+0x10,4);t.table_base=0x80122760;ok(s.owner.commit_enter(s.token,t));out=s;});}
Error commit_finish(Memory m,const std::uint32_t* g,unsigned ret,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    model::CommitTail t{};t.at=boundary(r,a,s,false);t.frame=frame(g);t.vm=vm(r);t.records=records(r);t.costs=costs(r);t.latched_return=ret;
    ok(s.owner.commit_finish(s.token,t));out=s;});}
namespace {
void cleanup_context(const Reader& r,const std::uint32_t* g,const Authority& a,State& s){
    (void)frame(g);const auto b=boundary(r,a,s,false);
    need(b.raw.hp[0]>0&&b.raw.hp[1]>0,Error::cleanup);removal_set(r,s.roots);
    if(s.action_cleanup_step){
        for(unsigned i=0;i<2;++i)need(b.raw.map_flags[i]==(s.admission.at.raw.map_flags[i]|
            ((i==0&&s.action_cleanup_step>=2)?0x28000000u:0x20000000u)),Error::identity);
    }
}
void scan_frame(const Reader& r,const std::uint32_t* g,const State& s){
    exact_vm(r,0x80011f47,2);need(r.u(0x80011f46)==0x90&&r.u(0x80011f47)==7,Error::script);
    need(g[29]==s.outer_sp-0x18&&g[31]==0x8008b74c&&r.u(g[29]+0x10,4)==0x80069af4,Error::frame);
}
void cleanup_emit(const Reader& r,const Authority& a,State& s,model::CleanupSite site,unsigned from,unsigned opcode){
    model::Cleanup c{};c.moment={1,a.generation,s.capture,a.tick};c.immutable_identity=s.seal;c.site=site;
    c.vm=vm(r);c.returned_from_operand=from;c.next_opcode=opcode;
    c.original_causal_return_verified=c.fixed_pair_identity_and_alive_verified=c.no_unit_retired_verified=c.native_contract_verified=true;
    ok(s.owner.cleanup(s.token,c));
}
}
Error scan_enter(Memory m,const std::uint32_t* g,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    cleanup_context(r,g,a,s);need(s.owner.phase()==model::Phase::committed&&s.cleanup_step==1&&s.action_cleanup_step==3&&!s.scan_entered,Error::sequence);
    scan_frame(r,g,s);s.scan_entered=true;out=s;});}
Error scan_finish(Memory m,const std::uint32_t* g,unsigned ret,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    cleanup_context(r,g,a,s);need(s.owner.phase()==model::Phase::committed&&s.cleanup_step==1&&s.scan_entered,Error::sequence);
    scan_frame(r,g,s);need(ret==0x8008b74c&&g[2]==0x6001,Error::frame);s.scan_entered=false;s.cleanup_step=2;out=s;});}
Error pop_enter(Memory m,const std::uint32_t* g,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);const auto operand=r.u(0x8013bf78,4);
    if(operand!=0x80011f51&&operand!=0x80011e95)return;
    State s=out;cleanup_context(r,g,a,s);need(!s.pop_entered,Error::sequence);
    const bool inner=operand==0x80011f51;need(inner?(s.owner.phase()==model::Phase::removal_returned&&s.cleanup_step==3):(s.owner.phase()==model::Phase::inner_returned&&s.cleanup_step==5),Error::sequence);
    exact_vm(r,operand,inner?2u:1u);need(r.u(operand-1)==8&&g[29]==s.outer_sp&&g[31]==0x80069af4,Error::frame);
    s.pop_entered=true;s.pop_operand=operand;out=s;});}
Error pop_finish(Memory m,const std::uint32_t* g,unsigned ret,const Authority& a,State& out)noexcept{return checked([&]{
    if(!out.pop_entered)return;
    Reader r(m);State s=out;cleanup_context(r,g,a,s);
    const bool inner=s.pop_operand==0x80011f51;
    need(g[29]==s.outer_sp&&g[31]==0x80069af4&&ret==g[31]&&g[2]==0xf000,Error::frame);
    exact_vm(r,inner?0x80011e8au:0x80011375u,inner?1u:0u);
    s.pop_entered=false;s.cleanup_step=inner?4u:6u;out=s;});}
Error vm_decoded(Memory m,const std::uint32_t* g,const Authority& a,State& out)noexcept{return checked([&]{Reader r(m);State s=out;
    const auto operand=r.u(0x8013bf78,4);
    const bool action_landmark=operand==0x80011f3bu||operand==0x80011f3eu||operand==0x80011f41u;
    if(action_landmark||s.action_cleanup_step==1||s.action_cleanup_step==2){
        need(s.owner.phase()==model::Phase::committed&&s.cleanup_step==1&&s.action_cleanup_step<3,Error::sequence);
        constexpr unsigned operands[]={0x80011f3b,0x80011f3e,0x80011f41};
        constexpr unsigned opcodes[]={0x88,0x88,0x90},subcodes[]={10,9,4};
        const auto index=s.action_cleanup_step;exact_vm(r,operands[index],2);
        need(r.u(0x8013c13c)==slots[0],Error::identity);
        need(g[29]==s.outer_sp&&g[31]==0x80069af4,Error::frame);
        need(g[2]==operands[index]&&g[3]==opcodes[index]&&r.u(0x8013bf7c,4)==g[3]&&
             r.u(operands[index]-1)==g[3]&&r.u(operands[index])==subcodes[index]&&
             r.u(operands[index]+1)==(index==2?1u:0x11u),Error::script);
        // Existing VM notifications bracket the two original helpers. Advancing
        // this local copy before checking makes the expected header phase exact;
        // any failure leaves the authoritative receipt and owner unchanged.
        ++s.action_cleanup_step;cleanup_context(r,g,a,s);out=s;return;
    }
    const bool landmark=s.cleanup_step==0||s.cleanup_step==2||s.cleanup_step==4||s.cleanup_step==6;
    if(!landmark)return;
    cleanup_context(r,g,a,s);need(g[29]==s.outer_sp&&g[31]==0x80069af4,Error::frame);
    const unsigned operands[]={0x80011ef1,0x80011f49,0x80011e8b,0x80011376};
    const unsigned opcodes[]={0x85,0x89,0x89,0x12};const unsigned index=s.cleanup_step/2;
    exact_vm(r,operands[index],index==3?0u:index==2?1u:2u);
    need(g[2]==operands[index]&&g[3]==opcodes[index]&&r.u(0x8013bf7c,4)==g[3]&&r.u(operands[index]-1)==g[3],Error::script);
    if(index==0)need(s.owner.phase()==model::Phase::committed,Error::sequence);
    else cleanup_emit(r,a,s,index==1?model::CleanupSite::removal_return:index==2?model::CleanupSite::inner_pop:model::CleanupSite::outer_pop,
        index==1?0x80011f47u:index==2?0x80011f51u:0x80011e95u,opcodes[index]);
    ++s.cleanup_step;out=s;});}
}
