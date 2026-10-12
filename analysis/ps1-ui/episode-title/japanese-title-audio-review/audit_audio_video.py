#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only delivery audit: actual video PTS and decoded audio versus its captured PCM."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import numpy as np

def need(c,m):
 if not c:raise ValueError(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def audit(run,output):
 run=Path(run);output=Path(output)
 need(not output.exists(),'Fresh output')
 movie=run/'briefing-map-japanese-title-game-audio.mp4'
 report=json.loads((run/'av-validation.json').read_text())
 need(report['result']=='PASS' and report['sha256']==sha(movie),'Finished movie identity')
 timeline=json.loads((run/'frame-audio-timeline.json').read_text())
 need(len(timeline)==1643,'Bounded capture count')
 need([x['vsync']for x in timeline]==list(range(9000,12285,2)),'Continuous requested VSync interval')
 for x in timeline:
  need(sha(run/('continuous-'+str(x['vsync']).zfill(5)+'.pixels'))==x['sha256'],'Original capture identity')
 frames=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(movie)]))['frames']
 pts=[float(x['best_effort_timestamp_time'])for x in frames]
 need(len(pts)==len(timeline)+1,'Actual captures plus one final hold repeat')
 expected=[(x['sample_frame']-timeline[0]['sample_frame'])/44100 for x in timeline]
 errors=[abs(a-b)for a,b in zip(pts,expected)]
 need(max(errors)<1/44100+1e-6,'Every actual frame follows recorded PCM timestamp')
 need(all(a<b for a,b in zip(pts,pts[1:])),'Strictly monotonic PTS')
 streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))['streams']
 video=next(x for x in streams if x['codec_type']=='video');audio=next(x for x in streams if x['codec_type']=='audio')
 need(audio['codec_name']=='aac' and int(audio['sample_rate'])==44100 and audio['channels']==2,'Real stereo audio track')
 need(abs(float(video['duration'])-float(audio['duration']))<.05,'AV duration agreement')
 source_path=run/'encoding/clip.f32le'
 if not source_path.exists():
  candidates=sorted(run.glob('encoding*/clip.f32le'))
  need(bool(candidates),'Captured PCM clip exists');source_path=candidates[-1]
 raw_audio=run/'game-audio.f32le';need(sha(raw_audio)==report['source_pcm_sha256'],'Same complete recorded PCM')
 with raw_audio.open('rb')as f:
  f.seek(report['sample_start']*8);expected_pcm=f.read((report['sample_end_exclusive']-report['sample_start'])*8)
 need(source_path.read_bytes()==expected_pcm,'Unmodified contiguous same-run audio interval')
 source=np.fromfile(source_path,dtype='<f4').reshape(-1,2)
 decoded_bytes=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(movie),'-map','0:a:0','-f','f32le','-acodec','pcm_f32le','-'])
 decoded=np.frombuffer(decoded_bytes,dtype='<f4').reshape(-1,2)
 need(np.isfinite(source).all()and np.isfinite(decoded).all(),'Finite audio samples')
 n=min(len(source),len(decoded));need(abs(len(source)-len(decoded))<=2048,'AAC tail bound')
 x=source[:n].astype('f8');y=decoded[:n].astype('f8')
 corr=float(np.sum(x*y)/np.sqrt(np.sum(x*x)*np.sum(y*y)))
 need(corr>.985,'Decoded soundtrack matches actual same-run PCM')
 phases=[]
 for f in [0.1,0.5,0.85]:
  start=int(f*n);end=min(n,start+44100*2);a=x[start:end];b=y[start:end]
  rms=float(np.sqrt(np.mean(a*a)));q=float(np.sum(a*b)/np.sqrt(np.sum(a*a)*np.sum(b*b)))
  need(rms>.00001 and q>.985,'Audible same-recording phase')
  phases.append({'fraction':f,'sample_start':start,'frames':end-start,'source_rms':rms,'correlation':q})
 result={'result':'PASS_BOUNDED_AUDIO_VIDEO_DELIVERY','movie_sha256':sha(movie),'bytes':movie.stat().st_size,'continuous_original_captures':len(timeline),'encoded_frames_including_last_hold_repeat':len(pts),'first_vsync':9000,'last_vsync':12284,'max_video_pts_error_seconds':max(errors),'video_seconds':float(video['duration']),'audio_seconds':float(audio['duration']),'audio_sample_rate':44100,'audio_channels':2,'decoded_source_pcm_correlation':corr,'source_sample_frames':len(source),'decoded_sample_frames':len(decoded),'phase_checks':phases,'new_emulator_runs':0,'audio_added_or_replaced':False,'limits':['Output-clock synchronization only; no proof of internal guest sound latency or sample-exact game events','Audible signal and same-recording correlation verified; no claim of subjective listening quality','Every second VSync captured; last view is the original map camera transition, not proof of settled input-ready viewport']}
 output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False));return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.run,a.output)
