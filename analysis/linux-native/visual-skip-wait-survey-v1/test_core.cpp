#include "survey_core.h"
#include <cstdlib>
#define CHECK(x) do { if(!(x))std::abort(); } while(false)
using srw3::wait_survey::Core;using srw3::wait_survey::Result;
int main(){
 Core<> c;Result r;c.count(0);c.close();CHECK(!c.finish(true,r));
 c.begin();for(unsigned i=0;i<5;++i)for(unsigned j=0;j<=i;++j)c.count(i);
 c.close();c.count(0);CHECK(c.finish(true,r)&&r.valid&&r.normal);
 for(unsigned i=0;i<5;++i)CHECK(r.counts[i]==i+1);CHECK(!c.finish(true,r));
 c.begin();c.count(0);c.close();CHECK(c.finish(false,r)&&!r.valid&&!r.normal&&r.counts[0]==1);
 c.begin();c.begin();c.close();CHECK(c.finish(true,r)&&!r.valid);
 c.begin();c.close();c.begin();CHECK(c.finish(true,r)&&!r.valid);
 c.begin();c.count(5);c.close();CHECK(c.finish(true,r)&&!r.valid);
 c.begin();c.close();CHECK(c.finish(true,r)&&r.valid);for(auto v:r.counts)CHECK(v==0);
 Core<2> small;small.begin();for(int i=0;i<3;++i)small.count(0);small.close();
 CHECK(small.finish(true,r)&&!r.valid&&r.counts[0]==2);
}
