// Authored design test only. No runtime/owner integration and no game data.
#include "../sfc-owned-packet/sfc_owned_packet.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
namespace r=srw3::sfc_resolution;
namespace p=srw3::sfc_owned_packet;
static unsigned checks=0;
#define CHECK(x) do { ++checks; if(!(x)) { std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); std::exit(1); } } while(0)
struct Projection {
 std::array<unsigned,2> commit_flags{}, hp{};
 bool counter_executed=false;
};
// Test-only projection of the statically reviewed, unlinked PS1 consumer path.
// Both packets have already been generated. Never used to choose RNG draws.
static Projection projection(const std::array<p::Packet,2>& a,unsigned h0,unsigned h1) {
 Projection q{{a[0].ps1_flags,a[1].ps1_flags},{h0,h1},!a[0].arithmetic.lethal};
 q.hp[1]-=a[0].arithmetic.damage_result;
 if(q.counter_executed) q.hp[0]-=a[1].arithmetic.damage_result;
 else q.commit_flags[1]&=~8u;
 return q;
}
static r::Input input() {
 return {r::Profile::sfc_ordinary_explicit_state_v1,
 r::NeutralEvidence::declared_neutral_fixture,
 r::StatusEncoding::sfc_raw_status_and_flag_words,
 100,10,20,10,20,0,0,0,0,0};
}
static r::RngState taps(unsigned pointer,const std::array<unsigned,4>& words) {
 r::RngState s{};s.byte_pointer=pointer;
 for(unsigned i=0;i<4;++i) {
  const unsigned at=(pointer+2*i)&126u;
  s.words[((at+128u-0x6eu)&126u)/2]=static_cast<unsigned short>(words[i]);
 }
 return s;
}
struct Pair {std::array<p::Packet,2> packet{};r::RngState after{};};
static Pair calculate(const r::RngState& before,unsigned h0,unsigned h1) {
 Pair z{};z.after=before;
 // Artificial core values. Original HP is used in each direction.
 CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,input(),10,h1,1},z.after,z.packet[0])==p::Error::none);
 CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,input(),20,h0,0},z.after,z.packet[1])==p::Error::none);
 return z;
}
static bool same(const r::RngState& a,const r::RngState& b) {
 return a.words==b.words&&a.byte_pointer==b.byte_pointer;
}
int main() {
 for(unsigned pointer=0;pointer<128;pointer+=2) {
  for(bool critical:{false,true}) {
   auto s=taps(pointer,{0,critical?0u:255u,0,critical?0u:255u});
   const unsigned d0=critical?20:10,d1=critical?40:20;
   auto baseline=calculate(s,100,100);
   CHECK(baseline.packet[0].resolution.draw_count==2);
   CHECK(baseline.packet[1].resolution.draw_count==2);
   CHECK(baseline.packet[0].arithmetic.damage_result==d0);
   CHECK(baseline.packet[1].arithmetic.damage_result==d1);
   for(unsigned h1:{d0-1,d0,d0+1})for(unsigned h0:{d1-1,d1,d1+1}) {
    auto z=calculate(s,h0,h1);auto q=projection(z.packet,h0,h1);
    CHECK(same(z.after,baseline.after)); // lethal does NOT omit counter draws
    CHECK(z.packet[0].arithmetic.lethal==(h1<=d0));
    CHECK(z.packet[1].arithmetic.lethal==(h0<=d1)); // computed even if first killed
    CHECK(q.counter_executed==(h1>d0));
    CHECK(q.hp[1]==(h1>d0?h1-d0:0));
    CHECK(q.hp[0]==(h1<=d0?h0:(h0>d1?h0-d1:0)));
    CHECK(bool(q.commit_flags[0]&8)==(h1<=d0));
    CHECK(bool(q.commit_flags[1]&8)==(h1>d0&&h0<=d1));
    CHECK((q.commit_flags[1]&~8u)==(z.packet[1].ps1_flags&~8u));
    CHECK(z.packet[1].arithmetic.damage_result==(h0<d1?h0:d1));
   }
  }
  // Both miss; only the per-direction hit draw is consumed.
  auto ri=input();ri.adjusted_hit=0;auto s=taps(pointer,{99,99,0,0});
  const auto before=s;std::array<p::Packet,2> a{};
  for(unsigned i=0;i<2;++i) {
   CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,ri,10,1,i==0?1u:0u},s,a[i])==p::Error::none);
   CHECK(a[i].resolution.draw_count==1&&!a[i].arithmetic.lethal);
  }
  CHECK(s.byte_pointer==((before.byte_pointer+4)&126u));
  auto q=projection(a,1,1);CHECK(q.counter_executed&&q.hp[0]==1&&q.hp[1]==1);
  // First miss, reverse lethal: counter is executed and consumes its own draws.
  auto x=taps(pointer,{99,0,255,0});auto miss=input();miss.adjusted_hit=0;
  CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,miss,10,1,1},x,a[0])==p::Error::none);
  CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,input(),20,20,0},x,a[1])==p::Error::none);
  CHECK(a[0].resolution.draw_count==1&&a[1].resolution.draw_count==2);
  q=projection(a,20,1);CHECK(q.counter_executed&&q.hp[0]==0&&q.hp[1]==1);
  CHECK(x.byte_pointer==((pointer+6)&126u));
  // First lethal, reverse miss: counter is calculated (one draw), not executed.
  x=taps(pointer,{0,255,99,0});
  CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,input(),10,10,1},x,a[0])==p::Error::none);
  CHECK(p::evaluate({p::Profile::explicit_neutral_normal_attack,miss,20,100,0},x,a[1])==p::Error::none);
  CHECK(a[0].resolution.draw_count==2&&a[1].resolution.draw_count==1);
  q=projection(a,100,10);CHECK(!q.counter_executed&&q.hp[0]==100&&q.hp[1]==0);
  CHECK(x.byte_pointer==((pointer+6)&126u));
 }
 std::printf("PASS %u pure design checks; no game execution\n",checks);
}
