#pragma once
#include <cstdint>
struct SrwAndroidPhaseTiming {
 enum Phase { guest_between_vblank, sw_prepare_upload, present_wait, pacer_wait };
 struct Sample { double ms[4]{}; };
 std::uint64_t ticks[4]{},previous[4]{},last_exit{}; bool exited{},sample_started{};
 void add(Phase p,std::uint64_t begin,std::uint64_t end){if(end>=begin)ticks[p]+=end-begin;}
 void enter(std::uint64_t now){if(exited)add(guest_between_vblank,last_exit,now);exited=false;}
 void leave(std::uint64_t now){last_exit=now;exited=true;}
 Sample sample(bool ready,std::uint64_t frequency){
  Sample s;
  if(!sample_started){for(unsigned i=0;i<4;++i)previous[i]=ticks[i];sample_started=true;return s;}
  if(!ready||!frequency)return s;
  for(unsigned i=0;i<4;++i){s.ms[i]=double(ticks[i]-previous[i])*1000.0/frequency;previous[i]=ticks[i];}
  return s;
 }
};
