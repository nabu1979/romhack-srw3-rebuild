#include "native_binding.h"
#include "native_source.h"
#include "native_notifications.h"
#include "window_template_repair.h"
#include "cpu_state.h"
#include <cstdio>
#include <chrono>
#include <cstdlib>
#include <cstring>
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Native branch binding requires static native without COSIM/PGXP
#endif
extern "C" {
 unsigned char* memory_get_ram_ptr(void);
 unsigned memory_get_ram_bytes(void);
 std::uint64_t srw_visual_skip_host_timeline_serial(void);
}
namespace {
using namespace srw3::native_binding;
Binding binding;Sources sources;
bool busy=false,reentered=false;
constexpr const char* labels[]={"note","packet_valid","packet_invalid","source_reject","sequence_reject",
 "input_accept","confirmed","calculation","branch_accept","commit_complete","completed","cancelled","timeline_change"};
static_assert(sizeof(labels)/sizeof(*labels)==counter_count);
void audit() noexcept {
 static const bool enabled=[](){const auto* p=std::getenv("PSX_SRW_NATIVE_SKIP_AUDIT");return p&&std::strcmp(p,"1")==0;}();
 if(!enabled)return;
 std::fprintf(stderr,"[srw-native-skip] monotonic_seconds=%.9f",std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count());const auto& c=binding.counters();
 for(unsigned i=0;i<counter_count;++i)std::fprintf(stderr," %s=%llu",labels[i],static_cast<unsigned long long>(c[i]));
 const auto in=binding.input_status();
 std::fprintf(stderr," token_failure=%s input_phase=%u locked=%u armed=%u epoch=%llu root=%llu serial=%llu",failure_name(binding.token_failure()),unsigned(in.phase),unsigned(in.locked),unsigned(in.armed),static_cast<unsigned long long>(in.token.timeline.epoch),static_cast<unsigned long long>(in.token.timeline.root),static_cast<unsigned long long>(in.token.serial));
 std::fputc('\n',stderr);std::fflush(stderr);
}
Frame frame(const CPUState* cpu,std::uint32_t site,bool strong) noexcept {
 Memory m{memory_get_ram_ptr(),memory_get_ram_bytes()};const auto epoch=srw_visual_skip_host_timeline_serial();
 return {cpu?cpu->gpr:nullptr,m,epoch,sources.check(m,epoch,site,strong)};
}
bool square_candidate() noexcept {
 if(!binding.input_status().armed)return false;
 const auto* p=memory_get_ram_ptr();if(!p||memory_get_ram_bytes()!=0x200000u)return false;
 return p[0x1557e4]==0x80&&p[0x1557e5]==0&&p[0x1557f4]==0x80&&p[0x1557f5]==0;
}
void trace_square_attempt(const Frame& f,bool accepted) noexcept {
 static bool was_square=false;
 const auto* p=memory_get_ram_ptr();
 const bool square=p&&memory_get_ram_bytes()==0x200000u&&p[0x1557e4]==0x80&&p[0x1557e5]==0&&p[0x1557f4]==0x80&&p[0x1557f5]==0;
 const bool edge=square&&!was_square;was_square=square;
 static const bool enabled=[](){const auto* e=std::getenv("PSX_SRW_NATIVE_SKIP_AUDIT");return e&&std::strcmp(e,"1")==0;}();
 if(!enabled||!edge)return;
 const auto in=binding.input_status();
 std::fprintf(stderr,"[srw-square-attempt] accepted=%u input_phase=%u locked=%u armed=%u source=%s token_failure=%s\n",unsigned(accepted),unsigned(in.phase),unsigned(in.locked),unsigned(in.armed),failure_name(f.proof.failure),failure_name(binding.token_failure()));
}
bool leave(bool result,const Counters& before) noexcept {
 busy=false;
 if(reentered){reentered=false;sources.invalidate();binding.cancel(Failure::reentrant);result=false;}
 const auto& now=binding.counters();
 static Failure reported_token_failure=Failure::none;
 const bool new_failure=binding.token_failure()!=Failure::none&&binding.token_failure()!=reported_token_failure;
 reported_token_failure=binding.token_failure();
 if(now[input_accept]!=before[input_accept]||now[branch_accept]!=before[branch_accept]||
    now[commit_complete]!=before[commit_complete]||now[completed]!=before[completed]||
    new_failure||
    (before[sequence_reject]==0&&now[sequence_reject]!=0))audit();
 return result;
}
std::uint32_t site(std::uint32_t event) noexcept {
 switch(event){
 case SRW_VISUAL_INPUT_BEGIN:return 0x8005499cu;
 case SRW_VISUAL_INPUT_PORT_BEGIN:return 0x800549e0u;
 case SRW_VISUAL_INPUT_HEADER:return 0x800549fcu;
 case SRW_VISUAL_INPUT_VALID_BRANCH:return 0x80054a14u;
 case SRW_VISUAL_INPUT_WORD:return 0x80054a38u;
 case SRW_VISUAL_INPUT_PUBLISH:return 0x80054bb4u;
 case SRW_VISUAL_VM_ROOT_RESET:return 0x80069850u;
 case SRW_VISUAL_VM_DISPATCH:return 0x80069aecu;
 case SRW_VISUAL_VM_RETURN:return 0x80069af4u;
 case SRW_VISUAL_CONFIRM_ENTER:return 0x8006a72cu;
 case SRW_VISUAL_COMMIT_ENTER:return 0x800957a8u;
 case SRW_VISUAL_COMMIT_TAIL:return 0x80095da4u;
 default:return 0;
 }
}
}
extern "C" void srw_native_skip_note(const CPUState* cpu,std::uint32_t event,std::uint32_t a,std::uint32_t b){
 if(busy){reentered=true;return;}busy=true;const auto before=binding.counters();
 binding.note(frame(cpu,site(event),false),event,a,b);(void)leave(false,before);
}
extern "C" int srw_native_skip_confirm(const CPUState* cpu,std::uint32_t synthetic){
 if(busy){reentered=true;return 0;}busy=true;const auto before=binding.counters();
 const auto f=frame(cpu,0x8006a7a8u,square_candidate());
 const bool accepted=binding.confirm(f,synthetic,false);trace_square_attempt(f,accepted);
 return leave(accepted,before)?1:0;
}
extern "C" int srw_native_skip_player_confirm(const CPUState* cpu){
 if(busy){reentered=true;return 0;}busy=true;const auto before=binding.counters();
 const auto f=frame(cpu,0x8006b6b4u,square_candidate());
 const bool accepted=binding.confirm(f,0,true);trace_square_attempt(f,accepted);
 return leave(accepted,before)?1:0;
}
namespace { bool presentation_profile_supported(const Frame&); }
extern "C" int srw_native_skip_branch(const CPUState* cpu){
 if(busy){reentered=true;return 0;}busy=true;const auto before=binding.counters();
 const bool testing=binding.branch_status().phase==srw3::native_no_animation::Phase::testing;
 const auto f=frame(cpu,0x800b9efcu,testing);
 const bool override_animation=testing&&presentation_profile_supported(f);
 const bool decision=binding.branch(f,override_animation);
 if(testing&&!override_animation&&binding.branch_status().original_decision)
  std::fprintf(stderr,"[srw-map-presentation] original_branch_fallback admitted=1\n");
 return leave(decision,before)?1:0;
}

// Fixed pre-commit presentation adapter. Original canonical 89/05 remains sole
// game-state commit. No renderer wait opens a canonical VM dispatch receipt.
#include "presentation.h"
#include "combined_metadata_lease.h"
#include "profile_admission.h"
#include "pair_source_context.h"
#include "lethal_defense_source_context.h"
#include "ordinary_numeric_context.h"
#include "hit_sound_gate.h"
#include "sound_path_proof.h"
#include <chrono>
namespace {
srw3::map_presentation::Display display;
srw3::map_presentation::CombinedMetadataLease metadata;
srw3::map_presentation::HitSoundGate hit_sound;
srw3::map_presentation::SoundPathProof sound_path;
unsigned zero_sound_mask{},zero_sound_requested_mask{};
unsigned shown_zero_mask{};
srw3::map_presentation::PairSourceContext pair_context;
srw3::map_presentation::WithdrawalBoundLethalDefenseContext lethal_defense_context;
srw3::map_presentation::OrdinaryNumericContext numeric_context;
extern "C" void gr_vram_transfer_out(int,int,int,int,std::uint16_t*);
std::array<std::uint16_t,86*256> metadata_cache{};
std::array<std::uint16_t,24*16> glyph_pixels{};
std::array<std::uint16_t,848> hit_pixels{};
bool metadata_restoring{};
std::array<std::uint32_t,32> presentation_regs{};
std::uint32_t presentation_hi{},presentation_lo{};
std::uint64_t presentation_epoch{},presentation_serial{},completed_serial{},completed_epoch{};
unsigned shown_side=~0u;
unsigned presentation_return{}; // 1=wait; 2=palette resolve; 3=palette shadow copy
bool restore_palette{};
auto presentation_started=std::chrono::steady_clock::time_point{};
[[noreturn]] void presentation_fatal(const char* why){
 std::fprintf(stderr,"[srw-map-presentation] fatal=%s ticks=%u\n",why,display.ticks());std::fflush(stderr);
 std::_Exit(70); // trial process only; never fall through with live renderer owners
}
std::uint32_t pu(const unsigned char* p,std::uint32_t a,unsigned n=4){
 if(!p||a<0x80000000u||a>0x80200000u-n)return 0;
 std::uint32_t v=0;
 for(unsigned i=0;i<n;++i)v|=std::uint32_t(p[a-0x80000000u+i])<<(8*i);
 return v;
}
void read_metadata_pixels(){
 gr_vram_transfer_out(832,0,86,256,metadata_cache.data());
 gr_vram_transfer_out(340,224,24,16,glyph_pixels.data());
 gr_vram_transfer_out(328,0,4,20,hit_pixels.data());
 gr_vram_transfer_out(332,0,8,32,hit_pixels.data()+80);
 gr_vram_transfer_out(340,0,8,32,hit_pixels.data()+336);
 gr_vram_transfer_out(348,0,8,32,hit_pixels.data()+592);
}
bool zero_renderer_ready(const unsigned char* p,unsigned required_free=1){
 using namespace srw3::map_presentation;
 const bool sound=HitSoundGate::ready(p,memory_get_ram_bytes())||
  ((pair_context.active()||numeric_context.active())&&SoundPathProof::ready(p,memory_get_ram_bytes()));
 unsigned free_slots=0;for(unsigned i=0;i<4;++i)free_slots+=pu(p,0x80156a1c+2*i,2)==0xffff;
 unsigned free_handles=0;for(unsigned h=0;h<5;++h)free_handles+=!(pu(p,0x801576a0)&(1u<<h));
 if(free_slots<required_free||free_handles<required_free)return false;
 if(numeric_context.active()&&!SoundPathProof::ready(p,memory_get_ram_bytes()))return false;
 if(!sound||!srw3::native_binding::hash_equal(p+0x1c16bf,0x12,"8ad9308298277beec758ae5c310a3198821c085d6da93747ccc563403fd9a98b"))return false;
 read_metadata_pixels();
 const auto* cache=reinterpret_cast<const unsigned char*>(metadata_cache.data());
 return MetadataLease::validate(p,memory_get_ram_bytes(),cache,sizeof(metadata_cache),reinterpret_cast<const unsigned char*>(glyph_pixels.data()),sizeof(glyph_pixels))&&
  HitMetadataLease::validate(p,memory_get_ram_bytes(),cache,sizeof(metadata_cache),reinterpret_cast<const unsigned char*>(hit_pixels.data()),sizeof(hit_pixels));
}
bool presentation_sides(const unsigned char* p,std::array<srw3::map_presentation::Side,2>& s,unsigned& count,const Frame& f,bool branch_probe=false){
 if(branch_probe){pair_context.reset();lethal_defense_context.reset();numeric_context.reset();}
 else if(pair_context.active()&&!pair_context.matches(p,memory_get_ram_bytes(),srw_visual_skip_host_timeline_serial(),binding.counters()[confirmed],binding.counters()[calculation]))return false;
 if(!branch_probe&&lethal_defense_context.active()&&
    (!lethal_defense_context.matches(p,memory_get_ram_bytes(),srw_visual_skip_host_timeline_serial(),binding.counters()[confirmed],binding.counters()[calculation])||
     !lethal_defense_context.matches_withdrawal(binding.completed_withdrawal({p,memory_get_ram_bytes()}))))return false;
 if(!branch_probe&&numeric_context.active()&&!numeric_context.matches(p,memory_get_ram_bytes(),srw_visual_skip_host_timeline_serial(),binding.counters()[confirmed],binding.counters()[calculation],binding.published_calculation(f)))return false;
 if(!p||memory_get_ram_bytes()!=0x200000)return false;
 const auto actors=pu(p,0x8013bd28),raw=pu(p,0x8013bd34);
 if(actors<0x80000000||actors>0x801ff000||raw<0x80000000||raw>0x801fe200)return false;
 const auto published=binding.published_calculation(f);
 const bool ordinary=branch_probe?numeric_context.capture(p,memory_get_ram_bytes(),srw_visual_skip_host_timeline_serial(),binding.counters()[confirmed],binding.counters()[calculation],published):numeric_context.active();
 for(unsigned i=0;i<2;++i){
  const auto actor=ordinary?numeric_context.feedback_actor(i):pu(p,0x8013bffc+(1-i),1);
  const auto row=actors+16*actor;
  if(actor==0xff||(!ordinary&&(pu(p,row+8,1)!=0xff||(pu(p,row+4)&4))))return false;
  const auto robot=pu(p,row+2,1);
  const auto r=ordinary?numeric_context.feedback_raw(i):raw+30*robot;
  s[i]={static_cast<std::uint16_t>(actor),static_cast<std::uint16_t>(pu(p,i?0x8013c10a:0x8013c112,2)),static_cast<std::uint16_t>(pu(p,r+0x16,2)),r};
 }
 using namespace srw3::map_presentation;
 ResultProfile profile{{static_cast<std::uint16_t>(pu(p,0x8013c0ac,1)),static_cast<std::uint16_t>(pu(p,0x8013c0ad,1))},
  {static_cast<std::uint16_t>(pu(p,0x8013c110,2)),static_cast<std::uint16_t>(pu(p,0x8013c108,2))},
  {s[0].damage,s[1].damage},{s[0].hp,s[1].hp}};
 auto a=ordinary?numeric_context.admit():admit_profile(profile);
 if(ordinary&&a.zero_mask){const unsigned need=(a.zero_mask&1u)+((a.zero_mask>>1)&1u);if(!zero_renderer_ready(p,need)){numeric_context.reset();return false;}}
 if(a.profile==Profile::unsupported){
  const auto candidate=admit_profile(profile,true);
  // First integration handles only a primary zero followed by positive counter.
  // Later/both zero requires separate sound-slot lifetime evidence.
  if(candidate.profile!=Profile::unsupported&&candidate.zero_mask==1&&zero_renderer_ready(p))a=candidate;
  else {
   const auto epoch=srw_visual_skip_host_timeline_serial();
   const auto& counters=binding.counters();
   const auto owner=binding.input_status();
   const bool owner_ok=owner.locked&&owner.phase==srw3::ps1_input::Phase::confirmed&&owner.token.confirmed_owner&&owner.token.timeline.epoch==epoch;
   const bool lethal=branch_probe?owner_ok&&lethal_defense_context.capture(p,memory_get_ram_bytes(),epoch,counters[confirmed],counters[calculation],owner.token.timeline.root,owner.token.serial):lethal_defense_context.active();
   if(lethal){a=lethal_defense_context.admit();}
   else {
   if(branch_probe){
    if(!pair_context.capture(p,memory_get_ram_bytes(),epoch,counters[confirmed],counters[calculation]))return false;
   }else if(!pair_context.matches(p,memory_get_ram_bytes(),epoch,counters[confirmed],counters[calculation]))return false;
   a=pair_context.admit(false);
   if(a.profile==Profile::unsupported){
    if(!zero_renderer_ready(p))return false;
    a=pair_context.admit(true);
   }
   if(a.profile==Profile::unsupported)return false;
   }
  }
 }
 count=a.sides;
 return s[0].actor!=s[1].actor&&s[0].raw!=s[1].raw;
}
bool presentation_profile_supported(const Frame& f){
 std::array<srw3::map_presentation::Side,2> sides{};unsigned count{};
 return presentation_sides(memory_get_ram_ptr(),sides,count,f,true);
}
void wait_frame(CPUState* cpu){presentation_return=1;cpu->gpr[2]=0;cpu->pc=0x80069af4;}
bool sound_context_matches(const CPUState* cpu){
 const auto*p=memory_get_ram_ptr();const auto n=memory_get_ram_bytes();const auto e=srw_visual_skip_host_timeline_serial(),r=binding.counters()[confirmed],c=binding.counters()[calculation];
 if(numeric_context.active())return numeric_context.matches(p,n,e,r,c,binding.published_calculation(frame(cpu,0x80069aec,false)));
 if(pair_context.active())return pair_context.matches(p,n,e,r,c);
 // Legacy free-slot zero path has no source context; its canonical display owner and
 // authenticated immutable original publication still bind the one request.
 const auto q=binding.published_calculation(frame(cpu,0x80069aec,false));
 return display.active()&&e==presentation_epoch&&r==presentation_serial&&q.valid&&q.epoch==e&&q.confirmed==r&&q.calculation==c;
}
void call_hit_sound(CPUState* cpu){
 const auto* p=memory_get_ram_ptr();const auto n=memory_get_ram_bytes();
 if(presentation_return||!sound_context_matches(cpu))presentation_fatal("zero_sound_context_not_owned");
 hit_sound=srw3::map_presentation::HitSoundGate{};sound_path=srw3::map_presentation::SoundPathProof{};
 if(srw3::map_presentation::HitSoundGate::ready(p,n)){
  if(!hit_sound.begin(p,n))presentation_fatal("hit_sound_slot_not_free");
 }else if((!pair_context.active()&&!numeric_context.active())||!sound_path.begin(p,n,srw_visual_skip_host_timeline_serial(),binding.counters()[confirmed],binding.counters()[calculation],cpu->gpr[29]))presentation_fatal("hit_sound_path_not_owned");
 std::copy(cpu->gpr,cpu->gpr+32,presentation_regs.begin());presentation_hi=cpu->hi;presentation_lo=cpu->lo;
 presentation_return=4;cpu->gpr[4]=0;cpu->gpr[5]=15;cpu->gpr[6]=124;cpu->gpr[7]=124;
 cpu->gpr[31]=0x80069af4;cpu->pc=0x80056db8;
}
void call_palette(CPUState* cpu,bool restore){
 std::copy(cpu->gpr,cpu->gpr+32,presentation_regs.begin());presentation_hi=cpu->hi;presentation_lo=cpu->lo;
 restore_palette=restore;presentation_return=2;
 cpu->gpr[4]=restore?0x30:0x31;cpu->gpr[5]=restore?0xe2:0;cpu->gpr[31]=0x80069af4;cpu->pc=0x8005fd10;
}
}
namespace {
srw3::map_presentation::WindowTemplateRepair window_templates;
bool window_template_sources(const unsigned char* p,std::size_t n){
 return p&&n==0x200000&&
 srw3::native_binding::hash_equal(p+0x87060,0xa8,"ac1878705c314af2a236140b3504e90072ea782dfb3eb598c07c019ff6942360")&&
 srw3::native_binding::hash_equal(p+0x714d4,0x128,"516f5dc43bfd2c649dde153b39d1c4812313995a9c854dac576d84ad8263cc9f")&&
 srw3::native_binding::hash_equal(p+0x109890,20,"6a3d5730a8afcb6d60d820be07f4f2c7ab801b6a6bc68face1a7cbbe0205be06");
}
}
extern "C" void srw_map_window_template_block(const CPUState* cpu){
 auto*p=memory_get_ram_ptr();const auto n=memory_get_ram_bytes();
 const auto epoch=srw_visual_skip_host_timeline_serial();
 window_templates.timeline_changed(p,epoch);
 if(!window_templates.pending()||display.active()||metadata_restoring)return;
 if(!cpu)presentation_fatal("window_template_cpu");
 if(cpu->gpr[21]!=0)return;
 if(!window_template_sources(p,n))presentation_fatal("window_template_source");
 const int repaired=window_templates.build(p,n,epoch,cpu->gpr[22],cpu->gpr[21],cpu->gpr[18],display.active()||metadata_restoring);
 if(repaired<0)presentation_fatal("window_template_owner");
 if(repaired)std::fprintf(stderr,"[srw-window-template] repaired window=%u arena=%08x pending=%u fields=tag_length_opcode_xy_only\n",cpu->gpr[22],cpu->gpr[18],window_templates.pending());
}
extern "C" void srw_map_sound_block(const CPUState* cpu,std::uint32_t pc){
 if(!sound_path.active())return;
 const auto* p=memory_get_ram_ptr();const auto n=memory_get_ram_bytes();
 const auto e=srw_visual_skip_host_timeline_serial(),r=binding.counters()[confirmed],c=binding.counters()[calculation];
 if(!cpu||presentation_return!=4||!sound_context_matches(cpu)||!sound_path.observe(p,n,e,r,c,cpu->gpr,pc))presentation_fatal("sound_allocator_path_changed");
}
extern "C" int srw_map_before_dispatch(CPUState* cpu){
 if(!cpu)return 0;
 const auto serial=binding.counters()[confirmed],epoch=srw_visual_skip_host_timeline_serial();
 if(pair_context.active()&&(display.active()||metadata_restoring)&&
    !pair_context.matches(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch,serial,binding.counters()[calculation]))presentation_fatal("pair_source_identity_changed");
 if(lethal_defense_context.active()&&(display.active()||metadata_restoring)&&
    (!lethal_defense_context.matches(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch,serial,binding.counters()[calculation])||
     !lethal_defense_context.matches_withdrawal(binding.completed_withdrawal({memory_get_ram_ptr(),memory_get_ram_bytes()}))))presentation_fatal("lethal_defense_source_identity_changed");
 if(numeric_context.active()&&(display.active()||metadata_restoring)&&
    !numeric_context.matches(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch,serial,binding.counters()[calculation],binding.published_calculation(frame(cpu,0x80069aec,false))))presentation_fatal("positive_pair_source_identity_changed");
 if(metadata_restoring){
  if(epoch!=presentation_epoch||serial!=presentation_serial)presentation_fatal("metadata_restore_identity");
  if(!window_template_sources(memory_get_ram_ptr(),memory_get_ram_bytes())||!window_templates.mark(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch))presentation_fatal("window_template_layout");
  metadata_restoring=false;completed_serial=serial;completed_epoch=epoch;pair_context.reset();lethal_defense_context.reset();numeric_context.reset();
  std::fprintf(stderr,"[srw-map-presentation] metadata_restored frame_boundary=1 normal_commit_next=1\n");return 0;
 }
 if(!display.active()&&!binding.presentation_ready(frame(cpu,0x80069aec,false)))return 0;
 if(!display.active()&&completed_serial==serial&&completed_epoch==epoch)return 0;
 if(display.active()&&(epoch!=presentation_epoch||serial!=presentation_serial))presentation_fatal("identity_changed");
 using srw3::map_presentation::Step;
 Step action;
 if(!display.active()){
  std::array<srw3::map_presentation::Side,2>s{};unsigned side_count{};
  if(!presentation_sides(memory_get_ram_ptr(),s,side_count,frame(cpu,0x80069aec,false))){
   completed_serial=serial;completed_epoch=epoch;
   std::fprintf(stderr,"[srw-map-presentation] unsupported_narrow_profile ordinary_active=%u receipt_valid=%u\n",numeric_context.active()?1u:0u,binding.published_calculation(frame(cpu,0x80069aec,false)).valid?1u:0u);return 0;
  }
  const unsigned display_mask=numeric_context.active()?numeric_context.display_mask():((1u<<side_count)-1u);
  if(!display_mask){
   // Authenticated original miss-only outcome: no synthetic impact/zero/MISS, no lease.
   completed_serial=serial;completed_epoch=epoch;numeric_context.reset();
   std::fprintf(stderr,"[srw-map-presentation] original_miss_only no_overlay_no_sound=1 normal_commit_next=1\n");return 0;
  }
  bool displayed_zero=false;for(unsigned i=0;i<side_count;++i)displayed_zero=displayed_zero||((display_mask&(1u<<i))&&s[i].damage==0);
  read_metadata_pixels();
  if(!metadata.begin(memory_get_ram_ptr(),memory_get_ram_bytes(),reinterpret_cast<const unsigned char*>(metadata_cache.data()),sizeof(metadata_cache),reinterpret_cast<const unsigned char*>(glyph_pixels.data()),sizeof(glyph_pixels),displayed_zero,reinterpret_cast<const unsigned char*>(hit_pixels.data()),sizeof(hit_pixels))){
   if(metadata.active())presentation_fatal("metadata_partial_rollback");
   completed_serial=serial;completed_epoch=epoch;std::fprintf(stderr,"[srw-map-presentation] metadata_rejected\n");return 0;
  }
  action=display.start(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch,s,side_count,display_mask,numeric_context.active()?numeric_context.suppressed_impact_mask():0,numeric_context.active()?numeric_context.recovery_mask():0);
  if(action==Step::reject){if(!metadata.restore())presentation_fatal("metadata_admission_restore");completed_serial=serial;completed_epoch=epoch;std::fprintf(stderr,"[srw-map-presentation] admission_rejected\n");return 0;}
  hit_sound=srw3::map_presentation::HitSoundGate{};sound_path=srw3::map_presentation::SoundPathProof{};zero_sound_mask=0;zero_sound_requested_mask=0;for(unsigned i=0;i<side_count;++i)if((display_mask&(1u<<i))&&!s[i].damage)zero_sound_mask|=1u<<i;
  if(pair_context.active())std::fprintf(stderr,"[srw-map-presentation] bounded_pair_source_identity profile=getter_tomahawk_graf_melee_v1 epoch=%llu receipt=%llu calculation=%llu\n",static_cast<unsigned long long>(epoch),static_cast<unsigned long long>(serial),static_cast<unsigned long long>(binding.counters()[calculation]));
  if(lethal_defense_context.active())std::fprintf(stderr,"[srw-map-presentation] bounded_lethal_defense_source_identity profile=dratsche_gm_known_withdrawal_v3 epoch=%llu receipt=%llu calculation=%llu\n",static_cast<unsigned long long>(epoch),static_cast<unsigned long long>(serial),static_cast<unsigned long long>(binding.counters()[calculation]));
  if(numeric_context.active())std::fprintf(stderr,"[srw-map-presentation] ordinary_calculated_numeric profile=ordinary_outcome_recipient_v11 epoch=%llu receipt=%llu calculation=%llu\n",static_cast<unsigned long long>(epoch),static_cast<unsigned long long>(serial),static_cast<unsigned long long>(binding.counters()[calculation]));
  std::fprintf(stderr,"[srw-map-presentation] display_mask=%u original_side_count=%u suppressed_impact_mask=%u recovery_mask=%u\n",display_mask,side_count,numeric_context.active()?numeric_context.suppressed_impact_mask():0,numeric_context.active()?numeric_context.recovery_mask():0);
  shown_zero_mask=0;shown_side=~0u;presentation_epoch=epoch;presentation_serial=serial;presentation_started=std::chrono::steady_clock::now();
  std::fprintf(stderr,"[srw-map-presentation] begin profile=%s monotonic_seconds=%.9f\n",numeric_context.active()&&numeric_context.recovery_mask()?"signed_recovery_pair":side_count==2?(numeric_context.active()&&numeric_context.suppressed_impact_mask()?"primary_lethal_counter_hp_suppressed":s[1].damage==s[1].hp?"counter_lethal_pair":(display_mask==3?"two_nonlethal_hits":"mixed_hit_miss")):(s[0].damage==s[0].hp?"single_lethal_no_counter":"single_positive_no_counter"),std::chrono::duration<double>(presentation_started.time_since_epoch()).count());
 }else{
  if(!metadata.unchanged())presentation_fatal("metadata_changed");
  if(!binding.presentation_ready(frame(cpu,0x80069aec,false)))presentation_fatal("canonical_boundary_changed");
  action=display.tick(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch);
 }
 if(action==Step::fatal)presentation_fatal(display.reason());
 if(display.active()&&display.zero_seen()&&!(shown_zero_mask&(1u<<display.side()))){
  shown_zero_mask|=1u<<display.side();std::fprintf(stderr,"[srw-map-presentation] zero_hit_root_seen side=%u number_gauge_for_zero=0\n",display.side());
 }
 if(display.active()&&display.number_seen()&&display.side()<2&&shown_side!=display.side()){
  shown_side=display.side();std::fprintf(stderr,"[srw-map-presentation] number_root_seen side=%u monotonic_seconds=%.9f\n",shown_side,std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count());
 }
 if(action==Step::done){
  std::fprintf(stderr,"[srw-map-presentation] task_pool_snapshot_restored bytes=2560 exact_entry_snapshot=1\n");
  if(!metadata.restore())presentation_fatal("metadata_retired_restore");
  metadata_restoring=true;
  auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-presentation_started).count();
  std::fprintf(stderr,"[srw-map-presentation] retired ticks=%u display_seconds=%.6f normal_commit_next=0\n",display.ticks(),seconds);wait_frame(cpu);return 1;
 }
 if(display.active()&&(zero_sound_mask&(1u<<display.side()))&&!(zero_sound_requested_mask&(1u<<display.side()))){
  zero_sound_requested_mask|=1u<<display.side();call_hit_sound(cpu);return 1;
 }
 if(action==Step::palette_prepare||action==Step::palette_restore)call_palette(cpu,action==Step::palette_restore);
 else wait_frame(cpu);
 return 1;
}
// 0 normal receipt; 1 bypass receipt and execute original zero-result unwind;
// 2 continue the fixed palette helper CPS call before unwinding.
extern "C" int srw_map_after_return(CPUState* cpu){
 if(!presentation_return)return 0;
 if(srw_visual_skip_host_timeline_serial()!=presentation_epoch)presentation_fatal("palette_epoch_changed");
 if(presentation_return==1){presentation_return=0;return 1;}
 if(presentation_return==4){
  const bool path=sound_path.active();
  if(cpu->gpr[31]!=0x80069af4||!sound_context_matches(cpu))presentation_fatal("sound_allocator_return_identity");
  const bool accepted=path?sound_path.complete(memory_get_ram_ptr(),memory_get_ram_bytes(),srw_visual_skip_host_timeline_serial(),binding.counters()[confirmed],binding.counters()[calculation],cpu->gpr[29],cpu->gpr[2]):hit_sound.complete(memory_get_ram_ptr(),memory_get_ram_bytes(),cpu->gpr[2]);
  if(cpu->gpr[29]!=presentation_regs[29]||!accepted)presentation_fatal("hit_sound_request_return");
  if(path)std::fprintf(stderr,"[srw-map-presentation] sound_allocator_attested slot=%u one_original_request=1\n",sound_path.selected());
  std::copy(presentation_regs.begin(),presentation_regs.end(),cpu->gpr);cpu->hi=presentation_hi;cpu->lo=presentation_lo;
  cpu->gpr[2]=0;presentation_return=0;
  std::fprintf(stderr,"[srw-map-presentation] hit_sound_request_returned accepted_path=1 audible_unverified=1\n");return 1;
 }
 if(presentation_return==2){
  const auto resolved=cpu->gpr[2];if(resolved<0x80000000||resolved>0x80200000u-(restore_palette?2u:32u))presentation_fatal("palette_pointer");
  cpu->gpr[4]=restore_palette?0x1102:0x1100;cpu->gpr[5]=resolved;cpu->gpr[6]=restore_palette?1:0x10;
  cpu->gpr[31]=0x80069af4;cpu->pc=0x8005f84c;presentation_return=3;return 2;
 }
 if(cpu->gpr[29]!=presentation_regs[29])presentation_fatal("palette_stack_return");
 std::copy(presentation_regs.begin(),presentation_regs.end(),cpu->gpr);cpu->hi=presentation_hi;cpu->lo=presentation_lo;
 cpu->gpr[2]=0;presentation_return=0;
 if(!display.palette_done(restore_palette))presentation_fatal(display.reason());
 return 1;
}
