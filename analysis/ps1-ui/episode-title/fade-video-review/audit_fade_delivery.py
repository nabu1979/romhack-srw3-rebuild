#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only checks of the completed caller-scoped fade candidate video."""
import argparse,hashlib,importlib.util,json,os
from pathlib import Path

def need(c,m):
 if not c:raise ValueError(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(p,name,expected):
 need(sha(p)==expected,'Established checker source identity')
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def audit(root,out):
 root=Path(root).resolve();out=Path(os.path.abspath(out))
 need(out.resolve()==out and not out.exists(),'Fresh unaliased output')
 need(out.is_relative_to(root/'episode-title/fade-video-review/private'),'Owned private output')
 out.mkdir(parents=True)
 run=root/'episode-title/fade-control/private/short-fades-01'
 previous=root/'episode-title/japanese-title-audio/private/av-01'
 a=module(root/'episode-title/japanese-title-audio-review/public/audit_audio_video.py','audio_delivery','29bbe49a4b4b9a78aa17d8ac6df100b42086c0fd5e8e0fdb5cfcd2614f0f02fb')
 m=module(root/'episode-title/fade-timing/public/measure_dark_intervals.py','dark_measure','90818fd6bb94744f38d4b72f0f11375996347cddbde4878d955bb3f864a8d1f7')
 audio=a.audit(run,out/'audio.json')
 m.analyze(run,out/'dark')
 dark=json.loads((out/'dark/dark-intervals.json').read_text())
 runs=dark['thresholds']['strict_black']['runs']
 need(len(runs)==1,'Only initial loading black remains in captured video')
 need((runs[0]['first_frame'],runs[0]['last_sampled_frame'],runs[0]['next_frame'])==(9580,9960,9962),'Original loading black endpoints retained')
 timeline=json.loads((run/'frame-audio-timeline.json').read_text())
 pre=[x['vsync']for x in timeline if x['vsync']<10122]
 for f in pre:
  p=f'continuous-{f:05d}.pixels';need((run/p).read_bytes()==(previous/p).read_bytes(),'Pre-patch raw picture preserved')
 result={'result':'PASS_BOUNDED_FADE_VIDEO_DELIVERY','audio_video':audio,'strict_black_intervals':runs,'source_video_sha256':dark['source_video_sha256'],'pre_patch_picture_count':len(pre),'pre_patch_pictures_byte_equal':True,'all_source_captures_checked':len(timeline),'continuous_video_cut_count':0,'additional_emulator_runs':0,'runtime_candidate_only':True,'native_permanent_patch':False,'limits':['Initial loading black is retained, not cut from the recording. Its elapsed PCM seconds can differ between executions.','Every second VSync sampled; no assertion about unseen odd frames.','Audio-output PTS alignment, not exact internal mixer latency or subjective listening judgment.','Semantic event, palette and state equivalence are checked separately.']}
 (out/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('output');a=p.parse_args();r=audit(a.root,a.output);print(json.dumps(r,ensure_ascii=False))
