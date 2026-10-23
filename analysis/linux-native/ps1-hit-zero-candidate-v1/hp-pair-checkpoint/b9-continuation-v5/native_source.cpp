#include "native_source.h"
#include "source_pins.h"
#include "sha256.h"
#include <limits>
extern "C" {
 int dirty_ram_text_image_registered(void);
 int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
 void dirty_ram_span_get(unsigned*,unsigned*);
 extern int g_psx_precise_slice;
}
namespace srw3::native_binding {
namespace {
bool check(Memory m,const pins::Pin& p) noexcept {
 return m.bytes&&m.size==0x200000u&&p.address>=0x80000000u&&p.size<=0x200000u&&
 p.address<=0x80200000u-p.size&&hash_equal(m.bytes+p.address-0x80000000u,p.size,p.sha256);
}
bool variants(Memory m) noexcept {
 for(const auto& p:pins::variants){
  const pins::Pin original{p.address,16,p.original},patched{p.address,16,p.patched};
  if(!check(m,original)&&!check(m,patched))return false;
 }
 return true;
}
bool code(Memory m) noexcept {for(const auto& p:pins::fixed)if(!check(m,p))return false;return variants(m);}
std::uint32_t u(Memory m,std::uint32_t a) noexcept {
 if(!m.bytes||m.size!=0x200000u||a<0x80000000u||a>0x801ffffcu)return 0;
 auto p=m.bytes+a-0x80000000u;return p[0]|(std::uint32_t(p[1])<<8)|(std::uint32_t(p[2])<<16)|(std::uint32_t(p[3])<<24);
}
bool script(Memory m,std::uint32_t a) noexcept {
 if(a<0x80010000u||a>=0x80054800u)return false;
 return check(m,pins::scripts[(a-0x80010000u)/0x100u]);
}
}
Proof Sources::check(Memory m,std::uint64_t epoch,std::uint32_t site,bool strong) noexcept {
 Proof p;
 if(!epoch||epoch==std::numeric_limits<std::uint64_t>::max()||epoch<epoch_){p.failure=Failure::source_epoch;return p;}
 if(epoch!=epoch_){epoch_=epoch;attempted_=valid_=false;}
 if(!m.bytes||m.size!=0x200000u||g_psx_precise_slice||!dirty_ram_text_image_registered()){valid_=false;p.failure=Failure::source_environment;return p;}
 if(!attempted_){
  // Do not lock an uninitialised cold-boot or an in-progress BIOS patch as
  // the epoch's permanent identity. Admission starts at an actual known
  // prompt dispatch candidate; the input owner still proves its full frame.
  const auto a=u(m,0x8013bf78u),op=u(m,0x8013bf7cu);
  if(site!=0x80069aecu||!((a==0x80011d56u&&op==0x51u)||(a==0x80011dcbu&&op==0x52u))){p.failure=Failure::source_wait;return p;}
  attempted_=true;valid_=code(m);if(!valid_){p.failure=Failure::source_fixed_code;return p;}
 }
 if(!valid_){p.failure=Failure::source_sticky;return p;}
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 for(const auto& pin:pins::fixed){
  const unsigned a=pin.address&0x1fffffffu;
  const unsigned range[]={a,pin.size};
  if(lo<a+pin.size&&hi>a){valid_=false;p.failure=Failure::source_dirty_range;return p;}
  if(!dirty_ram_text_native_ok_ranges(range,1)){valid_=false;p.failure=Failure::source_native_range;return p;}
 }
 // The mutable runtime reference is not sufficient at an action boundary.
 // Recheck fixed code bytes immediately before local input/branch acceptance.
 if(!variants(m)){valid_=false;p.failure=Failure::source_bios_variant;return p;}
 if(strong&&!code(m)){valid_=false;p.failure=Failure::source_fixed_code;return p;}
 p.native=true;p.serialized=true;p.fixed_scripts=true;p.fixed_tables=true;
 for(const auto& pin:pins::small)if(!::srw3::native_binding::check(m,pin)){
  if(pin.address<0x80100000u){p.fixed_scripts=false;if(p.failure==Failure::none)p.failure=Failure::source_small_script;}
  else{p.fixed_tables=false;if(p.failure==Failure::none)p.failure=Failure::source_small_table;}
 }
 if(site==0x80069aecu||site==0x80069af4u||site==0x800b9efcu||site==0x800957a8u||site==0x80095da4u||
    site==0x8006a72cu||site==0x8006a7a8u||site==0x8006b6b4u){
  const auto a=u(m,0x8013bf78u);const auto d=u(m,0x8013bf98u);
  p.components=true;p.return_count=d;
  auto point=[&](std::uint32_t address){
   if(address<0x80000000u||address>=0x80200000u)return LiveScript::invalid;
   if(address>=0x80010000u&&address<0x80054800u)return script(m,address)?LiveScript::pinned:LiveScript::invalid;
   return LiveScript::external;
  };
  auto merge=[](LiveScript x,LiveScript y){
   if(x==LiveScript::invalid||y==LiveScript::invalid)return LiveScript::invalid;
   if(x==LiveScript::external||y==LiveScript::external)return LiveScript::external;
   return LiveScript::pinned;
  };
  if(d>32||a==0){p.current=p.live=LiveScript::invalid;if(p.failure==Failure::none)p.failure=Failure::source_current_script;}
  else{
   p.current=merge(point(a-1),point(a));p.live=p.current;
   if(p.current==LiveScript::invalid&&p.failure==Failure::none)p.failure=Failure::source_current_script;
   for(unsigned i=0;i<d;++i){
    p.returns[i]=point(u(m,0x80150d08u+4*i));p.live=merge(p.live,p.returns[i]);
    if(p.returns[i]==LiveScript::invalid&&(p.failure==Failure::none||p.failure==Failure::source_dynamic_script))p.failure=Failure::source_stack_script;
   }
   if(p.live==LiveScript::external&&p.failure==Failure::none)p.failure=Failure::source_dynamic_script;
  }
 }
 return p;
}
}
