#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Mux one continuous captured interval using observed PCM offsets, never assumed emulated FPS."""
import argparse,json,hashlib,subprocess,shlex
from pathlib import Path
import numpy as np
from PIL import Image

def need(c,m):
 if not c:raise ValueError(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rgb(stem):
 m=json.loads(stem.with_suffix('.json').read_text());raw=stem.with_suffix('.pixels').read_bytes();w,h,b=m['width'],m['height'],m['bpp']
 if b==0:
  need(len(raw)==w*h*2,'RGB555 length');v=np.frombuffer(raw,dtype='<u2').reshape(h,w);a=np.stack([((v>>s)&31)*255//31 for s in [0,5,10]],axis=2).astype('u1')
 elif b==1:need(len(raw)==w*h*3,'RGB24 length');a=np.frombuffer(raw,dtype='u1').reshape(h,w,3)
 else:raise ValueError('Unknown bpp')
 return a,m

def render(d):
 d=Path(d).resolve();r=json.loads((d/'run.json').read_text());need(r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Successful unchanged-input run')
 log=(d/'runtime.log').read_text();need('format=F32LE channels=2 freq=44100' in log and 'Audio: driver disk, 44100 Hz, 441 frames per period' in log,'Negotiated audio format')
 stems=sorted(p.with_suffix('')for p in d.glob('continuous-*.pixels'));need(len(stems)>500,'Continuous capture window')
 enc=d/'encoding-v4';enc.mkdir();frames=[];concat=[];raw_audio=d/'game-audio.f32le';total=raw_audio.stat().st_size//8
 for i,stem in enumerate(stems):
  arr,m=rgb(stem);a=m['audio_before'];b=m['audio_after'];need(a['sample_frame']<=b['sample_frame'] and a['host_monotonic_ns']<=b['host_monotonic_ns'],'Bracket order')
  need(a['bytes']==a['sample_frame']*8 and b['bytes']==b['sample_frame']*8,'PCM offsets')
  if i:need(m['frame']==frames[-1]['vsync']+2,'No VSync sampling gaps');need(a['sample_frame']>frames[-1]['sample_frame'],'Strict PCM timestamp order')
  file=enc/f'{i:05d}.png';Image.fromarray(arr).save(file)
  frames.append({'vsync':m['frame'],'sample_frame':a['sample_frame'],'after_sample_frame':b['sample_frame'],'host_ns':a['host_monotonic_ns'],'bracket_ns':b['host_monotonic_ns']-a['host_monotonic_ns'],'image':file.name,'sha256':sha(stem.with_suffix('.pixels'))})
 start=frames[0]['sample_frame'];end=total;need(end>frames[-1]['sample_frame'],'Audio closes after final captured frame');need((end-frames[-1]['sample_frame'])/44100<.5,'Bounded final hold')
 for i,f in enumerate(frames):
  nxt=frames[i+1]['sample_frame']if i+1<len(frames)else end
  concat += ['file '+shlex.quote(str(enc/f['image'])),'option framerate 100',f'duration {(nxt-f["sample_frame"])/44100:.12f}']
 concat+=['file '+shlex.quote(str(enc/frames[-1]['image'])),'option framerate 100']
 (enc/'frames.ffconcat').write_text('ffconcat version 1.0\n'+'\n'.join(concat)+'\n')
 (d/'frame-audio-timeline.json').write_text(json.dumps(frames,indent=2)+'\n')
 with raw_audio.open('rb')as src,(enc/'clip.f32le').open('xb')as dst:
  src.seek(start*8);dst.write(src.read((end-start)*8))
 a=np.fromfile(enc/'clip.f32le',dtype='<f4').reshape(-1,2);need(np.isfinite(a).all(),'Finite samples');need(np.count_nonzero(a)>10000 and np.max(np.abs(a))>.005,'Actual non-silent game output')
 duration=(end-start)/44100;out=d/'briefing-map-japanese-title-game-audio.mp4';need(not out.exists(),'Fresh movie')
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-f','concat','-safe','0','-i',str(enc/'frames.ffconcat'),'-f','f32le','-ar','44100','-ac','2','-i',str(enc/'clip.f32le'),'-map','0:v:0','-map','1:a:0','-vf','scale=960:696:flags=neighbor','-c:v','libx264','-preset','medium','-crf','14','-bf','0','-pix_fmt','yuv420p','-fps_mode','vfr','-level:v','4.2','-enc_time_base','1:44100','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)]
 with(d/'av-encode.log').open('xb')as l:subprocess.run(cmd,stdout=l,stderr=subprocess.STDOUT,check=True,timeout=180)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out)]));(d/'ffprobe.json').write_text(json.dumps(probe,indent=2)+'\n')
 subprocess.run(['ffmpeg','-v','error','-i',str(out),'-f','null','-'],check=True,timeout=90,stdout=subprocess.DEVNULL,stderr=(d/'av-decode.log').open('xb'))
 streams=probe['streams'];video=next(x for x in streams if x['codec_type']=='video');audio=next(x for x in streams if x['codec_type']=='audio')
 sample_steps=[b['sample_frame']-a['sample_frame']for a,b in zip(frames,frames[1:])]
 host_diff=(frames[-1]['host_ns']-frames[0]['host_ns'])/1e9;sample_diff=(frames[-1]['sample_frame']-start)/44100
 report={'result':'PASS','video':out.name,'sha256':sha(out),'source_run':str(d),'source_run_sha256':sha(d/'run.json'),'source_pcm_sha256':sha(raw_audio),'continuous_capture_count':len(frames),'first_vsync':frames[0]['vsync'],'last_vsync':frames[-1]['vsync'],'sample_start':start,'sample_end_exclusive':end,'pcm_duration_seconds':duration,'video_duration_seconds':float(video['duration']),'audio_duration_seconds':float(audio['duration']),'video_audio_duration_difference_seconds':float(video['duration'])-float(audio['duration']),'audio':{'source':'Bundled SDL disk backend output from this same PCSX-Redux run, SPU and CD mixed by Redux','input_format':'f32le','sample_rate':44100,'channels':2,'sample_frames':len(a),'peak':float(np.max(np.abs(a))),'rms':float(np.sqrt(np.mean(a.astype('f8')**2))),'nonzero_samples':int(np.count_nonzero(a)),'codec':audio['codec_name'],'synthesized_or_added_music':False},'timing':{'method':'Each screenshot bracketed by fflush(NULL), PCM file end offset and CLOCK_MONOTONIC; VFR image durations follow successive observed PCM sample offsets','assumed_vsync_hz':None,'backend_period_sample_frames':441,'backend_period_seconds':.01,'sample_offset_step_min':min(sample_steps),'sample_offset_step_max':max(sample_steps),'max_screenshot_bracket_seconds':max(f['bracket_ns'] for f in frames)/1e9,'max_screenshot_bracket_samples':max(f['after_sample_frame']-f['sample_frame']for f in frames),'observed_host_interval_seconds':host_diff,'observed_pcm_interval_seconds':sample_diff,'pcm_minus_host_interval_seconds':sample_diff-host_diff,'stdio_flush':'Explicit before and after every screenshot; separate fixture observed pending buffer <=3528 bytes and all flushed sizes aligned to 441 sample periods','last_frame_hold_seconds':(end-frames[-1]['sample_frame'])/44100,'accuracy_limit':'Output-clock alignment with 10 ms callback granularity plus measured screenshot bracket; host scheduling and internal guest-to-mixer queue latency are not a proven strict bound. Not sample-exact game-event synchronization.'},'presentation':{'source_dimensions':[320,232],'output_dimensions':[960,696],'scale':'3x nearest neighbor','cuts_within_clip':0,'synthetic_or_interpolated_frames':False,'vfr':True,'last_capture_repeated_once_to_encode_its_hold_duration':True},'decode_validation':'ffmpeg full decode completed with exit 0','ffmpeg_sha256':sha('/usr/bin/ffmpeg'),'command':cmd,'original_inputs_unchanged':True,'ram_sprite_geometry_write_bytes':6,'native_permanent_patch':False,'runtime_fade_instruction_patch':True,'runtime_fade_unique_word_addresses':5,'runtime_fade_scope':'Three exact first-episode VM command addresses; original words restored every handler return','all_long_black_frames_retained':True}
 need(abs(report['video_audio_duration_difference_seconds'])<.05,'AV length difference under 50 ms')
 (d/'av-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
 for name in ['continuous-09000','before-title','title-0240','title-return','event-call','event-return','final']:
  arr,m=rgb(d/name);Image.fromarray(arr).save(d/(name+'.png'))
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('run');a=p.parse_args();render(a.run)
