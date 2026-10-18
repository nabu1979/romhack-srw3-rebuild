#include "irq_cost_core.h"
#include <cstdio>
#include <cstdlib>
using namespace srw3::irq_cost;
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x))std::abort();}while(0)
int main(){
 Core c;Result r;Counters a{{10,20,30,40,50,60}},b{{12,24,36,48,60,72}};
 c.close(9,true,b);CHECK(!c.finish(true,r));
 c.begin(100,true,a);CHECK(c.active());c.close(170,true,b);CHECK(c.pending()&&!c.active());
 CHECK(c.finish(true,r)&&r.valid&&r.normal&&r.cpu_ns==70&&r.clocks==2&&r.errors==0);
 for(unsigned i=0;i<6;++i)CHECK(r.delta[i]==2*(i+1));
 CHECK(!c.finish(true,r));
 c.begin(200,true,a);c.close(270,true,b);CHECK(c.finish(false,r)&&!r.valid&&!r.normal&&r.cpu_ns==70);
 for(unsigned i=0;i<6;++i){auto x=b;x.value[i]=a.value[i]-1;c.begin(0,true,a);c.close(3,true,x);CHECK(c.finish(true,r)&&!r.valid&&r.errors==1&&r.delta[i]==0);}
 c.begin(10,true,a);c.close(9,true,b);CHECK(c.finish(true,r)&&!r.valid&&r.cpu_ns==0);
 c.begin(0,false,a);c.close(5,true,b);CHECK(c.finish(true,r)&&!r.valid&&r.errors==1);
 c.begin(0,true,a);c.close(0,false,b);CHECK(c.finish(true,r)&&!r.valid&&r.errors==1);
 c.begin(0,true,a);c.begin(1,true,b);c.close(5,true,b);CHECK(c.finish(true,r)&&!r.valid&&r.clocks==2);
 c.begin(0,true,a);c.close(5,true,b);c.begin(10,true,a);CHECK(c.finish(true,r)&&!r.valid&&!c.active());
 c.begin(20,true,a);c.close(25,true,b);CHECK(c.finish(true,r)&&r.valid&&r.cpu_ns==5);
 std::printf("PASS core %u checks\n",checks);
}
