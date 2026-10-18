// Private prototype additions; no new license grant.
#include "boot_runtime.hpp"
#include <array>
#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <type_traits>
#include <unistd.h>
namespace srw3::profile_boot_posix {
namespace {
struct Fd {
 int value=-1;
 explicit Fd(int n):value(n){}
 ~Fd(){if(value>=0)(void)::close(value);}
 Fd(const Fd&)=delete;Fd& operator=(const Fd&)=delete;
 int release()noexcept{const auto n=value;value=-1;return n;}
};
bool allowed(const Hooks& h,Step step)noexcept{return !h.allow||h.allow(h.context,step);}
bool private_regular(int fd)noexcept{
 struct stat st{};return ::fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_nlink==1&&
  st.st_uid==::geteuid()&&(st.st_mode&0077)==0;
}
bool sync_fd(int fd)noexcept{int r;do{r=::fsync(fd);}while(r<0&&errno==EINTR);return r==0;}
bool entropy(const Hooks& h,std::uint16_t& word)noexcept{
 if(h.entropy_word)return h.entropy_word(h.context,word);
 std::array<unsigned char,2> bytes{};std::size_t offset=0;
 while(offset<bytes.size()){
  const auto n=::getrandom(bytes.data()+offset,bytes.size()-offset,0);
  if(n<0&&errno==EINTR)continue;
  if(n<=0)return false;
  offset+=static_cast<std::size_t>(n);
 }
 word=static_cast<std::uint16_t>(std::uint16_t(bytes[0])|(std::uint16_t(bytes[1])<<8));return true;
}
Status read_record(int dir,const Hooks& hooks,candidate::BootRecord& record,bool& found)noexcept{
 if(!allowed(hooks,Step::read_record))return {Error::record_io};
 Fd input(::openat(dir,candidate::record_name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
 if(input.value<0){if(errno==ENOENT){found=false;return {};}return {Error::record_io};}
 if(!private_regular(input.value))return {Error::record_io};
 std::array<std::uint8_t,candidate::record_size+1> bytes{};std::size_t offset=0;
 while(offset<bytes.size()){
  const auto n=::read(input.value,bytes.data()+offset,bytes.size()-offset);
  if(n<0&&errno==EINTR)continue;
  if(n<0)return {Error::record_io};
  if(!n)break;
  offset+=static_cast<std::size_t>(n);
 }
 const auto e=candidate::decode_record(bytes.data(),offset,record);
 if(e!=candidate::Error::none)return {Error::record_invalid,e};
 found=true;return {};
}
}
Runtime::~Runtime(){if(lock_>=0)(void)::close(lock_);if(directory_>=0)(void)::close(directory_);}
Status Runtime::start_once(int dir,const candidate::Source& source,candidate::Policy policy,const Hooks& hooks)noexcept{
 if(uncertain_)return {Error::restart_required};
 if(lifetime_.started()||directory_>=0||lock_>=0)return {Error::already_started};
 if(!source.verified())return {Error::source,candidate::Error::unverified_source};
 if(policy!=candidate::Policy::reserve_warmup_plus_one_v1)return {Error::policy,candidate::Error::policy};
 if(!allowed(hooks,Step::directory))return {Error::directory};
 Fd directory(::fcntl(dir,F_DUPFD_CLOEXEC,0));
 struct stat st{};
 if(directory.value<0||::fstat(directory.value,&st)<0||!S_ISDIR(st.st_mode))return {Error::directory};
 if(st.st_uid!=::geteuid()||(st.st_mode&0077)!=0)return {Error::root_access};
 if(!allowed(hooks,Step::lock))return {Error::lock};
 Fd lock(::openat(directory.value,candidate::lock_name,O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK,0600));
 if(lock.value<0||!private_regular(lock.value)||::flock(lock.value,LOCK_EX|LOCK_NB)<0)return {Error::lock};
 candidate::BootRecord old{};bool found=false;
 auto status=read_record(directory.value,hooks,old,found);if(!status)return status;
 if(!allowed(hooks,Step::pending_check))return {Error::stale_pending};
 // Check BEFORE first-use entropy. Never delete or truncate an unknown pending.
 if(::fstatat(directory.value,candidate::temporary_name,&st,AT_SYMLINK_NOFOLLOW)==0)return {Error::stale_pending};
 if(errno!=ENOENT)return {Error::stale_pending};
 std::uint16_t first=0;
 if(!found&&(!allowed(hooks,Step::entropy)||!entropy(hooks,first)))return {Error::entropy};
 if(!allowed(hooks,Step::prepare))return {Error::prepare};
 candidate::PreparedBoot prepared{};
 const auto prepared_error=candidate::prepare_boot(source,found?&old:nullptr,first,prepared);
 if(prepared_error!=candidate::Error::none)return {Error::prepare,prepared_error};
 candidate::RecordBytes bytes{};const auto encoded=candidate::encode_record(prepared.reservation,bytes);
 if(encoded!=candidate::Error::none)return {Error::prepare,encoded};
 if(!allowed(hooks,Step::temporary))return {Error::temporary};
 Fd temp(::openat(directory.value,candidate::temporary_name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600));
 if(temp.value<0)return {Error::temporary};
 // Only this call's O_EXCL-created temporary may be removed. Cooperative private
 // directory ownership excludes path replacement by another writer here.
 const auto abandon=[&](Error e)noexcept{(void)::unlinkat(directory.value,candidate::temporary_name,0);return Status{e};};
 if(!allowed(hooks,Step::write))return abandon(Error::write);
 std::size_t offset=0;
 while(offset<bytes.size()){
  const auto n=::write(temp.value,bytes.data()+offset,bytes.size()-offset);
  if(n<0&&errno==EINTR)continue;
  if(n<=0)return abandon(Error::write);
  offset+=static_cast<std::size_t>(n);
 }
 if(!allowed(hooks,Step::file_sync)||!sync_fd(temp.value))return abandon(Error::file_sync);
 if(!allowed(hooks,Step::replace)||::renameat(directory.value,candidate::temporary_name,directory.value,candidate::record_name)<0)return abandon(Error::replace);
 if(!allowed(hooks,Step::directory_sync)||!sync_fd(directory.value)){
  uncertain_=true;return {Error::durability_uncertain};
 }
 // Durability completed. Fixed-size assignment and descriptor transfer only;
 // no callbacks, allocation, validation or fallible syscall before publication.
 static_assert(std::is_nothrow_copy_assignable<lifetime::RngState>::value,"fixed ring publication");
 directory_=directory.release();lock_=lock.release();
 lifetime_.rng_=prepared.rng;lifetime_.boot_=prepared.reservation.generation;
 lifetime_.progress_=1;lifetime_.phase_=lifetime::Phase::idle;
 return {};
}
}
