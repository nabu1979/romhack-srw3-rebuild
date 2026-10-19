#include "phase_cpu.h"
#include <cstdio>
#include <cstdlib>
using namespace srw3::visual_game;
static unsigned checks;
static void check(bool b){++checks;if(!b)std::abort();}
int main(){
 PostrestorePhaseCpu c;PostrestorePhaseSummary s;unsigned reads=0;std::uint64_t now=100;
 auto clock=[&](std::uint64_t& t)noexcept{++reads;t=now;now+=100;return true;};
 c.begin(false);c.boundary(PostrestoreBoundary::shutdown,clock);check(!c.finish(true,clock,s)&&!reads);
 c.begin(true);for(unsigned i=0;i<4;++i){auto e=static_cast<PostrestoreBoundary>(i);c.boundary(e,clock);if(i==0)for(unsigned j=0;j<100;++j)c.boundary(e,clock);}
 check(c.finish(true,clock,s)&&s.valid&&s.clock_reads==5&&reads==5&&!s.error&&!s.incomplete);for(auto v:s.cpu_ns)check(v==100);check(!c.finish(true,clock,s)&&reads==5);
 for(unsigned missing=0;missing<4;++missing){c.begin(true);reads=0;for(unsigned i=0;i<4;++i)if(i!=missing)c.boundary(static_cast<PostrestoreBoundary>(i),clock);check(c.finish(true,clock,s)&&!s.valid&&s.incomplete&&reads<=4);}
 c.begin(true);reads=0;c.boundary(PostrestoreBoundary::shutdown,clock);c.boundary(PostrestoreBoundary::map_setup,clock);c.boundary(PostrestoreBoundary::map_setup,clock);check(c.finish(true,clock,s)&&s.error&&!s.valid&&reads==2);
 c.begin(true);reads=0;c.boundary(PostrestoreBoundary::shutdown,clock);c.boundary(PostrestoreBoundary::map_setup,clock);c.boundary(PostrestoreBoundary::shutdown,clock);check(c.finish(true,clock,s)&&s.error&&!s.valid&&reads==2);
 c.begin(true);reads=0;c.boundary(static_cast<PostrestoreBoundary>(99),clock);check(c.finish(true,clock,s)&&s.error&&reads==0);
 c.begin(true);reads=0;c.boundary(PostrestoreBoundary::shutdown,clock);check(c.finish(false,clock,s)&&s.incomplete&&!s.valid&&reads==1);
 c.begin(true);reads=0;auto fail=[&](std::uint64_t&)noexcept{++reads;return false;};c.boundary(PostrestoreBoundary::shutdown,fail);for(unsigned i=0;i<4;++i)c.boundary(static_cast<PostrestoreBoundary>(i),clock);check(c.finish(true,clock,s)&&s.error&&reads==1&&s.clock_reads==1);
 c.begin(true);reads=0;now=1000;c.boundary(PostrestoreBoundary::shutdown,clock);now=0;c.boundary(PostrestoreBoundary::map_setup,clock);check(c.finish(true,clock,s)&&s.error&&reads==2);
 c.begin(true);reads=0;now=UINT64_MAX-4;auto large=[&](std::uint64_t& t)noexcept{++reads;t=now++;return true;};for(unsigned i=0;i<4;++i)c.boundary(static_cast<PostrestoreBoundary>(i),large);check(c.finish(true,large,s)&&s.valid&&reads==5);for(auto v:s.cpu_ns)check(v==1);
 c.begin(true);c.boundary(PostrestoreBoundary::shutdown,clock);c=PostrestorePhaseCpu{};check(!c.finish(true,clock,s));
 std::printf("PASS %u bounded phase CPU checks\n",checks);
}
