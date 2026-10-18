#include "profile_core.h"
#include <cstdio>
#include <cstdlib>
using namespace srw3::visual_profile;
static unsigned checks=0;
#define CHECK(x) do { ++checks; if(!(x)){std::fprintf(stderr,"check failed line %d\n",__LINE__);std::exit(1);} } while(0)
int main(){
    Core c;CHECK(!c.active());CHECK(c.enter(gpu,100)==0);c.count(timer_read);
    c.begin(100);c.clock_call();auto a=c.enter(audio,110);auto s=c.enter(spu,120);
    c.leave(s,150);c.leave(a,170);auto g=c.enter(gpu,180);c.leave(g,200);
    auto cdtoken=c.enter(cd,205);s=c.enter(spu,210);c.leave(s,220);c.leave(cdtoken,225);
    c.count(gpustat_read);c.count(timer_read);c.count(timer_read);c.clock_call();auto r=c.end(240);
    CHECK(r.valid);CHECK(r.total==140);CHECK(r.ns[audio]==30);CHECK(r.ns[spu]==40);
    CHECK(r.ns[gpu]==20);CHECK(r.ns[cd]==10);CHECK(r.unclassified==40);
    CHECK(r.calls[audio]==1&&r.calls[spu]==2&&r.calls[gpu]==1&&r.calls[cd]==1);
    CHECK(r.counts[gpustat_read]==1&&r.counts[timer_read]==2&&r.clock_calls==2);
    CHECK(r.total==r.unclassified+r.ns[0]+r.ns[1]+r.ns[2]+r.ns[3]);
    c.begin(300);auto old=c.enter(cd,301);r=c.end(310);CHECK(!r.valid&&r.incomplete==1);
    c.begin(400);auto next=c.enter(cd,401);CHECK(next!=old);c.leave(old,402);c.leave(next,403);r=c.end(404);CHECK(!r.valid&&r.errors==1);
    c.begin(500);c.enter(gpu,501);c.enter(spu,502);c.leave(UINT64_MAX,503);r=c.end(504);CHECK(!r.valid&&r.incomplete==2);
    c.begin(600);CHECK(c.enter(category_count,601)==0);c.count(counter_count);r=c.end(602);CHECK(!r.valid&&r.errors==2);
    c.begin(700);auto x=c.enter(spu,699);c.leave(x,701);r=c.end(702);CHECK(!r.valid);
    c.begin(800);for(unsigned i=0;i<32;i++)CHECK(c.enter(gpu,801+i)!=0);CHECK(c.enter(gpu,834)==0);r=c.end(835);CHECK(!r.valid&&r.incomplete==32);
    c.begin(900);c.clock_error();r=c.end(901);CHECK(!r.valid);
    c.begin(1000);r=c.end(1001);CHECK(r.valid&&r.total==1&&r.unclassified==1&&r.calls[gpu]==0);
    c.leave(old,1002);CHECK(!c.active());CHECK(c.end(1100).total==1);
    // Recursive category calls charge each elapsed CPU interval exactly once.
    c.begin(0);a=c.enter(gpu,1);s=c.enter(gpu,2);c.leave(s,3);c.leave(a,4);r=c.end(5);
    CHECK(r.valid&&r.ns[gpu]==3&&r.calls[gpu]==2&&r.unclassified==2);
    std::printf("PASS profile core %u checks\n",checks);
}
