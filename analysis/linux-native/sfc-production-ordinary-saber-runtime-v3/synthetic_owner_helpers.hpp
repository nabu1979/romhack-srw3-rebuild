// Authored test derivative of the pinned owner helpers; no new license grant.
// Private authored full synthetic host flow; no new license grant.
#include "../sfc-ordinary-saber-owner-v3/saber_session_adapter.hpp"
#include "../sfc-ordinary-saber-owner-v3/saber_endpoint.hpp"
#define main frozen_producer_test_main
#include "../sfc-ordinary-saber-producer-receipt-v3/test_producer.cpp"
#undef main
#include <cstring>
namespace o=srw3::ordinary_saber_owner_v3;namespace reader=srw_ordinary_saber_runtime_v3;
namespace model=reader::model;
constexpr unsigned entry=0x801ff000-0x18,frame_base=entry-0x7c0;
constexpr unsigned descriptors[]={0x8015a428,0x801557c0,0x8015d948,0x80156278};
constexpr unsigned results[]={0x8013c110,0x8013c108};
model::Digest tag(unsigned x){model::Digest d{};d[0]=static_cast<unsigned char>(x);return d;}
template<class T>auto representation(const T&x){std::array<unsigned char,sizeof(T)> b{};std::memcpy(b.data(),&x,sizeof x);return b;}
reader::Memory memory(Fixture&f){return {f.ram.data(),static_cast<unsigned>(f.ram.size())};}
void profile(Fixture&f){
 std::copy_n(f.ram.begin()+0x13c3cc,244,f.ram.begin()+0x15dd00);
 for(unsigned p:results)f.put(p,0,2);
 for(unsigned i=0;i<2;++i){unsigned row=i?9:22,slot=i?7:62;const auto u=0x80180000+slot*16,r=0x80181000+row*30,p=0x80182000+row*12;
  f.put(u+8,65535,4);f.put(r+7,i?0:3);f.put(r+22,i?900:800,2);
  f.put(p+2,i?2:4);f.put(p+8,255);f.put(p+9,100);
 }
 f.put(0x8018a000+0x10a+18*7+1,8);
 for(unsigned i=0;i<4;++i)CHECK(f.get(0x80052818+4*i,4)==descriptors[i]);
}
void producer(Fixture&f){f.pre(0x80011e4f);f.g[29]=entry;f.g[31]=0x80093528;f.put(entry+0x10,a::after_pc,4);}
template<class Owner>void prepared(Fixture&f,const Owner&owner,unsigned direction){
 const auto&s=owner.inspection();f.put(frame_base+0x7bc,0x80093528,4);
 for(unsigned k=0;k<4;++k){f.put(frame_base+0x778+4*k,descriptors[k],4);for(unsigned off=0x16;off<0x1c;++off)f.put(descriptors[k]+off,0);}
 for(unsigned i=0;i<2;++i){f.put(frame_base+0x770+4*i,results[i],4);f.put(frame_base+0x788+i,255);}
 for(unsigned n=0;n<2;++n){unsigned i=n?1-direction:direction,r=frame_base+(n?0x380:0x1d0),p=frame_base+(n?0x710:0x6e0),w=r+20;
  for(unsigned off=0;off<0x1b0;++off)f.put(r+off,0);
  f.put(r+0x16,s.model.live.hp[i],2);f.put(r+0x1a,i?900:800,2);f.put(r+0x18,s.model.live.en[i],2);f.put(r+0x1c,i?80:100,2);f.put(p+9,100);
  f.put(w+0x2c,i?783:825,2);f.put(w+0x30,i?350:500,2);f.put(w+0x32,1,2);f.put(w+0x39,1);
 }
 f.g[29]=frame_base;f.g[31]=0x80094624;f.g[4]=frame_base+0x380;f.g[5]=frame_base+0x710;f.g[19]=direction;f.g[20]=1-direction;
}
void at_barrier(Fixture&f,unsigned i){f.g[29]=frame_base-0x38;f.g[31]=0x80094d40;f.g[4]=frame_base+0x1d0;f.g[5]=1;f.g[6]=frame_base+0x10;f.g[7]=1;f.g[20]=i;f.g[18]=descriptors[2*i];f.put(f.g[29]+0x30,0x800947dc,4);f.put(f.g[29]+0x10,0,4);}
void at_publication(Fixture&f,unsigned i){unsigned u=frame_base-0x1f8;f.g[29]=u;f.g[21]=i;f.g[23]=1-i;f.g[19]=results[i];f.g[30]=frame_base+0x380;
 f.put(u+0x1f4,0x80094a00,4);f.put(u+0x1fc,descriptors[2*(1-i)],4);f.put(u+0x208,frame_base+0x1d0,4);f.put(u+0x20c,frame_base+0x6e0,4);
 f.put(u+0x210,frame_base+0x380,4);f.put(u+0x214,frame_base+0x710,4);f.put(u+0x218,255,4);f.put(u+0x1c8,255);f.put(results[i],1,2);}
template<class Owner,class F>void rejected(Fixture&f,Owner&owner,const l::Lifetime&life,F fn){const auto state=representation(owner.inspection());const auto ram=f.ram;const auto g=f.g;const auto ring=life.rng();const auto phase=life.phase();const auto epoch=life.encounter_epoch(),serial=life.operation_serial(),pub=life.publications(),completed=life.completed_battles();
 CHECK(!fn());CHECK(state==representation(owner.inspection())&&ram==f.ram&&g==f.g);CHECK(l::same_rng(ring,life.rng())&&phase==life.phase()&&epoch==life.encounter_epoch()&&serial==life.operation_serial()&&pub==life.publications()&&completed==life.completed_battles());}
template<class Owner>void commit_cleanup(Fixture&f,Owner&owner,const l::Lifetime&life){
 const auto ring=life.rng();const auto completed=life.completed_battles();
 f.g[29]=entry;f.g[31]=0x80093528;f.g[2]=0x800957a8;f.g[3]=0x80122760;
 f.put(0x8013bf98,7,4);f.put(0x80150d20,0x80011e8a,4);f.put(0x8013bf78,0x80011eef,4);
 for(unsigned i=0;i<8;++i)f.g[16+i]=0x13570000+i;
 f.g[30]=0x24681234;
 CHECK(owner.commit_enter(memory(f),f.g.data()));const auto proof=owner.inspection().commit;
 for(unsigned i=0;i<2;++i){f.put(proof.robots[i]+22,owner.inspection().model.contract.final_hp[i],2);f.put(proof.units[i]+4,0x20000000,4);}
 for(unsigned i=0;i<8;++i){f.g[16+i]=proof.saved[i];f.put(entry-0x28+4*i,proof.saved[i],4);}
 f.g[30]=proof.saved[8];f.put(entry-8,proof.saved[8],4);f.put(entry-4,0x80093528,4);f.g[29]=entry;f.g[31]=0x80093528;f.g[2]=0x6001;
 CHECK(owner.commit_finish(memory(f),f.g.data(),f.g[31]));CHECK(owner.active()&&life.phase()==l::Phase::battle&&life.completed_battles()==completed);
 const auto outer=owner.inspection().cleanup.outer_sp;
 auto held=[&](){CHECK(owner.active()&&life.phase()==l::Phase::battle&&life.completed_battles()==completed&&l::same_rng(ring,life.rng()));};
 f.put(0x8013bf78,0x80011ef1,4);f.g[29]=outer;f.g[31]=a::after_pc;f.g[2]=0x80011ef1;f.g[3]=0x85;f.put(0x8013bf7c,0x85,4);CHECK(owner.vm_decoded(memory(f),f.g.data()));held();
 f.put(0x8013bf78,0x80011f47,4);f.g[29]=outer-24;f.g[31]=0x8008b74c;f.put(f.g[29]+16,a::after_pc,4);CHECK(owner.scan_enter(memory(f),f.g.data()));held();f.g[2]=0x6001;CHECK(owner.scan_finish(memory(f),f.g.data(),f.g[31]));held();
 f.put(0x8013bf78,0x80011f51,4);f.g[29]=outer;f.g[31]=a::after_pc;CHECK(owner.pop_enter(memory(f),f.g.data()));held();
 f.put(0x8013bf98,6,4);f.put(0x8013bf78,0x80011e8a,4);f.g[2]=0xf000;CHECK(owner.pop_finish(memory(f),f.g.data(),f.g[31]));held();
 f.put(0x8013bf78,0x80011e8b,4);f.g[2]=0x80011e8b;f.g[3]=0x89;f.put(0x8013bf7c,0x89,4);CHECK(owner.vm_decoded(memory(f),f.g.data()));held();
 f.put(0x8013bf78,0x80011e95,4);CHECK(owner.pop_enter(memory(f),f.g.data()));held();f.put(0x8013bf98,5,4);f.put(0x8013bf78,0x800173b1,4);f.g[2]=0xf000;CHECK(owner.pop_finish(memory(f),f.g.data(),f.g[31]));held();
 f.put(0x8013bf78,0x800173b2,4);f.g[2]=0x800173b2;f.g[3]=0x82;f.put(0x8013bf7c,0x82,4);
 // The bad-final-decode fail-before-mutation case is covered by the frozen pure endpoint test.
 held();
 CHECK(owner.vm_decoded(memory(f),f.g.data()));CHECK(!owner.active()&&owner.consumed()&&life.phase()==l::Phase::idle&&life.completed_battles()==completed+1&&l::same_rng(ring,life.rng()));
}
