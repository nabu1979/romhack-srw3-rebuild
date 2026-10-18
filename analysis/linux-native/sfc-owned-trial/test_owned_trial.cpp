// SPDX-License-Identifier: MIT
// Self-authored synthetic memory and scalar fixtures; no source game bytes.
#include "owned_trial.hpp"
#include "backend_ranges.hpp"
#include <algorithm>
#include <cstring>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace srw_owned_trial;
namespace {
unsigned checks=0;
void check(bool b,const char* why){++checks;if(!b)throw std::runtime_error(why);}
template<class T> bool same(const T&a,const T&b){return std::memcmp(&a,&b,sizeof(T))==0;}
constexpr unsigned c=0x801fe840u,entry=c+0x7c0,ra=0x80093528u;
constexpr unsigned slots[2]={62,7},rows[2]={22,9},hp[2]={800,900},en[2]={91,80},ws[2]={1,2},weapons[2]={825,784};
constexpr unsigned ds[4]={0x8015a428u,0x801557c0u,0x8015d948u,0x80156278u};
struct Fixture {
 std::vector<unsigned char> ram=std::vector<unsigned char>(0x200000,0);
 std::array<unsigned,32> g{};Source source{};State state{};
 void put(unsigned a,unsigned v,unsigned n=1){check(a>=0x80000000u&&a-0x80000000u<=ram.size()-n,"fixture bounds");for(unsigned k=0;k<n;++k)ram[a-0x80000000u+k]=static_cast<unsigned char>(v>>(8*k));}
 Memory memory()const{return {ram.data(),static_cast<unsigned>(ram.size())};}
 explicit Fixture(unsigned mode=0){
  g[29]=entry;g[31]=ra;
  const unsigned roots[5]={0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu};
  const unsigned bases[5]={0x80010000u,0x80040000u,0x80050000u,0x80060000u,0x80070000u};
  for(unsigned k=0;k<5;++k)put(roots[k],bases[k],4);
  const unsigned ids[2]={224,211},pids[2]={322,170},words[2]={0x2b161303u,0x0f091403u};
  for(unsigned a=0;a<2;++a){unsigned unit=bases[0]+16*slots[a],robot=bases[1]+30*rows[a],pilot=bases[2]+12*rows[a];
   put(0x8013bffcu+a,slots[a]);put(0x8013c0acu+a,ws[a]);put(unit,words[a],4);put(unit+8,65535,4);
   put(robot,ids[a],2);put(robot+16,rows[a]);put(robot+22,hp[a],2);put(robot+24,en[a],2);put(robot+7+ws[a]/2,a==0?3u:0u);
   put(pilot,pids[a],2);put(pilot+2,a==0?4u:2u);put(pilot+9,100);put(bases[3]+64*(19+a)+3,24);
   source.values.actors[a].selected=fixed_exchange::selections[a];source.values.actors[a].weapon_percent=100;source.values.actors[a].size_percent=100;
  }
  put(0x80150391u,0x29);put(bases[4]+0x10a+18*7+1,8);
  for(unsigned k=0;k<4;++k)put(0x80052818u+4*k,ds[k],4);
  const unsigned roots2[3]={0x80021458u,0x80027e6cu,0x8002bd58u},values[3]={0x8002145cu,0x80027e70u,0x8002bd5cu};
  for(unsigned k=0;k<3;++k)put(roots2[k],values[k],4);
  const unsigned entries[6]={0x800217dcu,0x80028378u,0x8002ca40u,0x800217a8u,0x80028118u,0x8002c99cu},rels[6]={0x3c00,0x3041,0x3ea0,0x38ee,0x1ecf,0x3c8b};
  for(unsigned k=0;k<6;++k)put(entries[k],rels[k],4);
  put(0x80025410u,0xb39,2);put(0x800250ceu,0x1310,2);
  source.values.actors[0].grown.pilot={17,34,61,59,160};source.values.actors[1].grown.pilot={16,33,54,54,165};
  source.values.actors[0].unit={8,115};source.values.actors[1].unit={10,105};
  source.values.actors[0].weapon={35,130};source.values.actors[1].weapon={42,120};
  source.values.actors[0].joint_percent=95;source.values.actors[1].joint_percent=90;source.values.tile={100,100};source.attributes={0x40,0x120};
  resolution::RngState rng{};
  if(mode==0)rng.words[10]=rng.words[12]=100;
  else if(mode==2)rng.words[9]=rng.words[10]=99;
  check(initialize(state,rng)==Error::none,"init");
 }
 void admitted(){check(admit(memory(),g.data(),source,state)==Error::none,"admit");}
 void prep(unsigned i){
  put(c+0x7bc,ra,4);for(unsigned k=0;k<4;++k){put(c+0x778+4*k,ds[k],4);for(unsigned off=0x16;off<0x1c;++off)put(ds[k]+off,0);}
  put(c+0x770,0x8013c110u,4);put(c+0x774,0x8013c108u,4);put(c+0x788,255);put(c+0x789,255);
  for(unsigned n=0;n<2;++n){unsigned a=n?1-i:i,rob=c+(n?0x380:0x1d0),pil=c+(n?0x710:0x6e0),w=rob+20*ws[a];
   // Clear both full buffers before rebuilding direction-swapped mock operands.
   for(unsigned off=0;off<0x1b0;++off)put(rob+off,0);
   put(rob+0x16,hp[a],2);put(rob+0x1a,hp[a],2);put(rob+0x18,en[a],2);put(pil+9,100);
   put(w+0x2c,weapons[a],2);put(w+0x30,a==0?500u:420u,2);put(w+0x32,a<<8,2);put(w+0x39,a==0?1u:0u);
  }
 }
 void at_e(unsigned i){prep(i);g[29]=c;g[31]=0x80094624u;g[4]=c+0x380;g[5]=c+0x710;g[19]=i;g[20]=1-i;}
 void at_b(unsigned i){g[29]=c-0x38;g[31]=0x80094d40u;g[4]=c+0x1d0;g[5]=ws[i];g[6]=c+0x10;g[7]=ws[1-i];g[20]=i;g[18]=ds[2*i];put(g[29]+0x30,0x800947dcu,4);put(g[29]+0x10,0,4);}
 void at_p(unsigned i){unsigned u=c-0x1f8;g[29]=u;g[21]=i;g[23]=1-i;g[19]=i==0?0x8013c110u:0x8013c108u;g[30]=c+0x380;
  put(u+0x1f4,0x80094a00u,4);put(u+0x1fc,ds[2*(1-i)],4);put(u+0x208,c+0x1d0,4);put(u+0x20c,c+0x6e0,4);put(u+0x210,c+0x380,4);put(u+0x214,c+0x710,4);put(u+0x218,255,4);put(u+0x1c8,255);put(g[19],i==0?1u:0u,2);
 }
 void to_p(unsigned i){at_e(i);check(evasion(memory(),g.data(),state)==Error::none,"evasion");at_b(i);check(barrier(memory(),g.data(),state)==Error::none,"barrier");at_p(i);}
 void at_commit(){g[29]=entry;g[31]=ra;g[2]=0x800957a8u;g[3]=0x80122760u;
  put(entry+0x10,0x80069af4u,4);put(0x8013bf78u,0x80011eefu,4);put(0x80011eeeu,0x0589,2);
  put(0x8011de2cu,0x800934f4u,4);put(0x80122770u,0x8009426cu,4);put(0x80122774u,0x800957a8u,4);
  for(unsigned k=0;k<8;++k)g[16+k]=0x13570000u+k;
  g[30]=0x24681234u;
 }
 void model_commit_tail(){const auto& p=state.commit;
  for(unsigned i=0;i<2;++i){put(p.robots[i]+22,hp[i]-state.packets[1-i].arithmetic.damage_result,2);put(p.units[i]+4,0x20001234u,4);}
  for(unsigned k=0;k<8;++k){g[16+k]=p.saved[k];put(entry-0x28+4*k,p.saved[k],4);}
  g[30]=p.saved[8];put(entry-8,p.saved[8],4);put(entry-4,ra,4);g[29]=entry;g[31]=ra;g[2]=0x6001;
 }
};
void reject_admit(Fixture f){const auto ram=f.ram;const auto g=f.g;const auto s=f.state;check(admit(f.memory(),f.g.data(),f.source,f.state)!=Error::none,"must reject admit");check(f.ram==ram&&f.g==g&&same(f.state,s),"admit atomicity");}
void reject_hook(Fixture f,unsigned hook,Error expected=Error::none){const auto ram=f.ram;const auto g=f.g;const auto s=f.state;State next{};Publication p{55,66,77,88};const auto old=next;const auto po=p;
 Error e=hook==0?evasion(f.memory(),f.g.data(),f.state):hook==1?barrier(f.memory(),f.g.data(),f.state):prepare_publication(f.memory(),f.g.data(),f.state,next,p);
 check(e!=Error::none,"must reject hook");if(expected!=Error::none)check(e==expected,"specific rejection reason");check(f.ram==ram&&f.g==g&&same(f.state,s)&&same(next,old)&&same(p,po),"hook atomicity");}
void lifecycle(unsigned mode){Fixture f(mode);auto rng=f.state.owner.rng;const auto entry_ram=f.ram;const auto entry_g=f.g;f.admitted();check(f.ram==entry_ram&&f.g==entry_g,"admit input immutable");check(same(rng,f.state.owner.rng),"admit RNG immutable");
 const unsigned expected[3][2]={{325,357},{650,714},{0,0}};
 for(unsigned i=0;i<2;++i){f.to_p(i);const auto ram=f.ram;const auto g=f.g;State next{};Publication p{};check(prepare_publication(f.memory(),f.g.data(),f.state,next,p)==Error::none,"publish");check(f.ram==ram&&f.g==g,"publish input immutable");check(p.direction==i&&p.damage==expected[mode][i],"expected final");check((p.flags&8u)==0,"nonlethal");check(f.state.packets[i].resolution.critical_threshold== (mode==2?std::optional<unsigned>{}:std::optional<unsigned>{i==0?3u:1u}),"critical raw0100 threshold");
  const auto candidate=f.state.owner.transaction.after;check(same(next.owner.rng,candidate),"whole pair RNG committed");f.state=next;
  // Model only the three prescribed stores; originals own HP/resources.
  f.put(p.result_address,p.flags,2);f.put(p.result_address+4,p.damage,2);f.put(p.result_address+2,p.damage,2);
 }
 check(f.state.stage==7&&f.state.owner.phase==owner::Phase::published_1,"issued pair phase");reject_hook(f,2);reject_admit(f);
 f.at_commit();const auto before_ram=f.ram;const auto before_g=f.g;const auto before_owner=f.state.owner;
 check(commit_enter(f.memory(),f.g.data(),f.state)==Error::none,"commit entry");
 check(f.state.stage==8&&f.state.commit.active&&owner::equal(f.state.owner,before_owner)&&f.ram==before_ram&&f.g==before_g,"entry host-only");
 f.model_commit_tail();const auto tail_ram=f.ram;const auto tail_g=f.g;const auto committed_rng=f.state.owner.rng;
 check(commit_finish(f.memory(),f.g.data(),ra,f.state)==Error::none,"commit tail");
 check(f.state.stage==9&&!f.state.commit.active&&f.state.owner.phase==owner::Phase::idle&&f.state.owner.last_ticket==1,"single-use terminal");
 check(f.ram==tail_ram&&f.g==tail_g&&same(f.state.owner.rng,committed_rng),"finish guest/RNG immutable");
 check(f.state.owner.binding.source==before_owner.binding.source&&f.state.owner.binding.rules==before_owner.binding.rules&&f.state.owner.binding.mapping==before_owner.binding.mapping,"finish binding retained");
 check(owner::equal(f.state.owner.transaction.identity,owner::Identity{}),"finish transaction cleared");reject_admit(f);
}
Fixture issued(){Fixture f;f.admitted();for(unsigned i=0;i<2;++i){f.to_p(i);State next{};Publication p{};check(prepare_publication(f.memory(),f.g.data(),f.state,next,p)==Error::none,"issued fixture");f.state=next;f.put(p.result_address,p.flags,2);f.put(p.result_address+2,p.damage,2);f.put(p.result_address+4,p.damage,2);}f.at_commit();return f;}
void reject_commit(Fixture f,bool tail,unsigned target=ra){const auto ram=f.ram;const auto g=f.g;const auto s=f.state;
 check((tail?commit_finish(f.memory(),f.g.data(),target,f.state):commit_enter(f.memory(),f.g.data(),f.state))!=Error::none,"must reject commit hook");
 check(f.ram==ram&&f.g==g&&same(f.state,s),"commit rejection atomicity");}
void commit_rejections(){
 auto base=issued();reject_commit(base,true);
 for(unsigned reg:{29u,31u,2u,3u}){auto x=base;x.g[reg]++;reject_commit(x,false);}
 for(unsigned addr:{entry+0x10,0x8013bf78u,0x8011de2cu,0x80122770u,0x80122774u}){auto x=base;x.put(addr,0,4);reject_commit(x,false);}
 for(unsigned addr:{0x80011eeeu,0x80011eefu,0x8013bffcu,0x8013bffdu,0x8013c0acu,0x8013c0adu}){auto x=base;x.put(addr,0);reject_commit(x,false);}
 for(unsigned addr:{0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu}){auto x=base;x.put(addr,0x800a0000u,4);reject_commit(x,false);}
 for(unsigned i=0;i<2;++i){
  for(unsigned addr:{0x80010000u+16*slots[i]+2,0x80010000u+16*slots[i]+8,0x80040000u+30*rows[i],0x80040000u+30*rows[i]+16,0x80050000u+12*rows[i]}){auto x=base;x.put(addr,0);reject_commit(x,false);}
  for(unsigned off:{0u,2u}){auto x=base;x.put((i?0x8013c108u:0x8013c110u)+off,999,2);reject_commit(x,false);}
  auto x=base;x.state.packets[i].arithmetic.damage_result++;reject_commit(x,false);
 }
 for(unsigned stage:{0u,1u,3u,6u,8u,9u}){auto x=base;x.state.stage=stage;reject_commit(x,false);}
 {auto x=base;x.state.owner.last_ticket++;reject_commit(x,false);x=base;x.state.owner.transaction.identity.caller_ra++;reject_commit(x,false);x=base;x.state.owner.binding.rules[0]^=1;reject_commit(x,false);}
 check(commit_enter(base.memory(),base.g.data(),base.state)==Error::none,"enter for rejection fixtures");
 reject_commit(base,false);reject_commit(base,true); // No guest-tail effects: not complete.
 auto before=base.state;check(base.state.stage==8&&owner::equal(base.state.owner,before.owner),"interrupted stage remains active");
 base.model_commit_tail();
 for(unsigned reg:{29u,31u,2u,16u,17u,18u,19u,20u,21u,22u,23u,30u}){auto x=base;x.g[reg]++;reject_commit(x,true);}
 reject_commit(base,true,ra+4);
 for(unsigned addr:{entry-4,entry-8,entry-0x28,entry+0x10,0x8013bf78u}){auto x=base;x.put(addr,0,4);reject_commit(x,true);}
 for(unsigned i=0;i<2;++i){auto x=base;x.put(x.state.commit.robots[i]+22,hp[i],2);reject_commit(x,true);
  x=base;x.put(x.state.commit.units[i]+4,0,4);reject_commit(x,true);
  x=base;x.put(x.state.commit.results[i]+2,0xffff,2);reject_commit(x,true);
  x=base;x.state.commit.robots[i]+=30;reject_commit(x,true);
 }
 {auto x=base;x.state.commit.identity.ticket++;reject_commit(x,true);x=base;x.state.commit.rng.words[0]^=1;reject_commit(x,true);x=base;x.state.commit.active=false;reject_commit(x,true);}
 check(commit_finish(base.memory(),base.g.data(),ra,base.state)==Error::none,"valid tail after all rejections");
 reject_commit(base,true);reject_commit(base,false);reject_admit(base);
}
void rejections(){
 for(unsigned result:{0x8013c110u,0x8013c108u}){Fixture f;f.put(result,0x8000,2);reject_admit(f);}
 {Fixture f;f.put(0x8013c110u,0x7fff,2);f.put(0x8013c108u,0x7fff,2);f.admitted();}
 Fixture b;b.admitted();b.at_e(0);
 // Every admitted raw sample is protected against subsequent drift.
 for(unsigned k=0;k<b.state.raw.count;++k){auto f=b;const auto x=f.state.raw.fields[k];f.put(x.address,x.value^1u,x.width);reject_hook(f,0);}
 for(unsigned ptr:{0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu})for(unsigned value:{0u,0x7ffffffcu,0x80000001u,0x801ffffcu,0x80200000u,0xa0010000u,0xffffffffu}){Fixture f;f.put(ptr,value,4);reject_admit(f);}
 for(unsigned value:{0u,0x800009b4u,entry+1,0x80200000u,0xa01ff000u,0xffffffffu}){Fixture f;f.g[29]=value;reject_admit(f);}
 for(unsigned a=0;a<2;++a){
  for(unsigned value:{0xfbu,0xfcu,0xfdu,0xfeu,0xffu}){Fixture f;f.put(0x8013c0acu+a,value);reject_admit(f);}
  Fixture f;f.source.capability[a]=4;reject_admit(f);f=Fixture{};f.source.attributes[a]|=0x10;reject_admit(f);f=Fixture{};f.source.values.actors[a].selected.level++;reject_admit(f);
  f=Fixture{};f.source.values.actors[a].weapon.power_tens=255;reject_admit(f);f=Fixture{};f.source.values.actors[a].grown.pilot.reaction++;reject_admit(f);
 }
 for(unsigned reg:{29u,31u,4u,5u,19u,20u}){auto f=b;f.g[reg]++;reject_hook(f,0);}
 for(unsigned n=0;n<2;++n){
  auto x=b;unsigned rob=c+(n?0x380:0x1d0),other=c+(n?0x1d0:0x380),a=n;
  x.put(rob+20*ws[a]+0x32,(a<<8)|0x200u,2);x.put(other+0x1a4,0x20,4);reject_hook(x,0);
  x=b;x.put(rob+20*ws[a]+0x3e,2);x.put(other+0x1a4,0x80,4);reject_hook(x,0);
  // Remaining ammo stays 8 in the raw row; effective +0x39 is source data.
  x=b;x.put(rob+20*ws[a]+0x39,8);reject_hook(x,0,Error::prepared_source_byte);
  x=b;x.put(rob+20*ws[a]+0x36,1,2);reject_hook(x,0,Error::prepared_en_cost);
 }
 for(unsigned off:{0x16u,0x18u,0x1au})for(unsigned rob:{c+0x1d0,c+0x380}){auto f=b;f.put(rob+off,1,2);reject_hook(f,0);}
 auto f=b;check(evasion(f.memory(),f.g.data(),f.state)==Error::none,"E0");reject_hook(f,0);f.at_b(0);auto barrier_base=f;
 for(unsigned reg:{29u,31u,4u,5u,6u,7u,18u,20u}){auto x=barrier_base;x.g[reg]++;reject_hook(x,1);}
 for(unsigned addr:{c-0x38+0x30,c-0x38+0x10}){auto x=barrier_base;x.put(addr,1,4);reject_hook(x,1);}
 check(barrier(f.memory(),f.g.data(),f.state)==Error::none,"B0");reject_hook(f,1);f.at_p(0);auto publish_base=f;
 for(unsigned reg:{29u,21u,23u,19u,30u}){auto x=publish_base;x.g[reg]++;reject_hook(x,2);}
 for(unsigned off:{0x1f4u,0x1fcu,0x208u,0x20cu,0x210u,0x214u,0x218u}){auto x=publish_base;x.put(c-0x1f8+off,0xffffffffu,4);reject_hook(x,2);}
 for(unsigned flags:{0u,2u,3u,4u,5u,8u,0x100u,0xffffu}){auto x=publish_base;x.put(x.g[19],flags,2);reject_hook(x,2);}
 auto x=publish_base;x.put(c-0x1f8+0x1f4,0x800974d8u,4);reject_hook(x,2);
 x=publish_base;x.g[21]=1;x.g[23]=0;reject_hook(x,2);
 for(unsigned descriptor:ds)for(unsigned off=0x16;off<=0x1a;++off){x=publish_base;x.put(descriptor+off,1);reject_hook(x,2);}
 // Bad second direction/source must leave the first local packet unpublished.
 Fixture second;second.source.values.actors[1].weapon.power_tens=256;reject_admit(second);
 auto state=second.state;check(admit({nullptr,0x200000},second.g.data(),second.source,second.state)==Error::memory&&same(state,second.state),"null memory");
 check(admit(second.memory(),nullptr,second.source,second.state)==Error::memory&&same(state,second.state),"null GPR");
}
void all_pointers(){for(unsigned ptr=0;ptr<128;ptr+=2){Fixture f;resolution::RngState rng{};for(unsigned k=0;k<64;++k)rng.words[k]=static_cast<unsigned short>(k*997u+ptr);rng.byte_pointer=ptr;f.state=State{};check(initialize(f.state,rng)==Error::none,"pointer init");f.admitted();check(same(f.state.owner.rng,rng),"pointer local RNG");unsigned draws=0;for(unsigned i=0;i<2;++i){const auto& p=f.state.packets[i];draws+=p.resolution.draw_count;check(p.arithmetic.damage_result<hp[1-i],"all draws nonlethal");if(p.resolution.hit)check(p.resolution.critical_threshold==(i==0?3u:1u),"all threshold");}check(draws>=2&&draws<=4,"draw count");}}
void backend_ranges(){
 check(native_range_count==21,"complete native range table");
 check(!forced_native_overlap(0,0),"inactive forced span");
 for(unsigned k=0;k<2*native_range_count;k+=2){
  unsigned lo=native_ranges[k],hi=lo+native_ranges[k+1];
  check(forced_native_overlap(lo,lo+1),"forced overlap range start");
  check(forced_native_overlap(hi-1,hi),"forced overlap range last byte");
  check(forced_native_overlap(lo,hi),"forced overlap full range");
  if(k>=8){ // The first four caller ranges intentionally abut each other.
   check(!forced_native_overlap(lo-1,lo),"forced span immediately before range");
   check(!forced_native_overlap(hi,hi+1),"forced span immediately after range");
  }
 }
 // Explicit endpoints of the nested weapon functions omitted by the old gate.
 for(unsigned p:{0xb81a4u,0xb84b7u,0xb84b8u,0xb8887u})
  check(forced_native_overlap(p,p+1),"nested weapon builder protected");
 // Independent scalar list from the read-only generated CPS-call-closure review.
 constexpr unsigned closure[]={0x697bc,28,0x697f8,44,0x69824,8,0x7d9cc,152,
  0xb21e4,72,0xb2270,32,0xb3d48,192,0xb3e08,128,0xb3e90,2080,0xb46c0,188,
  0xb627c,3180,0xb6ee8,436,0xb709c,148,0xb81a4,788,0xb84b8,976,
  0xb8a14,72,0xb8a5c,52,0xb8a90,52,0xb8ac4,56,0xb8afc,52,0xb8b30,56,
  0xb8b68,52,0xb8b9c,72,0xb8be4,52,0xb8c18,96,0xba528,68};
 for(unsigned k=0;k<52;k+=2){bool contained=false;
  for(unsigned j=0;j<2*native_range_count;j+=2)
   contained|=closure[k]>=native_ranges[j]&&closure[k]+closure[k+1]<=native_ranges[j]+native_ranges[j+1];
  check(contained,"complete transitive builder function extent");
 }
 constexpr unsigned commit_closure[]={0x934f4,0x44,0x79fc4,0x10c,0x7cc54,0xd4,0x7cea4,0x36c,0x7d210,0x1cc,0xb61d4,0xa8};
 for(unsigned k=0;k<12;k+=2){bool contained=false;
  for(unsigned j=0;j<2*native_range_count;j+=2)contained|=commit_closure[k]>=native_ranges[j]&&commit_closure[k]+commit_closure[k+1]<=native_ranges[j]+native_ranges[j+1];
  check(contained,"commit dependency full extent");
 }
}
}
int main(){try {for(unsigned mode=0;mode<3;++mode)lifecycle(mode);rejections();all_pointers();backend_ranges();commit_rejections();std::cout<<"PASS "<<checks<<" synthetic checks; no game execution\n";return 0;}catch(const std::exception&e){std::cerr<<"FAIL after "<<checks<<": "<<e.what()<<'\n';return 1;}}
