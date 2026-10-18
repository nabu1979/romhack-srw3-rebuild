#include "postrestore_counts.h"
#include <cstdio>
#include <cstdlib>
using namespace srw3::visual_game;
static unsigned checks;
static void check(bool b){++checks;if(!b)std::abort();}
int main(){
 PostrestoreCounts<3> c;PostrestoreSummary s;
 check(!c.finish(true,s));c.begin(false);c.observe(0);check(!c.finish(true,s));
 c.begin(true);c.observe(0x6002);check(c.finish(true,s)&&s.immediate==1&&!s.pending&&!s.completion&&s.valid&&!s.incomplete&&!s.capped);check(!c.finish(true,s));
 c.begin(true);c.observe(0);c.observe(0);c.observe(0x6002);check(c.finish(true,s)&&s.pending==2&&s.completion==1&&s.valid&&!s.capped);
 c.begin(true);for(unsigned i=0;i<10;++i)c.observe(0);c.observe(0x6002);check(c.finish(true,s)&&s.pending==3&&!s.completion&&s.capped&&!s.valid&&!s.incomplete);
 c.begin(true);c.observe(0);check(c.finish(false,s)&&s.pending==1&&!s.valid&&s.incomplete);check(!c.finish(false,s));
 c.begin(true);c.observe(123);c.observe(0x6002);check(c.finish(true,s)&&!s.valid&&!s.incomplete);
 c.begin(true);c.observe(0x6002);c.observe(0);check(c.finish(true,s)&&!s.valid&&s.immediate==1&&!s.pending);
 c.begin(true);check(c.finish(true,s)&&!s.valid&&s.incomplete);
 c.begin(true);c.observe(0);c=PostrestoreCounts<3>{};check(!c.finish(true,s));
 std::printf("PASS %u bounded counter checks\n",checks);
}
