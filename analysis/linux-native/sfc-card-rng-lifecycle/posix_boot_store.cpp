#include "card_rng_lifecycle.hpp"
#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <unistd.h>

namespace srw3::card_rng {
namespace {
struct Fd {
    int value=-1;
    explicit Fd(int fd):value(fd){}
    ~Fd(){if(value>=0)(void)::close(value);}
    Fd(const Fd&)=delete;Fd& operator=(const Fd&)=delete;
};
bool allowed(const StorageHooks& h,StorageStep s) noexcept {return !h.allow||h.allow(h.context,s);}
bool regular(int fd) noexcept {struct stat st{};return ::fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_nlink==1;}
bool sync_fd(int fd) noexcept {int r;do{r=::fsync(fd);}while(r<0&&errno==EINTR);return r==0;}
bool entropy(const StorageHooks& h,std::uint16_t& out) noexcept {
    if(h.entropy_word)return h.entropy_word(h.context,out);
    std::uint8_t b[2]{};std::size_t off=0;
    while(off<2){const auto n=::getrandom(b+off,2-off,0);if(n<0&&errno==EINTR)continue;if(n<=0)return false;off+=std::size_t(n);}
    out=std::uint16_t(std::uint16_t(b[0])|(std::uint16_t(b[1])<<8));return true;
}
Error read_record(int dir,const StorageHooks& h,BootRecord& out,bool& found) noexcept {
    if(!allowed(h,StorageStep::read_record))return Error::record_io;
    Fd f(::openat(dir,record_name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
    if(f.value<0){if(errno==ENOENT){found=false;return Error::none;}return Error::record_io;}
    if(!regular(f.value))return Error::record_io;
    std::array<std::uint8_t,record_size+1> bytes{};std::size_t off=0;
    while(off<bytes.size()){
        const auto n=::read(f.value,bytes.data()+off,bytes.size()-off);
        if(n<0&&errno==EINTR)continue;
        if(n<0)return Error::record_io;
        if(!n)break;
        off+=std::size_t(n);
    }
    const auto e=decode_record(bytes.data(),off,out);if(e==Error::none)found=true;return e;
}
}
struct PosixStarter {
    static void publish(Session& out,const PreparedBoot& prepared) noexcept {
        out.rng_=prepared.rng;out.generation_=prepared.reservation.generation;out.started_=true;
    }
};
Error start_boot_posix(int dir,const Source& source,Session& out,const StorageHooks& hooks) noexcept {
    if(out.started())return Error::already_started;
    if(!source.verified())return Error::unverified_source;
    struct stat st{};if(::fstat(dir,&st)<0||!S_ISDIR(st.st_mode))return Error::directory;
    if(!allowed(hooks,StorageStep::lock))return Error::lock;
    Fd lock(::openat(dir,lock_name,O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK,0600));
    if(lock.value<0||!regular(lock.value)||::flock(lock.value,LOCK_EX|LOCK_NB)<0)return Error::lock;
    BootRecord old{};bool found=false;
    auto e=read_record(dir,hooks,old,found);if(e!=Error::none)return e;
    std::uint16_t first=0;
    if(!found&&(!allowed(hooks,StorageStep::entropy)||!entropy(hooks,first)))return Error::entropy;
    PreparedBoot prepared{};e=prepare_boot(source,found?&old:nullptr,first,prepared);if(e!=Error::none)return e;
    RecordBytes bytes{};e=encode_record(prepared.reservation,bytes);if(e!=Error::none)return e;
    if(!allowed(hooks,StorageStep::temporary))return Error::temporary;
    // O_EXCL preserves any stale pending file after an interrupted reservation.
    // Recovery is explicit; never truncate an unknown existing pending artifact.
    Fd temp(::openat(dir,temporary_name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600));
    if(temp.value<0)return Error::temporary;
    const auto abandon=[&](Error error){(void)::unlinkat(dir,temporary_name,0);return error;};
    if(!allowed(hooks,StorageStep::write))return abandon(Error::write);
    std::size_t off=0;
    while(off<bytes.size()){
        const auto n=::write(temp.value,bytes.data()+off,bytes.size()-off);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)return abandon(Error::write);
        off+=std::size_t(n);
    }
    if(!allowed(hooks,StorageStep::file_sync)||!sync_fd(temp.value))return abandon(Error::file_sync);
    if(!allowed(hooks,StorageStep::replace)||::renameat(dir,temporary_name,dir,record_name)<0)return abandon(Error::replace);
    // A rename already happened. Never claim rollback or successful activation.
    // A deliberate new attempt reads that replacement and may skip a reservation.
    if(!allowed(hooks,StorageStep::directory_sync)||!sync_fd(dir))return Error::durability_uncertain;
    PosixStarter::publish(out,prepared);return Error::none;
}
} // namespace srw3::card_rng
