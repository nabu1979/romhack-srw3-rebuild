from pathlib import Path
import subprocess,json,shlex,os,hashlib
b=Path.cwd();normal=b/'private/project-bullseye/build';out=b/'private/owner-runtime-no-listener001';assert not out.exists();out.mkdir()
src=b/'private/psxrecomp-bullseye/runtime/src/main.cpp';before=hashlib.sha256(src.read_bytes()).hexdigest();s=src.read_text();old='        debug_server_init(debug_port);\n        host_sampler_start();   /* this is the emulation thread */';assert s.count(old)==1
s=s.replace(old,'        /* Private owner trial: no diagnostic TCP listener or host sampler. */\n        (void)debug_port;');p=out/'main.cpp';p.write_text(s)
db=json.loads(subprocess.check_output([str(b/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']));r=next(r for r in db if r.get('file','').endswith('/runtime/src/main.cpp'));a=shlex.split(r['command']);oldobj=a[a.index('-o')+1];v=[a[0],'-I'+str(src.parent)];i=1
while i<len(a):
 if a[i] in ('-o','-MF','-MT','-MQ','-c'):i+=2;continue
 if a[i] in ('-MD','-MMD','-MP'):i+=1;continue
 v.append(a[i]);i+=1
obj=out/'main.o';v+=['-c',str(p),'-o',str(obj)]
line=subprocess.check_output([str(b/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','commands','SRW3_UI_Native_Prototype'],text=True).splitlines()[-1];link=shlex.split(line.split(' && ')[1]);assert link.count(oldobj)==1;link[link.index(oldobj)]=str(obj);link[link.index('-o')+1]=str(out/'srw3-runtime')
link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
env=os.environ.copy()
with (out/'build.log').open('w') as log:
 for cmd in [v,link]:subprocess.run(cmd,cwd=normal,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
assert hashlib.sha256(src.read_bytes()).hexdigest()==before
report={'original_source_unchanged':True,'original_source_sha256':before,'patched_source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'binary_sha256':hashlib.sha256((out/'srw3-runtime').read_bytes()).hexdigest(),'change':'omit diagnostic TCP init and host sampler startup only','game_tested':False};(out/'validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
