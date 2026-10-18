#!/usr/bin/env python3
"""Hash-bound, instruction-preserving fixed-category counts over wait-v3."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={
 'runtime/src/main.cpp':'f6b255e9542074814fc6d070ecb82145a1346692db0fb86671c34163304e1213',
 'runtime/src/srw_visual_skip_runtime_host.inc':'7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a',
 'generated/SLPS_025.30_full_173.c':'643ee2de054b19bec84e2b7bdba81bc30176fedf09faabab333d026146258a80',
 'generated/SLPS_025.30_full_176.c':'872cac7186bff0a3e4c182957c6d6504998bff0d19751f9fcf4aaa69267fba8f'}
AUTHOR_PINS={'survey_core.h': '49b8e08fd8343a2c964563751442bb3fb257574a26b76a6fca61bea7261a41b2', 'visual_wait_survey.h': 'f440116fd9a9076a35a762b3736ad05ac5fe6463a5be66451eff122ca94c13d2', 'visual_wait_survey.cpp': '0dae050d9d6d3795990902b97ce8204213e7bdd1e254d18db152a3f501fcf954'}
TAG=' /* srw wait survey */'
HEADER='#include "visual_wait_survey.h"'+TAG+'\n'
def require(x,msg):
 if not x:raise ValueError(msg)
def once(t,a,b):
 require(t.count(a)==1,'anchor cardinality');return t.replace(a,b)
def count(category,indent='    '):return indent+'srw_visual_wait_survey_count(SRW_WAIT_SURVEY_'+category+');'+TAG+'\n'
def strip(b):return ''.join(l for l in b.decode().splitlines(keepends=True) if TAG not in l).encode()
def prepare(inputs):
 for n,h in PINS.items():require(sha(inputs[n])==h,'unapproved source '+n)
 for n,h in AUTHOR_PINS.items():require(sha((HERE/n).read_bytes())==h,'unapproved authored source '+n)
 out={n:bytes(b) for n,b in inputs.items()}
 n='runtime/src/main.cpp';out[n]=HEADER.encode()+out[n]
 n='runtime/src/srw_visual_skip_runtime_host.inc';t=out[n].decode()
 a='static void srw_visual_skip_record(SrwVisualTransition transition) {\n'
 t=once(t,a,a+'    if (transition != SrwVisualTransition::begin) srw_visual_wait_survey_finish(transition == SrwVisualTransition::normal_end ? 1 : 0);'+TAG+'\n')
 a='    void quiet(bool value) noexcept {\n';t=once(t,a,a+'        if (!value) srw_visual_wait_survey_boundary(0);'+TAG+'\n')
 a='        s_srw_visual_audio_quiet.store(value ? 1 : 0, std::memory_order_release);\n';t=once(t,a,a+'        if (value) srw_visual_wait_survey_boundary(1);'+TAG+'\n');out[n]=t.encode()
 for shard,sites in [(173,[('800FEA1C',2,'CD_RETRY_A'),('800FEC9C',2,'CD_RETRY_B'),('800FF0F8',2,'CD_RETRY_C'),('800FF7D0',2,'DMA_RETRY')]),(176,[('80107114',3,'GPU_TIMEOUT')])]:
  n='generated/SLPS_025.30_full_'+str(shard)+'.c';t=out[n].decode()
  for pc,size,category in sites:
   a='    if (psx_slice_block(cpu, 0x'+pc+'u, '+str(size)+'u, 0)) return;\n#endif\n';t=once(t,a,a+count(category))
  out[n]=(HEADER+t).encode()
 for n in PINS:require(strip(out[n])==inputs[n],'reconstruction failed '+n)
 for n in ('visual_wait_survey.h','survey_core.h'):out['runtime/include/'+n]=(HERE/n).read_bytes()
 out['runtime/src/visual_wait_survey.cpp']=(HERE/'visual_wait_survey.cpp').read_bytes()
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 require(out==out.resolve() and ROOT/'private' in out.parents and not out.exists(),'absent separate private output required')
 inputs={n:(ROOT/'private/psxrecomp-visual-wait-v3'/n).read_bytes() for n in PINS if n.startswith('runtime/')}
 for num in (173,176):
  n='generated/SLPS_025.30_full_'+str(num)+'.c';inputs[n]=(ROOT/'private/project'/n).read_bytes()
 outputs=prepare(inputs);out.mkdir()
 for n,b in outputs.items():p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 manifest={'schema':'srw-visual-wait-survey-v2','base':'wait-v3/owned-visual-integration-v1','input_sha256':PINS,'authored_sha256':AUTHOR_PINS,'outputs':{n:sha(b) for n,b in outputs.items()},'original_sources_reconstruct_exactly':True,'fixed_categories':5,'category_calls':5,'guest_reads_added':0,'clock_calls_added':0,'changed_translation_units':['runtime/src/main.cpp','generated/SLPS_025.30_full_173.c','generated/SLPS_025.30_full_176.c','runtime/src/visual_wait_survey.cpp']}
 (out/'survey-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
