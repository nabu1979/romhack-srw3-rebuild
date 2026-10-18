#!/usr/bin/env python3
"""Private test bootstrap integration. New code grants no third-party license."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'private/sfc-gundam-rifle-native-o2-v3'
BASE_SHA='62475f40a903374d00b1b09d9ac06c1caeced4cbc07b69d0cb29880d00c0f76e'
COMPONENT_SHA='ce762a013a45b0aebd37b2b69a52872310ab4ff283a4c1e2e46b50ee10a8bc5c'
MAIN_SHA='27e1f06c0291188a66a1f08c183f4d495b75dd6a72684900cfe94c9d1d9e1176'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def main_source(data):
 require(hashlib.sha256(data).hexdigest()==MAIN_SHA,'main identity')
 original=data.decode();old='extern "C" void srw_sfc_rifle_reset(void) noexcept;\n';decl='extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;\n'
 anchor='    srw_sfc_rifle_reset();\n    psx_cycles_reset_for_boot();\n';added='    srw_sfc_profile_test_bootstrap();\n'
 require(original.count(old)==1 and original.count(anchor)==1,'unique bootstrap seam')
 out=original.replace(old,old+decl).replace(anchor,'    srw_sfc_rifle_reset();\n'+added+'    psx_cycles_reset_for_boot();\n')
 require(out.replace(decl,'',1).replace(added,'',1)==original,'main roundtrip')
 return out.encode()
def clean(cmd):
 out=[];i=0
 while i<len(cmd):
  if cmd[i] in ('-o','-c','-MF','-MT'):i+=2;continue
  if cmd[i]=='-MD' or cmd[i].startswith('-O'):i+=1;continue
  out.append(cmd[i]);i+=1
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 require(out==out.resolve() and ROOT/'private' in out.parents and not out.exists(),'new private output required')
 require(sha(BASE/'SRW3_UI_Native_Prototype')==BASE_SHA,'base binary')
 verifier=ROOT/'public/sfc-profile-rifle-adapter/verify_components.py';spec=importlib.util.spec_from_file_location('profile_components',verifier);component=importlib.util.module_from_spec(spec);spec.loader.exec_module(component)
 require(component.verify_components()==COMPONENT_SHA,'reviewed component manifest')
 plan=json.loads((BASE/'build-plan.json').read_text());rows=json.loads((BASE/'object-map.json').read_text());require(len(rows)==466,'base object count')
 protected={str(BASE/'SRW3_UI_Native_Prototype'):BASE_SHA}
 for row in rows:require(sha(row['object'])==row['object_sha256'],'base object changed');protected[row['object']]=row['object_sha256']
 # Frozen source/header inputs are rechecked before and after compilation.
 for group in ('source_hashes','protected','headers','author_headers'):
  for p,h in plan[group].items():require(sha(p)==h,'frozen input changed '+p);protected[p]=h
 additions=[ROOT/'public/sfc-profile-session/profile_session.cpp',ROOT/'public/sfc-profile-rifle-adapter/rifle_session_adapter.cpp']
 bridge=ROOT/'public/sfc-profile-rifle-adapter/runtime_bridge.cpp'
 for p in additions+[bridge]:require(p.is_file(),'missing reviewed source '+str(p))
 out.mkdir();(out/'objects').mkdir();(out/'main.cpp').write_bytes(main_source((BASE/'main.cpp').read_bytes()))
 oldbridge=ROOT/'public/sfc-gundam-rifle-runtime/runtime_bridge.cpp'
 replacements={str(BASE/'main.cpp'):out/'main.cpp',str(oldbridge):bridge}
 include_dirs=[BASE,ROOT/'public/sfc-profile-session',ROOT/'public/sfc-profile-rifle-adapter',ROOT/'public/sfc-card-rng-lifecycle']
 includes=['-I'+str(p) for p in include_dirs]
 def original_command(src):
  found=[c for c in plan['compile_commands'] if '-c' in c and c[c.index('-c')+1]==str(src)];require(len(found)==1,'compile command identity');return clean(found[0])
 commands=[];newrows=[];link=list(plan['link_command'])
 for row in rows:
  r=dict(row);r['action']='reuse'
  if row['source'] in replacements:
   src=replacements[row['source']];obj=out/'objects'/('main.o' if src.name=='main.cpp' else 'bridge.o');cmd=original_command(row['source']);cmd[1:1]=includes;cmd+=['-O2','-c',str(src),'-o',str(obj)];commands.append(cmd);link[link.index(row['object'])]=str(obj);r.update(source=str(src),object=str(obj),action='replace')
  newrows.append(r)
 for i,src in enumerate(additions):
  obj=out/'objects'/('profile'+str(i)+'.o');cmd=original_command(oldbridge);cmd[1:1]=includes;cmd+=['-O2','-std=c++17','-c',str(src),'-o',str(obj)];commands.append(cmd);link.insert(1,str(obj));newrows.append({'source':str(src),'object':str(obj),'action':'add'})
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 tracked={r['source']:sha(r['source']) for r in newrows}
 for d in include_dirs[1:]:
  for p in d.glob('*.h*'):tracked[str(p)]=sha(p)
 report={'schema':'srw-profile-session-test-build-v1','base_binary_sha256':BASE_SHA,'source_hashes':tracked,'protected':protected,'compile_commands':commands,'link_command':link,'object_map':newrows,'test_bootstrap_only':True,'component_manifest_sha256':COMPONENT_SHA}
 (out/'build-plan.json').write_text(json.dumps(report,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for i,c in enumerate(commands):
  with (out/f'compile-{i}.log').open('w') as f:subprocess.run(c,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',i,flush=True)
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for group in (protected,tracked):
  for p,h in group.items():require(sha(p)==h,'input changed during build '+p)
 require(component.verify_components()==COMPONENT_SHA,'components changed during build')
 for n in ('assets','bios','mods','psx_execution'):shutil.copytree(BASE/n,out/n)
 for n in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(BASE/n,out/n)
 for r in newrows:r['object_sha256']=sha(r['object'])
 (out/'object-map.json').write_text(json.dumps(newrows,indent=2)+'\n')
 validation={'schema':'srw-profile-session-test-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':len(commands),'linked':len(newrows),'reused':sum(r['action']=='reuse' for r in newrows),'inputs_unchanged':True,'test_bootstrap_only':True,'runtime_verified':False}
 (out/'build-validation.json').write_text(json.dumps(validation,indent=2)+'\n');print(json.dumps(validation))
if __name__=='__main__':main()
