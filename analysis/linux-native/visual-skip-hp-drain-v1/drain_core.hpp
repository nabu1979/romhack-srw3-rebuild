#pragma once
#include <array>
#include <cstdint>
namespace srw_drain_v1 {
enum class Decision { original, replay, stop };
// Values are internal qualification data, never diagnostic output.
struct View {
 std::uint64_t epoch{},battle{};
 std::uint32_t p{},scene{},sp{},gp{},s0{},s1{},saved_ra{},saved_s0{};
 std::array<std::uint16_t,3> queue{};
 std::array<std::uint8_t,3> done{};
 std::array<std::uint8_t,2> counts{};
 std::array<std::uint16_t,2> flags{},amount{},remainder{},hp{},max_hp{},en{},pending_en{};
 std::array<std::uint8_t,2> receiving_en{};
 bool supported{},task_retired{};
};
inline bool same(const View&a,const View&b) noexcept {
 return a.epoch==b.epoch&&a.battle==b.battle&&a.p==b.p&&a.scene==b.scene&&a.sp==b.sp&&a.gp==b.gp&&a.s0==b.s0&&a.s1==b.s1&&a.saved_ra==b.saved_ra&&a.saved_s0==b.saved_s0&&a.queue==b.queue&&a.done==b.done&&a.counts==b.counts&&a.flags==b.flags&&a.amount==b.amount&&a.remainder==b.remainder&&a.hp==b.hp&&a.max_hp==b.max_hp&&a.en==b.en&&a.pending_en==b.pending_en&&a.receiving_en==b.receiving_en&&a.supported==b.supported&&a.task_retired==b.task_retired;
}
class Core {
 View expected_{};bool armed_{};unsigned complete_mask_{},added_{};std::array<unsigned,2> side_added_{};bool stopped_{};
 static bool first(const View&v,unsigned side) noexcept {
  const unsigned d=side?357:325,q=d-d/4;
  return v.supported&&v.task_retired&&v.epoch&&v.battle&&
   (v.p&0x19eu)==(side?6u:4u)&&(v.scene&0x100400u)==0x400u&&
   !(v.sp&3)&&v.sp>=0x801f0000u&&v.sp<=0x801fffe8u&&v.gp==0x8013bcf0u&&v.s0==0x80150000u&&v.s1==5&&v.saved_ra==0x80068b14u&&v.saved_s0==0x8015bd44u&&
   v.queue==std::array<std::uint16_t,3>{{static_cast<std::uint16_t>(q),0,0}}&&
   v.done==std::array<std::uint8_t,3>{{255,255,255}}&&v.counts==std::array<std::uint8_t,2>{{1,1}}&&
   v.flags==std::array<std::uint16_t,2>{{3,2}}&&v.amount==std::array<std::uint16_t,2>{{325,357}}&&
   v.remainder==std::array<std::uint16_t,2>{{0,static_cast<std::uint16_t>(side?0:357)}}&&
   v.hp==std::array<std::uint16_t,2>{{static_cast<std::uint16_t>(side?800-d/4:800),static_cast<std::uint16_t>(side?575:900-d/4)}}&&
   v.max_hp==std::array<std::uint16_t,2>{{800,900}}&&v.en==std::array<std::uint16_t,2>{{91,80}}&&
   v.pending_en==std::array<std::uint16_t,2>{{0,0}}&&v.receiving_en==std::array<std::uint8_t,2>{{0,0}};
 }
 void predict(const View&v) noexcept {expected_=v;unsigned d=v.queue[0]>>2;if(!d)d=1;expected_.queue[0]-=d;const unsigned recipient=(v.p&2)?0:1;expected_.hp[recipient]-=d;}
public:
 bool armed()const noexcept{return armed_;}
 unsigned added()const noexcept{return added_;}
 unsigned completed_sides()const noexcept{return (complete_mask_&1)+((complete_mask_>>1)&1);}
 void reset()noexcept{*this=Core{};}
 Decision completed_return(const View&v)noexcept {
  if(stopped_)return Decision::stop;
  const unsigned side=(v.p>>1)&1;
  if(armed_){
   if(!same(v,expected_)){stopped_=true;return Decision::stop;}
   if(!v.queue[0]){armed_=false;complete_mask_|=1u<<side;return Decision::original;}
   if(added_>=40||side_added_[side]>=20){stopped_=true;return Decision::stop;}
  }else{
   if(complete_mask_&(1u<<side)){if(v.queue[0]||v.queue[1]||v.queue[2]){stopped_=true;return Decision::stop;}return Decision::original;}
   if(!first(v,side))return Decision::original;
  }
  predict(v);armed_=true;++added_;++side_added_[side];return Decision::replay;
 }
};
}
