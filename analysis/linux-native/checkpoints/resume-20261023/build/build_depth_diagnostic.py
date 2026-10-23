"""One-TU observation-only derivative. Never starts runtime; baseline retained."""
from pathlib import Path
import hashlib,json,subprocess,shlex,os
R=Path(__file__).resolve().parents[2];B=R/'build/runtime-v4-fresh';P=R/'private/project-x86-v4';D=R/'private/depth-diagnostic-v4';X=B/'SRW3_UI_x86_v4_recovered_candidate';Y=B/'SRW3_UI_x86_v4_depth_diagnostic'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert X.is_file() and (B/'BINARY_AUDIT.json').is_file() and not D.exists() and not Y.exists()
src=P/'candidate/native_binding.cpp';old=src.read_text();needle='if(failure!=Failure::none){fail(sequence_reject,failure);return;}'
assert old.count(needle)==1
log=r'''Read diag(f.memory);const auto diag_depth=diag.u(depth);
   std::fprintf(stderr,"[srw_depth_diag] failure=%u opcode=%02x operand=%08x sub=%08x target=%08x before_depth=%u after_depth=%u after_operand=%08x v0=%08x active=%u seen=%u second=%u replay=%u join=%u site=%u shared=%u pins=%u epoch=%llu root=%llu\\n",unsigned(failure),call_.opcode,call_.operand,call_.sub,call_.target,call_.depth,diag_depth,diag.u(operand),f.g[2],unsigned(b9_active_),unsigned(b9_seen_),unsigned(b9_second_),unsigned(b9_replay_pending_),unsigned(b9_join_pending_),unsigned(b9_site_),unsigned(shared_),unsigned(b9_callback_sources(f.memory)),static_cast<unsigned long long>(epoch_),static_cast<unsigned long long>(root_));
   for(unsigned i=0;i<32 && (i<call_.depth || i<diag_depth);++i)std::fprintf(stderr,"[srw_depth_diag] prefix[%u] before=%08x after=%08x\\n",i,call_.stack[i],diag.u(stack+4*i));
   std::fprintf(stderr,"[srw_depth_diag] read_ok=%u\\n",unsigned(diag.ok));
   '''.replace(r'\\n',r'\n')
new=old.replace('#include <limits>','#include <limits>\n#include <cstdio>').replace(needle,'if(failure!=Failure::none){'+log+'fail(sequence_reject,failure);return;}')
assert new.replace('#include <limits>\n#include <cstdio>','#include <limits>').replace(log,'')==old
D.mkdir();newsrc=D/'native_binding.cpp';newsrc.write_text(new)
entries=json.loads((B/'compile_commands.json').read_text());e=[e for e in entries if Path(e['file'])==src];assert len(e)==1
args=shlex.split(e[0]['command']);oldobj=Path(args[args.index('-o')+1]);oldobj=oldobj if oldobj.is_absolute() else B/oldobj
obj=D/'native_binding.cpp.o';args[args.index('-o')+1]=str(obj);assert args.count(str(src))==1;args[args.index(str(src))]=str(newsrc)
# Compiler dependency sidecars from a compile_commands entry, if present, stay private.
if '-MF' in args:args[args.index('-MF')+1]=str(D/'native_binding.cpp.d')
lines=subprocess.check_output([str(R/'private/recovered-host-tools/sysroot/usr/bin/ninja'),'-C',str(B),'-t','commands',X.name],text=True).splitlines()
links=[line for line in lines if ' -o '+X.name+' ' in line];assert len(links)==1
parts=links[0].split(' && ');part=[s for s in parts if ' -o '+X.name+' ' in s];assert len(part)==1
link=shlex.split(part[0]);assert link[0]=='/usr/bin/c++'
oldtoken=[x for x in link if (B/x).resolve()==oldobj.resolve()];assert len(oldtoken)==1
link[link.index(oldtoken[0])]=str(obj);link[link.index('-o')+1]=str(Y)
link=[('-Wl,--dependency-file='+str(D/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
protected={str(p):sha(p) for p in [X,src,oldobj,X.with_suffix('.execution.json')]}
for x in link[1:]:
 p=Path(x);p=p if p.is_absolute() else B/p
 if p.is_file() and p.suffix in {'.o','.a','.so'}:protected[str(p)]=sha(p)
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(R/'private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu');env['LIBRARY_PATH']=env['LD_LIBRARY_PATH']
subprocess.run(args,cwd=B,env=env,check=True);subprocess.run(link,cwd=B,env=env,check=True)
Y.with_suffix('.execution.json').write_bytes(X.with_suffix('.execution.json').read_bytes())
assert all(sha(Path(p))==h for p,h in protected.items())
report={'observation_only':True,'baseline_sha256':sha(X),'binary':str(Y.relative_to(R)),'sha256':sha(Y),'size':Y.stat().st_size,'original_source_sha256':sha(src),'diagnostic_source_sha256':sha(newsrc),'one_object_replaced':str(oldobj),'protected_unchanged_count':len(protected),'compile':args,'link':link,'limits':['failure-only logging changes timing; not used for equivalence claims','runtime not started','guard and fail/return unchanged']}
(D/'BUILD.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['compile','link']},indent=2))
