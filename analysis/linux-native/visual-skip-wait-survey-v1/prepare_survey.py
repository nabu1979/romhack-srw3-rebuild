#!/usr/bin/env python3
"""Hash-bound, instruction-preserving fixed-category counts over wait-v3."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={
 'runtime/src/main.cpp':'f6b255e9542074814fc6d070ecb82145a1346692db0fb86671c34163304e1213',
 'runtime/src/srw_visual_skip_runtime_host.inc':'7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a',
 'generated/SLPS_025.30_full_172.c':'e6cc382ffa5f0c2d52725c6b644a26aa4b9ef6c1b9cb1dcb8282c92a18fa3486',
 'generated/SLPS_025.30_full_174.c':'bf145f63e418051b692e76ed04aad0dcb25a14a0f972def0ce0260bf1e922972'}
AUTHOR_PINS={'survey_core.h': '49b8e08fd8343a2c964563751442bb3fb257574a26b76a6fca61bea7261a41b2', 'visual_wait_survey.h': 'ef5695375f4587b9547f614e5a27a4dfa4d14953b92661fea34088dd87a68c71', 'visual_wait_survey.cpp': '020ec87bcc5209d3be9dde1176bd6b80957630387463b327b2c7799009a499f3'}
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
 n='generated/SLPS_025.30_full_172.c';t=out[n].decode()
 a='    if (psx_slice_block(cpu, 0x800FCE70u, 9u, 0)) return;\n#endif\n';t=once(t,a,a+count('ENTRY'))
 a='        psx_check_interrupts_at(cpu, 0x800FCED0u);\n';t=once(t,a,count('NEGATIVE','        ')+a)
 for pc in ('800FCE94','800FCFAC'):
  a='        psx_check_interrupts_at(cpu, 0x'+pc+'u);\n';t=once(t,a,count('TIMER_RETRY','        ')+a)
 a='        psx_check_interrupts_at(cpu, 0x800FCF7Cu);\n        goto block_800FCF7C;  /* taken */\n';t=once(t,a,count('LCF_RETRY','        ')+a)
 out[n]=(HEADER+t).encode()
 n='generated/SLPS_025.30_full_174.c';t=out[n].decode()
 for pc in ('80100B18','80100BD4','80100C64'):
  a='    if (psx_slice_block(cpu, 0x'+pc+'u, 2u, 0)) return;\n#endif\n';t=once(t,a,a+count('FLAG_CALL'))
 out[n]=(HEADER+t).encode()
 for n in PINS:require(strip(out[n])==inputs[n],'reconstruction failed '+n)
 for n in ('visual_wait_survey.h','survey_core.h'):out['runtime/include/'+n]=(HERE/n).read_bytes()
 out['runtime/src/visual_wait_survey.cpp']=(HERE/'visual_wait_survey.cpp').read_bytes()
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 require(out==out.resolve() and ROOT/'private' in out.parents and not out.exists(),'absent separate private output required')
 inputs={n:(ROOT/'private/psxrecomp-visual-wait-v3'/n).read_bytes() for n in PINS if not n.endswith('_174.c')}
 inputs['generated/SLPS_025.30_full_174.c']=(ROOT/'private/project/generated/SLPS_025.30_full_174.c').read_bytes()
 outputs=prepare(inputs);out.mkdir()
 for n,b in outputs.items():p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 manifest={'schema':'srw-visual-wait-survey-v1','base':'wait-v3/owned-visual-integration-v1','input_sha256':PINS,'authored_sha256':AUTHOR_PINS,'outputs':{n:sha(b) for n,b in outputs.items()},'original_sources_reconstruct_exactly':True,'fixed_categories':5,'category_calls':8,'guest_reads_added':0,'clock_calls_added':0,'changed_translation_units':['runtime/src/main.cpp','generated/SLPS_025.30_full_172.c','generated/SLPS_025.30_full_174.c','runtime/src/visual_wait_survey.cpp']}
 (out/'survey-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
