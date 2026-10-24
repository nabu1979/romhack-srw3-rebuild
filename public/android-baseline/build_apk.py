#!/usr/bin/env python3
"""Build a private APK from authored app + pinned SDL glue + fresh Android libs.
No downloads, license acceptance, signing-key generation, or game media inclusion.
"""
import argparse, hashlib, json, os, shutil, subprocess, zipfile
from pathlib import Path

def sha(p): return hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
def run(a): subprocess.run([str(x) for x in a], check=True)
def main():
 p=argparse.ArgumentParser(); p.add_argument('--sdk',type=Path,required=True); p.add_argument('--jdk',type=Path,required=True)
 p.add_argument('--sdl-java',type=Path,required=True); p.add_argument('--native',type=Path,required=True)
 p.add_argument('--companions',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
 p.add_argument('--keystore',type=Path); p.add_argument('--password-file',type=Path); p.add_argument('--unsigned-only',action='store_true'); p.add_argument('--version-code',type=int,default=1); p.add_argument('--version-name',default='0.1-android-v25'); p.add_argument('--alias',default='srw3-private')
 a=p.parse_args(); root=Path(__file__).resolve().parent; out=a.output.resolve()
 if out.exists(): raise RuntimeError('Fresh output directory required; old APK preserved')
 if not a.unsigned_only and (not a.keystore or not a.password_file or not a.keystore.is_file() or not a.password_file.is_file()): raise RuntimeError('Explicitly approved private signing identity required')
 bt=a.sdk/'build-tools/35.0.0'; api=a.sdk/'platforms/android-35/android.jar'; j=a.jdk/'bin'
 for f in [bt/'aapt2',bt/'d8',bt/'zipalign',bt/'apksigner',api,bt/'core-lambda-stubs.jar',j/'java']:
  if not f.is_file(): raise RuntimeError(f'Missing approved tool: {f}')
 libs=sorted(a.native.glob('*.so'))
 if not {'libmain.so','libSDL2.so','libc++_shared.so'}.issubset({x.name for x in libs}): raise RuntimeError('Missing Android native library')
 # Require target-only ELF64/AArch64 objects; libc++ replaces Linux GNU libstdc++.
 for f in libs:
  b=f.read_bytes()[:64]
  if b[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(b[18:20],'little')!=183: raise RuntimeError(f'Wrong architecture: {f}')
  if f.name in {'libstdc++.so','libc.so','libc.so.6','libgcc_s.so.1'}: raise RuntimeError('OS/GNU runtime forbidden')
 out.mkdir(parents=True); assets=out/'assets/runtime'; assets.mkdir(parents=True)
 src=a.companions.resolve(); rows=[]
 allowed={'game.toml','libmain.so.execution.json'}
 for f in sorted(src.rglob('*')):
  if not f.is_file(): continue
  rel=f.relative_to(src).as_posix()
  if not (rel in allowed or rel.startswith(('bios/','assets/','psx_execution/','licenses/'))): raise RuntimeError(f'Unexpected companion: {rel}')
  if f.is_symlink() or f.resolve().is_relative_to(src) is False: raise RuntimeError('Companion must be an owned regular file')
  if f.suffix.lower() in {'.chd','.pst','.mcd','.iso','.cue'}: raise RuntimeError('Game media/save forbidden')
  dst=assets/rel; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(f,dst)
  rows.append(f'{sha(dst)}\t{dst.stat().st_size}\t{rel}')
 for req in ['game.toml','bios/openbios.bin','libmain.so.execution.json']:
  if not (assets/req).is_file(): raise RuntimeError(f'Missing companion: {req}')
 (assets/'companions.tsv').write_text('\n'.join(rows)+'\n')
 env=os.environ.copy(); env['JAVA_HOME']=str(a.jdk.resolve()); env['PATH']=str(j)+os.pathsep+env.get('PATH','')
 os.environ.update(env)
 run([bt/'aapt2','compile','--dir',root/'app/src/main/res','-o',out/'resources.zip'])
 gen=out/'generated'; gen.mkdir()
 run([bt/'aapt2','link','-o',out/'resources.apk','--manifest',root/'app/src/main/AndroidManifest.xml','-I',api,'--min-sdk-version','26','--target-sdk-version','35','--version-code',str(a.version_code),'--version-name',a.version_name,'--java',gen,'-A',out/'assets',out/'resources.zip'])
 java=sorted((root/'app/src/main/java').rglob('*.java'))+sorted(a.sdl_java.rglob('*.java'))+sorted(gen.rglob('*.java'))
 if not any(x.name=='SDLActivity.java' for x in java): raise RuntimeError('Pinned SDL Android Java missing')
 classes=out/'classes'; classes.mkdir(); args=out/'javac.args'
 args.write_text('\n'.join('"'+str(x)+'"' for x in java)+'\n')
 javac=[j/'javac'] if (j/'javac').is_file() else [j/'java','com.sun.tools.javac.Main']
 jar=[j/'jar'] if (j/'jar').is_file() else [j/'java','sun.tools.jar.Main']
 run(javac+['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',str(bt/'core-lambda-stubs.jar')+os.pathsep+str(api),'-d',classes,'@'+str(args)])
 run(jar+['cf',out/'classes.jar','-C',classes,'.'])
 dex=out/'dex'; dex.mkdir(); run([bt/'d8','--release','--min-api','26','--lib',api,'--output',dex,out/'classes.jar'])
 unsigned=out/'unsigned.apk'; shutil.copyfile(out/'resources.apk',unsigned)
 with zipfile.ZipFile(unsigned,'a') as z:
  for f in libs: z.write(f,'lib/arm64-v8a/'+f.name,compress_type=zipfile.ZIP_STORED)
  for f in dex.glob('*.dex'): z.write(f,f.name,compress_type=zipfile.ZIP_DEFLATED)
 run([bt/'zipalign','-P','16','-f','4',unsigned,out/'aligned.apk'])
 if a.unsigned_only:
  result={'status':'unsigned_apk_built','installable':False,'android_execution_verified':False,'apk':'aligned.apk','bytes':(out/'aligned.apk').stat().st_size,'sha256':sha(out/'aligned.apk')}
  (out/'PACKAGE_RESULT.json').write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result)); return
 final=out/'SRW3_Android_v25.apk'
 run([bt/'apksigner','sign','--ks',a.keystore,'--ks-key-alias',a.alias,'--ks-pass','file:'+str(a.password_file),'--out',final,out/'aligned.apk'])
 run([bt/'apksigner','verify','--verbose','--print-certs',final]); run([bt/'zipalign','-c','-P','16','4',final])
 with zipfile.ZipFile(final) as z:
  bad=z.testzip()
  if bad: raise RuntimeError(f'APK CRC failure: {bad}')
  names=z.namelist()
  if len(names)!=len(set(names)): raise RuntimeError('Duplicate APK members')
 result={'status':'built_and_package_verified','android_execution_verified':False,'apk':final.name,'bytes':final.stat().st_size,'sha256':sha(final),'native':{f.name:sha(f) for f in libs},'members':names,'game_media_included':False}
 (out/'PACKAGE_RESULT.json').write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result,indent=2))
if __name__=='__main__': main()
