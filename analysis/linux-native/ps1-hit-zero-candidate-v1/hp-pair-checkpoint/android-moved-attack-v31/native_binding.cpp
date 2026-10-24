#include "player_callers.h"
#include "native_binding.h"
#include "native_notifications.h"
#include "sha256.h"
#include <limits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace srw3::native_binding {
namespace {
inline bool b9_callback_core_sources(Memory m) noexcept {
 if(!m.bytes||m.size!=0x200000u)return false;
 struct Pin{unsigned a,n;const char* h;};
 constexpr Pin pins[]={
 {0x80122e38u,0x4u,"6f17d5e19ebade81b8328b9cb171edcc9cfe03296d5216afe97c9fb316a064a5"},
 {0x800cacdcu,0x44u,"15ce1e80530315a1e43c37bfe25a59fbef744c996ed8181f6bd30a00cf327e50"},
 {0x800cad98u,0x278u,"2de930a577f93c631d5b45eb479bcefe0d524b73d5e4df51e2ddbc52865f1cc6"},
 {0x800b2130u,0x68u,"7fb32d5227fa67f8626edab855edb9f47a19062710358d4cee8f03948aa2c6fd"},
 {0x800697bcu,0x1cu,"d20f3f2451d809f502ab20d073998826edd54109c4ca7b263efa85018ced3dc6"},
 {0x800162ccu,0x4u,"0dc3db75eb597bc89398bd4841496133191bd1a641956d45e0bb869027be9d94"},
 {0x80016358u,0x4u,"de6d696c194fb883fd153e435f68d0283ebcf1a28c46cba524df6a8c0807084a"},
 {0x8001637cu,0x3u,"8bcc6220290cad5e0a445ec1c2dd2312ad450a3bb61129d22530d3209331c5c8"},
 {0x800162e0u,0x4u,"1e961d39d2d491783110598fc80a534e6557a7bd594b93185bcffcbcaf24fb09"},
 {0x800163b3u,0x23u,"e7cf9c91f85624b00844a0a60c553f4d7f544cbb073f8040ffff54a79d88c49c"},
 {0x80016503u,0x28u,"834cb854bb251c0431d8bca70c60f6151010fd8d9c6fad7f0fe3cfef522a11ec"},
 {0x8011dd50u,0x4u,"f1035c0a9c1e0dddf664a1ce25fe2448de5f87dbaec951c009f7cf703de15af5"},
 {0x8011e054u,0x4u,"26d817b125674d980745c9b0f579db8f821026eff35d450406cdf80bb01761f4"},
 {0x8006b608u,0x1d0u,"ac45e02960968bf73e922201e19834705b6b8d855fc1b473f3d4af2a413f6dc9"},
 };
 for(auto p:pins)if(!hash_equal(m.bytes+p.a-0x80000000u,p.n,p.h))return false;
 return true;
}
constexpr std::uint32_t gp=0x8013bcf0u, operand=0x8013bf78u, depth=0x8013bf98u, stack=0x80150d08u;
constexpr auto maximum=std::numeric_limits<std::uint64_t>::max();
struct Read {
 Memory m; bool ok;
 explicit Read(Memory x):m(x),ok(x.bytes&&x.size==0x200000u){}
 bool range(std::uint32_t a,unsigned n) noexcept {
  if(!ok||!n||n>0x200000u||a<0x80000000u||a>0x80200000u-n){ok=false;return false;}return true;
 }
 std::uint32_t u(std::uint32_t a,unsigned n=4) noexcept {
  if((n!=1&&n!=2&&n!=4)||!range(a,n)){ok=false;return 0;}
  std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(m.bytes[a-0x80000000u+i])<<(8*i);return v;
 }
};
bool full(const Proof& p) noexcept{return p.native&&p.fixed_scripts&&p.fixed_tables&&p.serialized;}
std::array<std::uint32_t,9> saved(const std::uint32_t* g) noexcept {
 std::array<std::uint32_t,9> r{};if(g){for(unsigned i=0;i<8;++i)r[i]=g[16+i];r[8]=g[30];}return r;
}
bool interactive(std::uint32_t op,std::uint32_t sub) noexcept {
 return op==0x52u||(op==0x51u&&sub!=0)||(op==0x70u&&sub==5);
}
}
const char* failure_name(Failure f) noexcept {
 switch(f){
#define F(x) case Failure::x:return #x
 F(none);F(source_wait);F(source_epoch);F(source_environment);F(source_fixed_code);
 F(source_sticky);F(source_dirty_range);F(source_native_range);F(source_bios_variant);
 F(source_small_script);F(source_small_table);F(source_current_script);F(source_stack_script);
 F(source_dynamic_script);F(source_unspecified);F(frame_invalid);F(epoch_invalid);F(counter_exhausted);
 F(packet_sequence);F(vm_gp);F(dispatch_unpaired);F(dispatch_frame);F(dispatch_stack);
 F(dispatch_interactive);F(calc_admission);F(machine_dispatch);F(return_frame);
 F(return_stack);F(return_base_depth);F(return_base_prefix);F(return_push_depth);
 F(return_push_slot);F(return_value);F(return_e8_target);F(return_pop_depth);
 F(return_pop_operand);F(return_pop_clear);F(return_e7_resume);F(return_preserved_prefix);
 F(return_depth);F(shared_scope_dispatch);F(shared_scope_return);F(machine_return);F(commit_frame);F(event_unknown);F(branch_view);
 F(branch_decision);F(exit_receipt);F(exit_watch_context);F(reentrant);F(root_reset);F(timeline_change);
#undef F
 }return "invalid_enum";
}
void Binding::record_failure(Failure f) noexcept {
 if(failure_armed_&&token_failure_==Failure::none&&f!=Failure::none&&f!=Failure::source_wait)token_failure_=f;
}
void Binding::bump(Counter c) noexcept {if(counts_[c]!=maximum)++counts_[c];}
bool Binding::increment(std::uint64_t& n) noexcept {if(n>=maximum-1){disabled_=true;record_failure(Failure::counter_exhausted);cancel();return false;}++n;return true;}
void Binding::cancel(Failure reason) noexcept { cancel_observation(reason,false); }
void Binding::cancel_observation(Failure reason,bool preserve_terminal) noexcept {
 record_failure(reason);
 if(preserve_terminal)input_.suspend_observation_preserving_exit();else input_.invalidate();
 branch_.cancel();pending_=started_=exit_watch_=false;token_={};call_={};decode_={};e8_frames_={};b9_active_=b9_seen_=b9_replay_pending_=b9_second_=b9_join_pending_=false;b9_lease_={};shared_=Shared::none;bump(cancelled);
}
void Binding::diagnose_shared_rejection(const Frame& f,const char* site) noexcept {
 const char* enabled=std::getenv("PSX_SRW_NATIVE_SKIP_AUDIT");
 if(!enabled||std::strcmp(enabled,"1")!=0||!token_.serial)return;
 const std::array<std::uint64_t,3> identity{token_.timeline.epoch,token_.timeline.root,token_.serial};
 if(identity==diagnosed_shared_token_)return;
 diagnosed_shared_token_=identity;
 const auto& c=call_;const auto b=branch_.status();
 auto at=[&](unsigned i){return i<c.stack.size()?c.stack[i]:0u;};
 // Diagnostic-only mirror. Set bits identify failed capture conditions.
 // No shared state transitions, guest writes, or instruction bytes are logged.
 std::uint64_t capture_fail=0;unsigned bit=0;
 auto require=[&](bool ok){if(!ok)capture_fail|=std::uint64_t(1)<<bit;++bit;};
 Read diagnostic_read(f.memory);
 require(!b9_lease_.operand);require(!b9_seen_);require(!b9_active_);
 require(started_);require(!exit_watch_);require(shared_==Shared::dynamic);
 require(b.phase==native_no_animation::Phase::shared_continuation);
 require(b9_base_known());require(c.depth==token_.depth+2);require(c.opcode==0xb9u);
 require(c.sub==2);require(c.target==0x800cacdcu);
 require(active_scripts(f)==LiveScript::external);require(full(f.proof));
 require(at(token_.depth+0)==0x80011e6eu);require(at(token_.depth+1)==0x8001702eu);
 require(c.operand>0x80000000u&&c.operand<=0x801ffff8u);
 require(!(c.operand-1<0x80054800u&&c.operand+6>=0x80010000u));
 require(!f.proof.components||f.proof.current==LiveScript::external);
 require(diagnostic_read.range(c.operand-1,8));
 require(diagnostic_read.u(c.operand-1,1)==0xb9u);
 require(diagnostic_read.u(c.operand,1)==2u);
 require(b9_callback_core_sources(f.memory));require(diagnostic_read.ok);
 const auto in=input_.snapshot();
 require(c.occurrence&&c.occurrence<=occurrence_); // lease construction checks
 require(counts_[confirmed]&&counts_[calculation]);
 require(token_.confirmed_owner);require(in.locked&&in.token.confirmed_owner);
 require(in.phase==ps1_input::Phase::confirmed&&in.token.serial==token_.serial);
 require(in.token.timeline.epoch==epoch_&&in.token.timeline.root==root_&&token_.timeline.epoch==epoch_&&token_.timeline.root==root_);
 bool prefix_same=true;for(unsigned i=0;i<token_.depth&&i<token_.prefix.size();++i)if(at(i)!=token_.prefix[i])prefix_same=false;
 require(prefix_same);
 unsigned shared_clause=0;
 if(b9_join_pending_ && !(shared_==Shared::dynamic&&c.operand==b9_context().join&&c.depth==token_.depth+2&&b9_base_known()&&at(token_.depth+0)==0x80011e6eu&&at(token_.depth+1)==0x8001702eu))shared_clause=1;
 else if(b9_replay_pending_ && !(shared_==Shared::dynamic&&c.opcode==0xb9u&&c.operand==b9_context().operand&&c.sub==2&&c.target==0x800cacdcu&&c.depth==token_.depth+2&&b9_base_known()&&at(token_.depth+0)==0x80011e6eu&&at(token_.depth+1)==0x8001702eu))shared_clause=2;
 else if(c.operand==0x80011eefu&&shared_!=Shared::done)shared_clause=3;
 else if(shared_==Shared::none||shared_==Shared::done){
  if(c.operand==0x80011e6au&&(shared_!=Shared::none||!started_||exit_watch_||b.phase!=native_no_animation::Phase::shared_continuation||active_scripts(f)!=LiveScript::pinned||c.opcode!=6||c.target!=0x80069e40u||c.depth!=token_.depth))shared_clause=4;
 }else if(shared_==Shared::dynamic){
  if(b9_active_&&(c.depth<token_.depth+3||at(token_.depth+2)!=(b9_second_?b9_context().b_return:b9_context().a_return)||battle_e7()))shared_clause=5;
  else if(c.opcode==0xb9u&&c.operand==b9_context().operand&&!b9_lease_valid(f.memory))shared_clause=6;
  else if(!(c.depth>=token_.depth+2&&at(token_.depth)==0x80011e6eu&&at(token_.depth+1)==0x8001702eu&&!(c.opcode==0x89u&&(c.sub==4||c.sub==5))))shared_clause=7;
 }else if(active_scripts(f)!=LiveScript::pinned||c.depth!=token_.depth+1||at(token_.depth)!=0x80011e6eu)shared_clause=8;
 else switch(shared_){
 case Shared::enter:if(!(c.operand==0x80017027u&&c.opcode==0xeeu&&c.sub==0x17u&&c.target==0x800be3e8u))shared_clause=9;break;
 case Shared::select:if(!(c.operand==0x80017029u&&c.opcode==0xe8u&&c.wide_sub==0xff0cu&&c.target==0x800c02a8u))shared_clause=10;break;
 case Shared::push:if(!(shared_e8()&&c.target==0x800c02a8u))shared_clause=11;break;
 case Shared::restore:if(!(c.operand==0x8001702fu&&c.opcode==0xeeu&&c.sub==0x18u&&c.target==0x800be3e8u))shared_clause=12;break;
 case Shared::flag:if(!(c.operand==0x80017031u&&c.opcode==0x11u&&c.sub==0&&c.target==0x8006a21cu))shared_clause=13;break;
 case Shared::pop:if(!(c.operand==0x80017033u&&c.opcode==8&&c.target==0x80069f18u))shared_clause=14;break;
 default:shared_clause=15;break;
 }
 std::fprintf(stderr,"[srw-shared-reject] site=%s capture_fail_mask=%llx shared_fail_clause=%u shared_fail_mask=%x epoch=%llu root=%llu token=%llu occurrence=%llu opcode=%02x operand=%08x sub=%x target=%08x wide_sub=%x indirect_target=%08x profile=%u base_depth=%u call_depth=%u shared=%u machine_phase=%u live=%u current_proof=%u full=%u corepins=%u base_slot=%08x next_slot=%08x callback_slot=%08x dialogue_slot=%08x b9_operand=%08x active=%u seen=%u sealed=%u second=%u replay=%u join=%u\n",
  site,static_cast<unsigned long long>(capture_fail),shared_clause,shared_clause?(1u<<(shared_clause-1)):0u,static_cast<unsigned long long>(identity[0]),static_cast<unsigned long long>(identity[1]),static_cast<unsigned long long>(identity[2]),static_cast<unsigned long long>(c.occurrence),
  c.opcode,c.operand,c.sub,c.target,c.wide_sub,c.indirect_target,unsigned(token_.profile),token_.depth,c.depth,unsigned(shared_),unsigned(b.phase),unsigned(active_scripts(f)),unsigned(f.proof.current),unsigned(full(f.proof)),unsigned(b9_callback_core_sources(f.memory)),
  at(token_.depth),at(token_.depth+1),at(token_.depth+2),at(token_.depth+3),b9_lease_.operand,unsigned(b9_active_),unsigned(b9_seen_),unsigned(b9_lease_.sealed),unsigned(b9_second_),unsigned(b9_replay_pending_),unsigned(b9_join_pending_));
 std::fflush(stderr);
}
namespace {
bool prompt_audit_enabled() noexcept {
 const auto* value=std::getenv("PSX_SRW_NATIVE_SKIP_AUDIT");
 return value&&std::strcmp(value,"1")==0;
}
}
Binding::PromptObservation Binding::observe_prompt(const Frame& f,std::uint32_t target) const noexcept {
 PromptObservation o;Read r(f.memory);if(!f.g||!r.ok)return o;
 const auto in=input_.snapshot();o.epoch=epoch_;o.root=root_;o.occurrence=occurrence_;
 if(const auto* e=input_.exited())o.exit_occurrence=e->exit_occurrence;
 o.phase=unsigned(in.phase);o.profile=unsigned(in.profile);o.live=unsigned(f.proof.live);
 o.current=unsigned(f.proof.current);o.active=unsigned(active_scripts(f));o.full=unsigned(full(f.proof));
 o.forwarded=in.phase!=ps1_input::Phase::await_next_prompt||active_scripts(f)==LiveScript::pinned;
 o.operand=r.u(operand);o.opcode=r.u(gp+0x28c);o.sub=r.u(o.operand,1);o.target=target;o.depth=r.u(depth);
 for(unsigned i=0;i<6;++i)o.prefix[i]=r.u(stack+4*i);
 o.menu=r.u(0x8013c12cu,1);o.menu10=r.u(0x80156172u,1);o.menu11=r.u(0x80156173u,1);o.busy=r.u(0x80152660u,1);
 auto mask=[&](bool player){
  unsigned m=0;auto need=[&](bool ok,unsigned bit){if(!ok)m|=1u<<bit;};
  need(o.operand==(player?0x80011dcbu:0x80011d56u),0);
  need(o.opcode==(player?0x52u:0x51u),1);need(o.sub==(player?0u:1u),2);
  need(target==(player?0x8006b608u:0x8006a5ccu),3);need(o.depth==(player?1u:6u),4);
  need((player?native_route::known_player_return(o.prefix[0]):o.prefix[5]==0x800173b1u),5);
  bool script=player ? (r.u(0x80011dcau,1)==0x52&&r.u(0x80011dcbu,1)==0&&r.u(0x80011dccu,1)==0&&r.u(0x80011dcdu,1)==0x10&&r.u(0x8011e054u)==0x8006b64cu&&r.u(0x80011dceu,2)==0x2d&&r.u(0x80011dd0u,2)==4&&r.u(0x80011dd2u,2)==0xfff5)
   : (r.u(0x80011d55u,1)==0x51&&r.u(0x80011d56u,1)==1&&r.u(0x80011d57u,1)==0&&r.u(0x8011e028u)==0x8006a72cu);
  need(script,6);need(o.menu==(player?10u:11u),7);need((player?o.menu10:o.menu11)==0,8);need(o.busy==0,9);
  need(r.ok,10);return m;
 };
 o.player_fail=mask(true);o.enemy_fail=mask(false);o.valid=r.ok;return o;
}
void Binding::diagnose_prompt_dispatch(const Frame& f,std::uint32_t target) noexcept {
 if(prompt_audit_enabled())last_prompt_observation_=observe_prompt(f,target);
}
void Binding::diagnose_prompt_square(const Frame& f,bool accepted,bool player) noexcept {
 if(!prompt_audit_enabled())return;
 Read r(f.memory);const bool square=r.u(0x801557e4u,2)==0x80&&r.u(0x801557f4u,2)==0x80&&r.ok;
 const bool edge=square&&!diagnostic_square_;diagnostic_square_=square;if(!edge)return;
 const auto now=observe_prompt(f,call_.target);const auto in=input_.snapshot();
 std::fprintf(stderr,"[srw-prompt-observation] accepted=%u hook=%s phase=%u locked=%u armed=%u token=%llu",unsigned(accepted),player?"player52":"enemy51",unsigned(in.phase),unsigned(in.locked),unsigned(in.armed),static_cast<unsigned long long>(in.token.serial));
 auto print=[](const char* label,const PromptObservation& o){
  const bool known=o.operand==0x80011dcbu||o.operand==0x80011d56u;
  std::fprintf(stderr," %s={valid:%u,kind:%s,epoch:%llu,root:%llu,occ:%llu,exit:%llu,phase:%u,profile:%u,forwarded:%u,full:%u,live:%u,current:%u,active:%u,operand:%08x,op:%02x,sub:%x,target:%08x,depth:%u,prefix:%08x/%08x/%08x/%08x/%08x/%08x,menu:%u,m10:%u,m11:%u,busy:%u,player_fail:%x,enemy_fail:%x}",label,unsigned(o.valid),known?"known_prompt_address":"notbattleprompt",static_cast<unsigned long long>(o.epoch),static_cast<unsigned long long>(o.root),static_cast<unsigned long long>(o.occurrence),static_cast<unsigned long long>(o.exit_occurrence),o.phase,o.profile,unsigned(o.forwarded),o.full,o.live,o.current,o.active,o.operand,o.opcode,o.sub,o.target,o.depth,o.prefix[0],o.prefix[1],o.prefix[2],o.prefix[3],o.prefix[4],o.prefix[5],o.menu,o.menu10,o.menu11,o.busy,o.player_fail,o.enemy_fail);
 };print("dispatch",last_prompt_observation_);print("current",now);std::fputc('\n',stderr);std::fflush(stderr);
}
void Binding::fail(Counter c,Failure f) noexcept {
 // Only source observation rejection outside any live battle may retain a
 // historical exit. Sequence/reentry/reset failures remain fail-closed.
 const bool terminal_source = c==source_reject && !tracked() && !exit_watch_ &&
     f!=Failure::epoch_invalid && input_.snapshot().phase==ps1_input::Phase::await_next_prompt;
 record_failure(f);bump(c);cancel_observation(Failure::none,terminal_source);
}
LiveScript Binding::active_scripts(const Frame& f) const noexcept {
 const auto& p=f.proof;
 if(!p.components)return p.live; // Legacy synthetic facts cannot claim opaque qualification.
 Read r(f.memory);const auto d=r.u(depth),a=r.u(operand);
 if(p.return_count!=d||d>32)return LiveScript::invalid;
 bool enemy=false;
 auto valid_address=[](std::uint32_t v){return v>0x80000000u&&v<0x80200000u;};
 auto equal_prefix=[&](const std::array<std::uint32_t,6>& prefix,unsigned n){
  for(unsigned i=0;i<n;++i)if(!valid_address(prefix[i])||r.u(stack+4*i)!=prefix[i])return false;
  return r.ok;
 };
 if(has_token()&&token_.profile==ps1_input::Profile::enemy51&&token_.depth==6&&token_.prefix[5]==0x800173b1u){
  enemy=d>=6&&equal_prefix(token_.prefix,6);
  // Source validation precedes Adapter's exact outer-pop receipt. Carry only
  // the already owned return pair across depth6->5, then end this battle.
  if(!enemy&&exit_watch_&&d==5&&a==0x800173b1u&&call_.valid&&call_.opcode==8&&
     call_.operand==0x80011e95u&&call_.depth==6&&f.g&&f.g[2]==0xf000u&&
     f.g[29]==call_.sp&&f.g[31]==0x80069af4u)enemy=equal_prefix(token_.prefix,5);
 }else{
  const auto in=input_.snapshot();
  if(in.profile==ps1_input::Profile::enemy51&&d==6){
   if(in.locked&&in.token.profile==ps1_input::Profile::enemy51&&in.token.depth==6&&
      in.token.timeline.epoch==epoch_&&in.token.timeline.root==root_&&in.token.prefix[5]==0x800173b1u)
    enemy=equal_prefix(in.token.prefix,6);
   if(!enemy&&in.phase==ps1_input::Phase::prompt&&call_.valid&&call_.depth==6&&call_.stack[5]==0x800173b1u){
    enemy=true;for(unsigned i=0;i<6;++i)if(!valid_address(call_.stack[i])||r.u(stack+4*i)!=call_.stack[i])enemy=false;
   }
  }
  // Only a known fresh prompt candidate can introduce a new opaque prefix.
  // Adapter still independently proves menu/script/frame and captures all6.
  if(!enemy&&!has_token()&&d==6&&a==0x80011d56u&&r.u(gp+0x28c)==0x51u&&
     r.u(a,1)==1&&r.u(stack+20)==0x800173b1u&&r.u(gp+0x43c,1)==11&&
     f.g&&f.g[28]==gp&&f.g[31]==0x80069af4u&&f.g[2]==0x8006a5ccu){
   enemy=true;for(unsigned i=0;i<6;++i)if(!valid_address(r.u(stack+4*i)))enemy=false;
  }
 }
 if(!enemy||!r.ok)return p.live;
 // These five addresses are retained identity, not executable-source claims.
 // Current and every actually active return body retain their own provenance.
 auto result=p.current;
 if(result==LiveScript::not_checked)return LiveScript::invalid;
 for(unsigned i=5;i<d;++i){
  const auto x=p.returns[i];
  if(x==LiveScript::invalid||x==LiveScript::not_checked)return LiveScript::invalid;
  if(x==LiveScript::external&&result!=LiveScript::invalid)result=LiveScript::external;
 }
 return result;
}
bool Binding::passive_animation() const noexcept {
 return started_&&!exit_watch_&&branch_.status().phase==native_no_animation::Phase::passive_animation;
}
bool Binding::sync(const Frame& f) noexcept {
 if(disabled_)return false;
 if(!f.epoch||f.epoch==maximum||f.epoch<epoch_){disabled_=true;fail(source_reject,Failure::epoch_invalid);return false;}
 if(f.epoch!=epoch_){
  record_failure(Failure::timeline_change);failure_armed_=false;cancel();epoch_=f.epoch;root_=1;generation_=occurrence_=0;
  input_.reset({epoch_,root_});
  if(!branch_.on_timeline(epoch_)){disabled_=true;return false;}bump(timeline_change);
 }
 if(b9_lease_.operand&&!b9_lease_valid(f.memory)){fail(source_reject,Failure::source_small_script);return false;}
 if(!full(f.proof)){fail(source_reject,f.proof.failure==Failure::none?Failure::source_unspecified:f.proof.failure);return false;}
 const auto active=active_scripts(f);
 if(active==LiveScript::invalid||
    (active==LiveScript::external&&!pending_&&!shared_external(f)&&!passive_animation()&&!exit_watch_&&input_.snapshot().phase!=ps1_input::Phase::await_next_prompt)){
  fail(source_reject,f.proof.failure==Failure::none?Failure::source_unspecified:f.proof.failure);return false;
 }
 if(!f.g||f.g[0]||!f.memory.bytes||f.memory.size!=0x200000u){fail(source_reject,Failure::frame_invalid);return false;}
 return true;
}
ps1_input::View Binding::input_view(const Frame& f,std::uint32_t site) const noexcept {
 return {f.g,f.memory,{epoch_,root_},{f.proof.native&&f.proof.fixed_tables,f.proof.fixed_scripts,f.proof.serialized,full(f.proof)},call_.occurrence,site};
}
bool Binding::tracked() const noexcept {return pending_||started_;}
bool Binding::has_token() const noexcept {return tracked()||exit_watch_;}
bool Binding::exit_owned(const Frame& f) const noexcept {
 if(!exit_watch_||!token_.confirmed_owner||(token_.depth!=1&&token_.depth!=6))return false;
 const auto in=input_.snapshot();
 if(!in.locked||in.phase!=ps1_input::Phase::confirmed||in.token.serial!=token_.serial||
    in.token.timeline.epoch!=epoch_||in.token.timeline.root!=root_)return false;
 Read r(f.memory);const auto d=r.u(depth);
 if(d<token_.depth||d>32)return false;
 for(unsigned i=0;i<token_.depth;++i)if(r.u(stack+4*i)!=token_.prefix[i])return false;
 return r.ok;
}
bool Binding::b9_base_known() const noexcept {
 return (token_.profile==ps1_input::Profile::player52&&token_.depth==1)||
        (token_.profile==ps1_input::Profile::enemy51&&token_.depth==6);
}
Binding::B9Addresses Binding::b9_context() const noexcept {
 const auto a=b9_lease_.operand;return a?B9Addresses{a,a-1,a+7,a+8}:B9Addresses{};
}
bool Binding::b9_lease_valid(Memory memory) const noexcept {
 const auto& l=b9_lease_;const auto in=input_.snapshot();
 if(!l.operand||!memory.bytes||memory.bytes!=l.memory||memory.size!=0x200000u||
    l.operand<=0x80000000u||l.operand>0x801ffff8u||
    l.epoch!=epoch_||l.root!=root_||l.token!=token_.serial||!l.occurrence||l.occurrence>occurrence_||
    l.confirmed!=counts_[confirmed]||l.calculation!=counts_[calculation]||!l.confirmed||!l.calculation||
    !token_.confirmed_owner||!b9_base_known()||!in.locked||!in.token.confirmed_owner||
    in.phase!=ps1_input::Phase::confirmed||in.token.serial!=l.token||
    in.token.timeline.epoch!=l.epoch||in.token.timeline.root!=l.root||
    token_.timeline.epoch!=l.epoch||token_.timeline.root!=l.root||
    l.prefix[token_.depth+0]!=0x80011e6eu||l.prefix[token_.depth+1]!=0x8001702eu||!b9_callback_core_sources(memory))return false;
 for(unsigned i=0;i<token_.depth;++i)if(l.prefix[i]!=token_.prefix[i])return false;
 for(unsigned i=0;i<8;++i)if(memory.bytes[l.operand-1-0x80000000u+i]!=l.bytes[i])return false;
 return true;
}
bool Binding::b9_capture(const Frame& f) noexcept {
 const auto& c=call_;Read r(f.memory);
 if(b9_lease_.operand||b9_seen_||b9_active_||!started_||exit_watch_||shared_!=Shared::dynamic||
    branch_.status().phase!=native_no_animation::Phase::shared_continuation||
    !b9_base_known()||c.depth!=token_.depth+2||c.opcode!=0xb9u||c.sub!=2||c.target!=0x800cacdcu||
    active_scripts(f)!=LiveScript::external||!full(f.proof)||
    c.stack[token_.depth+0]!=0x80011e6eu||c.stack[token_.depth+1]!=0x8001702eu||
    c.operand<=0x80000000u||c.operand>0x801ffff8u||
    (c.operand-1<0x80054800u&&c.operand+6>=0x80010000u)||
    (f.proof.components&&f.proof.current!=LiveScript::external)||!r.range(c.operand-1,8)||r.u(c.operand-1,1)!=0xb9u||r.u(c.operand,1)!=2u||!b9_callback_core_sources(f.memory))return false;
 B9Lease l;l.memory=f.memory.bytes;l.operand=c.operand;l.epoch=epoch_;l.root=root_;l.token=token_.serial;
 l.occurrence=c.occurrence;l.confirmed=counts_[confirmed];l.calculation=counts_[calculation];
 for(unsigned i=0;i<8;++i)l.bytes[i]=r.u(c.operand-1+i,1);
 for(unsigned i=0;i<token_.depth+2;++i)l.prefix[i]=c.stack[i];
 if(!r.ok)return false;
 b9_lease_=l;
 if(!b9_lease_valid(f.memory)){b9_lease_={};return false;}return true;
}
bool Binding::b9_push(const Frame& f) const noexcept {
 return !b9_lease_.sealed&&b9_lease_valid(f.memory)&&b9_lease_.occurrence==call_.occurrence&&!b9_active_&&!b9_seen_&&started_&&!exit_watch_&&shared_==Shared::dynamic&&
  branch_.status().phase==native_no_animation::Phase::shared_continuation&&
  b9_base_known()&&call_.depth==token_.depth+2&&call_.opcode==0xb9u&&call_.operand==b9_context().operand&&
  call_.sub==2&&call_.target==0x800cacdcu&&call_.stack[token_.depth+0]==0x80011e6eu&&call_.stack[token_.depth+1]==0x8001702eu&&b9_lease_valid(f.memory);
}
bool Binding::b9_dialogue(const Frame& f) const noexcept {
 const auto& c=call_;const auto in=input_.snapshot();Read r(f.memory);
 return b9_active_&&b9_second_&&!b9_replay_pending_&&!b9_join_pending_&&started_&&!exit_watch_&&
  shared_==Shared::dynamic&&branch_.status().phase==native_no_animation::Phase::shared_continuation&&
  b9_base_known()&&c.depth==token_.depth+4&&c.opcode==0x52u&&c.operand==0x80016519u&&c.sub==0&&c.target==0x8006b608u&&
  c.stack[token_.depth+0]==0x80011e6eu&&c.stack[token_.depth+1]==0x8001702eu&&c.stack[token_.depth+2]==b9_context().b_return&&c.stack[token_.depth+3]==0x800163c5u&&
  in.locked&&in.phase==ps1_input::Phase::confirmed&&in.token.serial==token_.serial&&
  in.token.timeline.epoch==epoch_&&in.token.timeline.root==root_&&r.u(0x8011e054u)==0x8006b64cu&&r.ok&&b9_lease_valid(f.memory);
}
bool Binding::battle_e8() const noexcept {
 return ((pending_&&call_.operand==0x80017010u&&call_.wide_sub==0xfff5u)||shared_e8())&&
  call_.opcode==0xe8u&&call_.target==0x800c02a8u&&
  call_.indirect_target>=0x80000000u&&call_.indirect_target<0x80200000u;
}
bool Binding::battle_e7() const noexcept {
 return (pending_||(started_&&!exit_watch_&&shared_==Shared::dynamic))&&call_.opcode==0xe7u&&call_.sub==3u&&
  call_.target==0x800c1f00u&&call_.subhandler==0x800c21a4u&&
  call_.depth>token_.depth&&call_.depth<=32&&e8_frames_[call_.depth-1]&&
  call_.stack[call_.depth-1]==(pending_?0x80017012u:0x8001702eu);
}
bool Binding::shared_e8() const noexcept {
 return started_&&!exit_watch_&&shared_==Shared::push&&
  branch_.status().phase==native_no_animation::Phase::shared_continuation&&
  call_.opcode==0xe8u&&call_.operand==0x8001702cu&&call_.wide_sub==0xfff6u&&
  call_.depth==token_.depth+1&&call_.stack[token_.depth]==0x80011e6eu;
}
bool Binding::shared_external(const Frame& f) const noexcept {
 if(!started_||exit_watch_||branch_.status().phase!=native_no_animation::Phase::shared_continuation)return false;
 if(shared_!=Shared::dynamic&&!(shared_==Shared::push&&call_.valid&&shared_e8()))return false;
 Read r(f.memory);const auto d=r.u(depth);
 return d>=token_.depth+2&&d<=32&&r.u(stack+4*token_.depth)==0x80011e6eu&&
  r.u(stack+4*(token_.depth+1))==0x8001702eu&&r.ok;
}
bool Binding::shared_dispatch(const Frame& f) noexcept {
 const auto& c=call_;
 if(b9_join_pending_ && !(shared_==Shared::dynamic&&c.operand==b9_context().join&&c.depth==token_.depth+2&&b9_base_known()&&c.stack[token_.depth+0]==0x80011e6eu&&c.stack[token_.depth+1]==0x8001702eu))return false;
 if(b9_replay_pending_ && !(shared_==Shared::dynamic&&c.opcode==0xb9u&&c.operand==b9_context().operand&&c.sub==2&&c.target==0x800cacdcu&&c.depth==token_.depth+2&&b9_base_known()&&c.stack[token_.depth+0]==0x80011e6eu&&c.stack[token_.depth+1]==0x8001702eu))return false;
 if(c.operand==0x80011eefu&&shared_!=Shared::done)return false;
 if(shared_==Shared::none||shared_==Shared::done){
  if(c.operand!=0x80011e6au)return true;
  if(shared_!=Shared::none||!started_||exit_watch_||branch_.status().phase!=native_no_animation::Phase::shared_continuation||
     active_scripts(f)!=LiveScript::pinned||c.opcode!=6||c.target!=0x80069e40u||c.depth!=token_.depth)return false;
  shared_=Shared::opening;return true;
 }
 if(shared_==Shared::dynamic){
  if(b9_active_ && (c.depth<token_.depth+3||c.stack[token_.depth+2]!=(b9_second_?b9_context().b_return:b9_context().a_return)||battle_e7()))return false;
  if(c.opcode==0xb9u&&c.operand==b9_context().operand && !b9_lease_valid(f.memory))return false;
  return c.depth>=token_.depth+2&&c.stack[token_.depth]==0x80011e6eu&&c.stack[token_.depth+1]==0x8001702eu&&
   !(c.opcode==0x89u&&(c.sub==4||c.sub==5));
 }
 if(active_scripts(f)!=LiveScript::pinned||c.depth!=token_.depth+1||c.stack[token_.depth]!=0x80011e6eu)return false;
 switch(shared_){
 case Shared::enter:return c.operand==0x80017027u&&c.opcode==0xeeu&&c.sub==0x17u&&c.target==0x800be3e8u;
 case Shared::select:return c.operand==0x80017029u&&c.opcode==0xe8u&&c.wide_sub==0xff0cu&&c.target==0x800c02a8u;
 case Shared::push:return shared_e8()&&c.target==0x800c02a8u;
 case Shared::restore:return c.operand==0x8001702fu&&c.opcode==0xeeu&&c.sub==0x18u&&c.target==0x800be3e8u;
 case Shared::flag:return c.operand==0x80017031u&&c.opcode==0x11u&&c.sub==0&&c.target==0x8006a21cu;
 case Shared::pop:return c.operand==0x80017033u&&c.opcode==8&&c.target==0x80069f18u;
 default:return false;
 }
}
bool Binding::shared_return(const Frame& f) const noexcept {
 if(shared_==Shared::none||shared_==Shared::done)return true;
 Read r(f.memory);const auto d=r.u(depth),a=r.u(operand),v=f.g[2];
 const bool pinned=active_scripts(f)==LiveScript::pinned;
 if(shared_==Shared::opening)return pinned&&d==token_.depth+1&&a==0x80017026u&&v==0xf000u&&r.u(stack+4*token_.depth)==0x80011e6eu&&r.ok;
 if(shared_==Shared::push)return shared_e8()&&d==token_.depth+2&&a==call_.indirect_target&&v==0xf000u&&r.ok;
 if(shared_==Shared::dynamic){
  if(battle_e7())return pinned&&d==token_.depth+1&&a==0x8001702eu&&r.u(stack+4*token_.depth)==0x80011e6eu&&r.ok;
  return d>=token_.depth+2&&d<=32&&r.u(stack+4*token_.depth)==0x80011e6eu&&r.u(stack+4*(token_.depth+1))==0x8001702eu&&r.ok;
 }
 if(shared_==Shared::pop)return pinned&&d==token_.depth&&a==0x80011e6eu&&v==0xf000u&&r.ok;
 return pinned&&d==token_.depth+1&&r.u(stack+4*token_.depth)==0x80011e6eu&&
  a==call_.operand&&v==(shared_==Shared::select?0x6002u:0x6001u)&&r.ok;
}
void Binding::shared_returned() noexcept {
 switch(shared_){
 case Shared::opening:shared_=Shared::enter;break;
 case Shared::enter:shared_=Shared::select;break;
 case Shared::select:shared_=Shared::push;break;
 case Shared::push:shared_=Shared::dynamic;break;
 case Shared::dynamic:if(battle_e7())shared_=Shared::restore;break;
 case Shared::restore:shared_=Shared::flag;break;
 case Shared::flag:shared_=Shared::pop;break;
 case Shared::pop:shared_=Shared::done;break;
 default:break;
 }
}
Failure Binding::stack_failure(const Frame& f,unsigned floor,bool returning) const noexcept {
 Read r(f.memory);auto d=r.u(depth);
 if(!tracked()||floor!=token_.depth||!floor||floor>6||d>32||d<floor)return Failure::return_base_depth;
 for(unsigned i=0;i<floor;++i)if(r.u(stack+4*i)!=token_.prefix[i])return Failure::return_base_prefix;
 // Passive original animation owns only the retained base prefix. Its nested
 // script mutations are not skip-route E8/E7 contracts. Native call pairing,
 // SP and saved registers remain authenticated by note()/branch_view().
 if(returning&&passive_animation())return r.ok?Failure::none:Failure::return_stack;
 if(returning){
  if(call_.opcode==0x52u&&call_.operand==0x80016519u){
   if(!b9_dialogue(f)||d!=token_.depth+4||r.u(operand)!=call_.operand)return Failure::return_depth;
   if(f.g[2]<0x5003u||f.g[2]>0x500fu||!(f.g[2]&1u))return Failure::return_value;
  }
  unsigned preserved=call_.depth;
  const bool e8=battle_e8(),e7=battle_e7();
  if(b9_active_){
   if(call_.depth<token_.depth+3||call_.stack[token_.depth+2]!=(b9_second_?b9_context().b_return:b9_context().a_return))return Failure::return_base_prefix;
   if(d<token_.depth+3 && !(call_.opcode==8&&call_.operand==(b9_second_?0x800163d5u:0x8001637fu)&&call_.target==0x80069f18u&&call_.depth==token_.depth+3&&d==token_.depth+2))return Failure::return_pop_depth;
   if(d>=token_.depth+3&&r.u(stack+4*(token_.depth+2))!=(b9_second_?b9_context().b_return:b9_context().a_return))return Failure::return_preserved_prefix;
  }
  const bool b9=call_.opcode==0xb9u&&b9_lease_.operand&&call_.operand==b9_context().operand;
  if(b9_replay_pending_){
   if(!b9||call_.depth!=token_.depth+2)return Failure::return_depth;
   const bool terminal=d==token_.depth+2&&r.u(operand)==call_.operand&&f.g[2]==0x6007u;
   const bool second=d==token_.depth+3&&r.u(stack+4*(token_.depth+2))==b9_context().b_return&&r.u(operand)==0x800163b3u&&f.g[2]==0x6000u;
   if(!terminal&&!second)return Failure::return_depth;
   for(unsigned i=0;i<token_.depth+2;++i)if(r.u(stack+4*i)!=call_.stack[i])return Failure::return_preserved_prefix;
   return r.ok?Failure::none:Failure::return_stack;
  }
  if(b9 && d!=call_.depth){
   if(!b9_push(f)||d!=token_.depth+3||r.u(stack+4*(token_.depth+2))!=b9_context().a_return||r.u(operand)!=0x8001637cu||f.g[2]!=0x6000u)return Failure::return_depth;
   for(unsigned i=0;i<token_.depth+2;++i)if(r.u(stack+4*i)!=call_.stack[i])return Failure::return_preserved_prefix;
   return r.ok?Failure::none:Failure::return_stack;
  }
  if(b9&&(f.g[2]!=0x6007u||r.u(operand)!=call_.operand))return Failure::return_depth; // 6000 callback must have pushed

  if(call_.opcode==5||call_.opcode==6||call_.opcode==7||e8){
   const auto width=e8?2u:call_.opcode==5?2u:call_.opcode==6?4u:1u;
   if(d!=call_.depth+1)return Failure::return_push_depth;
   if(r.u(stack+4*call_.depth)!=call_.operand+width)return Failure::return_push_slot;
   if(f.g[2]!=0xf000u)return Failure::return_value;
   if(e8&&r.u(operand)!=call_.indirect_target)return Failure::return_e8_target;
  }else if(call_.opcode==8||e7){
   if(!call_.depth||d+1!=call_.depth)return Failure::return_pop_depth;
   if(r.u(operand)!=call_.stack[call_.depth-1])return Failure::return_pop_operand;
   if(f.g[2]!=0xf000u)return Failure::return_value;
   if(e7&&r.u(stack+4*d)!=0)return Failure::return_pop_clear;
   if(e7&&r.u(0x80156488u)!=call_.operand)return Failure::return_e7_resume;
   preserved=d;
  }else if(d!=call_.depth)return Failure::return_depth;
  for(unsigned i=0;i<preserved;++i)if(r.u(stack+4*i)!=call_.stack[i])return Failure::return_preserved_prefix;
 }
 return r.ok?Failure::none:Failure::return_stack;
}
void Binding::returned_stack() noexcept {

 // Called only after the full native return/frame and stack checks pass.
 if(battle_e8()&&call_.depth<32)e8_frames_[call_.depth]=true;
 else if((call_.opcode==8||battle_e7())&&call_.depth&&call_.depth<=32)e8_frames_[call_.depth-1]=false;
}
native_no_animation::View Binding::branch_view(const Frame& f,std::uint32_t site,bool& ok) const noexcept {
 using namespace native_no_animation;
 Read r(f.memory);View v;
 v.context={epoch_,token_.serial,token_.serial,root_};
 v.source={epoch_,f.proof.native&&f.proof.fixed_tables,f.proof.native,f.proof.native&&f.proof.fixed_scripts&&f.proof.fixed_tables,f.proof.native};
 v.occurrence=call_.occurrence;v.site=site;
 if(!f.g){ok=false;return v;}
 v.zero=f.g[0];v.gp=f.g[28];v.sp=f.g[29];v.ra=f.g[31];v.v0=f.g[2];v.saved=saved(f.g);
 v.operand=r.u(operand);v.opcode=r.u(gp+0x28c);v.depth=r.u(depth);
 for(unsigned i=0;i<token_.depth&&i<6;++i)v.prefix[i]=r.u(stack+4*i);
 if(v.depth>token_.depth)v.return_slot=r.u(stack+4*token_.depth);
 v.subcommand=call_.sub;v.dispatcher=call_.target;
 if(v.opcode==0x89u&&v.subcommand<15)v.subhandler=r.u(0x80122760u+4*v.subcommand);
 else if(v.opcode==0xd0u&&v.subcommand<4)v.subhandler=r.u(0x80122b60u+4*v.subcommand);
 else if(v.opcode==0x52u&&v.subcommand==0)v.subhandler=r.u(0x8011e054u);
 if(v.opcode==0xd0u&&v.subcommand==2)v.flag_id=r.u(call_.operand+1,2);
 for(unsigned i=0;i<16;++i)v.publication[i]=static_cast<unsigned char>(r.u(0x8013c108u+i,1));
 if(site==0x800b9efcu||site==0x800957a8u||site==0x80095da4u){
  v.saved_ra_16=r.u(v.sp+16);if(site==0x800b9efcu)v.saved_ra_40=r.u(v.sp+40);
 }
 v.authenticated=full(f.proof)&&call_.valid&&stack_owned(f,token_.depth,false)&&r.ok;
 v.original_return_verified=site==0x80069af4u&&v.authenticated&&
  v.sp==call_.sp&&v.ra==0x80069af4u&&v.saved==call_.saved&&stack_owned(f,token_.depth,true);
 ok=r.ok;return v;
}
bool Binding::begin_branch(const Frame& f) noexcept {
 using namespace native_no_animation;
 if(!pending_||active_scripts(f)!=LiveScript::pinned||!call_.valid||!stack_owned(f,token_.depth,false)||call_.depth!=token_.depth)return false;
 ConfirmedSquare r;r.context={epoch_,token_.serial,token_.serial,root_};
 r.source={epoch_,f.proof.native&&f.proof.fixed_tables,f.proof.native,f.proof.native&&f.proof.fixed_scripts&&f.proof.fixed_tables,f.proof.native};
 r.base_depth=token_.depth;r.prefix=token_.prefix;
 r.route=token_.profile==ps1_input::Profile::player52?InputRoute::player_52:InputRoute::enemy_51;
#define COPY(field) r.field=token_.field
 COPY(prompt_floor);COPY(release_generation);COPY(press_generation);COPY(raw_generation);COPY(mapped_generation);
 COPY(confirmation_occurrence);COPY(choice_occurrence);COPY(release_raw);COPY(release_mapped);COPY(press_raw);COPY(press_mapped);
 COPY(synthetic);COPY(confirmation_return);COPY(choice_return);COPY(packet_valid);COPY(identity_mapping);COPY(eligible);COPY(confirmed_owner);
#undef COPY
 if(!branch_.begin(r))return false;
 pending_=false;started_=true;bump(calculation);return true;
}
void Binding::note(const Frame& f,std::uint32_t event,std::uint32_t a,std::uint32_t b) noexcept {
 bump(Counter::note);if(!sync(f))return;
 const auto* g=f.g;Read r(f.memory);
 if(event>=SRW_VISUAL_INPUT_BEGIN&&event<=SRW_VISUAL_INPUT_PUBLISH){
  if(event==SRW_VISUAL_INPUT_BEGIN){
   if(decode_.active){fail(sequence_reject,Failure::packet_sequence);input_.invalidate_packet();return;}
   decode_={};decode_.active=true;decode_.sp=g[29];decode_.ra=g[31];return;
  }
  const auto port=g[15];
  if(!decode_.active||decode_.sp<24||g[29]!=decode_.sp-24||g[31]!=decode_.ra||port>1){fail(sequence_reject,Failure::packet_sequence);input_.invalidate_packet();return;}
  if(event==SRW_VISUAL_INPUT_PORT_BEGIN){
   if(decode_.open||port!=decode_.next||a!=port){fail(sequence_reject,Failure::packet_sequence);return;}
   decode_.port=port;decode_.open=true;decode_.header=decode_.valid=decode_.word=false;
   decode_.raw=0;decode_.status=0xff;decode_.id=0;if(port==0)input_.begin_packet();
  }
  if(!decode_.open||decode_.port!=port||g[12]!=0x80156440u+port*0x22u||g[10]!=0x801557e0u+port*8u){fail(sequence_reject,Failure::packet_sequence);return;}
  switch(event){
  case SRW_VISUAL_INPUT_PORT_BEGIN:break;
  case SRW_VISUAL_INPUT_HEADER:
   if(decode_.header){fail(sequence_reject,Failure::packet_sequence);return;}decode_.header=true;decode_.status=a;decode_.id=b;break;
  case SRW_VISUAL_INPUT_VALID_BRANCH:
   if(!decode_.header||decode_.valid||decode_.word||a!=port){fail(sequence_reject,Failure::packet_sequence);return;}decode_.valid=true;break;
  case SRW_VISUAL_INPUT_WORD:
   if(!decode_.valid||decode_.word||b!=port||a>0xffffu){fail(sequence_reject,Failure::packet_sequence);return;}decode_.word=true;decode_.raw=a;break;
  case SRW_VISUAL_INPUT_PUBLISH:
   if(a!=port){fail(sequence_reject,Failure::packet_sequence);return;}
   if(port==0){
    if(!increment(generation_))return;
    ps1_input::Packet p;p.timeline={epoch_,root_};p.generation=generation_;p.raw_word=decode_.raw;
    p.status=decode_.status;p.id=decode_.id;p.owner_checked=true;p.native_decode=f.proof.native;
    p.completed=decode_.header;p.valid_branch=decode_.valid&&decode_.word;
    for(unsigned i=0;i<3;++i){p.banks[i]=r.u(0x801557e2u+2*i,2);p.banks[i+3]=r.u(0x801557f2u+2*i,2);}
    if(!r.ok){fail(sequence_reject,Failure::packet_sequence);return;}
    const bool valid=p.completed&&p.valid_branch&&p.status==0&&p.id==0x41&&p.banks[1]==std::uint16_t(~p.raw_word)&&p.banks[4]==p.banks[1];
    input_.publish(p);bump(valid?packet_valid:packet_invalid);
   }
   decode_.open=false;++decode_.next;if(port==1)decode_.active=false;break;
  default:fail(sequence_reject,Failure::packet_sequence);return;
  }
  return;
 }
 if(g[28]!=gp){fail(sequence_reject,Failure::vm_gp);return;}
 if(event==SRW_VISUAL_VM_ROOT_RESET){
  record_failure(Failure::root_reset);failure_armed_=false;cancel();if(!increment(root_))return;input_.reset({epoch_,root_});return;
 }
 if(event==SRW_VISUAL_VM_DISPATCH){
  if(call_.valid){fail(sequence_reject,Failure::dispatch_unpaired);return;}
  if(!increment(occurrence_))return;
  Call c;c.occurrence=occurrence_;c.sp=g[29];c.opcode=r.u(gp+0x28c);c.operand=r.u(operand);
  c.sub=r.u(c.operand,1);if(c.opcode==0xe7u&&c.sub==3)c.subhandler=r.u(0x80122ca8u);if(c.opcode==0xe8u){c.wide_sub=r.u(c.operand,2);c.indirect_target=r.u(0x80156488u);}c.target=a;c.depth=r.u(depth);c.saved=saved(g);
  if(c.depth<=32)for(unsigned i=0;i<c.depth;++i)c.stack[i]=r.u(stack+4*i);
  c.valid=c.depth<=32&&c.opcode<=255&&g[31]==0x80069af4u&&g[2]==a&&
   r.u(c.operand-1,1)==c.opcode&&r.u(0x8011dc08u+4*c.opcode)==a&&
   !(c.sp&3u)&&r.range(c.sp,0x20)&&r.ok;
  call_=c;if(!c.valid){fail(sequence_reject,Failure::dispatch_frame);return;}
  // Fixed exit identity is distinct from current postlude provenance. Only
  // the terminal candidate needs live script/return-body reacquisition.
  if(exit_watch_&&c.operand==0x80011e95u&&active_scripts(f)!=LiveScript::pinned){fail(source_reject,Failure::exit_watch_context);return;}
  // External post-exit activity may be observed, but cannot consume the exit
  // receipt or open another input prompt before fixed live provenance returns.
  diagnose_prompt_dispatch(f,a);
  if(input_.snapshot().phase!=ps1_input::Phase::await_next_prompt||active_scripts(f)==LiveScript::pinned)
   input_.dispatch(input_view(f,0x80069aecu),a);
  // Original postlude is no longer an action scope. Keep only the immutable
  // base identity and native VM pair until Adapter proves the fixed outer exit.
  if(exit_watch_){if(!exit_owned(f))fail(sequence_reject,Failure::exit_watch_context);return;}
  if(!tracked())return;
  if(!stack_owned(f,token_.depth,false)){fail(sequence_reject,Failure::dispatch_stack);return;}
  if(started_&&shared_==Shared::dynamic&&c.opcode==0xb9u&&c.sub==2&&!b9_lease_.operand&&!b9_seen_){
   if(!b9_capture(f)){diagnose_shared_rejection(f,"b9_capture");fail(sequence_reject,Failure::shared_scope_dispatch);return;}
  }
  if(!passive_animation()&&!shared_dispatch(f)){diagnose_shared_rejection(f,"shared_dispatch");fail(sequence_reject,Failure::shared_scope_dispatch);return;}
  if(!passive_animation()&&interactive(c.opcode,c.sub)&&!b9_dialogue(f)){fail(sequence_reject,Failure::dispatch_interactive);return;}
  if(pending_&&c.opcode==0x89u&&c.sub==4){
   if(c.operand!=0x80011e50u||!begin_branch(f)){fail(sequence_reject,Failure::calc_admission);return;}
  }
  if(started_&&!exit_watch_){
   bool ok=false;auto v=branch_view(f,0x80069aecu,ok);
   native_no_animation::ContinuationProof p;
   p.verified=ok&&v.authenticated&&stack_owned(f,token_.depth,false);
   if(b9_dialogue(f))p.dialogue=native_no_animation::DialogueSite::withdrawal_16519;
   if(!ok||!branch_.dispatch(v,p,{passive_animation()&&ok&&v.authenticated&&stack_owned(f,token_.depth,false),passive_animation()&&active_scripts(f)==LiveScript::pinned&&v.operand==0x80011e65u&&v.depth==token_.depth})){fail(sequence_reject,Failure::machine_dispatch);return;}
  }
  return;
 }
 if(event==SRW_VISUAL_VM_RETURN){
  const auto c=call_;
  if(!c.valid||g[29]!=c.sp||g[31]!=0x80069af4u||a!=g[2]||saved(g)!=c.saved||r.u(gp+0x28c)!=c.opcode||!r.ok){fail(sequence_reject,Failure::return_frame);return;}
  if(exit_watch_&&c.operand==0x80011e95u&&active_scripts(f)!=LiveScript::pinned){fail(source_reject,Failure::exit_watch_context);return;}
  input_.returned(input_view(f,0x80069af4u),a);
  if(exit_watch_)if(const auto* exit=input_.exited()){
   if(exit->token.timeline.epoch!=epoch_||exit->token.timeline.root!=root_||
      exit->token.serial!=token_.serial||exit->exit_occurrence!=c.occurrence||
      exit->commit_occurrence!=branch_.status().commit_occurrence){fail(sequence_reject,Failure::exit_receipt);return;}
   // Adapter has proved the source-pinned outer 08 pop. Retain its lock and
   // exit receipt until a later independently authenticated prompt; do not
   // assert map readiness and do not call legacy finish().
   pending_=started_=exit_watch_=false;token_={};call_={};e8_frames_={};b9_active_=b9_seen_=b9_replay_pending_=b9_second_=b9_join_pending_=false;b9_lease_={};shared_=Shared::none;failure_armed_=false;bump(completed);return;
  }
  if(exit_watch_){
   if(!exit_owned(f)){fail(sequence_reject,Failure::exit_watch_context);return;}
   call_={};return; // Never re-import the already committed confirmed token.
  }
  if(!tracked())if(const auto* token=input_.confirmed()){
   token_=*token;pending_=true;bump(confirmed);
  }
  if(tracked()){const auto failure=stack_failure(f,token_.depth,true);if(failure!=Failure::none){fail(sequence_reject,failure);return;}if(!passive_animation()&&!shared_return(f)){fail(sequence_reject,Failure::shared_scope_return);return;}}
  if(started_&&!exit_watch_){
   bool ok=false;auto v=branch_view(f,0x80069af4u,ok);
   if(!ok||!branch_.returned(v)){fail(sequence_reject,Failure::machine_return);return;}
   if(branch_.status().phase==native_no_animation::Phase::commit_completed){
    exit_watch_=true;started_=false;pending_=false;bump(commit_complete);
    if(!input_.watch_exit(token_,{branch_.status().commit_occurrence,a,true})){fail(sequence_reject,Failure::exit_receipt);return;}
    e8_frames_={};b9_active_=b9_seen_=b9_replay_pending_=b9_second_=b9_join_pending_=false;b9_lease_={};shared_=Shared::none;
   }
  }
  // Preserve the original return evidence until the branch owner has consumed it.
  if(tracked()){
   const bool e7=battle_e7();
   if(c.opcode==0xb9u&&b9_lease_.operand&&c.operand==b9_context().operand&&r.u(depth)==token_.depth+3&&c.depth==token_.depth+2){b9_lease_.sealed=true;b9_second_=b9_replay_pending_;b9_active_=b9_seen_=true;b9_replay_pending_=false;}
   else if(b9_active_&&c.opcode==8&&c.operand==(b9_second_?0x800163d5u:0x8001637fu)&&c.depth==token_.depth+3&&r.u(depth)==token_.depth+2){b9_active_=false;b9_replay_pending_=!b9_second_;b9_join_pending_=b9_second_;}
   else if(b9_replay_pending_&&c.opcode==0xb9u&&c.operand==b9_context().operand)b9_replay_pending_=false;
   else if(b9_join_pending_&&c.operand==b9_context().join)b9_join_pending_=false;
   if(b9_lease_.operand&&!b9_lease_.sealed&&!b9_seen_)b9_lease_={};
   returned_stack();
   // Marker consumption must not change the already validated E7 stage decision.
   if(e7&&shared_==Shared::dynamic)shared_=Shared::restore;else shared_returned();
  }
  // Commit alone retains the one-shot lock; the separate original outer
  // return receipt and a future independently authenticated prompt release it.
  call_={};return;
 }
 if(event==SRW_VISUAL_CONFIRM_ENTER){input_.enemy_enter(input_view(f,0x8006a72cu));return;}
 if(event==SRW_VISUAL_COMMIT_ENTER||event==SRW_VISUAL_COMMIT_TAIL){
  if(!started_||exit_watch_)return;
  bool ok=false;auto v=branch_view(f,event==SRW_VISUAL_COMMIT_ENTER?0x800957a8u:0x80095da4u,ok);
  if(event==SRW_VISUAL_COMMIT_TAIL&&a!=g[31])ok=false;
  if(!ok||!(event==SRW_VISUAL_COMMIT_ENTER?branch_.commit_enter(v):branch_.commit_tail(v)))fail(sequence_reject,Failure::commit_frame);
  return;
 }
 fail(sequence_reject,Failure::event_unknown);
}
PublishedCalculation Binding::published_calculation(const Frame& f) const noexcept {
 const auto in=input_.snapshot();const auto p=branch_.published_calculation();
 if(disabled_||!started_||pending_||exit_watch_||token_failure_!=Failure::none||
    !full(f.proof)||!f.g||f.g[0]||f.epoch!=epoch_||!f.memory.bytes||f.memory.size!=0x200000u||
    active_scripts(f)!=LiveScript::pinned||!stack_owned(f,token_.depth,false)||
    !p.valid||!token_.confirmed_owner||!in.locked||in.phase!=ps1_input::Phase::confirmed||!in.token.confirmed_owner||
    !token_.serial||in.token.serial!=token_.serial||
    in.token.timeline.epoch!=epoch_||in.token.timeline.root!=root_||
    token_.timeline.epoch!=epoch_||token_.timeline.root!=root_||
    p.context.epoch!=epoch_||p.context.root_generation!=root_||
    p.context.battle!=token_.serial||p.context.request!=token_.serial||
    !counts_[confirmed]||!counts_[calculation])return {};
 Read r(f.memory);
 for(unsigned i=0;i<16;++i)if(r.u(0x8013c108u+i,1)!=p.publication[i])return {};
 if(!r.ok)return {};
 return {true,f.memory.bytes,epoch_,root_,token_.serial,counts_[confirmed],counts_[calculation],p.calculation_occurrence,p.publication};
}

CompletedWithdrawal Binding::completed_withdrawal(Memory memory) const noexcept {
 const auto in=input_.snapshot();const auto b=branch_.status();
 if(!b9_seen_||!b9_second_||b9_active_||b9_replay_pending_||b9_join_pending_||
    !b9_lease_.sealed||!started_||exit_watch_||shared_!=Shared::done||
    token_failure_!=Failure::none||!has_token()||!in.locked||in.phase!=ps1_input::Phase::confirmed||!in.token.confirmed_owner||
    in.token.serial!=token_.serial||in.token.timeline.epoch!=epoch_||in.token.timeline.root!=root_||
    token_.timeline.epoch!=epoch_||token_.timeline.root!=root_||
    b.phase!=native_no_animation::Phase::shared_continuation||!b.branch_consumed||b.original_decision||
    !counts_[confirmed]||!counts_[calculation]||!b9_lease_valid(memory))return {};
 return {true,b9_context().operand,epoch_,root_,token_.serial,counts_[confirmed],counts_[calculation]};
}
// Explicit bounded presentation admission, before the canonical commit receipt.
bool Binding::presentation_ready(const Frame& f) noexcept {
 Read r(f.memory);
 if(!full(f.proof)||!f.g || r.u(operand)!=0x80011eefu || r.u(gp+0x28c)!=0x89u || r.u(0x80011eefu,1)!=5u) return false;
 if(!sync(f)||call_.valid||!started_||exit_watch_||shared_!=Shared::done||
    branch_.status().phase!=native_no_animation::Phase::shared_continuation||
    !branch_.status().branch_consumed||branch_.status().original_decision||active_scripts(f)!=LiveScript::pinned||
    !stack_owned(f,token_.depth,false)||r.u(depth)!=token_.depth+1||
    r.u(stack+4*token_.depth)!=0x80011e8au||
    f.g[28]!=gp||f.g[31]!=0x80069af4u||f.g[2]!=r.u(0x8011dc08u+4*0x89u))return false;
 return r.ok;
}
bool Binding::confirm(const Frame& f,std::uint32_t synthetic,bool player) noexcept {
 if(!sync(f)){diagnose_prompt_square(f,false,player);return false;}
 const bool yes=player?input_.allow_player52(input_view(f,0x8006b6b4u)):
  input_.allow_enemy51(input_view(f,0x8006a7a8u),synthetic);
 if(yes){bump(input_accept);failure_armed_=true;token_failure_=Failure::none;}
 diagnose_prompt_square(f,yes,player);
 return yes;
}
bool Binding::branch(const Frame& f,bool override_animation) noexcept {
 if(!sync(f)||!started_||exit_watch_)return false;
 const auto status=branch_.status();
 if(status.phase!=native_no_animation::Phase::testing){
  // This generated predicate hook is shared by every original D0/02 call.
  // Non-target calls keep their original predicate. A repeat of the already
  // consumed owned test is still an invalid duplicate, not another branch.
  if((status.phase==native_no_animation::Phase::selected||status.phase==native_no_animation::Phase::original_selected)&&call_.valid&&
     call_.occurrence==status.branch_occurrence)fail(sequence_reject,Failure::branch_decision);
  return false;
 }
 bool ok=false;auto v=branch_view(f,0x800b9efcu,ok);
 if(!ok){fail(sequence_reject,Failure::branch_view);return false;}
 if(!override_animation){
  if(branch_.choose_original(v))bump(branch_accept);else fail(sequence_reject,Failure::branch_decision);
  return false;
 }
 const bool yes=branch_.choose_true_arm(v)==native_no_animation::Decision::true_arm_once;
 if(yes)bump(branch_accept);else fail(sequence_reject,Failure::branch_decision);return yes;
}
}
