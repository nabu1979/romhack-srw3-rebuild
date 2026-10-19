// Private authored offline source-effect comparison; no new license grant.
#include "../sfc-normal-move-lease-v2/move_lease.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstdint>
namespace mv=srw3::normal_move_lease_v2;
unsigned checks=0;
#define CHECK(x) do {++checks;if(!(x)){std::fprintf(stderr,"check failed line %d\n",__LINE__);std::exit(1);}}while(0)
std::uint32_t word(){unsigned char b[4];CHECK(std::fread(b,1,4,stdin)==4);return std::uint32_t(b[0])|(std::uint32_t(b[1])<<8)|(std::uint32_t(b[2])<<16)|(std::uint32_t(b[3])<<24);}
mv::Error apply(mv::Lease&l,unsigned op,unsigned raw,const mv::Snapshot&s){switch(op){case 0:return l.begin(s);case 1:return l.origin_saved(s);case 2:return l.destination(s);case 3:return l.eligibility(raw,s);case 4:return l.planned(s);case 5:return l.next(raw,s);case 6:return l.tick(raw,s);case 7:return l.cancel(s);case 8:CHECK(raw==0x6002);return l.post_move_mark(false,s);case 9:CHECK(raw==0x6002);return l.post_move_mark(true,s);default:std::abort();}}
int main(){const auto cases=word();CHECK(cases==96);unsigned frames=0;
 for(unsigned c=0;c<cases;++c){mv::Lease l;const auto n=word();CHECK(n>=7&&n<300);
  for(unsigned f=0;f<n;++f){const auto op=word(),raw=word();mv::Snapshot s;std::uint32_t* fields[]={&s.actor,&s.selected,&s.origin_x,&s.origin_y,&s.dest_x,&s.dest_y,&s.cursor,&s.dx,&s.dy,&s.interpolation_x,&s.interpolation_y,&s.work_en,&s.roster_en,&s.cost};for(auto*p:fields)*p=word();
   CHECK(std::fread(s.record.data(),1,s.record.size(),stdin)==s.record.size());CHECK(std::fread(s.occupancy.data(),1,s.occupancy.size(),stdin)==s.occupancy.size());CHECK(std::fread(s.path.data(),1,s.path.size(),stdin)==s.path.size());
   const auto before=l.view();auto bad=s;bad.selected=74;CHECK(apply(l,op,raw,bad)!=mv::Error::none);CHECK(mv::equal(before,l.view()));
   CHECK(apply(l,op,raw,s)==mv::Error::none);++frames;
  }
  CHECK(l.view().post_marked&&l.view().movement_completed&&l.view().phase==mv::Phase::cancelled);
 }
 CHECK(std::fgetc(stdin)==EOF);std::printf("PASS %u checks, %u synthetic source-derived frames in 96 cases; no guest/save input\n",checks,frames);
}
