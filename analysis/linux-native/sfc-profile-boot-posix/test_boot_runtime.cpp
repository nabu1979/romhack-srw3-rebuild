// Private prototype additions; no new license grant.
#include "boot_runtime.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <limits>
#include <string>
#include <type_traits>
#include <vector>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
namespace b=srw3::profile_boot_posix;
namespace c=srw3::card_rng;
namespace l=srw3::profile_session_production;
namespace r=srw3::sfc_resolution;
static unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x);std::exit(1);}}while(0)
constexpr auto policy=c::Policy::reserve_warmup_plus_one_v1;
struct View {
 l::Phase phase;l::RngState ring;std::uint64_t boot,progress,epoch,serial,published,completed;bool locked,uncertain;
 explicit View(const b::Runtime& rt):phase(rt.session().phase()),ring(rt.session().rng()),boot(rt.session().boot_generation()),progress(rt.session().progress_generation()),epoch(rt.session().encounter_epoch()),serial(rt.session().operation_serial()),published(rt.session().publications()),completed(rt.session().completed_battles()),locked(rt.root_locked()),uncertain(rt.restart_required()){}
 bool same_lifetime(const b::Runtime& rt)const {const auto& s=rt.session();return phase==s.phase()&&l::same_rng(ring,s.rng())&&boot==s.boot_generation()&&progress==s.progress_generation()&&epoch==s.encounter_epoch()&&serial==s.operation_serial()&&published==s.publications()&&completed==s.completed_battles();}
 bool same(const b::Runtime& rt)const {return same_lifetime(rt)&&locked==rt.root_locked()&&uncertain==rt.restart_required();}
};
static_assert(!std::is_copy_constructible<b::Runtime>::value&&!std::is_move_constructible<b::Runtime>::value);
static_assert(!std::is_copy_constructible<l::Lifetime>::value&&!std::is_move_constructible<l::Lifetime>::value);
std::vector<std::uint8_t> read(const std::string& p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
struct Directory {
 std::string path;int fd=-1;
 Directory(){char p[]=".build/production-boot-XXXXXX";const auto result=::mkdtemp(p);CHECK(result);path=result;fd=::open(path.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC);CHECK(fd>=0);}
 ~Directory(){if(fd>=0)::close(fd);std::filesystem::remove_all(path);}
 std::string file(const char* n)const{return path+"/"+n;}
 void put(const char* name,const std::vector<std::uint8_t>& v,unsigned mode=0600)const{
  int f=::open(file(name).c_str(),O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,mode);CHECK(f>=0);
  CHECK(::write(f,v.data(),v.size())==static_cast<ssize_t>(v.size()));CHECK(::close(f)==0);
 }
};
struct Injection {
 bool fail=false,entropy_ok=true;b::Step step=b::Step::lock;unsigned entropy_calls=0,phases=0;std::uint16_t seed=0x1234;
 static bool allow(void* p,b::Step s)noexcept{auto& i=*static_cast<Injection*>(p);++i.phases;return !(i.fail&&i.step==s);}
 static bool entropy(void* p,std::uint16_t& out)noexcept{auto& i=*static_cast<Injection*>(p);++i.entropy_calls;out=i.seed;return i.entropy_ok;}
 b::Hooks hooks(){return {this,allow,entropy};}
};
void record(const Directory& d,std::uint64_t generation=9){c::RecordBytes wire{};CHECK(c::encode_record({policy,generation,0xabcd},wire)==c::Error::none);d.put(c::record_name,{wire.begin(),wire.end()});}
c::BootRecord decoded(const Directory& d){const auto bytes=read(d.file(c::record_name));c::BootRecord out{};CHECK(c::decode_record(bytes.data(),bytes.size(),out)==c::Error::none);return out;}
void failures(const c::Source& source){
 const b::Step steps[]={b::Step::directory,b::Step::lock,b::Step::read_record,b::Step::pending_check,b::Step::entropy,b::Step::prepare,b::Step::temporary,b::Step::write,b::Step::file_sync,b::Step::replace,b::Step::directory_sync};
 for(bool existing:{false,true})for(auto step:steps){
  if(existing&&step==b::Step::entropy)continue;
  Directory d;if(existing)record(d);const auto before=read(d.file(c::record_name));
  const std::vector<std::uint8_t> card(128,0xa7);d.put("synthetic-card-placeholder",card);
  Injection i;i.fail=true;i.step=step;b::Runtime out;const View saved(out);
  const auto status=out.start_once(d.fd,source,policy,i.hooks());CHECK(!status);CHECK(saved.same_lifetime(out));CHECK(!out.root_locked());CHECK(read(d.file("synthetic-card-placeholder"))==card);
  CHECK(!std::filesystem::exists(d.file(c::temporary_name)));
  if(step==b::Step::directory_sync){
   CHECK(status.error==b::Error::durability_uncertain&&out.restart_required());CHECK(read(d.file(c::record_name))!=before);
   const auto phases=i.phases;const auto calls=i.entropy_calls;const View poisoned(out);
   CHECK(out.start_once(d.fd,source,policy,i.hooks()).error==b::Error::restart_required);CHECK(poisoned.same(out)&&phases==i.phases&&calls==i.entropy_calls);
   const auto reserved=decoded(d);c::PreparedBoot expected{};CHECK(c::prepare_boot(source,&reserved,0,expected)==c::Error::none);
   const auto entropy_calls=i.entropy_calls;i.fail=false;
   // Explicit later caller attempt; no automatic retry inside start_once.
   b::Runtime deliberate_later;CHECK(deliberate_later.start_once(d.fd,source,policy,i.hooks()));CHECK(i.entropy_calls==entropy_calls);
   CHECK(poisoned.same(out));CHECK(deliberate_later.session().boot_generation()==reserved.generation+1);CHECK(l::same_rng(deliberate_later.session().rng(),expected.rng));
  }else {CHECK(saved.same(out));CHECK(read(d.file(c::record_name))==before);}
 }
 {Directory d;Injection i;i.entropy_ok=false;b::Runtime out;const View before(out);CHECK(out.start_once(d.fd,source,policy,i.hooks()).error==b::Error::entropy);CHECK(before.same(out));CHECK(!std::filesystem::exists(d.file(c::record_name)));}
}
void invalid_inputs(const c::Source& source){
 {Directory d;Injection i;b::Runtime out;const View before(out);
  CHECK(out.start_once(d.fd,c::Source{},policy,i.hooks()).error==b::Error::source);CHECK(before.same(out)&&i.phases==0);
  CHECK(out.start_once(d.fd,source,c::Policy(0),i.hooks()).error==b::Error::policy);CHECK(before.same(out)&&i.phases==0);
  CHECK(out.start_once(-1,source,policy,i.hooks()).error==b::Error::directory);CHECK(before.same(out)&&i.entropy_calls==0);
  CHECK(std::filesystem::is_empty(d.path));
 }
 {Directory d;CHECK(::mkdir(d.file("shared").c_str(),0755)==0);int fd=::open(d.file("shared").c_str(),O_RDONLY|O_DIRECTORY);CHECK(fd>=0);Injection i;b::Runtime out;CHECK(out.start_once(fd,source,policy,i.hooks()).error==b::Error::root_access);CHECK(!out.session().started()&&i.entropy_calls==0);CHECK(std::filesystem::is_empty(d.file("shared")));::close(fd);}
 for(unsigned kind=0;kind<6;++kind){
  Directory d;c::RecordBytes good{};CHECK(c::encode_record({policy,1,123},good)==c::Error::none);std::vector<std::uint8_t> bytes(good.begin(),good.end());
  if(kind==0)bytes.clear();
  if(kind==1)bytes.push_back(0);
  if(kind==2)bytes[56]^=1;
  if(kind==3)bytes[8]=2;
  if(kind==4)bytes[16]^=1;
  if(kind==5)bytes[58]=1;
  d.put(c::record_name,bytes);Injection i;b::Runtime out;const View before(out);
  CHECK(out.start_once(d.fd,source,policy,i.hooks()).error==b::Error::record_invalid);CHECK(before.same(out));CHECK(i.entropy_calls==0);CHECK(read(d.file(c::record_name))==bytes);
 }
 {Directory d;record(d,std::numeric_limits<std::uint64_t>::max());const auto bytes=read(d.file(c::record_name));Injection i;b::Runtime out;const View before(out);const auto s=out.start_once(d.fd,source,policy,i.hooks());CHECK(s.error==b::Error::prepare&&s.detail==c::Error::generation);CHECK(before.same(out)&&i.entropy_calls==0);CHECK(read(d.file(c::record_name))==bytes);}
 for(bool existing:{false,true}){
  Directory d;if(existing)record(d);const auto old=read(d.file(c::record_name));const std::vector<std::uint8_t> bytes{1,2,3};d.put(c::temporary_name,bytes);Injection i;b::Runtime out;const View before(out);
  CHECK(out.start_once(d.fd,source,policy,i.hooks()).error==b::Error::stale_pending);CHECK(before.same(out)&&i.entropy_calls==0);CHECK(read(d.file(c::temporary_name))==bytes&&read(d.file(c::record_name))==old);
 }
 for(const char* name:{c::record_name,c::lock_name,c::temporary_name})for(unsigned kind=0;kind<4;++kind){
  Directory d;const std::vector<std::uint8_t> keep{7,8,9};d.put("preserve",keep);const auto target=std::filesystem::absolute(d.file("preserve")).string();
  if(kind==0)CHECK(::symlink(target.c_str(),d.file(name).c_str())==0);
  if(kind==1)CHECK(::link(target.c_str(),d.file(name).c_str())==0);
  if(kind==2)CHECK(::mkfifo(d.file(name).c_str(),0600)==0);
  if(kind==3)d.put(name,keep,0644);
  Injection i;b::Runtime out;const View before(out);CHECK(!out.start_once(d.fd,source,policy,i.hooks()));CHECK(before.same(out)&&i.entropy_calls==0);CHECK(read(target)==keep);CHECK(std::filesystem::exists(d.file(name)));
 }
}
void owned_fd_and_record_identity(const c::Source& source){
 Directory d;record(d,42);const auto old=decoded(d);c::PreparedBoot expected{};
 CHECK(c::prepare_boot(source,&old,0,expected)==c::Error::none);
 Injection i;i.entropy_ok=false;b::Runtime rt;
 CHECK(rt.start_once(d.fd,source,policy,i.hooks()));CHECK(i.entropy_calls==0);
 CHECK(rt.session().boot_generation()==43&&l::same_rng(rt.session().rng(),expected.rng));
 CHECK(::close(d.fd)==0);d.fd=-1;
 int alias=::open(d.path.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC);CHECK(alias>=0);
 b::Runtime contender;Injection j;CHECK(contender.start_once(alias,source,policy,j.hooks()).error==b::Error::lock);
 CHECK(!contender.session().started()&&j.entropy_calls==0);CHECK(::close(alias)==0);
 CHECK(rt.root_locked());const auto reserved=decoded(d);
 CHECK(reserved.generation==43&&reserved.next_seed==expected.reservation.next_seed);
}
void lifecycle(const c::Source& source){
 Directory d;Injection i;std::vector<std::uint8_t> first_record;
 {b::Runtime unstarted;const View empty(unstarted);l::BattleTicket bt;const auto old_bt=bt;l::CardTicket ct;const auto old_ct=ct;CHECK(unstarted.session().begin_battle(l::Profile::rifle_fixture_v3,{},bt)==l::Error::phase);CHECK(unstarted.session().begin_card(c::CardOperation::load,ct)==l::Error::phase);CHECK(empty.same(unstarted)&&l::equal(bt,old_bt)&&l::equal(ct,old_ct));}
 {b::Runtime rt;CHECK(rt.start_once(d.fd,source,policy,i.hooks()));auto& life=rt.session();CHECK(rt.root_locked()&&life.phase()==l::Phase::idle&&life.boot_generation()==1&&life.progress_generation()==1&&i.entropy_calls==1);
  c::PreparedBoot prepared{};CHECK(c::prepare_boot(source,nullptr,i.seed,prepared)==c::Error::none);CHECK(l::same_rng(life.rng(),prepared.rng));first_record=read(d.file(c::record_name));
  const View started(rt);const auto phases=i.phases;CHECK(rt.start_once(-1,c::Source{},c::Policy(0),i.hooks()).error==b::Error::already_started);CHECK(started.same(rt)&&i.phases==phases);
  // Same directory under a second FD cannot create a concurrent Runtime.
  int alias=::dup(d.fd);CHECK(alias>=0);b::Runtime second;Injection j;CHECK(second.start_once(alias,source,policy,j.hooks()).error==b::Error::lock);CHECK(!second.session().started()&&j.entropy_calls==0);::close(alias);
  l::BattleTicket previous{};l::CardTicket old_card{};
  for(unsigned n=0;n<128;++n){
   const View idle(rt);const auto before=life.rng();l::BattleTicket ticket=previous;auto wrong=before;wrong.words[0]^=1;
   CHECK(life.begin_battle(l::Profile::unknown,before,ticket)==l::Error::profile);CHECK(l::equal(ticket,previous)&&idle.same(rt));
   CHECK(life.begin_battle(l::Profile::rifle_fixture_v3,wrong,ticket)==l::Error::rng);CHECK(l::equal(ticket,previous)&&idle.same(rt));
   const auto profile=(n&1)?l::Profile::gm_saber_initial_nonlethal_v1:l::Profile::rifle_fixture_v3;
   CHECK(life.begin_battle(profile,before,ticket)==l::Error::none);const View battle(rt);l::CardTicket card=old_card;
   CHECK(life.begin_card(c::CardOperation::load,card)==l::Error::phase);CHECK(l::equal(card,old_card)&&battle.same(rt));
   CHECK(life.complete_battle(ticket,before)==l::Error::publication);CHECK(battle.same(rt));
   CHECK(life.check_battle(previous,before,false)!=l::Error::none);CHECK(battle.same(rt));
   auto after=before;r::RngDraw draw{};CHECK(r::step_rng(after,draw)==r::Error::none);
   auto invalid=after;invalid.byte_pointer=127;CHECK(life.publish_battle(ticket,before,invalid)==l::Error::rng);CHECK(battle.same(rt));
   CHECK(life.publish_battle(ticket,before,after)==l::Error::none);const View published(rt);
   CHECK(life.publish_battle(ticket,before,after)==l::Error::publication);CHECK(life.complete_battle(ticket,before)==l::Error::rng);CHECK(published.same(rt));
   CHECK(life.complete_battle(ticket,after)==l::Error::none);CHECK(life.publications()==n+1&&life.completed_battles()==n+1);previous=ticket;
   for(auto op:{c::CardOperation::save,c::CardOperation::load,c::CardOperation::cancel})for(bool success:{false,true}){
    const auto current=life.rng();const auto generation=life.progress_generation();const auto boot=life.boot_generation();
    CHECK(life.begin_card(op,card)==l::Error::none);const View lease(rt);
    l::BattleTicket unchanged=ticket;CHECK(life.begin_battle(profile,current,unchanged)==l::Error::phase);CHECK(l::equal(ticket,unchanged));
    CHECK(life.finish_card(old_card,true)==l::Error::token);CHECK(lease.same(rt));
    CHECK(life.finish_card(card,success)==l::Error::none);CHECK(l::same_rng(current,life.rng())&&life.boot_generation()==boot);
    CHECK(life.progress_generation()==generation+(success&&op==c::CardOperation::load?1:0));old_card=card;
   }
  }
  CHECK(read(d.file(c::record_name))==first_record&&i.entropy_calls==1);
 }
 // New process-lifetime simulation: previous owner destroyed, lock released.
 b::Runtime next;const auto prior=decoded(d);c::PreparedBoot expected{};CHECK(c::prepare_boot(source,&prior,0,expected)==c::Error::none);i.entropy_ok=false;
 CHECK(next.start_once(d.fd,source,policy,i.hooks()));CHECK(next.session().boot_generation()==2&&next.session().progress_generation()==1&&next.session().operation_serial()==0);CHECK(l::same_rng(next.session().rng(),expected.rng)&&i.entropy_calls==1);
}
int main(int argc,char** argv){const auto old_mask=::umask(0);CHECK(argc==2);const auto rom=read(argv[1]);c::Source source;CHECK(c::authenticate_source(rom,source)==c::Error::none);failures(source);invalid_inputs(source);owned_fd_and_record_identity(source);lifecycle(source);::umask(old_mask);std::printf("PASS %u checks; injected entropy only; synthetic temporary roots; no guest execution\n",checks);}
