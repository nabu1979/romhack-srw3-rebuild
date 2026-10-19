// Private authored synthetic tests; no new license grant.
#include "move_lease.hpp"
#include <iostream>
#include <stdexcept>
#include <utility>
namespace m=srw3::normal_move_lease_v2;
unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
m::Snapshot snapshot(unsigned x=10,unsigned y=10,unsigned actor=10){
 m::Snapshot s;s.actor=s.selected=actor;s.record[0]=x;s.record[1]=y;s.record[2]=7;s.record[3]=2;
 s.occupancy.fill(255);s.occupancy[y*64+x]=actor;s.path.fill(255);
 s.origin_x=s.dest_x=x;s.origin_y=s.dest_y=y;s.work_en=s.roster_en=150;return s;
}
void init(m::Lease&l,m::Snapshot&s){CHECK(l.begin(s)==m::Error::none);CHECK(l.origin_saved(s)==m::Error::none);}
void delta(unsigned dir,int&x,int&y){x=dir==8?1:dir==4?-1:0;y=dir==2?1:dir==1?-1:0;}
void plan(m::Lease&l,m::Snapshot&s,unsigned dir,unsigned cost){
 int x,y;delta(dir,x,y);s.dest_x=s.origin_x+x;s.dest_y=s.origin_y+y;s.path[0]=dir;s.path[1]=255;s.cost=cost;
 CHECK(l.destination(s)==m::Error::none);CHECK(l.eligibility(0x5003,s)==m::Error::none);CHECK(l.planned(s)==m::Error::none);
}
void start(m::Lease&l,m::Snapshot&s){
 int x,y;delta(s.path[s.cursor-m::path_base],x,y);s.dx=std::uint8_t(x);s.dy=std::uint8_t(y);++s.cursor;
 s.occupancy[s.origin_y*64+s.origin_x]=255;
 CHECK(l.next(0x5003,s)==m::Error::none);
}
void finish_step(m::Lease&l,m::Snapshot&s){
 int x,y;delta(s.path[s.cursor-m::path_base-1],x,y);s.record[0]+=x;s.record[1]+=y;s.interpolation_x=s.interpolation_y=0;
 CHECK(l.tick(0x6001,s)==m::Error::none);
}
void finish(m::Lease&l,m::Snapshot&s){
 s.record[0]=s.dest_x;s.record[1]=s.dest_y;s.occupancy[s.dest_y*64+s.dest_x]=s.actor;
 if(s.cost!=255){s.work_en-=s.cost;s.roster_en-=s.cost;}s.dx=s.dy=0;
 CHECK(l.next(0x5001,s)==m::Error::none);CHECK(l.view().movement_completed);
}
void cancel(m::Lease&l,m::Snapshot&s){
 s.occupancy[s.dest_y*64+s.dest_x]=255;s.occupancy[s.origin_y*64+s.origin_x]=s.actor;
 s.record[0]=s.origin_x;s.record[1]=s.origin_y;s.record[3]|=4;
 if(s.cost!=255){s.work_en+=s.cost;s.roster_en+=s.cost;}
 CHECK(l.cancel(s)==m::Error::none);CHECK(l.view().phase==m::Phase::cancelled);
}
template<class F>void rejected(m::Lease&l,F fn,m::Error expected){const auto before=l.view();CHECK(fn()==expected);CHECK(m::equal(before,l.view()));}
void run(){
 // All map-edge positions and four directions, with original energy sentinel.
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x)for(unsigned dir:{1,2,4,8}){
  int dx,dy;delta(dir,dx,dy);if(int(x)+dx<0||int(x)+dx>=64||int(y)+dy<0||int(y)+dy>=64)continue;
  m::Lease l;auto s=snapshot(x,y,(x+y)%74);init(l,s);plan(l,s,dir,(x+y)%2?3:255);start(l,s);
  for(unsigned count:{16,1}){s.interpolation_x=count;CHECK(l.tick(0,s)==m::Error::none);CHECK(l.view().record[0]==x&&l.view().record[1]==y);}
  finish_step(l,s);finish(l,s);CHECK(l.unchanged(s)==m::Error::none);cancel(l,s);CHECK(s.work_en==150&&s.roster_en==150);
  rejected(l,[&]{return l.cancel(s);},m::Error::sequence);l.invalidate();CHECK(l.view().phase==m::Phase::idle);
 }
 {m::Lease l;auto s=snapshot();init(l,s);s.dest_x=11;s.occupancy[10*64+11]=12;rejected(l,[&]{return l.destination(s);},m::Error::occupancy);}
 {m::Lease l;auto s=snapshot();init(l,s);s.dest_x=64;rejected(l,[&]{return l.destination(s);},m::Error::geometry);}
 for(unsigned bad:{0,3,5,6,7,9,15,254}){
  m::Lease l;auto s=snapshot();init(l,s);s.dest_x=11;CHECK(l.destination(s)==m::Error::none);CHECK(l.eligibility(0x5003,s)==m::Error::none);s.path[0]=bad;
  rejected(l,[&]{return l.planned(s);},m::Error::path);
 }
 {m::Lease l;auto s=snapshot();init(l,s);s.dest_x=11;CHECK(l.destination(s)==m::Error::none);CHECK(l.eligibility(0x5001,s)==m::Error::none);
  CHECK(l.view().phase==m::Phase::cursor);rejected(l,[&]{return l.planned(s);},m::Error::sequence);}
 for(unsigned variant=0;variant<8;++variant){
  m::Lease l;auto s=snapshot();init(l,s);plan(l,s,8,3);auto bad=s;unsigned raw=0x5003;m::Error want=m::Error::result;
  bad.cursor++;bad.dx=1;bad.occupancy[10*64+10]=255;
  switch(variant){case 0:raw=0x5001;break;case 1:bad.dx=255;break;case 2:bad.cursor++;want=m::Error::path;break;
   case 3:bad.path[0]=4;want=m::Error::path;break;case 4:bad.selected++;want=m::Error::identity;break;
   case 5:bad.record[3]|=1;want=m::Error::record;break;case 6:bad.occupancy[9]=1;want=m::Error::occupancy;break;
   case 7:bad.work_en--;want=m::Error::energy;break;}
  rejected(l,[&]{return l.next(raw,bad);},want);
 }
 {m::Lease l;auto s=snapshot();init(l,s);plan(l,s,8,3);start(l,s);
  rejected(l,[&]{return l.tick(0,s);},m::Error::result);s.interpolation_y=1;
  rejected(l,[&]{return l.tick(0x6001,s);},m::Error::result);s.interpolation_y=0;
  rejected(l,[&]{return l.tick(0x6001,s);},m::Error::record);
  rejected(l,[&]{return l.tick(0x6002,s);},m::Error::result);finish_step(l,s);
  auto bad=s;bad.dx=bad.dy=0;bad.occupancy[s.dest_y*64+s.dest_x]=s.actor;
  rejected(l,[&]{return l.next(0x5001,bad);},m::Error::energy);finish(l,s);
  bad=s;bad.record[0]=s.origin_x;bad.occupancy[s.dest_y*64+s.dest_x]=255;bad.occupancy[s.origin_y*64+s.origin_x]=s.actor;
  bad.work_en+=3;bad.roster_en+=3;rejected(l,[&]{return l.cancel(bad);},m::Error::record);cancel(l,s);
 }
 // Exact mark, suppression, every-byte rejection, post-mark cancellation,
 // then a fresh transaction after revocation. No mark may be applied twice.
 for(bool suppressed:{false,true})for(unsigned a:{0,10,73})for(unsigned flags=0;flags<256;++flags){
  m::Lease l;auto s=snapshot(10,10,a);s.record[3]=flags;s.record[7]=255-flags;init(l,s);
  rejected(l,[&]{return l.post_move_mark(suppressed,s);},m::Error::sequence);
  plan(l,s,8,3);start(l,s);finish_step(l,s);finish(l,s);
  auto marked=s;if(!suppressed){marked.record[7]|=8;marked.record[3]&=std::uint8_t(~4u);}
  for(unsigned byte=0;byte<16;++byte){auto bad=marked;bad.record[byte]^=1;
   rejected(l,[&]{return l.post_move_mark(suppressed,bad);},m::Error::record);}
  CHECK(l.post_move_mark(suppressed,marked)==m::Error::none);s=marked;
  CHECK(l.view().post_marked);CHECK(l.unchanged(s)==m::Error::none);
  rejected(l,[&]{return l.post_move_mark(suppressed,s);},m::Error::sequence);
  cancel(l,s);CHECK(l.view().record[7]==marked.record[7]);
  l.invalidate();s=snapshot(12,12,a);init(l,s);plan(l,s,1,255);start(l,s);finish_step(l,s);finish(l,s);
  s.record[7]|=8;s.record[3]&=std::uint8_t(~4u);CHECK(l.post_move_mark(false,s)==m::Error::none);
 }
 // No-distance execution still has a completed movement history. Equal
 // coordinates alone never turn it into a stationary action proof.
 {m::Lease l;auto s=snapshot(0,0,0);init(l,s);CHECK(l.destination(s)==m::Error::none);CHECK(l.eligibility(0x5003,s)==m::Error::none);
  CHECK(l.planned(s)==m::Error::none);rejected(l,[&]{return l.planned(s);},m::Error::sequence);finish(l,s);CHECK(l.view().movement_completed);cancel(l,s);}
 // A closed loop returning to the starting cell retains the movement fact.
 {m::Lease l;auto s=snapshot();init(l,s);s.path[0]=8;s.path[1]=4;s.path[2]=255;
  CHECK(l.destination(s)==m::Error::none);CHECK(l.eligibility(0x5003,s)==m::Error::none);CHECK(l.planned(s)==m::Error::none);
  start(l,s);finish_step(l,s);start(l,s);finish_step(l,s);finish(l,s);CHECK(l.view().movement_completed);cancel(l,s);}
}
int main(){try{run();std::cout<<"PASS "<<checks<<" synthetic movement lease checks; no guest execution, seed or card access\n";}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
