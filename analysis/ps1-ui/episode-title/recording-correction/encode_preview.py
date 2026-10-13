#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""New full-VSync viewing copy. No wall-time claim, dropped images, or audio stretch."""
import argparse,csv,hashlib,json,os,subprocess
from fractions import Fraction
from pathlib import Path
import numpy as np
from PIL import Image
from analyze_clock import CLOCK,PERIOD,RATE
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def rgb(raw,w,h,bpp):
 if bpp==0:
  need(len(raw)==w*h*2,'RGB555 source byte count')
  v=np.frombuffer(raw,dtype='<u2').reshape(h,w)
  # Exact mapping from pinned old render_av.py: PS1 R bits0:4, G5:9, B10:14.
  return np.stack([((v>>s)&31)*255//31 for s in [0,5,10]],axis=2).astype('u1')
 need(bpp==1 and len(raw)==w*h*3,'RGB24 source byte count')
 return np.frombuffer(raw,dtype='u1').reshape(h,w,3)
def test_rgb():
 values=np.array([0,0x001f,0x03e0,0x7c00,0x7fff,0x8000,0xffff,0x0842],dtype='<u2')
 got=rgb(values.tobytes(),8,1,0)[0].tolist()
 want=[[0,0,0],[255,0,0],[0,255,0],[0,0,255],[255,255,255],[0,0,0],[255,255,255],[16,16,16]]
 need(got==want,'Pinned PS1 RGB555 basis/bit15 fixture')
 # Exhaustive independent scalar check for all 65536 possible raw words.
 values=np.arange(65536,dtype='<u2');got=rgb(values.tobytes(),65536,1,0)[0]
 for i,row in enumerate(got):
  want=[(i%32)*255//31,((i//32)%32)*255//31,((i//1024)%32)*255//31]
  need(row.tolist()==want,'Exhaustive RGB555 scalar equivalence')
 return {'basis_cases':8,'exhaustive_rgb555_words':65536,'mapping':'R0..4/G5..9/B10..14; bit15 ignored; 5bit*255//31','passed':True}
def encode(work,output_label='viewing-copy-02'):
 work=Path(work).resolve();analysis=json.loads((work/'clock-analysis.json').read_text())
 need(analysis['terminal_passed'] and analysis['capture'],'Complete capture run')
 source_files=[work/'frames.raw',work/'game-audio.f32le',work/'timeline.csv',work/'audio-marks.jsonl',work/'events.jsonl',work/'run.json']
 hashes={p.name:sha(p) for p in source_files}
 frames=[{k:int(v) for k,v in r.items()}for r in csv.DictReader((work/'timeline.csv').open())if int(r['raw_bytes'])>0]
 need(len(frames)==analysis['raw_frame_count'],'All source frames')
 need(all(b['vsync']==a['vsync']+1 for a,b in zip(frames,frames[1:])),'Every VSync retained')
 w,h,bpp=[frames[0][x] for x in ['width','height','bpp']]
 need(all((f['width'],f['height'],f['bpp'])==(w,h,bpp) for f in frames),'Stable format')
 marks=[json.loads(x)for x in (work/'audio-marks.jsonl').read_text().splitlines()]
 a=next(m for m in marks if m['kind']=='capture_start');b=next(m for m in marks if m['kind']=='capture_end')
 start,end=a['sample_frame'],b['sample_frame'];need(end>start,'Natural semantic audio interval')
 need(output_label in ['viewing-copy-02'],'Fixed fresh output version')
 out=work/output_label;out.mkdir()
 clip=out/'clip.f32le'
 with (work/'game-audio.f32le').open('rb')as src,clip.open('xb')as dst:
  src.seek(start*8);remain=(end-start)*8
  while remain:
   data=src.read(min(remain,1048576));need(bool(data),'Complete original PCM interval');dst.write(data);remain-=len(data)
 pcm=np.fromfile(clip,dtype='<f4').reshape(-1,2)
 need(len(pcm)==end-start and np.isfinite(pcm).all(),'Complete finite PCM')
 nonzero=int(np.count_nonzero(pcm));peak=float(np.max(np.abs(pcm)))
 need(nonzero>10000 and peak>.005,'Actual non-silent game audio')
 pcm_metrics={'sample_frames':len(pcm),'channels':2,'sample_rate':RATE,'finite':True,'peak':peak,'rms':float(np.sqrt(np.mean(pcm.astype('f8')**2))),'nonzero_samples':nonzero}
 del pcm
 rate=Fraction(CLOCK,PERIOD);period=1/rate
 movie=out/('srw3-title-original-game-audio-evenframes-20261013.mp4'if analysis['media_label']=='A'else'srw3-title-native-cache-game-audio-corrected-20261013.mp4')
 command=['ffmpeg','-nostdin','-hide_banner','-v','warning','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(rate),'-i','pipe:0','-f','f32le','-ar',str(RATE),'-ac','2','-i',str(clip),'-map','0:v:0','-map','1:a:0','-vf',f'scale={w*3}:{h*3}:flags=neighbor','-c:v','libx264','-preset','fast','-crf','14','-bf','0','-pix_fmt','yuv420p','-fps_mode','passthrough','-enc_time_base:v',f'{period.numerator}:{period.denominator}','-video_track_timescale',str(rate.numerator),'-c:a','aac','-b:a','192k','-movflags','+faststart',str(movie)]
 with (out/'encode.log').open('xb')as log:
  proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT)
  try:
   with (work/'frames.raw').open('rb')as src:
    for i,f in enumerate(frames):
     need(src.tell()==f['raw_offset'],'Raw sequential cursor');raw=src.read(f['raw_bytes']);image=rgb(raw,w,h,bpp)
     if i==0:Image.fromarray(image).save(out/'first-frame.png')
     proc.stdin.write(image.tobytes())
   proc.stdin.close();need(proc.wait(timeout=300)==0,'Encoder success')
  except BaseException:
   proc.kill();proc.wait();raise
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(movie)]))
 packets=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration','-of','json',str(movie)]))['packets']
 video=next(x for x in probe['streams']if x['codec_type']=='video');audio=next(x for x in probe['streams']if x['codec_type']=='audio')
 need(Fraction(audio['time_base'])==Fraction(1,RATE),'Native audio timebase unchanged')
 need(abs(Fraction(int(audio['duration_ts']),RATE)-Fraction(end-start,RATE))<=Fraction(1,RATE),'AAC presentation duration equals source sample interval')
 tb=Fraction(video['time_base']);need(len(packets)==len(frames),'No encoded drop/duplication')
 need(all(Fraction(int(p['pts']))*tb==i*period for i,p in enumerate(packets)),'Exact arithmetic-progression PTS')
 need(all(Fraction(int(p['duration']))*tb==period for p in packets),'Constant frame durations')
 with (out/'decode.log').open('xb')as log:
  subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-err_detect','explode','-i',str(movie),'-map','0:v:0','-map','0:a:0','-f','null','-'],stdout=subprocess.DEVNULL,stderr=log,check=True,timeout=180)
 need((out/'decode.log').stat().st_size==0,'Full decode empty error log')
 need(hashes=={p.name:sha(p)for p in source_files},'Original recorded evidence unchanged')
 vd=Fraction(len(frames))*period;ad=Fraction(end-start,RATE)
 result={'purpose':'Viewing correction for title/music/smoothness; not real-time hardware-performance proof','media_label':analysis['media_label'],'source_sha256':hashes,'video':str(movie),'video_sha256':sha(movie),'video_bytes':movie.stat().st_size,'source_first_vsync':frames[0]['vsync'],'source_last_vsync':frames[-1]['vsync'],'source_and_encoded_frames':len(frames),'fps_rational':str(rate),'frame_period_rational':str(period),'source_clock':'Redux396 ideal NTSC guest-cycle period, verified against actual per-VSync cycles','raw_dimensions':[w,h],'rgb_mapping_validation':test_rgb(),'pcm_start_sample':start,'pcm_end_sample_exclusive':end,'pcm_clipped_at':'Observed first capture VSync and terminal VSync, independent of video duration; shutdown tail remains in original PCM','pcm_sha256':sha(clip),'pcm_duration_seconds':float(ad),'video_duration_seconds':float(vd),'video_minus_pcm_duration_seconds':float(vd-ad),'container_video_duration_seconds':float(video['duration']),'container_audio_duration_seconds':float(audio['duration']),'audio_codec':'AAC (lossy encoding of untouched same-run PCM excerpt)','audio_stretch_or_resample':False,'frame_omission_duplication_or_interpolation':False,'source_frame_count_equals_encoded_packet_count':True,'encoded_pts_exact_arithmetic_progression':True,'full_av_decode_passed':True,'source_clock_diagnostics':{k:analysis[k]for k in ['guest_seconds','host_seconds','marked_pcm_seconds','pcm_guest_drift_peak_to_peak_seconds','gates','sample_exact_event_sync_proven','audio_underflow_count']},'command':command}
 result['source_pcm_metrics']=pcm_metrics
 result['audio_time_base']=audio['time_base'];result['audio_presentation_duration_matches_pcm_within_one_sample']=True
 (out/'ffprobe.json').write_text(json.dumps(probe,indent=2)+'\n');(out/'encoded-packets.json').write_text(json.dumps(packets,indent=2)+'\n');(out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('run',nargs='?',type=Path);p.add_argument('--test-rgb-only',action='store_true');a=p.parse_args()
 if a.test_rgb_only:print(json.dumps(test_rgb()))
 else:need(a.run,'Explicit run');encode(a.run)
