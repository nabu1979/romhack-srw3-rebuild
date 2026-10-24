// Android-only host setup. No guest calculation or save mutation.
#include <jni.h>
#include <cstdlib>
#include <cstring>
#include <limits.h>
#include <sys/stat.h>
#include <unistd.h>

extern "C" JNIEXPORT void JNICALL
Java_jp_nabu_srw3_GameActivity_nativePrepareRuntime(JNIEnv* env, jclass, jstring value) {
    auto fail=[&](const char* why) { jclass c=env->FindClass("java/lang/IllegalStateException"); if(c) env->ThrowNew(c,why); };
    if(!value) { fail("Missing runtime directory"); return; }
    const char* raw=env->GetStringUTFChars(value,nullptr);
    if(!raw) return;
    char canonical[PATH_MAX]; struct stat st{};
    bool valid=raw[0]=='/' && realpath(raw,canonical) && std::strcmp(raw,canonical)==0 && stat(canonical,&st)==0 && S_ISDIR(st.st_mode);
    env->ReleaseStringUTFChars(value,raw);
    if(!valid) { fail("Runtime directory must be an existing canonical absolute directory"); return; }
    const char* old=std::getenv("SRW_ANDROID_ROOT");
    if(old && std::strcmp(old,canonical)!=0) { fail("Runtime directory cannot change during this process"); return; }
    if(chdir(canonical)!=0 || setenv("SRW_ANDROID_ROOT",canonical,1)!=0 || setenv("PSX_OVERLAY_AUTOCOMPILE_OFF","1",1)!=0) {
        fail("Cannot establish Android private runtime directory"); return;
    }
}
