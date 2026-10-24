#!/usr/bin/env python3
"""Stage a private Android package from verified build outputs; no game media/save."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--build',type=Path,required=True);p.add_argument('--ndk',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 R=a.root.resolve();B=a.build.resolve();O=a.output.resolve();assert not O.exists()
 baseline=R/'private/SRW3_PortMaster_skip_v25_20261024/stage/srw3-skip-v25'
 required=[B/'libmain.so',B/'main.execution.json',B/'psx_execution/SRW3_UI_Native_Prototype/manifest.json']
 for f in required:assert f.is_file(),f
 sdl=list((B/'sdl').rglob('libSDL2.so'));assert len(sdl)==1,sdl
 cpp=a.ndk/'toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so';assert cpp.is_file()
 lib=O/'native';comp=O/'companions';lib.mkdir(parents=True);comp.mkdir()
 originals={str(f):sha(f) for f in required+[sdl[0],cpp]}
 for src,name in [(B/'libmain.so','libmain.so'),(sdl[0],'libSDL2.so'),(cpp,'libc++_shared.so')]:
  dst=lib/name;shutil.copyfile(src,dst)
  subprocess.run([str(a.ndk/'toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip'),'--strip-unneeded',str(dst)],check=True)
 shutil.copyfile(baseline/'setup/profile/game.toml',comp/'game.toml')
 shutil.copyfile(B/'main.execution.json',comp/'libmain.so.execution.json')
 shutil.copytree(B/'psx_execution',comp/'psx_execution')
 for d in ['bios','assets']:shutil.copytree(baseline/d,comp/d)
 L=comp/'licenses';L.mkdir()
 for f in (baseline/'licenses').rglob('*'):
  if f.is_file() and not f.name.endswith('Debian-copyright'):
   dst=L/f.relative_to(baseline/'licenses');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
 for src,name in [(a.ndk/'NOTICE.toolchain','NDK-toolchain-NOTICE'),(R/'private/android-deps/SDL2-2.32.4/LICENSE.txt','SDL2-LICENSE.txt'),(R/'private/android-deps/libwebp-4fa21912338357f89e4fd51cf2368325b59e9bd9/COPYING','WebP-COPYING')]:shutil.copyfile(src,L/name)
 for f,h in originals.items():assert sha(Path(f))==h,f
 report={'status':'staged','source_unchanged':True,'native':{f.name:sha(f) for f in lib.glob('*.so')},'companions':{str(f.relative_to(comp)):sha(f) for f in comp.rglob('*') if f.is_file()},'game_media_and_saves_included':False}
 (O/'STAGE_RESULT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
