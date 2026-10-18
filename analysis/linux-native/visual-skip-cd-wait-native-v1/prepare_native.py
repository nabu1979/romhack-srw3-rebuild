#!/usr/bin/env python3
"""Source-pinned CD retry adapter over the frozen combined wait-v3 inputs."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cd_api',HERE.parent/'visual-skip-cd-wait-v1/prepare_api.py')
api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
sha=api.sha;require=api.require;once=api.once
BOOT='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
SHARD='643ee2de054b19bec84e2b7bdba81bc30176fedf09faabab333d026146258a80'
PINS={'runtime/src/debug_server.c': 'd33dbc7e7669bf8463744d46c8fce706f1b16fd836eb617739fe239fb7922379', 'runtime/include/debug_server.h': '6e308b6eaf5cfd0c9a2832515cfcda202f0a2b75ab0a3f74d138ed65d76f32c4', 'runtime/src/parity_trace.c': 'dfa7d869076f8be70285d15aa42b16831235211edf4b829dc888587c4a7470ae', 'runtime/include/parity_trace.h': 'a66766bc683f4ad3dbccfa1b8b7a67aa3020bc8a3effafce135b8e3febb517d5', 'runtime/include/psx_instr_cost.h': '9b28f96c8354085f42606d16a68142f14fe3cfd8ca3f9ce3c8079d596fc43c5d', 'runtime/include/pgxp_hooks.h': 'cf087f594a1fbb1572f09a59ece7fbb29ed766b52d7462d8fabf489cdd3494e9', 'generated/SLPS_025.30_full_172.c': 'e6cc382ffa5f0c2d52725c6b644a26aa4b9ef6c1b9cb1dcb8282c92a18fa3486'}
PINS.update({
 'runtime/src/wait_runtime.cpp':'793f44fbbe111b415513e78fd0bccdf8c1baacdb9b5b3695e2a67d4601e3f19f',
 'runtime/src/load_accel.c':'93c9d46f2e4698293c915e86057b7fc33638201b8acbdac223f1d35f6f42536a',
 'runtime/src/memory.c':'e55ae9f7611c9b104121052fda61ba0f0732d0b92f1583ca59ba97e72e6b9177',
 'runtime/include/cpu_state.h':'9b9f3b9406da827aacecb71ac01062dcc8d223b443c41ece1895ed11233b74fe',
 'runtime/include/psx_cyc.h':'ce8622933e7321b7dadc945cc4a0c03a2232c8df18421aaee8be31a6c61f36b2',
 'runtime/include/psx_icache.h':'fc9454ae4fe06bfe337e0a218ea37c890baab99f4cd7d6659b84a8cee9c42005',
 'runtime/src/psx_icache.c':'d22ffe2bc12c49d87fa6094742bfb6d1cbdd849e902b6595d8ab35b16c40aa17',
 'runtime/include/psx_memory.h':'12216569ce2096dca26146de1ebb5c92f41340f6e252e3034df21869e02cbac3',
 'runtime/include/psx_cycles.h':'d52d4390d5735810fb9cf126f2f6bd4c27358a9f330d6dd1a29df7357f6f9bdc',
 'runtime/include/psx_cycle_freeze.h':'12686240885002e384956561561bd00e2d430ad5b17fa120fe2a19e9f61c4bac'})
GENERATED_PINS={
 'SLPS_025.30_full_172.c':'283e5031e65bdaefd3fe18b5185fb5db7c2af40762b0443d12849b4f99d4eecd',
 'SLPS_025.30_dispatch.c':'4d220cf5836f0ffdc60cfe56514ddf9dd8a15b00e588975ea5a54a04df4563a8'}
DEPENDENCY_PINS={'prepare_api.py': 'a64dd8cf21270955fa4c8b645e8d37130c8fe432850e6175450fc18f4b662d49', 'cd_wait_plan.cpp': 'd17d0d7ac47304b0e846d2ed109cd6f1c24b220309a6e90e3af59978e7eb30ed', 'cd_wait_plan.hpp': '507ac572c0f1787fc24b02da9dd97fa4d23a62c626d16288dbe89fd65854c11b'}
AUTHOR_PINS={'cd_wait_runtime.cpp': '6520ff50016d3c0ae42fddbc4af13335238fbdc62293f39b6405511cf1a134b2', 'cd_wait_runtime.h': '28b2fc0b476031f72e903ac3f4ccc5741d5de665a460bd20934a5b049c8b3e8e', 'debug_observer_guard.inc': 'dc71abb16f4bf2d3afb5a3c0929009e30cef944e8f8acb4b496acd0a86e4866f'}
def prepare(source,boot,generated):
 for n,h in DEPENDENCY_PINS.items():require(sha((api.HERE/n).read_bytes())==h,"dependency "+n)
 for n,h in AUTHOR_PINS.items():require(sha((HERE/n).read_bytes())==h,'authored '+n)
 for n,h in PINS.items():require(sha((source/n).read_bytes())==h,'source '+n)
 for n,h in GENERATED_PINS.items():require(sha((generated/n).read_bytes())==h,'generated '+n)
 raw=boot.read_bytes();require(sha(raw)==BOOT,'BOOT identity');base=struct.unpack_from('<I',raw,0x18)[0]
 original=(generated/'SLPS_025.30_full_173.c').read_bytes();require(sha(original)==SHARD,'shard173 identity')
 out=api.prepare(source)
 for n in ['cd_wait_runtime.cpp','cd_wait_runtime.h']:
  out['runtime/'+('include/' if n.endswith('.h') else 'src/')+n]=(HERE/n).read_bytes()
 for n in ['cd_wait_plan.hpp','cd_wait_plan.cpp']:
  out['runtime/'+('include/' if n.endswith('.hpp') else 'src/')+n]=(api.HERE/n).read_bytes()
 t=out['runtime/src/interrupts.c'].decode()
 t='#include "cd_wait_runtime.h" /* SRW CD wait boundary */\n'+t
 t=once(t,'        srw_visual_wait_note(cpu, s_compiled_interrupt_resume_pc, safe, native_wait_origin);',
  '        srw_cd_wait_irq_note(cpu, s_compiled_interrupt_resume_pc, safe); /* SRW CD wait boundary */\n        srw_visual_wait_note(cpu, s_compiled_interrupt_resume_pc, safe, native_wait_origin);')
 out['runtime/src/interrupts.c']=t.encode()
 t=(source/'runtime/src/wait_runtime.cpp').read_text()
 t='#include "cd_wait_runtime.h" /* SRW CD wait lifecycle */\n'+t
 t=once(t,'extern "C" void srw_visual_wait_reset(void) {reset_evidence();}',
  'extern "C" void srw_visual_wait_reset(void) {srw_cd_wait_reset();reset_evidence();}')
 t=once(t,'extern "C" void srw_visual_wait_boundary(int active) {',
  'extern "C" void srw_visual_wait_boundary(int active) {\n    srw_cd_wait_boundary(active); /* SRW CD wait lifecycle */')
 out['runtime/src/wait_runtime.cpp']=t.encode()
 t=(source/'runtime/src/load_accel.c').read_text()
 t=once(t,'static uint32_t s_cfg_func;',
  'static uint32_t s_cfg_func;\nint srw_cd_wait_vsync_hle_configured(void) { return s_cfg_func != 0; } /* SRW CD wait HLE gate */')
 out['runtime/src/load_accel.c']=t.encode()
 t=(source/'runtime/src/debug_server.c').read_text()
 t=once(t,'static void handle_wtrace_range(int id, const char *json)',
  (HERE/'debug_observer_guard.inc').read_text()+'\nstatic void handle_wtrace_range(int id, const char *json)')
 out['runtime/src/debug_server.c']=t.encode()
 t='#include "cd_wait_runtime.h" /* SRW CD wait native backedge */\n'+original.decode()
 t=once(t,'        psx_check_interrupts_at(cpu, 0x800FEA1Cu);',
  '        psx_check_interrupts_at(cpu, 0x800FEA1Cu);\n        srw_cd_wait_native_backedge(cpu); /* SRW CD wait native backedge */')
 out['generated/SLPS_025.30_full_173.c']=t.encode()
 sig='/* Private input-derived instruction signatures; do not distribute. */\n'
 for label,start,end in [('vsync',0x800fce70,0x800fd1e4),('retry',0x800fea1c,0x800febec)]:
  b=raw[0x800+start-base:0x800+end-base];require(len(b)==end-start,'signature range')
  sig+='static const unsigned char srw_cd_wait_'+label+'_expected['+str(len(b))+']={\n'+','.join('0x%02x'%x for x in b)+'\n};\n'
 out['runtime/include/srw_cd_wait_expected.h']=sig.encode()
 return out

def materialize(source,boot,generated,output,private):
 source=source.resolve();output=output.resolve();private=private.resolve()
 require(private in output.parents and not output.exists(),'new absent private output')
 require(source not in output.parents and output not in source.parents,'separate source/output')
 out=prepare(source,boot,generated);output.mkdir(parents=True)
 for n,b in out.items():p=output/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 m={'schema':'srw-cd-wait-native-v1','source_pins':dict(api.PINS,**PINS),'authored_pins':AUTHOR_PINS,'dependency_pins':DEPENDENCY_PINS,
  'boot_sha256':BOOT,'shard173_sha256':SHARD,'generated_pins':GENERATED_PINS,'outputs':{n:sha(b) for n,b in out.items()},
  'changed_translation_units':[n for n in out if n.endswith(('.c','.cpp'))]}
 (output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return m
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['source-root','boot','generated','output-root','private-root']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();print(json.dumps(materialize(a.source_root,a.boot,a.generated,a.output_root,a.private_root),indent=2))
