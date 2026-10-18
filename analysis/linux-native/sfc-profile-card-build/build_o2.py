#!/usr/bin/env python3
"""Private shared-Session/card build recipe. No new third-party permission."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'private/sfc-profile-session-native-o2-v1'
BASE_SHA='68ec9eab89c5f5180ecbf93ed70ddddbf17fa70d1be5a76f416e605c731d5ad4'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def module(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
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
 plan=json.loads((BASE/'build-plan.json').read_text());oldplan=json.loads((ROOT/'private/sfc-gundam-rifle-native-o2-v3/build-plan.json').read_text());rows=json.loads((BASE/'object-map.json').read_text());require(len(rows)==468,'base objects')
 protected={str(BASE/'SRW3_UI_Native_Prototype'):BASE_SHA}
 for group in ('source_hashes','protected'):
  for p,h in plan[group].items():require(sha(p)==h,'frozen source changed '+p);protected[p]=h
 for row in rows:require(sha(row['object'])==row['object_sha256'],'object changed');protected[row['object']]=row['object_sha256']
 card=ROOT/'public/sfc-card-owner-bridge';seams=module(card/'prepare_card_seams.py','card_seams')
 shard=[r for r in rows if Path(r['source']).name=='SLPS_025.30_full_122.c'];require(len(shard)==1,'unique shard122');shard=shard[0]
 derived,evidence=seams.transform(Path(shard['source']).read_bytes())
 def command(source):
  found=[c for p in (plan,oldplan) for c in p['compile_commands'] if '-c' in c and c[c.index('-c')+1]==str(source)];require(len(found)==1,'compile command identity '+str(source));return clean(found[0])
 out.mkdir();(out/'objects').mkdir();newshard=out/'SLPS_025.30_full_122.c';newshard.write_bytes(derived)
 link=list(plan['link_command']);commands=[];newrows=[];obj=out/'objects/shard122.o';commands.append(command(shard['source'])+['-O2','-c',str(newshard),'-o',str(obj)])
 link[link.index(shard['object'])]=str(obj)
 for r in rows:
  n=dict(r);n['action']='reuse'
  if r is shard:n.update(source=str(newshard),object=str(obj),action='replace')
  newrows.append(n)
 bridge=ROOT/'public/sfc-profile-rifle-adapter/runtime_bridge.cpp'
 for i,name in enumerate(('card_owner_bridge.cpp','card_native_bridge.cpp')):
  src=card/name;obj=out/'objects'/('card'+str(i)+'.o');cmd=command(bridge);cmd[1:1]=['-I'+str(card)];cmd+=['-O2','-std=c++17','-c',str(src),'-o',str(obj)];commands.append(cmd);link.insert(1,str(obj));newrows.append({'source':str(src),'object':str(obj),'action':'add'})
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 tracked={r['source']:sha(r['source']) for r in newrows}
 for p in card.glob('*'):
  if p.is_file():tracked[str(p)]=sha(p)
 report={'schema':'srw-profile-card-build-v1','base_binary_sha256':BASE_SHA,'source_hashes':tracked,'protected':protected,'compile_commands':commands,'link_command':link,'object_map':newrows,'seam_evidence':evidence,'test_bootstrap_only':True}
 (out/'build-plan.json').write_text(json.dumps(report,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for i,c in enumerate(commands):
  with (out/f'compile-{i}.log').open('w') as f:subprocess.run(c,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',i,flush=True)
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for g in (protected,tracked):
  for p,h in g.items():require(sha(p)==h,'input changed during build '+p)
 for n in ('assets','bios','mods','psx_execution'):shutil.copytree(BASE/n,out/n)
 for n in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(BASE/n,out/n)
 for r in newrows:r['object_sha256']=sha(r['object'])
 (out/'object-map.json').write_text(json.dumps(newrows,indent=2)+'\n');v={'schema':'srw-profile-card-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':len(commands),'linked':len(newrows),'reused':sum(r['action']=='reuse' for r in newrows),'inputs_unchanged':True,'test_bootstrap_only':True,'runtime_verified':False}
 (out/'build-validation.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(v))
if __name__=='__main__':main()
