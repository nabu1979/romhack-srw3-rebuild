#include "cd_wait_plan.hpp"
#include <cstdio>
#include <cstdlib>
#include <limits>
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#x);std::abort();}}while(0)
using namespace srw3::cd_wait;
static Observation fixture() {
 Observation o;o.epoch=1;o.proofs=all_proofs;o.counter=10;
 o.clock={1000,980,10000,20000,30000,2000,1980,20};
 o.irq={1000,100,1000,900,0x80000000,500,0x3fff-500};
 o.gpu_polls=10;o.gpu_room=989;o.stores=100;o.mmio=60;
 auto&g=o.cpu.gpr;g[1]=0x80140000;g[3]=9;g[4]=0xffffffff;g[5]=0x1f801110;
 g[18]=0x80125924;g[19]=2;g[29]=0x801fe000;g[31]=0x800feae4;
 o.witness={0x1f801814,0x1f801110,30,50,0,0,400,{0x800fea24,0,0,400}};
 return o;
}
static void step(Observation&o,unsigned q=96) {
 o.clock.cycle+=q;o.clock.synced+=q;o.clock.timer_tick-=q;o.clock.distance-=q;
 o.irq.cycle+=q;o.irq.entry+=19;o.irq.fast_none+=19;o.irq.maintenance+=19;o.irq.room-=19;
 ++o.counter;++o.cpu.gpr[3];++o.gpu_polls;--o.gpu_room;o.stores+=5;o.mmio+=3;
}
static Plan train(Planner&p,Observation&o){CHECK(!p.observe(o));Plan r;for(unsigned i=0;i<4;++i){step(o);r=p.observe(o);if(i<3)CHECK(!r);}return r;}
int main(){
 Planner p;auto o=fixture();auto r=train(p,o);CHECK(r);CHECK(r.cycles==r.loops*96);CHECK(r.cycles<o.clock.distance);
 CHECK(r.loops<=o.gpu_room&&r.loops*19<=o.irq.room);CHECK(!p.observe(o));
 for(unsigned bit=0;bit<12;++bit){p.reset();o=fixture();o.proofs^=1u<<bit;CHECK(!train(p,o));}
 p.reset();o=fixture();CHECK(!p.observe(o));for(unsigned i=0;i<3;++i){step(o);CHECK(!p.observe(o));}
 step(o);o.cpu.absorb[4]=1;CHECK(!p.observe(o)); // no timing fixed point
 p.reset();o=fixture();CHECK(!p.observe(o));step(o);o.witness.getter=1;CHECK(!p.observe(o));
 p.reset();o=fixture();CHECK(!p.observe(o));step(o);++o.mmio;CHECK(!p.observe(o));
 p.reset();o=fixture();CHECK(!p.observe(o));step(o);++o.irq.entry;CHECK(!p.observe(o));
 p.reset();o=fixture();CHECK(!p.observe(o));step(o);++o.epoch;CHECK(!p.observe(o));
 p.reset();o=fixture();CHECK(!p.observe(o));step(o);o.clock.lag=21;--o.clock.synced;CHECK(!p.observe(o));
 // Each independently limiting bound remains strict; boundary iteration stays original.
 for(unsigned kind=0;kind<4;++kind){p.reset();o=fixture();
   if(kind==0){o.gpu_polls=994;o.gpu_room=5;}
   if(kind==1){o.irq.maintenance=0x3fff-95;o.irq.room=95;}
   if(kind==2){o.counter=counter_limit-4;o.cpu.gpr[3]=o.counter-1;}
   if(kind==3){o.clock.timer_tick=501;o.clock.distance=481;}
   r=train(p,o);CHECK(r&&r.loops==1);
 }
 p.reset();o=fixture();o.clock.timer_tick=405;o.clock.distance=385;r=train(p,o);CHECK(!r);
 p.reset();o=fixture();o.counter=counter_limit-3;o.cpu.gpr[3]=o.counter-1;r=train(p,o);CHECK(!r);
 p.reset();o=fixture();o.irq.entry=std::numeric_limits<std::uint64_t>::max()-80;r=train(p,o);CHECK(!r);
 // Exact observation comparison rejects stale requests, including unchanged CPU with new scope.
 o=fixture();auto b=o;CHECK(same_observation(o,b));++b.epoch;CHECK(!same_observation(o,b));
 std::puts("PASS planner: four stable native loops, affine state, strict event/poll/tick/maintenance bounds, stale/reset rejection");
}
