#!/usr/bin/env python3
"""Additional pure planner/memory/deadline/host and configuration-only checks."""
from pathlib import Path
import argparse, importlib.util, json, os, subprocess, sys, types
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('host_tests', HERE/'test_recovery.py')
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
p = t.p

def main(prepared):
    data, manifest, wait2, game3 = p.compose()
    p.require(json.loads((prepared/'manifest.json').read_text()) == json.loads(json.dumps(manifest)), 'prepared manifest changed')
    for n,h in manifest['outputs'].items():
        p.require(p.sha((prepared/n).read_bytes()) == h, 'prepared source changed')
    root = prepared/'support-tests'
    p.require(not root.exists(), 'fresh private support directory required')
    root.mkdir()
    host = root/'host'
    admission = wait2.base.base
    t.saved_fixture('visual-skip-admission-v1', host, admission, 'test_prepare_admission.py')
    (host/'runtime_host.inc').write_bytes(data['runtime/srw_visual_skip_runtime_host.inc'])
    test = (host/'test_runtime_host.cpp').read_text()
    stub = 'static unsigned wait_begin_calls=0,wait_clear_calls=0;\nstatic void srw_visual_wait_boundary(int active){if(active)++wait_begin_calls;else ++wait_clear_calls;}\n'
    test = test.replace('#include "runtime_host.inc"', stub+'#include "runtime_host.inc"', 1)
    p.require(test.count('rab_free(&s_drc);std::printf') == 1, 'host test final anchor')
    test = test.replace('rab_free(&s_drc);std::printf', 'check(wait_begin_calls>0&&wait_clear_calls>=wait_begin_calls,"real host lifecycle notifies wait begin/clear");rab_free(&s_drc);std::printf')
    (host/'test_runtime_host.cpp').write_text(test)
    wait = wait2.base.base.wait
    (root/'test_wait_plan.cpp').write_bytes((wait.HERE/'test_wait_plan.cpp').read_bytes())
    (root/'wait_plan.h').write_bytes(data['runtime/wait_plan.h'])
    (root/'wait_decisions.h').write_bytes(data['runtime/wait_decisions.h'])
    (root/'wait_plan.cpp').write_bytes(data['runtime/wait_plan.cpp'])
    # Test the newly disclosed diagnostic mapping with the actual coordinator.
    (root/'diagnostic.cpp').write_text('''#include "visual_skip_scope.h"
#include "admission_counts.h"
#include <cstdio>
#include <cstdlib>
using namespace srw3::visual_skip;
using namespace srw3::visual_game;
static AdmissionDecision classify(Result result){return result==Result::invalid_sample?AdmissionDecision::sample_invalid:result==Result::invalid_generation?AdmissionDecision::sample_invalid:AdmissionDecision::sample_wait;}
static void check(bool b){if(!b)std::abort();}
int main(){Coordinator c;check(c.restore(1)==Result::ok);check(c.open_prompt({1,1,1})==Result::ok);Sample s;s.context={1,1,1};s.packet_valid=s.identity_mapping=s.eligible=true;s.raw_generation=s.mapped_generation=1;check(c.sample(s)==Result::ok);auto r=c.sample(s);check(r==Result::invalid_generation&&classify(r)==AdmissionDecision::sample_invalid);check(c.snapshot().phase==Phase::prompt&&!c.snapshot().armed);s.raw_generation=2;s.mapped_generation=3;r=c.sample(s);check(r==Result::invalid_generation&&classify(r)==AdmissionDecision::sample_invalid);s.raw_generation=s.mapped_generation=0;r=c.sample(s);check(r==Result::invalid_generation&&classify(r)==AdmissionDecision::sample_invalid);check(c.pending_lease().serial==0);std::puts("PASS stale, mismatched and zero generations reject; classification only");}
''')
    env = os.environ.copy()
    env.pop('PSX_SRW_VISUAL_SCOPE_AUDIT',None)
    env['ASAN_OPTIONS']='detect_leaks=0'
    common=['-Wall','-Wextra','-Werror','-Wpedantic']
    modes={'o0':['-O0'],'o2':['-O2'],'ndebug':['-O2','-DNDEBUG'],
        'ubsan':['-O1','-fsanitize=undefined','-fno-sanitize-recover=all'],
        'asan':['-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie']}
    rows=[]
    for mode,flags in modes.items():
        cxx=[os.environ.get('CXX','g++'),'-std=c++17',*common,*flags]
        cc=[os.environ.get('CC','gcc'),'-std=c11',*common,*flags]
        suites=[
            ('planner',cxx+['-I'+str(root),str(root/'wait_plan.cpp'),str(root/'test_wait_plan.cpp')]),
            ('distance',cc+[str(wait.HERE/'test_internal_distance.c')]),
            ('plain-word',cc+[str(wait.HERE/'test_plain_word.c')]),
            ('host-admission',cxx+['-I'+str(host),'-I'+str(prepared/'runtime'),'-I'+str(p.SOURCE/'runtime/src'),str(prepared/'runtime/srw_visual_skip_scope.cpp'),str(host/'test_runtime_host.cpp')]),
            ('diagnostic',cxx+['-I'+str(prepared/'runtime'),'-I'+str(prepared/'game'),str(prepared/'runtime/srw_visual_skip_scope.cpp'),str(root/'diagnostic.cpp')])]
        for name,command in suites:
            binary=root/(name+'-'+mode)
            subprocess.run(command+['-o',str(binary)],check=True,env=env,cwd=root)
            result=subprocess.run([str(binary)],check=True,env=env,cwd=root,capture_output=True,text=True)
            p.require(not result.stderr,'unexpected support diagnostics')
            rows.append({'suite':name,'mode':mode,'result':result.stdout.strip()})
            print(name,mode,result.stdout.strip(),flush=True)
    # A synthetic CMake target uses the actual path shapes and properties; only
    # configure/generate is invoked. No game/runtime object is compiled.
    cm=root/'cmake-project'
    (cm/'generated').mkdir(parents=True)
    (cm/'generated/SLPS_025.30_full_172.c').write_text('/* Synthetic empty CMake fixture. */\n')
    (cm/'CMakeLists.txt').write_text('''cmake_minimum_required(VERSION 3.20)
project(WaitRecoveryCMakeSmoke LANGUAGES C CXX)
set(PSXRECOMP_ROOT "'''+str(p.SOURCE)+'''")
set(SRW_RECOVERED "'''+str(p.BASELINE)+'''")
set(SRW_WAIT_RECOVERY "'''+str(prepared)+'''")
add_library(SRW3_UI_Native_Prototype STATIC
 "${SRW_RECOVERED}/runtime/main.cpp"
 "${PSXRECOMP_ROOT}/runtime/src/interrupts.c"
 "${PSXRECOMP_ROOT}/runtime/src/memory.c"
 "${PSXRECOMP_ROOT}/runtime/src/psx_cycles.c"
 "${SRW_RECOVERED}/game/srw_visual_title_decoder.cpp"
 "${SRW_RECOVERED}/game/srw_visual_runtime_bridge.cpp"
 "${CMAKE_CURRENT_SOURCE_DIR}/generated/SLPS_025.30_full_172.c"
 "${SRW_RECOVERED}/runtime/debug_server.c"
 "${SRW_RECOVERED}/runtime/srw_visual_skip_scope.cpp")
set_source_files_properties("${SRW_RECOVERED}/runtime/main.cpp" PROPERTIES COMPILE_DEFINITIONS "PSX_ENABLE_OPENGL=1")
if(TEST_DUPLICATE)
 target_sources(SRW3_UI_Native_Prototype PRIVATE "${SRW_RECOVERED}/runtime/main.cpp")
endif()
include("'''+str(HERE/'wait-target.cmake')+'''")
get_source_file_property(_defs "${SRW_WAIT_RECOVERY}/runtime/main.cpp" COMPILE_DEFINITIONS)
if(NOT _defs STREQUAL "PSX_ENABLE_OPENGL=1")
 message(FATAL_ERROR "Main compiler branch changed")
endif()
get_target_property(_sources SRW3_UI_Native_Prototype SOURCES)
list(LENGTH _sources _count)
if(NOT _count EQUAL 11)
 message(FATAL_ERROR "Unexpected final source count")
endif()
foreach(_keep debug_server.c srw_visual_skip_scope.cpp)
 list(FIND _sources "${SRW_RECOVERED}/runtime/${_keep}" _index)
 if(_index LESS 0)
  message(FATAL_ERROR "Unchanged original source lost")
 endif()
endforeach()
''')
    cmake=p.ROOT/'dependencies/sysroot/usr/bin/cmake'
    cm_env={**env,'LD_LIBRARY_PATH':str(p.ROOT/'dependencies/sysroot/usr/lib/x86_64-linux-gnu')}
    for case,extra in [('valid',[]),('duplicate',['-DTEST_DUPLICATE=ON'])]:
        result=subprocess.run([str(cmake),'-S',str(cm),'-B',str(root/('cmake-'+case)),*extra],env=cm_env,capture_output=True,text=True)
        (root/('cmake-'+case+'.log')).write_text(result.stdout+result.stderr)
        p.require((result.returncode==0) if case=='valid' else (result.returncode!=0 and 'Expected exactly one baseline source' in result.stderr),'CMake configuration guard: '+case)
        print('cmake',case,'PASS (configuration only)',flush=True)
    p.inputs()
    for n,h in manifest['outputs'].items():
        p.require(p.sha((prepared/n).read_bytes())==h,'prepared source changed')
    report={'schema':'srw-ps1-wait-recovery-support-validation-v1','tests':rows,'cmake_configuration':'pass','cmake_duplicate_rejected':True,'runtime_built':False,'guest_executed':False}
    (prepared/'support-validation.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared',type=Path,required=True)
    main(parser.parse_args().prepared.resolve())
