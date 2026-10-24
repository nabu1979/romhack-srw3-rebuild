"""Create private Android source copies only; no downloads, tool execution, or APK build."""
from pathlib import Path
import argparse,hashlib,json,shutil
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);a=ap.parse_args();R=a.root.resolve();D=R/'private/android-baseline';assert not D.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
V=R/'private/arm64-v25-build';v=json.loads((V/'BUILD.json').read_text())
assert v['source_snapshot_binary_sha256']=='c76268ab2cf3eabcd2e1486e4cc12c7ba7c05f26f27516fdce3a80169147d87d'
for n,h in v['source_snapshot_hashes'].items():assert sha(V/'candidate'/n)==h,n
O=R/'private/arm64-v25-owner-build';o=json.loads((O/'RESULT.json').read_text());assert sha(O/'main.cpp')==o['patched_source_sha256']
base=R/'private/project-arm64-v17';proof=json.loads((base/'PREPARATION.json').read_text())
for n,h in proof['inputs'].items():assert sha(R/n)==h,n
for n,h in proof['outputs'].items():assert sha(base/n)==h,n
framework=R/'private/psxrecomp-software';cm=framework/'runtime/runtime.cmake';original=cm.read_text();needle='    add_executable(${target}\n';assert original.count(needle)==1
webp=R/'private/android-deps/libwebp.tar.gz';assert sha(webp)=='923f3382a47a2af185c3240c954cf004428b237bd7317413a95146d01eb4b94b'
D.mkdir();shutil.copytree(framework,D/'framework');shutil.copyfile(webp,D/'framework/third_party/libwebp-4fa21912338357f89e4fd51cf2368325b59e9bd9.tar.gz');(D/'framework/runtime/runtime.cmake').write_text(original.replace(needle,'    add_library(${target} SHARED\n'))
assert (D/'framework/runtime/runtime.cmake').read_text().replace('    add_library(${target} SHARED\n',needle)==original
dma=D/'framework/runtime/src/dma.c';before=dma.read_text();old='    struct timespec ts; timespec_get(&ts, TIME_UTC);   /* C11; diagnostics only */';new='    struct timespec ts;\n#if defined(__ANDROID__)\n    if (clock_gettime(CLOCK_REALTIME, &ts) != 0) return 0; /* Android API26 diagnostics only */\n#else\n    timespec_get(&ts, TIME_UTC);\n#endif';assert before.count(old)==1;dma.write_text(before.replace(old,new))
(D/'project').mkdir();shutil.copytree(base/'generated',D/'project/generated');shutil.copytree(V/'candidate',D/'project/candidate')
(D/'host').mkdir();text=(O/'main.cpp').read_text();anchor='static std::filesystem::path exe_dir_from_argv(const char* argv0) {\n';assert text.count(anchor)==1
patch=anchor+'''#if defined(__ANDROID__)
    const char* root = std::getenv("SRW_ANDROID_ROOT");
    if (root && root[0] == '/') return std::filesystem::path(root);
    std::fprintf(stderr, "Android runtime directory not prepared\\n");
    std::abort();
#endif
'''
text=text.replace(anchor,patch);entry='int main(int argc, char** argv) {\n';assert text.count(entry)==1
new=entry+'''#if defined(__ANDROID__)
    const char* android_root = std::getenv("SRW_ANDROID_ROOT");
    if (!android_root || android_root[0] != '/' || argc < 1 || !argv) return 1;
    // Keep every argv-derived sidecar anchored to app-private runtime, not app_process/APK.
    std::string android_argv0 = std::string(android_root) + "/libmain.so";
    // SDL owns and frees its original argv; never replace its pointers.
    std::vector<char*> android_args(argv, argv + argc);
    android_args.push_back(nullptr);
    android_args[0] = android_argv0.data();
    argv = android_args.data();
#endif
'''
text=text.replace(entry,new);assert text.replace(patch,anchor).replace(new,entry)==(O/'main.cpp').read_text();(D/'host/main.cpp').write_text(text)
import subprocess,sys
subprocess.run([sys.executable,str(Path(__file__).with_name('apply_pixel_present.py')),'--main',str(D/'host/main.cpp')],check=True)
subprocess.run([sys.executable,str(Path(__file__).with_name('apply_menu_labels.py')),'--menu',str(D/'framework/runtime/src/psx_savestate_menu.c')],check=True)
subprocess.run([sys.executable,str(Path(__file__).with_name('apply_frame_telemetry.py')),'--main',str(D/'host/main.cpp')],check=True)
subprocess.run([sys.executable,str(Path(__file__).with_name('apply_audio_telemetry.py')),'--main',str(D/'host/main.cpp')],check=True)
report={'schema':'android-baseline-private-source-v1','source_snapshot':'final-v25','all_objects_must_be_android_ndk_fresh':True,'preserved_linux_owner_main_sha256':sha(O/'main.cpp'),'android_main_sha256':sha(D/'host/main.cpp'),'main_patch_inverse_equal':True,'framework_patch':'one add_executable to SHARED target in private copy','framework_original_cmake_sha256':sha(cm),'candidate_source_hashes':v['source_snapshot_hashes'],'generated_file_count':len(list((D/'project/generated').iterdir())),'downloads':False,'build_executed':False}
(D/'PREPARATION.json').write_text(json.dumps(report,indent=2)+'\n');print('Private Android source prepared; no toolchain invoked')
