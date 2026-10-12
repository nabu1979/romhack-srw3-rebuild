#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Losslessly decode actual captures; create one 30 fps review video without synthetic frames."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from preview_contract import need,digest

def rgb(stem):
 meta=json.loads(stem.with_suffix('.json').read_text());raw=stem.with_suffix('.pixels').read_bytes();w,h,bpp=meta['width'],meta['height'],meta['bpp'];need(w>0 and h>0,'Capture dimensions')
 if bpp==0:
  need(len(raw)==w*h*2,'RGB555 bytes');v=np.frombuffer(raw,dtype='<u2').reshape(h,w);out=np.stack([((v>>shift)&31)*255//31 for shift in [0,5,10]],axis=2).astype(np.uint8)
 elif bpp==1:need(len(raw)==w*h*3,'RGB24 bytes');out=np.frombuffer(raw,dtype=np.uint8).reshape(h,w,3)
 else:raise ValueError('Unknown pixel encoding')
 return out,meta

def render(d):
 d=Path(d);run=json.loads((d/'run.json').read_text());need(run['returncode']==0 and not run['timed_out'],'Finished native run')
 stems=sorted(p.with_suffix('')for p in d.glob('video-*.pixels'));need(len(stems)>2,'Video captures')
 out=d/'title-preview.mp4';need(not out.exists(),'Fresh video')
 first,m=rgb(stems[0]);h,w,_=first.shape
 cmd=['/usr/bin/ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-preset','slow','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
 frames=[]
 with(d/'video-encode.log').open('xb')as log:
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT)
  try:
   previous=None
   for stem in stems:
    arr,meta=rgb(stem);need(arr.shape==first.shape,'Uniform video dimensions')
    if previous is not None:need(meta['frame']==previous+2,'Two VSync sampling')
    previous=meta['frame'];frames.append(meta['frame']);proc.stdin.write(arr.tobytes())
   proc.stdin.close();rc=proc.wait(timeout=60);need(rc==0,'ffmpeg failed')
  finally:
   if proc.poll()is None:proc.kill();proc.wait()
 previews=[]
 for name in ['background-entry','before-title','title-0240','title-0300','title-0330','title-return','event-return','final']:
  stem=d/name
  if not stem.with_suffix('.pixels').exists():continue
  p=stem.with_suffix('.png');need(not p.exists(),'Fresh PNG');arr,meta=rgb(stem);Image.fromarray(arr).save(p);previews.append({'file':p.name,'frame':meta['frame'],'sha256':digest(p)})
 report={'video':out.name,'sha256':digest(out),'frames':len(frames),'width':w,'height':h,'vsync_sample_interval':2,'first_vsync':frames[0],'last_vsync':frames[-1],'playback_fps':30,'duration_seconds':len(frames)/30,'timing_assumption':'60 emulated VSync updates per playback second; every second actual capture; no real-hardware timing claim','synthetic_or_interpolated_frames':False,'audio':False,'png_previews':previews,'ffmpeg_sha256':digest('/usr/bin/ffmpeg')}
 (d/'preview.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();render(a.run)
