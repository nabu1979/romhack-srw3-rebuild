// Private prototype additions; no new license grant.
#include "production_host.hpp"
#include <array>
#include <cerrno>
#include <fcntl.h>
#include <fstream>
#include <sys/stat.h>
#include <unistd.h>
namespace srw3::ordinary_saber_host_v3 {
namespace {
bool path(const std::string& s)noexcept{
 if(s.size()<2||s.size()>4095||s[0]!='/'||s.back()=='/'||s.find('\0')!=std::string::npos)return false;
 std::size_t start=1;
 while(start<s.size()){
  const auto end=s.find('/',start),n=(end==std::string::npos?s.size():end)-start;
  if(!n||(n==1&&s[start]=='.')||(n==2&&s[start]=='.'&&s[start+1]=='.'))return false;
  if(end==std::string::npos)break;
  start=end+1;
 }
 return true;
}
struct Fd{int value=-1;explicit Fd(int v):value(v){}~Fd(){if(value>=0)(void)::close(value);}Fd(const Fd&)=delete;Fd&operator=(const Fd&)=delete;int release()noexcept{int v=value;value=-1;return v;}};
// Walk the already-validated absolute path with no symlink component. Existing
// directories only: no mkdir/chmod and no alternate/fallback root selection.
int open_root(const std::string& s){
 Fd current(::open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC));if(current.value<0)return -1;
 std::size_t start=1;
 while(start<s.size()){
  const auto end=s.find('/',start);const auto component=s.substr(start,(end==std::string::npos?s.size():end)-start);
  const int next=::openat(current.value,component.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
  if(next<0)return -1;
  (void)::close(current.value);current.value=next;
  if(end==std::string::npos)break;
  start=end+1;
 }
 struct stat st{};
 if(::fstat(current.value,&st)<0||!S_ISDIR(st.st_mode)||st.st_uid!=::geteuid()||(st.st_mode&0077)!=0)return -1;
 return current.release();
}
bool read_source(const std::string& path,std::size_t exact,std::vector<std::uint8_t>& out){
 std::ifstream f(path,std::ios::binary|std::ios::ate);if(!f||f.tellg()!=static_cast<std::streamoff>(exact))return false;
 std::vector<std::uint8_t> bytes(exact);f.seekg(0);if(!f.read(reinterpret_cast<char*>(bytes.data()),static_cast<std::streamsize>(exact))||f.peek()!=std::ifstream::traits_type::eof()||f.bad())return false;
 out=std::move(bytes);return true;
}
}
Error parse_config(const Options& opts,Config& output)noexcept{
 try{
  std::array<std::string,6> values{};std::array<bool,6> seen{};
  const std::array<const char*,6> names{{"SRW_SFC_RUNTIME_MODE","SRW_SFC_BOOT_POLICY","SRW_SFC_STATE_ROOT","SRW_SFC_OWNED_ROM","SRW_SFC_OWNED_BOOT","SRW_SFC_PROFILE_OUTCOME_AUDIT"}};
  for(const auto& item:opts){
   if(item.first=="PSX_LOAD_SLOT"||item.first.compare(0,15,"PSX_SRW_VISUAL_")==0)return Error::config;
   if(item.first.compare(0,8,"SRW_SFC_")!=0)continue;
   std::size_t i=0;while(i<names.size()&&item.first!=names[i])++i;
   if(i==names.size()||seen[i])return Error::config;
   seen[i]=true;values[i]=item.second;
  }
  if(values[0]!="ordinary_saber_counter_once_v3"||values[1]!="reserve_warmup_plus_one_v1"||!path(values[2])||!path(values[3])||!path(values[4])||(seen[5]&&values[5]!="1"))return Error::config;
  Config next;next.root_=std::move(values[2]);next.rom_=std::move(values[3]);next.boot_=std::move(values[4]);next.valid_=true;output=std::move(next);return Error::none;
 }catch(...){return Error::allocation;}
}
Host::~Host(){if(root_>=0)(void)::close(root_);}
Status Host::prepare(const Config& config)noexcept{
 if(stage_!=Stage::empty)return {Error::phase};
 if(!config.valid_)return {Error::config};
 try{
  std::vector<std::uint8_t> rom,boot;
  if(!read_source(config.rom_,1572864,rom)||!read_source(config.boot_,1232896,boot))return {Error::source};
  card_rng::Source rng_source;production_card_bridge::Source card_source;
  if(card_rng::authenticate_source(rom,rng_source)!=card_rng::Error::none||production_card_bridge::authenticate(boot,card_source)!=production_card_bridge::Error::none)return {Error::source};
  Fd root(open_root(config.root_));if(root.value<0)return {Error::root};
  auto bridge=std::make_unique<production_card_bridge::Bridge>(runtime_.session(),card_source);
  auto endpoint=std::make_unique<ordinary_saber_endpoint_v3::Endpoint>(runtime_.session());
  if(!endpoint->prepare_source(rom,boot))return {Error::source};
  source_=rng_source;cards_=std::move(bridge);endpoint_=std::move(endpoint);root_=root.release();stage_=Stage::prepared;return {};
 }catch(...){return {Error::allocation};}
}
Status Host::start(const profile_boot_posix::Hooks& hooks)noexcept{
 if(stage_!=Stage::prepared)return {Error::phase};
 const auto s=runtime_.start_once(root_,source_,card_rng::Policy::reserve_warmup_plus_one_v1,hooks);
 if(!s){stage_=Stage::failed;return {Error::storage,s};}
 stage_=Stage::booted;return {};
}
Status Host::enter_guest_boot()noexcept{
 if(stage_!=Stage::booted){if(stage_!=Stage::empty)stage_=Stage::failed;return {Error::phase};}
 stage_=Stage::ready;return {};
}
Route Host::route(Hook hook)const noexcept{
 if(stage_!=Stage::ready)return Route::not_ready;
 switch(hook){
  case Hook::admission:case Hook::evasion:case Hook::barrier:case Hook::publication:case Hook::producer_finish:case Hook::commit_enter:case Hook::commit_finish:return Route::ordinary_battle;
  case Hook::test_bootstrap:return Route::reject_prototype;
  case Hook::restore_request:case Hook::restore_begin:case Hook::restore_applied:case Hook::restore_commit:case Hook::restore_abort:case Hook::host_reset:return Route::reject_restore;
  // These are unconditional observer notifications at ordinary VM/menu sites.
  // Native wrapper additionally routes active cleanup to the owned endpoint.
  case Hook::original_decision:case Hook::cleanup_scan_enter:case Hook::cleanup_scan_finish:case Hook::cleanup_pop_enter:case Hook::cleanup_pop_finish:case Hook::vm_decode_finish:return Route::nonowning_notification;
  case Hook::card_before:case Hook::card_after:return Route::ordinary_card;
 }
 return Route::reject_prototype;
}
Status Host::invalidate_progress_caches()noexcept{
 if(stage_!=Stage::ready||!cards_||!cards_->active()||!endpoint_||!endpoint_->invalidate_progress())return {Error::cache};
 return {};
}
Status Host::acknowledge_progress_caches(std::uint64_t operation)noexcept{
 if(stage_!=Stage::ready||!cards_||!endpoint_)return {Error::cache};
 const auto& s=cards_->view();
 if(!cards_->active()||(!s.progress_replaced&&!s.bookkeeping_possible)||s.pending.active||operation!=s.operation||s.cache_invalidated||
   (s.stage==production_card_bridge::Stage::saving&&s.save!=production_card_bridge::Save::written&&s.save!=production_card_bridge::Save::zero_written&&s.save!=production_card_bridge::Save::returned))return {Error::cache};
 const auto invalidated=invalidate_progress_caches();if(!invalidated)return invalidated;
 if(cards_->acknowledge_cache_invalidation(operation)!=production_card_bridge::Error::none)return {Error::cache};
 return {};
}
}
