// Private authored prototype. No new third-party license grant.
#include "presentation.h"
#include "sha256.h"
#include <cstring>
namespace srw3::map_presentation {
namespace {
constexpr std::uint32_t queue=0x80153558,count=0x80153758,signals=0x80153554,entry=0x80156a68;
struct Span {std::uint32_t a;unsigned n;};
constexpr Span leased[]={{entry,8},{0x8013bfd0,1},{0x8013c068,4},{0x8013beb0,12},{0x8013c118,8},{0x801574e2,6},{0x8013bfac,1},{0x8013c030,4}};
bool map_stream(std::uint32_t x){return x>=0x801c0000&&x<0x801d0000;}
bool stream(std::uint32_t x) {return (x>=0x801c133a&&x<0x801c13f0)||(x>=0x801c15b1&&x<0x801c1653)||(x>=0x801c16bf&&x<0x801c16d1);}
}
bool Display::range(std::uint32_t a,unsigned n)const noexcept{return m_&&n&&a>=0x80000000&&a<=0x80200000-n;}
std::uint32_t Display::read(std::uint32_t a,unsigned n)const noexcept {if(!range(a,n))return 0;std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(m_[a-0x80000000+i])<<(i*8);return v;}
void Display::write(std::uint32_t a,std::uint32_t v,unsigned n)noexcept {for(unsigned i=0;i<n;++i)m_[a-0x80000000+i]=static_cast<unsigned char>(v>>(i*8));}
Step Display::fail(const char* why)noexcept {reason_=why;phase_=Phase::failed;return Step::fatal;}
bool Display::renderer_ready()const noexcept {
 const auto descriptor=read(0x8013bd3c);
 return range(descriptor,0xa1)&&!(read(descriptor+0xa0,1)&4)&&
        (read(0x80156cb8)&0x200)&&!(read(0x80155800)&0x34);
}
bool Display::empty()const noexcept {
 if(read(count,1))return false;
 for(unsigned i=0;i<32;++i)if(read(queue+16*i+1,1)!=0xff)return false;
 for(unsigned i=0;i<pool_count_;++i){auto r=pool_+40*i;if(map_stream(read(r+16))||map_stream(read(r+20)))return false;}
 return true;
}
void Display::lease(bool restore)noexcept {
 unsigned pos=0;for(auto s:leased)for(unsigned i=0;i<s.n;++i){auto& b=m_[s.a-0x80000000+i];if(restore)b=saved_[pos];else saved_[pos]=b;++pos;}
 if(restore){
  write(signals,(read(signals)&~7u)|saved_[pos]);
  // Original 8005B154 lifecycle: release only our renderer and enable bit.
  write(0x8015bd3c,0);write(0x80153350,read(0x80153350)&~1u);
 }else{
  saved_[pos]=read(signals)&7;write(signals,read(signals)&~7u);
  // Original 8005B130 lifecycle, admitted only when both are unowned.
  write(0x8015bd3c,0x8005be78);write(0x80153350,read(0x80153350)|1u);
 }
}
bool Display::enqueue(std::uint32_t root)noexcept {
 if(read(0x80155800)&4)return false;
 for(unsigned i=0;i<32;++i){auto p=queue+16*i;if(read(p+1,1)!=0xff)continue;
  if(read(count,1)>=32)return false;
  // Exact 8005F2B4 pending-record contract; +14/+15 remain untouched.
  write(p,0,1);write(p+1,0x80,1);write(p+2,0,1);write(p+3,0,1);write(p+4,root);
  write(p+8,0,2);write(p+10,0,2);write(p+12,0xf011,2);write(count,read(count,1)+1,1);return true;
 }return false;
}
void Display::setup_side()noexcept {
 owned_.fill(false);gauge_seen_=number_seen_=zero_seen_=false;delay_=0;
 write(entry,entry_delta());write(entry+4,sides_[side_].actor,2);write(entry+6,0x37,2);
 write(0x8013bfac,1,1);write(0x8013c030,0x30d2,2);write(0x8013c032,0x1102,2);
 write(0x8013bfd0,0x38,1);write(0x8013c068,0x30d7,2);write(0x8013c06a,0x10d8,2);
 write(signals,read(signals)&~7u);
}
bool Display::unchanged()const noexcept {
 if(read(0x8015bd3c)!=0x8005be78||!(read(0x80153350)&1))return false;
 if(read(0x8013bfac,1)!=1||read(0x8013c030,2)!=0x30d2||read(0x8013c032,2)!=0x1102||read(0x8013bfd0,1)!=0x38||read(0x8013c068,2)!=0x30d7||read(0x8013c06a,2)!=0x10d8)return false;
 if(std::memcmp(m_+0x13c108,results_.data(),16))return false;
 constexpr unsigned widths[]={12,4,16,16,30,30};unsigned at=0;
 for(unsigned j=0;j<6;++j){if(std::memcmp(m_+invariant_addresses_[j]-0x80000000,invariant_bytes_.data()+at,widths[j]))return false;at+=widths[j];}
 for(unsigned i=0;i<2;++i)if(read(0x8013bffc+i,1)!=selected_[i]||read(0x8013c0ac+i,1)!=selected_[2+i])return false;
 for(auto s:sides_)if(read(s.raw+0x16,2)!=s.hp)return false;
 return read(entry)==entry_delta()&&read(entry+4,2)==sides_[side_].actor&&read(entry+6,2)==0x37;
}
bool Display::scan(bool& live)noexcept {
 auto permitted=[&](std::uint32_t a){return stream(a)&&((a>=0x801c16bf&&a<0x801c16d1)==(sides_[side_].damage==0));};
 live=false;
 for(unsigned i=0;i<pool_count_;++i){auto r=pool_+40*i;const auto flags=read(r),a=read(r+16),b=read(r+20);
  if((map_stream(a)&&!permitted(a))||(map_stream(b)&&!permitted(b)))return false;
  const bool relevant=permitted(a)||permitted(b);
  if((flags&1)&&!relevant)return false;
  if(relevant){if(!(flags&1))return false;owned_[i]=true;live=true;
   if(a==0x801c15b1|| (a>=0x801c15b1&&a<0x801c15d2)||(a>=0x801c160e&&a<0x801c1627))gauge_seen_=true;
   if(a>=0x801c16bf&&a<0x801c16d1)zero_seen_=true;
   if(a==0x801c133a|| (a>=0x801c133a&&a<0x801c136f))number_seen_=true;
  }
  if(owned_[i]&&!relevant&&((flags&1)||a||b))return false;
  if(!task_pool_.observe(i,relevant))return false;
 }
 for(unsigned i=0;i<32;++i)if(read(queue+16*i+1,1)!=0xff){if(!permitted(read(queue+16*i+4)))return false;live=true;}
 return true;
}
Step Display::start(unsigned char* bytes,std::size_t size,std::uint64_t epoch,const std::array<Side,2>& sides,unsigned side_count,unsigned display_mask,unsigned suppressed_impact_mask,unsigned recovery_mask)noexcept {
 if((side_count!=1&&side_count!=2)||active()||!bytes||size!=0x200000||!epoch)return Step::reject;
 display_mask&=(1u<<side_count)-1u;
 if(!display_mask)return Step::reject;
 if(recovery_mask&&(side_count!=2||(recovery_mask&~display_mask)||suppressed_impact_mask))return Step::reject;
 for(unsigned i=0;i<side_count;++i)if((recovery_mask&(1u<<i))&&!sides[i].damage)return Step::reject;
 if(suppressed_impact_mask && !(suppressed_impact_mask==2&&side_count==2&&display_mask==1&&sides[0].hp&&sides[0].damage==sides[0].hp))return Step::reject;
 for(unsigned i=0;i<side_count;++i)if(!(display_mask&(1u<<i))&&sides[i].damage&&!(suppressed_impact_mask&(1u<<i)))return Step::reject;
 m_=bytes;epoch_=epoch;pool_=read(0x80153360);pool_count_=read(0x80153352,2);
 if(!pool_count_||pool_count_>64||!range(pool_,pool_count_*40)||!renderer_ready()||read(0x8015bd3c)||(read(0x80153350)&1)||!empty())return Step::reject;
 if(pool_!=TaskPoolLease::address||pool_count_!=TaskPoolLease::count)return Step::reject;
 for(unsigned i=0;i<pool_count_;++i)if(read(pool_+40*i)&1)return Step::reject;
 using srw3::native_binding::hash_equal;
 if(!(hash_equal(m_+0x5ee90,0xb4,"f6729deccd0b26f9cbd6d7cda43c1fb111821de09974bb5c0dd745bee46d5885")&&hash_equal(m_+0x61c0c,0x3c,"88562ebbeadba2c0f8d1ebd7b31fda6a386d7c69319ebcded520c8229b190df4")&&hash_equal(m_+0x11d358,4,"6ae783a8d196dbe60ad5e7e720514cee010a4809ad16548189ff7b003c602f06")))return Step::reject;
 if(!hash_equal(m_+0x1c133a,0xb6,"de096450d4467bb669992d15ae884f8b008d98e9751c42544691252d2bb19913")||
    !hash_equal(m_+0x1c15b1,0xa2,"8724db8ce41f47cf97bdfb8339c569a99958178cbca5ca972e9e15c05f2d3604"))return Step::reject;
 for(unsigned i=0;i<2;++i){const auto s=sides[i];
  if(s.actor>=0xff||!range(s.raw,0x1e)||read(s.raw+0x16,2)!=s.hp)return Step::reject;
  if(i<side_count&&(!s.hp||s.damage>s.hp||(side_count==2&&i==0&&s.damage==s.hp&&suppressed_impact_mask!=2)))return Step::reject;
 }
 if(side_count==1&&sides[1].damage!=0)return Step::reject;
 if(sides[0].actor==sides[1].actor||sides[0].raw==sides[1].raw)return Step::reject;
 for(unsigned i=0;i<side_count;++i)if((display_mask&(1u<<i))&&!sides[i].damage&&!hash_equal(m_+0x1c16bf,0x12,"8ad9308298277beec758ae5c310a3198821c085d6da93747ccc563403fd9a98b"))return Step::reject;
 sides_=sides;side_count_=side_count;display_mask_=display_mask;recovery_mask_=recovery_mask;side_=ticks_=0;while(!(display_mask_&(1u<<side_)))++side_;
 for(unsigned i=0;i<2;++i){selected_[i]=read(0x8013bffc+i,1);selected_[2+i]=read(0x8013c0ac+i,1);}
 invariant_addresses_={0x8013bd28,0x8013bd34,read(0x8013bd28)+16*sides[0].actor,read(0x8013bd28)+16*sides[1].actor,sides[0].raw,sides[1].raw};
 constexpr unsigned widths[]={12,4,16,16,30,30};unsigned at=0;
 for(unsigned j=0;j<6;++j){if(!range(invariant_addresses_[j],widths[j]))return Step::reject;std::memcpy(invariant_bytes_.data()+at,m_+invariant_addresses_[j]-0x80000000,widths[j]);at+=widths[j];}std::memcpy(results_.data(),m_+0x13c108,16);
 // Fixed arena must not alias any dynamic invariant or renderer descriptor.
 for(unsigned j=0;j<6;++j)if(TaskPoolLease::overlaps(invariant_addresses_[j],widths[j]))return Step::reject;
 if(TaskPoolLease::overlaps(read(0x8013bd3c),0xa1)||!source_ok())return Step::reject;
 // Fixed queue/globals/metadata/source spans are outside this exact arena.
 if(!task_pool_.begin(bytes,size,epoch))return Step::reject;
 lease(false);setup_side();
 if(!begin_side()){
  if(!task_pool_.restore(bytes,size,epoch))return fail("pool_start_rollback");
  lease(true);phase_=Phase::idle;return Step::reject;
 }
 return Step::wait;
}
Step Display::tick(unsigned char* bytes,std::size_t size,std::uint64_t epoch)noexcept {
 if(phase_==Phase::failed)return Step::fatal;
 if(phase_==Phase::done)return Step::done;
 if(phase_==Phase::idle)return Step::reject;
 if(bytes!=m_||size!=0x200000||epoch!=epoch_)return fail("timeline_changed_no_restore");
 if(++ticks_>3600)return fail("presentation_timeout");
 using srw3::native_binding::hash_equal;
 if(!hash_equal(m_+0x1c133a,0xb6,"de096450d4467bb669992d15ae884f8b008d98e9751c42544691252d2bb19913")||!hash_equal(m_+0x1c15b1,0xa2,"8724db8ce41f47cf97bdfb8339c569a99958178cbca5ca972e9e15c05f2d3604"))return fail("renderer_source_changed");
 if(!source_ok())return fail("zero_source_changed");
 if(!task_pool_.identity(bytes,size,epoch)||!(hash_equal(m_+0x5ee90,0xb4,"f6729deccd0b26f9cbd6d7cda43c1fb111821de09974bb5c0dd745bee46d5885")&&hash_equal(m_+0x61c0c,0x3c,"88562ebbeadba2c0f8d1ebd7b31fda6a386d7c69319ebcded520c8229b190df4")&&hash_equal(m_+0x11d358,4,"6ae783a8d196dbe60ad5e7e720514cee010a4809ad16548189ff7b003c602f06")))return fail("pool_source_or_owner_changed");
 if(!renderer_ready()||read(0x80153360)!=pool_||read(0x80153352,2)!=pool_count_||!unchanged())return fail("lease_or_result_changed");
 bool live=false;if(!scan(live))return fail("renderer_ownership");
 switch(phase_){
 case Phase::zero:if(zero_seen_&&(read(signals)&1)){write(signals,read(signals)&~1u);phase_=Phase::zero_retire;delay_=0;}break;
 case Phase::zero_retire:
  if(++delay_>=1&&!live&&empty()&&zero_seen_){
   do{++side_;}while(side_<side_count_&&!(display_mask_&(1u<<side_)));
   if(side_<side_count_){setup_side();if(!begin_side())return fail("next_side_enqueue");}
   else{if(!task_pool_.restore(bytes,size,epoch))return fail("pool_restore_guard");lease(true);phase_=Phase::done;return Step::done;}
  }break;
 case Phase::gauge:if(gauge_seen_&&(read(signals)&2)){write(signals,read(signals)&~2u);phase_=Phase::prepare;return Step::palette_prepare;}break;
 case Phase::number_start:if(!enqueue(0x801c133a))return fail("number_enqueue");phase_=Phase::number;break;
 case Phase::number:if(number_seen_&&(read(signals)&1)){write(signals,read(signals)&~1u);phase_=Phase::restore;return Step::palette_restore;}break;
 case Phase::retire:
  if(++delay_>=10&&!live&&empty()&&gauge_seen_&&number_seen_){
   do{++side_;}while(side_<side_count_&&!(display_mask_&(1u<<side_)));
   if(side_<side_count_){setup_side();if(!begin_side())return fail("next_side_enqueue");}
   else{if(!task_pool_.restore(bytes,size,epoch))return fail("pool_restore_guard");lease(true);phase_=Phase::done;return Step::done;}
  }break;
 default:break;
 }return Step::wait;
}
bool Display::source_ok()const noexcept {
 bool zero=false;for(unsigned i=0;i<side_count_;++i)zero=zero||((display_mask_&(1u<<i))&&sides_[i].damage==0);
 return !zero||srw3::native_binding::hash_equal(m_+0x1c16bf,0x12,"8ad9308298277beec758ae5c310a3198821c085d6da93747ccc563403fd9a98b");
}
bool Display::begin_side()noexcept {
 if(sides_[side_].damage==0){phase_=Phase::zero;return enqueue(0x801c16bf);}
 phase_=Phase::gauge;return enqueue(0x801c15b1);
}
bool Display::palette_done(bool restore)noexcept {
 if(restore&&phase_==Phase::restore){phase_=Phase::retire;delay_=0;return true;}
 if(!restore&&phase_==Phase::prepare){phase_=Phase::number_start;return true;}
 fail("palette_sequence");return false;
}
}
