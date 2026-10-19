// Private authored candidate validation; no new license grant.
#include "move_lease.hpp"
#include <algorithm>
#include <tuple>
namespace srw3::normal_move_lease_v2 {
namespace {
bool point(std::uint32_t x,std::uint32_t y)noexcept{return x<64&&y<64;}
std::uint32_t cell(std::uint32_t x,std::uint32_t y)noexcept{return 64*y+x;}
bool direction(std::uint8_t value,int&x,int&y)noexcept{
 x=0;y=0;switch(value){case 8:x=1;return true;case 4:x=-1;return true;case 2:y=1;return true;case 1:y=-1;return true;default:return false;}
}
std::uint32_t encoded(int x)noexcept{return static_cast<std::uint8_t>(x);}
}
bool equal(const View&a,const View&b)noexcept{
 return std::tie(a.phase,a.actor,a.origin_x,a.origin_y,a.dest_x,a.dest_y,a.work_en,a.roster_en,a.cost,a.length,a.index,a.dx,a.dy,a.origin_removed,a.movement_completed,a.post_marked,a.record,a.occupancy,a.path)==
        std::tie(b.phase,b.actor,b.origin_x,b.origin_y,b.dest_x,b.dest_y,b.work_en,b.roster_en,b.cost,b.length,b.index,b.dx,b.dy,b.origin_removed,b.movement_completed,b.post_marked,b.record,b.occupancy,b.path);
}
Error Lease::stable(const Snapshot&in,const View&s,bool dest,bool path)const noexcept{
 if(in.actor!=s.actor||in.selected!=s.actor)return Error::identity;
 if(in.record!=s.record)return Error::record;
 if(in.occupancy!=s.occupancy)return Error::occupancy;
 if(in.work_en!=s.work_en||in.roster_en!=s.roster_en)return Error::energy;
 if(s.phase!=Phase::idle&&(in.origin_x!=s.origin_x||in.origin_y!=s.origin_y))return Error::geometry;
 if(dest&&(in.dest_x!=s.dest_x||in.dest_y!=s.dest_y))return Error::geometry;
 if(path&&(in.cursor!=path_base+s.index||in.cost!=s.cost||
    !std::equal(s.path.begin(),s.path.begin()+s.length+1,in.path.begin())))return Error::path;
 return Error::none;
}
Error Lease::begin(const Snapshot&in)noexcept{
 if(state_.phase!=Phase::idle)return Error::sequence;
 if(in.actor>=74||in.selected!=in.actor)return Error::identity;
 if(!point(in.record[0],in.record[1]))return Error::geometry;
 if(in.occupancy[cell(in.record[0],in.record[1])]!=in.actor)return Error::occupancy;
 if(in.work_en>999||in.roster_en>999)return Error::energy;
 View next;next.actor=in.actor;next.origin_x=in.record[0];next.origin_y=in.record[1];
 next.dest_x=next.origin_x;next.dest_y=next.origin_y;next.work_en=in.work_en;next.roster_en=in.roster_en;
 next.record=in.record;next.occupancy=in.occupancy;
 // Origin globals are checked only after the real writer has returned.
 // A dedicated phase is needed even for actor slot zero.
 next.phase=Phase::captured;state_=next;return Error::none;
}
Error Lease::origin_saved(const Snapshot&in)noexcept{
 if(state_.phase!=Phase::captured)return Error::sequence;
 const auto e=stable(in,state_,false,false);if(e!=Error::none)return e;
 View next=state_;next.phase=Phase::cursor;state_=next;return Error::none;
}
Error Lease::destination(const Snapshot&in)noexcept{
 if(state_.phase!=Phase::cursor)return Error::sequence;
 auto e=stable(in,state_,false,false);if(e!=Error::none)return e;
 if(!point(in.dest_x,in.dest_y))return Error::geometry;
 const auto occupant=in.occupancy[cell(in.dest_x,in.dest_y)];
 if(occupant!=255&&!(in.dest_x==state_.origin_x&&in.dest_y==state_.origin_y&&occupant==state_.actor))return Error::occupancy;
 View next=state_;next.dest_x=in.dest_x;next.dest_y=in.dest_y;next.phase=Phase::destination;state_=next;return Error::none;
}
Error Lease::eligibility(std::uint32_t raw,const Snapshot&in)noexcept{
 if(state_.phase!=Phase::destination)return Error::sequence;
 const auto e=stable(in,state_,true,false);if(e!=Error::none)return e;
 if(raw!=0x5001&&raw!=0x5003)return Error::result;
 View next=state_;next.phase=raw==0x5003?Phase::eligible:Phase::cursor;state_=next;return Error::none;
}
Error Lease::planned(const Snapshot&in)noexcept{
 if(state_.phase!=Phase::eligible)return Error::sequence;
 auto e=stable(in,state_,true,false);if(e!=Error::none)return e;
 if(in.cursor!=path_base||in.cost>255)return Error::path;
 View next=state_;int x=next.origin_x,y=next.origin_y;std::uint32_t n=0;
 for(;n<in.path.size()&&in.path[n]!=255;++n){int dx,dy;if(!direction(in.path[n],dx,dy))return Error::path;
  x+=dx;y+=dy;if(x<0||x>=64||y<0||y>=64)return Error::geometry;
 }
 if(n==in.path.size()||std::uint32_t(x)!=next.dest_x||std::uint32_t(y)!=next.dest_y)return Error::path;
 if(in.cost!=255&&(in.work_en<in.cost||in.roster_en<in.cost))return Error::energy;
 next.path=in.path;next.length=n;next.cost=in.cost;
 next.phase=Phase::ready;state_=next;return Error::none;
}
Error Lease::next(std::uint32_t raw,const Snapshot&in)noexcept{
 if(state_.phase!=Phase::ready)return Error::sequence;
 View next=state_;
 if(!next.origin_removed){next.occupancy[cell(next.origin_x,next.origin_y)]=255;next.origin_removed=true;}
 if(next.index==next.length){
  if(raw!=0x5001)return Error::result;
  next.record[0]=std::uint8_t(next.dest_x);next.record[1]=std::uint8_t(next.dest_y);
  next.occupancy[cell(next.dest_x,next.dest_y)]=std::uint8_t(next.actor);
  if(next.cost!=255){next.work_en-=next.cost;next.roster_en-=next.cost;}
  if(in.dx||in.dy)return Error::result;
  next.dx=next.dy=0;next.phase=Phase::completed;next.movement_completed=true;
 }else{
  if(raw!=0x5003)return Error::result;
  int dx,dy;if(!direction(next.path[next.index],dx,dy))return Error::path;
  next.dx=encoded(dx);next.dy=encoded(dy);++next.index;
  if(in.dx!=next.dx||in.dy!=next.dy)return Error::result;
  next.phase=Phase::interpolating;
 }
 const auto e=stable(in,next,true,true);if(e!=Error::none)return e;
 state_=next;return Error::none;
}
Error Lease::tick(std::uint32_t raw,const Snapshot&in)noexcept{
 if(state_.phase!=Phase::interpolating)return Error::sequence;
 if(in.dx!=state_.dx||in.dy!=state_.dy)return Error::result;
 View next=state_;
 if(raw==0){if(!in.interpolation_x&&!in.interpolation_y)return Error::result;}
 else if(raw==0x6001){
  if(in.interpolation_x||in.interpolation_y)return Error::result;
  int dx,dy;if(!direction(next.path[next.index-1],dx,dy))return Error::path;
  const int x=int(next.record[0])+dx,y=int(next.record[1])+dy;
  if(x<0||x>=64||y<0||y>=64)return Error::geometry;
  next.record[0]=std::uint8_t(x);next.record[1]=std::uint8_t(y);
  next.phase=Phase::ready;
 }else return Error::result;
 const auto e=stable(in,next,true,true);if(e!=Error::none)return e;
 state_=next;return Error::none;
}
Error Lease::post_move_mark(bool suppressed,const Snapshot&in)noexcept{
 if(state_.phase!=Phase::completed||state_.post_marked)return Error::sequence;
 View next=state_;
 if(!suppressed){next.record[7]|=8u;next.record[3]&=std::uint8_t(~4u);}
 const auto e=stable(in,next,true,true);if(e!=Error::none)return e;
 next.post_marked=true;state_=next;return Error::none;
}
Error Lease::cancel(const Snapshot&in)noexcept{
 if(state_.phase!=Phase::completed)return Error::sequence;
 View next=state_;next.occupancy[cell(next.dest_x,next.dest_y)]=255;
 next.record[0]=std::uint8_t(next.origin_x);next.record[1]=std::uint8_t(next.origin_y);next.record[3]|=4u;
 next.occupancy[cell(next.origin_x,next.origin_y)]=std::uint8_t(next.actor);
 if(next.cost!=255){
  if(next.work_en+next.cost<1000){next.work_en+=next.cost;next.roster_en+=next.cost;}
  else next.work_en=next.roster_en=999;
 }
 next.phase=Phase::cancelled;
 const auto e=stable(in,next,true,true);if(e!=Error::none)return e;
 state_=next;return Error::none;
}
Error Lease::unchanged(const Snapshot&in)const noexcept{
 if(state_.phase==Phase::idle)return Error::sequence;
 const bool bound=state_.phase==Phase::interpolating||state_.phase==Phase::completed||state_.phase==Phase::cancelled||state_.phase==Phase::ready;
 return stable(in,state_,state_.phase!=Phase::captured&&state_.phase!=Phase::cursor,bound);
}
}
