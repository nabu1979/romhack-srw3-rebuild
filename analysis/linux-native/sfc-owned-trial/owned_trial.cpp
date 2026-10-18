// SPDX-License-Identifier: MIT
#include "owned_trial.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <cstring>
#include <vector>
namespace srw_owned_trial {
namespace {
constexpr unsigned bytes=0x200000u;
constexpr std::array<unsigned,2> slots{{62,7}}, rows{{22,9}}, weapons{{825,784}}, ws{{1,2}}, hp{{800,900}}, en{{91,80}};
constexpr std::array<unsigned,4> ds{{0x8015a428u,0x801557c0u,0x8015d948u,0x80156278u}};
constexpr std::array<unsigned,2> results{{0x8013c110u,0x8013c108u}};
struct Rejected { Error error; };
void need(bool yes,Error e) { if(!yes)throw Rejected{e}; }
struct Reader {
 Memory m;
 explicit Reader(Memory x):m(x) { need(m.bytes&&m.size==bytes,Error::memory); }
 unsigned offset(unsigned a,unsigned n,unsigned alignment=1) const {
  need(n&&n<=bytes&&a>=0x80000000u&&a<=0x80200000u-n&&a%alignment==0,Error::memory);
  return a-0x80000000u;
 }
 unsigned u(unsigned a,unsigned n=1) const {
  need(n==1||n==2||n==4,Error::memory);unsigned p=offset(a,n,n),v=0;
  for(unsigned k=0;k<n;++k)v|=unsigned(m.bytes[p+k])<<(8*k);
  return v;
 }
 void range(unsigned a,unsigned n,unsigned align=1)const { (void)offset(a,n,align); }
};
owner::Digest digest(const std::vector<unsigned char>& b) {
 const auto h=fixed_exchange::sha256(b);owner::Digest d{};
 auto nib=[](char c){return unsigned(c>='a'?c-'a'+10:c-'0');};
 for(unsigned k=0;k<32;++k)d[k]=static_cast<unsigned char>((nib(h[2*k])<<4)|nib(h[2*k+1]));
 return d;
}
owner::Digest text_digest(const char* s) { return digest(std::vector<unsigned char>(s,s+std::strlen(s))); }
owner::Binding binding() {
 return {text_digest(fixed_exchange::rom_sha256),text_digest(profile),
 text_digest("UI2c8fb04e|224/322/825=135/161=169/51;211/170/784=115/20/178;L4/2;scenario0-role-0100/0;PS1-manual-actions")};
}
void add(Snapshot& s,const Reader& r,unsigned a,unsigned n=1) {
 need(s.count<s.fields.size(),Error::memory);s.fields[s.count++]={a,r.u(a,n),n};
}
Snapshot raw_snapshot(const Reader& r) {
 Snapshot s{};
 const unsigned ptrs[]={0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu};
 unsigned base[5]{};
 for(unsigned k=0;k<5;++k){add(s,r,ptrs[k],4);base[k]=r.u(ptrs[k],4);r.range(base[k],k<3?0x1000u:0x2000u,4);}
 const unsigned ids[2]={224,211},pids[2]={322,170},levels[2]={4,2},words[2]={0x2b161303,0x0f091403};
 for(unsigned a=0;a<2;++a){
  unsigned unit=base[0]+16*slots[a],robot=base[1]+30*rows[a],pilot=base[2]+12*rows[a];
  r.range(unit,16,4);r.range(robot,30,2);r.range(pilot,12,2);
  need(r.u(0x8013bffcu+a)==slots[a]&&r.u(0x8013c0acu+a)==ws[a],Error::raw_profile);
  need(r.u(unit,4)==words[a]&&r.u(unit+8,4)==0xffffu&&(r.u(unit+4)&1u)==0,Error::raw_profile);
  need(r.u(robot,2)==ids[a]&&r.u(robot+16)==rows[a]&&r.u(pilot,2)==pids[a]&&r.u(pilot+2)==levels[a]&&r.u(pilot+9)==100,Error::raw_profile);
  need((r.u(robot+2,2)&0xfe00u)==0&&r.u(robot+4,2)==0&&(r.u(robot+6,2)&1u)==0,Error::raw_profile);
  for(unsigned k=0;k<4;++k)need(r.u(robot+18+k)==0,Error::raw_profile);
  need(r.u(robot+22,2)==hp[a]&&r.u(robot+24,2)==en[a],Error::raw_profile);
  need(((r.u(robot+7+ws[a]/2)>>(ws[a]%2?0:4))&15u)==(a==0?3u:0u),Error::raw_profile);
  unsigned tile=base[3]+64*r.u(unit+1)+r.u(unit);need(r.u(tile)==24,Error::raw_profile);add(s,r,tile);
  for(unsigned k=0;k<16;++k)add(s,r,unit+k);
  for(unsigned k=0;k<30;++k)add(s,r,robot+k);
  for(unsigned k=0;k<12;++k)add(s,r,pilot+k);
  add(s,r,0x8013bffcu+a);add(s,r,0x8013c0acu+a);
  // The complete action resource row is immutable until original HP/resource commit.
  for(unsigned k=0;k<18;++k)add(s,r,base[4]+0x10a+18*slots[a]+k);
 }
 need((r.u(0x80150391u)&15u)==9,Error::raw_profile);add(s,r,0x80150391u);
 need(r.u(base[4]+0x10a+18*7+1)==8,Error::raw_profile);
 for(unsigned k=0;k<4;++k){need(r.u(0x80052818u+4*k,4)==ds[k],Error::raw_profile);r.range(ds[k],0x20,4);add(s,r,0x80052818u+4*k,4);}
 // Fixed prefix overwrites bits0..14, but bit15 survives both directions.
 // Reject it for BOTH records before any packet can be published.
 for(auto p:results){r.range(p,8,4);need((r.u(p,2)&0x8000u)==0,Error::flags);}
 // Pin selected mounts before either actor's prepared buffers exist.
 const unsigned roots[3]={0x80021458u,0x80027e6cu,0x8002bd58u};
 const unsigned tables[3]={0x8002145cu,0x80027e70u,0x8002bd5cu};
 for(unsigned k=0;k<3;++k){need(r.u(roots[k],4)==tables[k],Error::raw_profile);add(s,r,roots[k],4);}
 const unsigned entries[6]={0x800217dcu,0x80028378u,0x8002ca40u,0x800217a8u,0x80028118u,0x8002c99cu};
 const unsigned rels[6]={0x3c00,0x3041,0x3ea0,0x38ee,0x1ecf,0x3c8b};
 for(unsigned k=0;k<6;++k){need(r.u(entries[k],4)==rels[k],Error::raw_profile);add(s,r,entries[k],4);}
 const unsigned mounts[2]={0x80025410u,0x800250ceu};
 for(unsigned a=0;a<2;++a){need(r.u(mounts[a],2)==((ws[a]<<11)|weapons[a])&&(r.u(mounts[a]+2)&0xc0u)==0,Error::raw_profile);add(s,r,mounts[a],2);add(s,r,mounts[a]+2);add(s,r,mounts[a]+3);}
 return s;
}
void unchanged(const Reader& r,const State& s) {
 need(s.stage>=1&&s.stage<=6&&owner::validate(s.owner)==owner::Error::none,Error::state);
 for(unsigned k=0;k<s.raw.count;++k){const auto& f=s.raw.fields[k];need(r.u(f.address,f.width)==f.value,Error::raw_profile);}
}
unsigned caller(const Reader& r,const unsigned* g,const State& s) {
 need(g!=nullptr,Error::memory);unchanged(r,s);
 unsigned c=s.owner.transaction.identity.entry_sp-0x7c0u;
 need(r.u(c+0x7bc,4)==s.owner.transaction.identity.caller_ra,Error::frame);
 for(unsigned k=0;k<4;++k)need(r.u(c+0x778+4*k,4)==ds[k],Error::frame);
 for(unsigned k=0;k<2;++k)need(r.u(c+0x770+4*k,4)==results[k]&&r.u(c+0x788+k)==255,Error::frame);
 return c;
}
void prepared(const Reader& r,unsigned c,unsigned i) {
 // Checked source/pinned tables establish both actors before publication; these
 // late checks assert generated builders still produced that admitted exchange.
 for(unsigned n=0;n<2;++n){unsigned a=n?1-i:i,rob=c+(n?0x380:0x1d0),pil=c+(n?0x710:0x6e0);
  r.range(rob,0x1b0,4);r.range(pil,0x30,4);
  need(r.u(rob+0x16,2)==hp[a],Error::prepared_hp);
  need(r.u(rob+0x1a,2)==hp[a],Error::prepared_max_hp);
  need(r.u(rob+0x18,2)==en[a],Error::prepared_en);
  need(r.u(pil+9)==100,Error::prepared_morale);
  unsigned w=rob+20*ws[a];
  need(r.u(w+0x2c,2)==weapons[a],Error::prepared_weapon);
  need(r.u(w+0x30,2)==(a==0?500u:420u),Error::prepared_power);
  need(((r.u(w+0x32,2)>>8)&1u)==a,Error::prepared_selector);
  need(r.u(w+0x36,2)==0,Error::prepared_en_cost); // Both selected ordinary actions cost zero EN.
  // B8668 copies pinned static weapon byte+2 &0x3f; B86CC..B8714
  // only change the LOW byte at +0x38. This is not the live ammo count,
  // which is separately pinned to 8 in the raw selected resource row.
  need(r.u(w+0x39)==(a==0?1u:0u),Error::prepared_source_byte);
  need(!((r.u(w+0x32,2)&0x200u)&&(r.u(c+(n?0x1d0:0x380)+0x1a4,4)&0x20u)),Error::prepared_exception);
  need(!(r.u(w+0x3e)>=2&&(r.u(c+(n?0x1d0:0x380)+0x1a4,4)&0x80u)),Error::prepared_exception);
 }
}
owner::Digest snapshot_digest(const Snapshot& s) {
 need(s.count<=s.fields.size(),Error::state);
 std::vector<unsigned char>b; b.reserve(s.count*12u);
 for(unsigned k=0;k<s.count;++k)for(unsigned v:{s.fields[k].address,s.fields[k].value,s.fields[k].width})for(unsigned n=0;n<4;++n)b.push_back(static_cast<unsigned char>(v>>(n*8)));
 return digest(b);
}
owner::Digest packet_digest(const std::array<packet::Packet,2>& packets) {
 std::vector<unsigned char>b;
 for(const auto& p:packets){const auto& a=p.arithmetic;
  for(unsigned v:{a.after_defend,unsigned(a.hit_stages_present),a.after_double,
   a.before_hp_cap,a.damage_result,unsigned(a.lethal),a.sfc_reference_flags,p.ps1_flags})
   for(unsigned n=0;n<4;++n)b.push_back(static_cast<unsigned char>(v>>(8*n)));
 }return digest(b);
}
bool same_rng(const resolution::RngState& a,const resolution::RngState& b) {
 return a.words==b.words&&a.byte_pointer==b.byte_pointer;
}
bool same_binding(const owner::Binding& a,const owner::Binding& b) {
 return a.source==b.source&&a.rules==b.rules&&a.mapping==b.mapping;
}
unsigned admitted_value(const State& s,unsigned address,unsigned width) {
 need(s.raw.count<=s.raw.fields.size(),Error::state);
 for(unsigned k=0;k<s.raw.count;++k){const auto& f=s.raw.fields[k];
  if(f.address==address&&f.width==width)return f.value;
 }throw Rejected{Error::commit_identity};
}
void issued_pair(const State& s) {
 need(owner::validate(s.owner)==owner::Error::none&&s.owner.phase==owner::Phase::published_1&&
  s.owner.last_ticket==1&&s.owner.transaction.identity.ticket==1&&same_binding(s.owner.binding,binding()),Error::state);
 need(snapshot_digest(s.raw)==s.owner.transaction.identity.raw_snapshot&&packet_digest(s.packets)==s.packet_seal,Error::commit_identity);
 need(same_rng(s.owner.rng,s.owner.transaction.after),Error::state);
 for(unsigned i=0;i<2;++i){const auto& p=s.packets[i];const auto& original=s.owner.transaction.packets[i];
  owner::Packet checked{owner::PacketKind::resolved_ordinary,original.input,p.resolution};
  need(owner::equal(checked,original)&&!p.arithmetic.lethal&&p.arithmetic.damage_result<hp[1-i]&&
   p.ps1_flags==((i==0?1u:0u)|(p.resolution.hit?2u:0u)|(p.resolution.natural_critical?4u:0u)),Error::commit_result);
 }
}
void commit_script(const Reader& r,const CommitProof& p) {
 need(p.operand==0x80011eefu&&r.u(0x8013bf78u,4)==p.operand&&r.u(p.operand-1)==0x89&&r.u(p.operand)==5&&
  r.u(0x8011de2cu,4)==0x800934f4u&&r.u(0x80122770u,4)==0x8009426cu&&r.u(0x80122774u,4)==0x800957a8u,Error::commit_identity);
 need(p.outer_return==0x80069af4u&&r.u(p.entry_sp+0x10,4)==p.outer_return,Error::frame);
}
void commit_actors(const Reader& r,const State& s,const CommitProof& p,bool finished) {
 const unsigned roots[5]={0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu};
 for(unsigned k=0;k<5;++k)need(p.roots[k]==admitted_value(s,roots[k],4)&&r.u(roots[k],4)==p.roots[k],Error::commit_identity);
 for(unsigned i=0;i<2;++i){
  need(p.units[i]==p.roots[0]+16*slots[i]&&p.robots[i]==p.roots[1]+30*rows[i]&&p.pilots[i]==p.roots[2]+12*rows[i]&&
   p.results[i]==results[i]&&p.descriptors[i]==ds[2*i],Error::commit_identity);
  need(r.u(0x8013bffcu+i)==slots[i]&&r.u(0x8013c0acu+i)==ws[i]&&r.u(p.units[i]+2)==rows[i]&&r.u(p.units[i]+8)==255&&
   r.u(p.robots[i],2)==(i==0?224u:211u)&&r.u(p.robots[i]+16)==rows[i]&&r.u(p.pilots[i],2)==(i==0?322u:170u),Error::commit_identity);
  need(r.u(0x80052818u+8*i,4)==p.descriptors[i],Error::commit_identity);
  need(r.u(p.results[i],2)==s.packets[i].ps1_flags&&r.u(p.results[i]+2,2)==s.packets[i].arithmetic.damage_result,Error::commit_result);
  need(r.u(p.robots[i]+22,2)==hp[i]-(finished?s.packets[1-i].arithmetic.damage_result:0u),Error::commit_endpoint);
  // Named zero-cost inputs, not animated descriptor HP or whole-record equality.
  need(r.u(p.robots[i]+24,2)==en[i]&&r.u(p.descriptors[i]+0x16,2)==0&&
   r.u(p.descriptors[i]+0x18,2)==0&&r.u(p.descriptors[i]+0x1a)==0,Error::commit_endpoint);
  if(finished)need((r.u(p.units[i]+4,4)&0x20000000u)!=0,Error::commit_endpoint);
 }
}
}
Error initialize(State& out,const resolution::RngState& rng) noexcept {
 try {need(out.stage==0&&out.owner.initialization==owner::Initialization::absent,Error::state);State s{};
 need(owner::initialize(s.owner,owner::Profile::external_prepared_two_normal_nonlethal_v1,binding(),rng)==owner::Error::none,Error::owner_rejected);out=s;return Error::none;
 }catch(const Rejected& e){return e.error;}catch(...){return Error::state;}
}
Error admit(Memory memory,const unsigned* g,const Source& src,State& out) noexcept {
 try {Reader r(memory);need(g,Error::memory);need(out.stage==0&&owner::validate(out.owner)==owner::Error::none&&out.owner.phase==owner::Phase::idle&&out.owner.last_ticket==0,Error::state);
  r.range(g[29],4,4);need(g[29]>=0x800009b8u,Error::frame);r.range(g[29]-0x9b8u,0x9bcu,4);r.range(g[31],4,4);
  State s=out;s.raw=raw_snapshot(r);
  std::array<owner::Packet,2> op{};auto rng=s.owner.rng;
  for(unsigned i=0;i<2;++i){
   const auto& a=src.values.actors[i];const auto& d=src.values.actors[1-i];const auto& expected=fixed_exchange::selections[i];
   need(a.selected.ps1_robot==expected.ps1_robot&&a.selected.ps1_pilot==expected.ps1_pilot&&a.selected.ps1_weapon==expected.ps1_weapon&&a.selected.unit_id==expected.unit_id&&a.selected.pilot_id==expected.pilot_id&&a.selected.pilot_alias==expected.pilot_alias&&a.selected.weapon_id==expected.weapon_id&&a.selected.level==expected.level&&a.selected.morale==100,Error::source);
   need(src.capability[i]==0&&src.attributes[i]==(i==0?0x40u:0x120u),Error::source);
   const auto ex=fixed_exchange::detail::exchange(a,d,src.values.tile); // derive, never trust cached core or prepared operands.
   need(ex.core.hit_core==(i==0?99u:86u)&&a.grown.pilot.reaction==(i==0?59u:54u)&&a.unit.limit==(i==0?115u:105u),Error::source_arithmetic);
   srw3::sfc_reference::OrdinaryResult upper{};
   need(srw3::sfc_reference::evaluate_resolved_ordinary({srw3::sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,ex.core.damage_core,hp[1-i],true,false,true},upper)==srw3::sfc_reference::Error::none,Error::source_arithmetic);
   need(!upper.lethal&&upper.damage_result<hp[1-i],Error::nonlethal);
   resolution::Input ri{resolution::Profile::sfc_ordinary_explicit_state_v1,resolution::NeutralEvidence::declared_neutral_fixture,resolution::StatusEncoding::sfc_raw_status_and_flag_words,ex.core.hit_core,a.grown.pilot.reaction,a.unit.limit,d.grown.pilot.reaction,d.unit.limit,0,0,i==0?0x100u:0u,0,0};
   packet::Input input{packet::Profile::explicit_neutral_normal_attack,ri,ex.core.damage_core,hp[1-i],i==0?1u:0u};
   need(packet::evaluate(input,rng,s.packets[i])==packet::Error::none,Error::source_arithmetic);
   need(!s.packets[i].arithmetic.lethal,Error::nonlethal);
   op[i]={owner::PacketKind::resolved_ordinary,ri,s.packets[i].resolution};
  }
  owner::Identity id{1,g[29],g[31],{(slots[0]<<16)|weapons[0],(slots[1]<<16)|weapons[1]},snapshot_digest(s.raw)};
  need(owner::admit(s.owner,id,op)==owner::Error::none,Error::owner_rejected);s.packet_seal=packet_digest(s.packets);s.stage=1;out=s;return Error::none;
 }catch(const Rejected& e){return e.error;}catch(...){return Error::source_arithmetic;}
}
Error evasion(Memory memory,const unsigned* g,State& out) noexcept {
 try {Reader r(memory);unsigned c=caller(r,g,out);need(out.stage==1||out.stage==4,Error::sequence);unsigned i=(out.stage-1)/3;
 need(g[29]==c&&g[31]==0x80094624u&&g[4]==c+0x380&&g[5]==c+0x710&&g[19]==i&&g[20]==1-i,Error::frame);prepared(r,c,i);
 State next=out;++next.stage;out=next;return Error::none;
 }catch(const Rejected&e){return e.error;}catch(...){return Error::state;}
}
Error barrier(Memory memory,const unsigned* g,State& out) noexcept {
 try {Reader r(memory);unsigned c=caller(r,g,out);need(out.stage==2||out.stage==5,Error::sequence);unsigned i=(out.stage-2)/3;
 need(g[29]==c-0x38&&g[31]==0x80094d40u&&r.u(g[29]+0x30,4)==0x800947dcu&&g[20]==i&&g[18]==ds[2*i],Error::frame);
 need(g[4]==c+0x1d0&&g[5]==ws[i]&&g[6]==c+0x10&&g[7]==ws[1-i]&&r.u(g[29]+0x10,4)==0,Error::frame);prepared(r,c,i);
 State next=out;++next.stage;out=next;return Error::none;
 }catch(const Rejected&e){return e.error;}catch(...){return Error::state;}
}
Error prepare_publication(Memory memory,const unsigned* g,const State& s,State& out,Publication& pub) noexcept {
 try {Reader r(memory);unsigned c=caller(r,g,s);need(s.stage==3||s.stage==6,Error::sequence);unsigned i=(s.stage-3)/3,u=c-0x1f8;
 need(g[29]==u&&g[21]==i&&g[23]==1-i&&g[19]==results[i]&&r.u(u+0x1f4,4)==0x80094a00u,Error::frame);
 need(r.u(u+0x1fc,4)==ds[2*(1-i)]&&r.u(u+0x208,4)==c+0x1d0&&r.u(u+0x20c,4)==c+0x6e0&&r.u(u+0x210,4)==c+0x380&&g[30]==c+0x380&&r.u(u+0x214,4)==c+0x710,Error::frame);
 need(r.u(u+0x1c8)==255&&r.u(u+0x218,4)==255,Error::frame);prepared(r,c,i);
 need(r.u(results[i],2)==(i==0?1u:0u),Error::flags);
 for(unsigned k=0;k<4;++k){need(r.u(ds[k]+0x16,2)==0&&r.u(ds[k]+0x18,2)==0&&r.u(ds[k]+0x1a)==0,Error::prepared);}
 State next=s;owner::Packet p{};
 need(owner::publish(next.owner,next.owner.transaction.identity,i,p)==owner::Error::none,Error::owner_rejected);
 need(owner::equal(p,s.owner.transaction.packets[i]),Error::owner_rejected);
 Publication next_pub{results[i],s.packets[i].ps1_flags,s.packets[i].arithmetic.damage_result,i};
 ++next.stage;out=next;pub=next_pub;return Error::none;
 }catch(const Rejected&e){return e.error;}catch(...){return Error::state;}
}
Error commit_enter(Memory memory,const unsigned* g,State& out) noexcept {
 try {Reader r(memory);need(g,Error::memory);need(out.stage==7&&!out.commit.active,Error::sequence);issued_pair(out);
  const auto& id=out.owner.transaction.identity;
  need(g[29]==id.entry_sp&&g[29]>=0x80000208u&&g[31]==0x80093528u&&id.caller_ra==g[31]&&
   g[2]==0x800957a8u&&g[3]==0x80122760u,Error::frame);
  r.range(g[29]-0x208u,0x220u,4);
  CommitProof p{};p.active=true;p.identity=id;p.rng=out.owner.rng;p.entry_sp=g[29];p.return_pc=g[31];p.outer_return=0x80069af4u;p.operand=0x80011eefu;
  for(unsigned k=0;k<8;++k){p.saved[k]=g[16+k];}
  p.saved[8]=g[30];
  const unsigned roots[5]={0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu};
  for(unsigned k=0;k<5;++k)p.roots[k]=admitted_value(out,roots[k],4);
  for(unsigned i=0;i<2;++i){p.units[i]=p.roots[0]+16*slots[i];p.robots[i]=p.roots[1]+30*rows[i];p.pilots[i]=p.roots[2]+12*rows[i];p.results[i]=results[i];p.descriptors[i]=ds[2*i];}
  commit_script(r,p);commit_actors(r,out,p,false);
  State next=out;next.commit=p;next.stage=8;out=next;return Error::none;
 }catch(const Rejected&e){return e.error;}catch(...){return Error::state;}
}
Error commit_finish(Memory memory,const unsigned* g,unsigned latched_return,State& out) noexcept {
 try {Reader r(memory);need(g,Error::memory);need(out.stage==8&&out.commit.active,Error::sequence);issued_pair(out);
  const auto& p=out.commit;
  need(owner::equal(p.identity,out.owner.transaction.identity)&&same_rng(p.rng,out.owner.rng),Error::commit_identity);
  need(g[29]==p.entry_sp&&p.entry_sp==p.identity.entry_sp&&g[31]==p.return_pc&&latched_return==p.return_pc&&p.return_pc==0x80093528u&&g[2]==0x6001,Error::frame);
  r.range(p.entry_sp-0x208u,0x220u,4);
  for(unsigned k=0;k<8;++k)need(g[16+k]==p.saved[k]&&r.u(p.entry_sp-0x28+4*k,4)==p.saved[k],Error::frame);
  need(g[30]==p.saved[8]&&r.u(p.entry_sp-8,4)==p.saved[8]&&r.u(p.entry_sp-4,4)==p.return_pc,Error::frame);
  commit_script(r,p);commit_actors(r,out,p,true);
  State next=out;need(owner::finish(next.owner,p.identity)==owner::Error::none,Error::owner_rejected);
  need(next.owner.phase==owner::Phase::idle&&next.owner.last_ticket==1&&same_rng(next.owner.rng,p.rng)&&same_binding(next.owner.binding,out.owner.binding),Error::state);
  next.commit.active=false;next.stage=9;out=next;return Error::none;
 }catch(const Rejected&e){return e.error;}catch(...){return Error::state;}
}
const char* error_name(Error e) noexcept {
 switch(e){case Error::none:return "none";case Error::memory:return "memory";case Error::source:return "source";case Error::raw_profile:return "raw-profile";case Error::source_arithmetic:return "source-arithmetic";case Error::nonlethal:return "nonlethal";case Error::state:return "state";case Error::sequence:return "sequence";case Error::frame:return "frame";case Error::prepared:return "prepared";case Error::flags:return "flags";case Error::owner_rejected:return "owner";
 case Error::prepared_hp:return "prepared-hp";case Error::prepared_max_hp:return "prepared-max-hp";case Error::prepared_en:return "prepared-en";case Error::prepared_morale:return "prepared-morale";case Error::prepared_weapon:return "prepared-weapon";case Error::prepared_power:return "prepared-power";case Error::prepared_selector:return "prepared-selector";case Error::prepared_en_cost:return "prepared-en-cost";case Error::prepared_source_byte:return "prepared-source-byte";case Error::prepared_exception:return "prepared-exception";
 case Error::commit_identity:return "commit-identity";case Error::commit_result:return "commit-result";case Error::commit_endpoint:return "commit-endpoint";}return "unknown";
}
}
