// Private prototype additions; no new license grant.
#include "production_host.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <type_traits>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
namespace h=srw3::production_host;namespace c=srw3::production_card_bridge;
namespace l=srw3::profile_session_production;namespace b=srw3::profile_boot_posix;
unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
#include "synthetic_vm_fixture.hpp"
std::vector<std::uint8_t> read(const std::string& path){std::ifstream f(path,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
struct Directory{
 std::string path;
 Directory(){char n[]=".build/host-XXXXXX";auto s=::mkdtemp(n);CHECK(s);path=std::filesystem::absolute(s).string();}
 ~Directory(){std::filesystem::remove_all(path);}
};
struct Inject{
 unsigned entropy_calls=0,phases=0;bool fail=false;b::Step step=b::Step::lock;
 static bool allow(void*p,b::Step s)noexcept{auto&i=*static_cast<Inject*>(p);++i.phases;return !i.fail||i.step!=s;}
 static bool entropy(void*p,std::uint16_t& seed)noexcept{++static_cast<Inject*>(p)->entropy_calls;seed=0x1234;return true;}
 b::Hooks hooks(){return {this,allow,entropy};}
};
h::Options options(const std::string& root,const std::string& rom,const std::string& boot){return {{"SRW_SFC_RUNTIME_MODE","ordinary_card_no_battle_v1"},{"SRW_SFC_BOOT_POLICY","reserve_warmup_plus_one_v1"},{"SRW_SFC_STATE_ROOT",root},{"SRW_SFC_OWNED_ROM",rom},{"SRW_SFC_OWNED_BOOT",boot},{"PATH","not interpreted"}};}
h::Config config(const h::Options& o){h::Config c;CHECK(h::parse_config(o,c)==h::Error::none);return c;}
void prepare_tests(const std::string& rom,const std::string& boot){
 Directory d;auto opts=options(d.path,rom,boot);const auto valid=config(opts);
 const char* denied[]={"SRW_SFC_PROFILE","SRW_SFC_PROFILE_TEST_BOOTSTRAP","SRW_SFC_OWNED_RNG_FIXTURE","SRW_SFC_GUNDAM_RIFLE_TRIAL","SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL","SRW_SFC_CARD_BRIDGE","SRW_SFC_UNKNOWN","PSX_LOAD_SLOT","PSX_SRW_VISUAL_OWNER"};
 for(const auto name:denied)for(const char* value:{"","1"}){
  auto bad=opts;bad.emplace_back(name,value);auto retained=valid;CHECK(h::parse_config(bad,retained)==h::Error::config);h::Host host;CHECK(host.prepare(retained));CHECK(host.stage()==h::Stage::prepared);CHECK(std::filesystem::is_empty(d.path));
 }
 for(unsigned field=0;field<5;++field){auto bad=opts;bad[field].second="";h::Config out;CHECK(h::parse_config(bad,out)==h::Error::config);h::Host host;CHECK(host.prepare(out).error==h::Error::config);CHECK(host.stage()==h::Stage::empty);}
 {auto bad=opts;bad.push_back(opts[0]);h::Config out;CHECK(h::parse_config(bad,out)==h::Error::config);}
 for(const char* path:{"relative","/","/tmp/../x","/tmp/./x","/tmp//x","/tmp/x/"}){auto bad=opts;bad[2].second=path;h::Config out;CHECK(h::parse_config(bad,out)==h::Error::config);}
 {auto bad=opts;bad[2].second=std::string("/tmp/x\0y",8);h::Config out;CHECK(h::parse_config(bad,out)==h::Error::config);}
 {auto bad=opts;bad[3].second=d.path+"/missing";h::Host host;CHECK(host.prepare(config(bad)).error==h::Error::source);CHECK(host.stage()==h::Stage::empty&&std::filesystem::is_empty(d.path));}
 {auto bad=opts;bad[2].second=d.path+"/missing";h::Host host;CHECK(host.prepare(config(bad)).error==h::Error::root);CHECK(host.stage()==h::Stage::empty&&std::filesystem::is_empty(d.path));}
 {CHECK(::mkdir((d.path+"/unsafe").c_str(),0755)==0);auto bad=opts;bad[2].second=d.path+"/unsafe";h::Host host;CHECK(host.prepare(config(bad)).error==h::Error::root);CHECK(std::filesystem::is_empty(d.path+"/unsafe"));}
 {CHECK(::symlink(d.path.c_str(),(d.path+"/alias").c_str())==0);auto bad=opts;bad[2].second=d.path+"/alias";h::Host host;CHECK(host.prepare(config(bad)).error==h::Error::root);CHECK(std::filesystem::is_symlink(d.path+"/alias"));}
}
void routing(h::Host& host){
 const auto ring=host.lifetime().rng();const auto generation=host.lifetime().progress_generation();
 for(auto hook:{h::Hook::admission,h::Hook::evasion,h::Hook::barrier,h::Hook::publication,h::Hook::producer_finish,h::Hook::commit_enter,h::Hook::commit_finish})CHECK(host.route(hook)==h::Route::reject_unsupported_battle);
 CHECK(host.route(h::Hook::test_bootstrap)==h::Route::reject_prototype);
 for(auto hook:{h::Hook::restore_request,h::Hook::restore_begin,h::Hook::restore_applied,h::Hook::restore_commit,h::Hook::restore_abort,h::Hook::host_reset})CHECK(host.route(hook)==h::Route::reject_restore);
 for(auto hook:{h::Hook::original_decision,h::Hook::cleanup_scan_enter,h::Hook::cleanup_scan_finish,h::Hook::cleanup_pop_enter,h::Hook::cleanup_pop_finish,h::Hook::vm_decode_finish})CHECK(host.route(hook)==h::Route::nonowning_notification);
 CHECK(host.route(h::Hook::card_before)==h::Route::ordinary_card);CHECK(host.route(h::Hook::card_after)==h::Route::ordinary_card);CHECK(host.route(h::Hook(999))==h::Route::reject_prototype);
 CHECK(l::same_rng(ring,host.lifetime().rng())&&host.lifetime().progress_generation()==generation&&host.lifetime().publications()==0&&host.lifetime().completed_battles()==0);
}
void card_roundtrip(h::Host& host,const std::vector<std::uint8_t>& boot){
 auto* card=host.cards();CHECK(card);auto& bridge=*card;Fixture f(boot,2);const auto before=host.lifetime().rng();const auto initial_progress=host.lifetime().progress_generation();
 f.step(bridge,0x80010ff1);f.step(bridge,0x80016ece,0x6006);f.step(bridge,0x80016ed5,0x5001);
 CHECK(!host.acknowledge_empty_caches(bridge.view().operation));f.step(bridge,0x80016edb,0x6003);f.step(bridge,0x80016ee0,0x6002);f.step(bridge,0x80016eea,0x6006);CHECK(host.acknowledge_empty_caches(bridge.view().operation));f.step(bridge,0x80016ef1);f.step(bridge,0x80016ef3);
 f.prepare(0x80010ff6);c::Receipt out;CHECK(bridge.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);CHECK(out.event==c::Event::save_completed);CHECK(host.lifetime().progress_generation()==initial_progress);routing(host);
 f.step(bridge,0x8001100b);f.step(bridge,0x8001062c);f.step(bridge,0x80016db0);CHECK(host.lifetime().phase()==l::Phase::card);routing(host);
 f.step(bridge,0x80016a0f,0x6006);const auto applied=f.step(bridge,0x80016a16,0x6004);CHECK(applied.event==c::Event::progress_replaced);CHECK(host.acknowledge_empty_caches(bridge.view().operation));
 f.step(bridge,0x80016a1b);f.step(bridge,0x80016a1d);f.step(bridge,0x80016db3,0x5002);
 f.step(bridge,0x80016dbd);f.step(bridge,0x80016e09);f.step(bridge,0x80016dc2);f.step(bridge,0x80016dc5);f.step(bridge,0x80016e09);f.step(bridge,0x80016dc8);
 f.step(bridge,0x80010b8d);f.step(bridge,0x80010bb9,0x5002);f.step(bridge,0x80010cf9);f.step(bridge,0x80016e09);f.step(bridge,0x80010cfc);
 f.prepare(0x80010d04);CHECK(bridge.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);CHECK(out.event==c::Event::load_completed);CHECK(host.lifetime().phase()==l::Phase::idle&&host.lifetime().progress_generation()==initial_progress+1);CHECK(l::same_rng(before,host.lifetime().rng()));routing(host);
 // A read-error/cancel route must release the lease without resetting the ring.
 Fixture cancel(boot,2);cancel.step(bridge,0x80016db0);cancel.step(bridge,0x80016a0f,0x5002);cancel.step(bridge,0x80016a23);cancel.step(bridge,0x80016bd2,0x5004);cancel.step(bridge,0x80016bfb);cancel.step(bridge,0x80016c00);cancel.step(bridge,0x80016a26);cancel.step(bridge,0x800169c3);cancel.step(bridge,0x800169c5);
 cancel.prepare(0x80016db3);CHECK(bridge.before(cancel.memory(),cancel.g.data(),c::before_pc,out)==c::Error::none);CHECK(out.event==c::Event::load_cancelled&&host.lifetime().progress_generation()==initial_progress+1);CHECK(l::same_rng(before,host.lifetime().rng()));
}
void started_tests(const std::string& rom,const std::string& boot){
 Directory d;const auto cfg=config(options(d.path,rom,boot));Inject i;
 for(unsigned generation=1;generation<=2;++generation){
  h::Host host;CHECK(host.prepare(cfg));CHECK(host.cards()==nullptr&&host.route(h::Hook::admission)==h::Route::not_ready);CHECK(host.start(i.hooks()));CHECK(host.stage()==h::Stage::booted&&host.lifetime().boot_generation()==generation);CHECK(host.cards()==nullptr);CHECK(host.enter_guest_boot());routing(host);
  const auto record_before=read(d.path+"/"+srw3::card_rng::record_name);card_roundtrip(host,read(boot));CHECK(record_before==read(d.path+"/"+srw3::card_rng::record_name));CHECK(i.entropy_calls==1);
  const auto ring=host.lifetime().rng();CHECK(!host.enter_guest_boot());CHECK(host.stage()==h::Stage::failed&&host.cards()==nullptr);CHECK(l::same_rng(ring,host.lifetime().rng()));const auto phases=i.phases;CHECK(!host.start(i.hooks()));CHECK(phases==i.phases);
 }
 for(auto step:{b::Step::entropy,b::Step::directory_sync}){
  Directory bad;h::Host host;CHECK(host.prepare(config(options(bad.path,rom,boot))));Inject j;j.fail=true;j.step=step;
  CHECK(!host.start(j.hooks()));CHECK(host.stage()==h::Stage::failed&&!host.lifetime().started());CHECK(host.restart_required()==(step==b::Step::directory_sync));const auto calls=j.phases;CHECK(!host.start(j.hooks()));CHECK(calls==j.phases);CHECK(host.route(h::Hook::admission)==h::Route::not_ready&&host.cards()==nullptr);
 }
}
int main(int argc,char** argv){try{CHECK(argc==3);const auto mask=::umask(0);static_assert(!std::is_copy_constructible<h::Host>::value&&!std::is_move_constructible<h::Host>::value);prepare_tests(argv[1],argv[2]);started_tests(argv[1],argv[2]);::umask(mask);std::cout<<"PASS "<<checks<<" production-host checks; synthetic boot/card seams; all enumerated owned battle hooks rejected; native_ready=false\n";}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
