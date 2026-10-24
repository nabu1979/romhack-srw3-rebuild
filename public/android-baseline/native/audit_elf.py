"""Android native-library closure/ABI audit only; does not load or execute code."""
from pathlib import Path
import argparse,subprocess,json,re,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);a=ap.parse_args();R=a.root.resolve();B=R/'build/android-baseline';N=R/'private/android-tooling/sdk/ndk/30.0.16248370';libs=[B/'libmain.so',B/'sdl/libSDL2.so',N/'toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so'];read=lambda *x:subprocess.check_output(x,text=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();out=[]
allowed={'libmain.so','libSDL2.so','libc++_shared.so','libc.so','libm.so','libdl.so','liblog.so','libandroid.so','libz.so','libOpenSLES.so','libGLESv1_CM.so','libGLESv2.so','libEGL.so','libaaudio.so'}
for p in libs:
 h=read('readelf','-h',str(p));assert 'AArch64' in h and 'DYN' in h,p
 dyn=read('readelf','-d',str(p));assert 'TEXTREL' not in dyn,p;deps=re.findall(r'\(NEEDED\).*?\[(.*?)\]',dyn);assert set(deps)<=allowed,(p,deps);assert not re.search(r'\((?:RPATH|RUNPATH)\)',dyn),p
 ver=read('readelf','--version-info',str(p));assert not re.search(r'GLIBC(?:XX)?_',ver),p
 ph=read('readelf','-lW',str(p));assert 'INTERP' not in ph,p
 stack=[x.split() for x in ph.splitlines() if x.strip().startswith('GNU_STACK ')];assert len(stack)==1 and not any('E' in z for z in stack[0][6:-1]),p
 loads=[x.split() for x in ph.splitlines() if x.strip().startswith('LOAD ')];assert loads and all(int(x[-1],16)>=16384 for x in loads),p
 out.append({'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p),'needed':deps,'all_load_align_at_least_16KiB':True})
syms=read('nm','-D','--defined-only',str(libs[0]));required=['SDL_main','Java_jp_nabu_srw3_GameActivity_nativePrepareRuntime','srw_map_sound_block','srw_map_before_dispatch','srw_map_after_return','srw_native_skip_note','srw_native_skip_confirm','srw_native_skip_player_confirm','srw_native_skip_branch']
for n in required:assert sum(line.split()[-1]==n for line in syms.splitlines() if line.split())==1,n
# Recheck original Linux source/artifacts, not whole historical private data.
prep=json.loads((R/'private/android-baseline/PREPARATION.json').read_text());
for n,h in prep['candidate_source_hashes'].items():assert sha(R/'private/android-baseline/project/candidate'/n)==h,n
assert sha(R/'private/android-baseline/host/main.cpp')==prep['android_main_sha256']
owner=R/'private/arm64-v25-owner-build';assert sha(owner/'main.cpp')==prep['preserved_linux_owner_main_sha256'];assert sha(owner/'SRW3_ARM64_v25_owner_trial')=='1e3ec7ebabe3f3e68163e6e2f2cbce27747573a06985655dc3f753a2135be07a'
assert sha(R/'build/arm64-v25/SRW3_ARM64_v25_internal_candidate')=='44bbe975e96447442af9b412f2899dd8cf840cde28920713c04b59cd90296d5f'
ninja=(B/'build.ninja').read_text();assert '--no-undefined' in ninja and '--fatal-warnings' in ninja
report={'schema':'android-baseline-elf-v1','api':26,'abi':'arm64-v8a','ndk':'30.0.16248370','libraries':out,'exports_exact_once':required,'original_portmaster_binaries_unchanged':True,'device_or_android_runtime_tested':False};(B/'ELF_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
