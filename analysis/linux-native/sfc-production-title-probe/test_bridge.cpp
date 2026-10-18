// Private prototype additions; no new license grant.
#include "runtime_bridge.hpp"
#include "../sfc-profile-boot-posix/boot_runtime.hpp"
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <sys/wait.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/file.h>
namespace b=srw3::profile_boot_posix;
unsigned checks=0;int save_block=0,rewind_block=0;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
extern "C" void psx_mod_set_savestate_blocked(int v){save_block=v;}
extern "C" void psx_mod_set_rewind_blocked(int v){rewind_block=v;}
extern "C" int savestate_title_blocked(void){return save_block;}
extern "C" int psx_rewind_title_blocked(void){return rewind_block;}
struct Directory {
 std::string path;
 Directory(){char text[]=".build/title-XXXXXX";auto*p=mkdtemp(text);CHECK(p);path=std::filesystem::absolute(p).string();}
 ~Directory(){std::filesystem::remove_all(path);}
};
std::vector<char> bytes(const std::string& p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
void configure(const std::string& root,const char*rom,const char*boot){
 const std::pair<const char*,const char*> options[]={{"SRW_SFC_RUNTIME_MODE","ordinary_card_no_battle_v1"},{"SRW_SFC_BOOT_POLICY","reserve_warmup_plus_one_v1"},{"SRW_SFC_STATE_ROOT",root.c_str()},{"SRW_SFC_OWNED_ROM",rom},{"SRW_SFC_OWNED_BOOT",boot},{"SRW_SFC_TITLE_PROBE","title_exit_only_v1"},{"SRW_SFC_PROFILE_OUTCOME_AUDIT","1"}};
 for(auto kv:options)if(setenv(kv.first,kv.second,1))std::_Exit(99);
}
void child(const std::string& mode,const std::string& root,const char*rom,const char*boot){
 configure(root,rom,boot);
 if(mode=="missing-flag")unsetenv("SRW_SFC_TITLE_PROBE");
 if(mode=="source")setenv("SRW_SFC_OWNED_ROM","/missing",1);
 if(mode=="old-profile")setenv("SRW_SFC_PROFILE","rifle_fixture_v3",1);
 if(mode=="old-load")setenv("PSX_LOAD_SLOT","",1);
 if(mode=="entropy")srw_sfc_title_test_failure(static_cast<int>(b::Step::entropy));
 if(mode=="uncertain")srw_sfc_title_test_failure(static_cast<int>(b::Step::directory_sync));
 if(mode=="before-boot"){srw_sfc_rifle_vm_decode_finish(nullptr);std::_Exit(98);}
 srw_sfc_production_prepare_and_start();
 if(mode=="repeat-start")srw_sfc_production_prepare_and_start();
 srw_sfc_production_before_guest_reset();
 if(mode=="reentry")srw_sfc_production_before_guest_reset();
 if(mode=="unblock")save_block=0;
 if(mode=="test-bootstrap")srw_sfc_profile_test_bootstrap();
 if(mode=="restore-request")srw_sfc_rifle_restore_request();
 if(mode=="restore-begin")srw_sfc_rifle_restore_buffer_begin();
 if(mode=="restore-applied")srw_sfc_rifle_restore_buffer_applied(nullptr,0,nullptr);
 if(mode=="restore-commit")srw_sfc_rifle_restore_commit(nullptr);
 if(mode=="restore-abort")srw_sfc_rifle_restore_abort();
 if(mode=="reset")srw_sfc_rifle_reset();
 if(mode=="admit")srw_sfc_rifle_admit(nullptr);
 if(mode=="evasion")srw_sfc_rifle_evasion(nullptr);
 if(mode=="barrier")srw_sfc_rifle_barrier(nullptr);
 if(mode=="publish")srw_sfc_rifle_publish(nullptr);
 if(mode=="producer")srw_sfc_rifle_producer_finish(nullptr,0);
 if(mode=="commit-enter")srw_sfc_rifle_commit_enter(nullptr);
 if(mode=="commit-finish")srw_sfc_rifle_commit_finish(nullptr,0);
 if(mode=="lock"){
  const auto pid=fork();if(pid<0)std::_Exit(97);
  if(!pid){int fd=open((root+"/"+srw3::card_rng::lock_name).c_str(),O_RDWR);if(fd<0)std::_Exit(96);const int result=flock(fd,LOCK_EX|LOCK_NB);close(fd);std::_Exit(result==-1?0:95);}
  int status=0;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status)!=0)std::_Exit(94);
 }
 if(mode!="unblock"&&(!save_block||!rewind_block))std::_Exit(93);
 if(srw_sfc_rifle_original_decision(nullptr,0)||srw_sfc_rifle_cleanup_scan_enter(nullptr)||srw_sfc_rifle_cleanup_scan_finish(nullptr,0)||srw_sfc_rifle_cleanup_pop_enter(nullptr)||srw_sfc_rifle_cleanup_pop_finish(nullptr,0)||srw_sfc_rifle_vm_decode_finish(nullptr))std::_Exit(92);
 std::exit(0);
}
std::string run(const std::string& mode,const std::string& root,const char*rom,const char*boot,int expected){
 int pipefd[2];CHECK(pipe(pipefd)==0);std::cout.flush();const auto pid=fork();CHECK(pid>=0);
 if(!pid){close(pipefd[0]);if(dup2(pipefd[1],2)<0)std::_Exit(91);close(pipefd[1]);child(mode,root,rom,boot);std::_Exit(90);}
 close(pipefd[1]);std::string result;char buffer[2048];ssize_t n=0;while((n=read(pipefd[0],buffer,sizeof(buffer)))>0)result.append(buffer,static_cast<std::size_t>(n));CHECK(n==0);close(pipefd[0]);int status=0;CHECK(waitpid(pid,&status,0)==pid);CHECK(WIFEXITED(status));CHECK(WEXITSTATUS(status)==expected);return result;
}
int main(int argc,char**argv){try{
 CHECK(argc==3);const mode_t mask=umask(0);
 // Test process must not accidentally inherit legacy configuration.
 extern char**environ;std::vector<std::string> names;for(char**p=environ;*p;++p){const std::string t(*p);const auto k=t.substr(0,t.find('='));if(k.rfind("SRW_SFC_",0)==0||k=="PSX_LOAD_SLOT"||k.rfind("PSX_SRW_VISUAL_",0)==0)names.push_back(k);}for(const auto&k:names)unsetenv(k.c_str());
 {
  Directory d;
  for(unsigned generation=1;generation<=2;++generation){
   const auto out=run(generation==1?"lock":"normal",d.path,argv[1],argv[2],0);
   CHECK(out.find("outcome=process-exit")!=std::string::npos);CHECK(out.find("generation="+std::to_string(generation))!=std::string::npos);CHECK(out.find("entropy_requests="+std::to_string(generation==1?1:0))!=std::string::npos);CHECK(out.find("guest_entries=1 publication=0 completed=0")!=std::string::npos);
   const int fd=open((d.path+"/"+srw3::card_rng::lock_name).c_str(),O_RDWR);CHECK(fd>=0);CHECK(flock(fd,LOCK_EX|LOCK_NB)==0);close(fd);
  }
 }
 for(const char* mode:{"missing-flag","source","old-profile","old-load","before-boot"}){Directory d;const auto out=run(mode,d.path,argv[1],argv[2],86);CHECK(out.find("rejected")!=std::string::npos);CHECK(std::filesystem::is_empty(d.path));}
 for(const char* mode:{"repeat-start","reentry","unblock","test-bootstrap","restore-request","restore-begin","restore-applied","restore-commit","restore-abort","reset","admit","evasion","barrier","publish","producer","commit-enter","commit-finish"}){
  Directory d;const auto out=run(mode,d.path,argv[1],argv[2],86);CHECK(out.find("rejected")!=std::string::npos);CHECK(out.find("outcome=process-exit")==std::string::npos);CHECK(bytes(d.path+"/"+srw3::card_rng::record_name).size()==srw3::card_rng::record_size);
 }
 for(const char* mode:{"entropy","uncertain"}){Directory d;const auto out=run(mode,d.path,argv[1],argv[2],86);CHECK(out.find("outcome=boot")==std::string::npos);CHECK(out.find(mode==std::string("uncertain")?"reason=durability-uncertain":"reason=entropy")!=std::string::npos);CHECK(std::filesystem::exists(d.path+"/"+srw3::card_rng::record_name)==(mode==std::string("uncertain")));}
 umask(mask);std::cout<<"PASS "<<checks<<" title-probe host/stub checks; injected entropy only; no game execution\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
