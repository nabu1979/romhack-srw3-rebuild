// Android-only host setup. No guest calculation or save mutation.
#include <jni.h>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <cerrno>
#include <limits.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>
#include <unistd.h>

namespace {
// Keep diagnostics private and finite while continuing to drain the pipe.
// A full log must never block the emulator or grow without limit.
struct LogPipe { int input, output; };
void* copy_log(void* data) {
    LogPipe p=*static_cast<LogPipe*>(data); std::free(data);
    constexpr size_t limit=1024*1024;
    constexpr char marker[]="\n[startup log truncated at 1 MiB]\n";
    size_t used=0; bool truncated=false; char buffer[2048];
    auto emit=[&](const char* bytes,size_t size) {
        while(size) { ssize_t n=write(p.output,bytes,size); if(n<0 && errno==EINTR) continue;
            if(n<=0) break; bytes+=n;size-=static_cast<size_t>(n); }
    };
    for(;;) {
        ssize_t n=read(p.input,buffer,sizeof(buffer));
        if(n<0 && errno==EINTR) continue;
        if(n<=0) break;
        size_t room=(limit-(sizeof(marker)-1))-used;
        size_t keep=static_cast<size_t>(n)<room?static_cast<size_t>(n):room;
        emit(buffer,keep); used+=keep;
        if(keep<static_cast<size_t>(n) && !truncated) { emit(marker,sizeof(marker)-1); truncated=true; }
    }
    close(p.input);close(p.output);return nullptr;
}
bool startup_log(const char* root) {
    // One sink per process; a recreated Activity must not truncate live logging.
    static bool initialized=false; if(initialized) return true;
    int dir=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW); if(dir<0)return false;
    if(mkdirat(dir,"logs",0700)<0 && errno!=EEXIST) {close(dir);return false;}
    int logs=openat(dir,"logs",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);close(dir);
    if(logs<0)return false;
    int out=openat(logs,"startup.log",O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);close(logs);
    if(out<0)return false;
    struct stat st{}; if(fstat(out,&st)!=0 || !S_ISREG(st.st_mode) || st.st_nlink!=1) {close(out);return false;}
    int fds[2];if(pipe2(fds,O_CLOEXEC)!=0) {close(out);return false;}
    auto* data=static_cast<LogPipe*>(std::malloc(sizeof(LogPipe)));
    if(!data) {close(out);close(fds[0]);close(fds[1]);return false;}
    *data={fds[0],out};pthread_t thread;
    if(pthread_create(&thread,nullptr,copy_log,data)!=0) {std::free(data);close(out);close(fds[0]);close(fds[1]);return false;}
    pthread_detach(thread);
    bool ok=dup2(fds[1],STDOUT_FILENO)>=0 && dup2(fds[1],STDERR_FILENO)>=0;
    close(fds[1]);if(!ok)return false;
    setvbuf(stdout,nullptr,_IOLBF,BUFSIZ);setvbuf(stderr,nullptr,_IOLBF,BUFSIZ);
    initialized=true;std::fprintf(stderr,"SRW Android: revision=android-v25-v7-lifecycle-diagnostics\n");
    std::fprintf(stderr,"SRW Android: runtime root established; startup log active\n");return true;
}
}
extern "C" JNIEXPORT void JNICALL
Java_jp_nabu_srw3_GameActivity_nativePrepareRuntime(JNIEnv* env, jclass, jstring value) {
    auto fail=[&](const char* why) { jclass c=env->FindClass("java/lang/IllegalStateException"); if(c) env->ThrowNew(c,why); };
    if(!value) { fail("Missing runtime directory"); return; }
    const char* raw=env->GetStringUTFChars(value,nullptr);
    if(!raw) return;
    char canonical[PATH_MAX]; struct stat st{};
    // Android can expose /data/user/0 and /data/data aliases for the same root.
    bool valid=raw[0]=='/' && realpath(raw,canonical) && stat(canonical,&st)==0 && S_ISDIR(st.st_mode);
    env->ReleaseStringUTFChars(value,raw);
    if(!valid) { fail("Runtime directory must resolve to an existing absolute directory"); return; }
    const char* old=std::getenv("SRW_ANDROID_ROOT");
    if(old && std::strcmp(old,canonical)!=0) { fail("Runtime directory cannot change during this process"); return; }
    if(chdir(canonical)!=0 || setenv("SRW_ANDROID_ROOT",canonical,1)!=0 || setenv("PSX_OVERLAY_AUTOCOMPILE_OFF","1",1)!=0 ||
        setenv("PSX_SRW_NATIVE_SKIP_AUDIT","1",1)!=0 || setenv("PSX_FPS_TELEMETRY","1",1)!=0) {
        fail("Cannot establish Android private runtime directory"); return;
    }
    if(!startup_log(canonical)) fail("Cannot create private startup log");
}
