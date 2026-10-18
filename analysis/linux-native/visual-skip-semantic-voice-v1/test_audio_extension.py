#!/usr/bin/env python3
"""Old/new audio-body differential, plus explicit new-proof synthetic cases."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('voice_prepare',HERE/'prepare_runtime.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
BASE=p.BASE
TEST=ROOT/'public/visual-skip-semantic-audio-v1/test_audio_guard.cpp'
TEST_SHA='6e5e89a7f9e5fa7eceff748b5b5959663884d5f75ac8d916783a34e915426a08'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 if sha(BASE/'manifest.json')!=p.BASE_MANIFEST:raise ValueError('frozen source changed')
 if TEST_SHA!='TO_BE_PINNED' and sha(TEST)!=TEST_SHA:raise ValueError('synthetic test changed')
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'private/visual-semantic-voice-audio-tests-v2');a=ap.parse_args();out=a.output.absolute()
 if ROOT/'private' not in out.parents or out!=out.resolve():raise ValueError('private test output')
 if out.exists():raise ValueError('fresh test output required')
 out.mkdir();protected={str(BASE/n):sha(BASE/n) for n in ['runtime/audio_guard.hpp','runtime/audio_guard.cpp','runtime/resource_guard.cpp']};protected[str(TEST)]=sha(TEST)
 source=TEST.read_text()
 source=p.replace(source,'using namespace srw_audio_v1;',
 'static unsigned checks=0;\nstatic std::uint64_t trace=1469598103934665603ull;\n'
 '#undef assert\n#define assert(x) do { ++checks; if(!(x)){std::cerr<<"synthetic assertion failed\\n";std::abort();} }while(false)\n'
 'using namespace srw_audio_v1;')
 source=p.replace(source,'        const auto& f=*static_cast<const Fake*>(c);',
 '        trace=(trace^a)*1099511628211ull;trace=(trace^n)*1099511628211ull;\n'
 '        const auto& f=*static_cast<const Fake*>(c);')
 marker='    std::cout << "audio guard synthetic tests passed\\n";'
 base_summary='    std::cout<<"default "<<checks<<" "<<trace<<"\\n";'
 extra='''
    auto x=fixture();x.put(0x801700A2,0,1);
    auto old_proof=proven_for_synthetic_test();
    assert(!old_proof.original_xa_voice_and_waits);
    assert(check(x,old_proof).reason==Reject::future_voice);
    auto explicit_proof=old_proof;explicit_proof.original_xa_voice_and_waits=true;
    assert(check(x,explicit_proof));
    for(auto member:obligations){auto q=explicit_proof;q.*member=false;assert(check(x,q).reason==Reject::missing_proof);}
    x.put(B+329,1,1);assert(check(x,explicit_proof).reason==Reject::ring);
    x=fixture();x.put(0x801700A2,0,1);x.put(0x8015CED8,0x80010000);
    assert(check(x,explicit_proof).reason==Reject::callbacks);
    x=fixture();x.put(0x801700A2,0,1);x.put(0x801576A0,0);
    assert(check(x,explicit_proof).reason==Reject::allocation_mask);
    x=fixture();x.put(0x801700A2,0,1);x.put(0x801578E0,0x80010000);
    assert(check(x,explicit_proof).reason==Reject::voice_hook);
    std::cout<<"explicit "<<checks<<"\\n";
'''
 for variant in ['before','after']:
  d=out/variant;d.mkdir()
  for n in ['audio_guard.hpp','audio_guard.cpp','resource_guard.cpp']:
   s=(BASE/'runtime'/n).read_text()
   if variant=='after':
    if n=='audio_guard.hpp':s=p.audio_header(s)
    if n=='audio_guard.cpp':s=p.audio_source(s)
   (d/n).write_text(s)
  (d/'test.cpp').write_text(p.replace(source,marker,base_summary+(extra if variant=='after' else '')))
 modes={'debug':['-O0'],'O2':['-O2'],'NDEBUG':['-O2','-DNDEBUG'],'UBSan':['-O1','-fsanitize=undefined','-fno-sanitize-recover=all'],'ASan':['-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie']}
 results={}
 for name,flags in modes.items():
  outputs={}
  for variant in ['before','after']:
   d=out/variant;exe=d/name
   cmd=[os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Wpedantic',*flags,'-I'+str(d),str(d/'audio_guard.cpp'),str(d/'resource_guard.cpp'),str(d/'test.cpp'),'-o',str(exe)]
   subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0:halt_on_error=1';env['UBSAN_OPTIONS']='halt_on_error=1'
   outputs[variant]=subprocess.check_output([str(exe)],env=env,text=True).splitlines()
  if outputs['before'][0]!=outputs['after'][0]:raise ValueError('default reads/assertions differ')
  results[name]={'default_equal':True,'default_summary':outputs['before'][0],'extension_summary':outputs['after'][1]}
  print(name,'default differential and explicit proof passed',flush=True)
 for n,h in protected.items():
  if sha(Path(n))!=h:raise ValueError('protected source changed')
 result={'schema':'srw-original-xa-audio-differential-v1','modes':results,'original_inputs_unchanged':True,'guest_execution':False,'only_audio_body_delta':'extra explicit proof in original future_voice predicate','protected_inputs':protected,'authored_sources':{n:sha(HERE/n) for n in ['test_audio_extension.py','prepare_runtime.py']}}
 (HERE/'audio-differential-validation.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
