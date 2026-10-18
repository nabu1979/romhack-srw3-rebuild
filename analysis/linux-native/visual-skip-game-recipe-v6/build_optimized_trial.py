from pathlib import Path
import subprocess,shlex,json,os,hashlib,concurrent.futures,shutil
b=Path.cwd();normal=b/'private/project/build';out=b/'private/visual-game-native-v6-o2';game=b/'private/visual-game-bridge-v6';runtime=b/'private/psxrecomp-visual-skip-v4'
if out.exists():raise ValueError('new output required')
db=json.loads(subprocess.check_output([str(b/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']))
records={}
for r in db:
 a=shlex.split(r['command'])
 if '-c' in a and '-o' in a:records[a[a.index('-o')+1]]=r
line=subprocess.check_output([str(b/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','commands','SRW3_UI_Native_Prototype'],text=True).splitlines()[-1]
link=shlex.split(line.split(' && ')[1]);keys=[x for x in link if x.endswith('.o')];assert all(x in records for x in keys)
out.mkdir();(out/'objects').mkdir();env=os.environ.copy();env['LD_LIBRARY_PATH']=str(b/'sysroot/usr/lib/x86_64-linux-gnu')
oldhash=hashlib.sha256((normal/'SRW3_UI_Native_Prototype').read_bytes()).hexdigest();jobs=[];sources={}
def command(rec,src,obj):
 a=shlex.split(rec['command']);v=[a[0],'-I'+str(game),'-I'+str(normal.parent/'generated'),'-I'+str(runtime/'runtime/include')];i=1
 while i<len(a):
  if a[i] in ('-o','-c','-MF','-MT','-MQ'):i+=2;continue
  if a[i] in ('-MD','-MMD','-MP') or a[i].startswith('-O'):i+=1;continue
  v.append(a[i]);i+=1
 return v+['-O2','-c',str(src),'-o',str(obj)]
for n,key in enumerate(keys):
 rec=records[key];a=shlex.split(rec['command']);src=Path(a[a.index('-c')+1]);src=src if src.is_absolute() else normal/src
 if (game/src.name).is_file():src=game/src.name
 elif src.name in ['main.cpp','debug_server.c','psx_sdl_audio.cpp']:src=runtime/'runtime/src'/src.name
 obj=out/'objects'/f'{n}.o';jobs.append(command(rec,src,obj));link[link.index(key)]=str(obj);sources[str(src)]=hashlib.sha256(src.read_bytes()).hexdigest()
main=next(r for r in db if r.get('file','').endswith('/runtime/src/main.cpp'))
for n,src in enumerate([game/'srw_visual_title_decoder.cpp',game/'srw_visual_runtime_bridge.cpp',b/'public/visual-skip-scope/visual_skip_scope.cpp']):
 obj=out/'objects'/f'extra{n}.o';jobs.append(command(main,src,obj));link.insert(1,str(obj));sources[str(src)]=hashlib.sha256(src.read_bytes()).hexdigest()
link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
(out/'build-plan.json').write_text(json.dumps({'source_hashes':sources,'compile_count':len(jobs),'optimization':'O2','normal_binary_sha256':oldhash},indent=2))
def run(pair):
 n,c=pair
 with (out/f'compile-{n}.log').open('w') as f:subprocess.run(c,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 print('compiled',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(run,enumerate(jobs)))
with (out/'link.log').open('w') as f:subprocess.run(link,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
assert hashlib.sha256((normal/'SRW3_UI_Native_Prototype').read_bytes()).hexdigest()==oldhash
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items())
for n in ['assets','bios','mods','psx_execution']:shutil.copytree(normal/n,out/n)
for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(normal/n,out/n)
(out/'build-validation.json').write_text(json.dumps({'optimization':'O2','compile_count':len(jobs),'normal_binary_unchanged':True,'sources_unchanged':True,'binary_sha256':hashlib.sha256((out/'SRW3_UI_Native_Prototype').read_bytes()).hexdigest()},indent=2));print('LINK OK',flush=True)
