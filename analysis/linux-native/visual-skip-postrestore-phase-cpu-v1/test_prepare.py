#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,re,subprocess,os
import prepare
H=Path(__file__).resolve().parent;R=H.parents[1];P=R/'private/visual-skip-postrestore-phase-cpu-prepared-v1';B=H/'.build';B.mkdir(exist_ok=True)
manifest=json.loads((P/'manifest.json').read_text())
for n,h in manifest['outputs'].items():prepare.req(prepare.sha(P/n)==h,'prepared identity')
for src,dst in [(list(prepare.PINS)[0],'title_decoder.h'),(list(prepare.PINS)[1],'srw_visual_title_decoder.cpp'),(list(prepare.PINS)[3],'srw_visual_runtime_bridge.cpp')]:prepare.req(prepare.strip((P/dst).read_text())==(R/src).read_text(),'inverse proof')
original=(R/list(prepare.PINS)[1]).read_text();changed=(P/'srw_visual_title_decoder.cpp').read_text()
for pattern in [r'\br\.u\(',r'\br\.range\(',r'\bg\[[^\]]+\]',r'\bc\.g\[[^\]]+\]']:
 prepare.req(re.findall(pattern,original)==re.findall(pattern,changed),'guest access lexical sequence')
fixture=R/'public/visual-skip-game-recipe-v6/test_title_decoder.cpp'
prepare.req(prepare.sha(fixture)=='b33944d49fc23fcf7dffc5ae6b8300a643572061b5cc31f1d2108bc36bcfc687','fixture identity')
(B/'regression.cpp').write_text(fixture.read_text().replace('case 7:f.put(0x8013c108,0,2);break;','case 7:f.put(0x8013c108,8,2);break;'))
(B/'old_decoder.cpp').write_text(original)
prefix=fixture.read_text().split('#ifdef SRW_TEST_RUNTIME_BRIDGE\nint main(){')[0]
prefix=prefix.replace('struct FakeHost:Host {','''struct FakeHost:Host {
 bool phase_enabled=true;unsigned reports=0,clock_reads=0;PostrestorePhaseSummary summary;
 bool postrestore_phase_enabled() noexcept override {return phase_enabled;}
 bool postrestore_phase_clock(std::uint64_t& value) noexcept override {value=1000*++clock_reads;return true;}
 void postrestore_phase_report(const PostrestorePhaseSummary& value) noexcept override {summary=value;++reports;}''')
(B/'integration.cpp').write_text(prefix+(H/'test_integration.inc').read_text())
results=[]
for mode,flags in [('o0',['-O0']),('o2',['-O2']),('ndebug',['-O2','-DNDEBUG']),('ubsan',['-O1','-fsanitize=undefined','-fno-sanitize-recover=all']),('asan',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
 for name,sources in [('counter',[H/'test_phase_cpu.cpp']),('integration',[B/'integration.cpp',P/'srw_visual_title_decoder.cpp',R/'public/visual-skip-scope/visual_skip_scope.cpp']),('regression',[B/'regression.cpp',P/'srw_visual_title_decoder.cpp',R/'public/visual-skip-scope/visual_skip_scope.cpp']),('old_regression',[B/'regression.cpp',B/'old_decoder.cpp',R/'public/visual-skip-scope/visual_skip_scope.cpp'])]:
  exe=B/(name+'-'+mode);cmd=['g++','-std=c++17','-Wall','-Wextra','-Werror','-Wpedantic',*flags,'-I'+str(P),*[str(s) for s in sources],'-o',str(exe)]
  subprocess.run(cmd,check=True);env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';s=subprocess.check_output([str(exe)],env=env,text=True);print(mode,name,s.strip());results.append({'mode':mode,'test':name,'result':s.strip()})
result={'schema':'srw-postrestore-phase-cpu-pure-v1','exact_source_inverse':True,'guest_read_lexical_sequence_preserved':True,'tests':results,'guest_execution':False,'prepared_manifest_sha256':prepare.sha(P/'manifest.json')}
(H/'pure-validation.json').write_text(json.dumps(result,indent=2)+'\n')
