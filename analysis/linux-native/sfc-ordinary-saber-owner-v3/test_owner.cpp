// Private authored full synthetic host flow; no new license grant.
#include "saber_session_adapter.hpp"
#include "saber_endpoint.hpp"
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
template<class Owner,class F>void rejected(Fixture&f,Owner&owner,l::Lifetime&life,F fn){const auto state=representation(owner.inspection());const auto ram=f.ram;const auto g=f.g;const auto ring=life.rng();const auto phase=life.phase();const auto epoch=life.encounter_epoch(),serial=life.operation_serial(),pub=life.publications(),completed=life.completed_battles();
 CHECK(!fn());CHECK(state==representation(owner.inspection())&&ram==f.ram&&g==f.g);CHECK(l::same_rng(ring,life.rng())&&phase==life.phase()&&epoch==life.encounter_epoch()&&serial==life.operation_serial()&&pub==life.publications()&&completed==life.completed_battles());}
template<class Owner>void commit_cleanup(Fixture&f,Owner&owner,l::Lifetime&life){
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
 auto bad=f;bad.g[2]=0x800173b3;rejected(bad,owner,life,[&]{return owner.vm_decoded(memory(bad),bad.g.data());});held();
 CHECK(owner.vm_decoded(memory(f),f.g.data()));CHECK(!owner.active()&&owner.consumed()&&life.phase()==l::Phase::idle&&life.completed_battles()==completed+1&&l::same_rng(ring,life.rng()));
}
int main(int argc,char**argv){try{
 CHECK(argc==3);scene.resize(10880);std::cin.read(reinterpret_cast<char*>(scene.data()),scene.size());CHECK(std::cin.gcount()==10880);
 auto count=input();CHECK(count==48);for(unsigned i=0;i<count;++i)cases.push_back({input(),input(),input()});CHECK(std::cin.get()==std::char_traits<char>::eof());
 const auto rom=readfile(argv[1]),boot=readfile(argv[2]);a::Source selection_source;CHECK(a::authenticate(boot,selection_source)==a::Error::none);
 const auto source=saber_source::verify(rom,boot);const model::Binding binding{source.verified_source,tag(2),tag(3),tag(4)};
 c::Source rng_source;CHECK(c::authenticate_source(rom,rng_source)==c::Error::none);Temp root;b::Runtime runtime;unsigned entropy_calls=0;
 CHECK(runtime.start_once(root.fd,rng_source,c::Policy::reserve_warmup_plus_one_v1,{&entropy_calls,nullptr,entropy}));auto&life=runtime.session();CHECK(entropy_calls==1);
 for(unsigned direction=0;direction<4;++direction){o::Adapter owner(life);Fixture f(boot,12,23,direction,direction?0:100,direction?0:80);profile(f);a::Gate gate(life,selection_source);
  // A cold ordinary load can precede a new actual manual selection. Neither
  // this cancellation nor successful replacement consumes the owner/RNG.
  const auto before_load=life.rng();l::CardTicket card;CHECK(life.begin_card(c::CardOperation::load,card)==l::Error::none);CHECK(owner.invalidate_progress());CHECK(!owner.consumed());CHECK(life.finish_card(card,true)==l::Error::none&&l::same_rng(before_load,life.rng()));
  path(f,gate);a::ProducerReceipt receipt;CHECK(gate.prepare_producer(receipt)==a::Error::none);producer(f);
  auto wrong=f;wrong.put(0x8013c0ad,253);rejected(wrong,owner,life,[&]{return owner.admit(memory(wrong),wrong.g.data(),source,binding,gate,receipt);});
  wrong=f;wrong.put(0x80181000+22*30+24,33,2);rejected(wrong,owner,life,[&]{return owner.admit(memory(wrong),wrong.g.data(),source,binding,gate,receipt);});
  a::ProducerReceipt empty;rejected(f,owner,life,[&]{return owner.admit(memory(f),f.g.data(),source,binding,gate,empty);});
  const auto ring=life.rng();const auto publications=life.publications();const auto ram=f.ram;
  const auto admitted=owner.admit(memory(f),f.g.data(),source,binding,gate,receipt);if(!admitted)throw std::runtime_error("synthetic owner admission "+std::to_string(unsigned(admitted.error))+" reader "+std::to_string(unsigned(admitted.reader_error)));
  CHECK(f.ram==ram&&l::same_rng(ring,life.rng())&&life.phase()==l::Phase::battle);a::Notice notice;gate.invalidate(notice);
  CHECK(owner.inspection().model.live.en[0]==(direction?0u:100u));CHECK(life.begin_card(c::CardOperation::save,card)==l::Error::phase);
  for(unsigned i=0;i<2;++i){prepared(f,owner,i);CHECK(owner.evasion(memory(f),f.g.data()));at_barrier(f,i);CHECK(owner.barrier(memory(f),f.g.data()));at_publication(f,i);
   o::PendingPublication p;CHECK(owner.prepare_publication(memory(f),f.g.data(),p));CHECK(owner.check_pending(p));const auto result=p.publication();
   const auto prior=life.rng();CHECK(l::same_rng(prior,owner.inspection().model.rng));f.put(result.result_address,result.flags,2);f.put(result.result_address+2,result.damage,2);f.put(result.result_address+4,result.damage,2);
   CHECK(owner.accept_publication(p));CHECK(life.publications()==publications+1&&l::same_rng(life.rng(),owner.inspection().model.rng));if(i)CHECK(l::same_rng(prior,life.rng()));else CHECK(!l::same_rng(prior,life.rng()));
   rejected(f,owner,life,[&]{return owner.accept_publication(p);});
  }
  commit_cleanup(f,owner,life);CHECK(life.begin_card(c::CardOperation::save,card)==l::Error::none);CHECK(owner.invalidate_progress());CHECK(owner.consumed());CHECK(life.finish_card(card,true)==l::Error::none);
  rejected(f,owner,life,[&]{return owner.admit(memory(f),f.g.data(),source,binding,gate,receipt);});
 }
 CHECK(life.publications()==4&&life.completed_battles()==4&&entropy_calls==1);
 // Full endpoint: authentic source preparation BEFORE durable boot, actual
 // Gate and original-instruction-fed writer/event route, then exact cleanup.
 {Temp endpoint_root;b::Runtime endpoint_runtime;auto& session=endpoint_runtime.session();srw3::ordinary_saber_endpoint_v3::Endpoint endpoint(session);
  auto corrupt=rom;corrupt[7]^=1;CHECK(!endpoint.prepare_source(corrupt,boot)&&!endpoint.source_ready()&&!session.started());
  CHECK(endpoint.prepare_source(rom,boot)&&endpoint.source_ready());CHECK(!endpoint.prepare_source(rom,boot));
  unsigned calls=0;CHECK(endpoint_runtime.start_once(endpoint_root.fd,rng_source,c::Policy::reserve_warmup_plus_one_v1,{&calls,nullptr,entropy}));
  Fixture f(boot,44,31,2,27,3);profile(f);l::CardTicket card;const auto initial=session.rng();
  CHECK(session.begin_card(c::CardOperation::load,card)==l::Error::none);CHECK(endpoint.invalidate_progress()&&!endpoint.consumed());CHECK(session.finish_card(card,true)==l::Error::none&&l::same_rng(initial,session.rng()));
  for(const auto& x:cases){if(!x.raw||(x.pc==0x80012779&&x.raw!=0x5001))continue;f.pre(x.pc);a::Notice n;CHECK(endpoint.before(memory(f),f.g.data(),a::before_pc,n)==a::Error::none);f.post(x.pc,x.raw);CHECK(endpoint.after(memory(f),f.g.data(),a::after_pc,n)==a::Error::none);}
  producer(f);CHECK(endpoint.admit(memory(f),f.g.data()));CHECK(!l::same_rng(session.rng(),l::RngState{})&&l::same_rng(initial,session.rng()));
  for(unsigned i=0;i<2;++i){prepared(f,endpoint,i);CHECK(endpoint.evasion(memory(f),f.g.data()));at_barrier(f,i);CHECK(endpoint.barrier(memory(f),f.g.data()));at_publication(f,i);
   srw3::ordinary_saber_endpoint_v3::PendingPublication publication;CHECK(endpoint.prepare_publication(memory(f),f.g.data(),publication)&&endpoint.check_pending(publication));
   const auto p=publication.publication();f.put(p.result_address,p.flags,2);f.put(p.result_address+2,p.damage,2);f.put(p.result_address+4,p.damage,2);CHECK(endpoint.accept_publication(publication));
  }
  commit_cleanup(f,endpoint,session);CHECK(session.publications()==1&&session.completed_battles()==1&&calls==1);
  const auto after=session.rng();CHECK(session.begin_card(c::CardOperation::save,card)==l::Error::none);CHECK(endpoint.invalidate_progress()&&endpoint.consumed());CHECK(session.finish_card(card,true)==l::Error::none&&l::same_rng(after,session.rng()));
 }

 std::cout<<"PASS "<<checks<<" synthetic source-to-receipt-to-owned-publication/commit/cleanup checks; one Session; no native run\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
