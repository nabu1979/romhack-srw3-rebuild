#!/usr/bin/env python3
"""Read-only luminance measurements of an existing RGB555/24 capture."""
import argparse,json,csv,hashlib
from pathlib import Path
import numpy as np

def need(condition,message):
 if not condition:raise ValueError(message)

def rgb(stem):
 m=json.loads(stem.with_suffix('.json').read_text());w,h,b=m['width'],m['height'],m['bpp'];raw=stem.with_suffix('.pixels').read_bytes()
 if b==0:
  need(len(raw)==w*h*2,"RGB555 byte count")
  v=np.frombuffer(raw,dtype='<u2').reshape(h,w);a=np.stack([((v>>s)&31)*255//31 for s in [0,5,10]],axis=2).astype('u1')
 elif b==1:
  need(len(raw)==w*h*3,"RGB24 byte count")
  a=np.frombuffer(raw,dtype='u1').reshape(h,w,3)
 else:raise ValueError(b)
 return a,m

def analyze(src,out):
 src=Path(src);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 t=json.loads((src/'frame-audio-timeline.json').read_text());a=json.loads((src/'av-validation.json').read_text());start=t[0]['sample_frame'];end=a['sample_end_exclusive'];rows=[]
 for i,f in enumerate(t):
  stem=src/f'continuous-{f["vsync"]:05d}';arr,m=rgb(stem)
  need(m['frame']==f['vsync'] and m['audio_before']['sample_frame']==f['sample_frame'],"Metadata/timeline consistency")
  need(hashlib.sha256(stem.with_suffix('.pixels').read_bytes()).hexdigest()==f['sha256'],"Pixel SHA256 consistency")
  lum=np.sum(arr.astype('f8')*np.array([0.2126,0.7152,0.0722]),axis=2)
  q=np.percentile(lum,[50,95,99,99.9]);s=m['state'];nxt=t[i+1]['sample_frame']if i+1<len(t)else end
  need(nxt>f['sample_frame'],"Positive PCM duration")
  if i:need(f['vsync']==t[i-1]['vsync']+2,"Continuous every-two-VSync capture")
  rows.append(dict(frame=f['vsync'],pts_seconds=(f['sample_frame']-start)/44100,duration_seconds=(nxt-f['sample_frame'])/44100,host_seconds=(f['host_ns']-t[0]['host_ns'])/1e9,channel_max=int(arr.max()),luma_max=float(lum.max()),luma_mean=float(lum.mean()),luma_p50=float(q[0]),luma_p95=float(q[1]),luma_p99=float(q[2]),luma_p999=float(q[3]),nonzero_pixel_fraction=float(np.any(arr!=0,axis=2).mean()),bright_pixel_fraction=float((lum>16).mean()),cd_pending=s['cd_pending'],cd_state=s['cd_state'],vm_opcode=s['vm_opcode'],vm_argument=s['vm_argument'],pad_held=s['pad_held'],signals=s['signals'],map=s['map']))
 with(out/'frame-luminance.csv').open('w')as f:
  wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
 def runs(pred):
  r=[];first=None
  for i,row in enumerate(rows+[None]):
   if row is not None and pred(row):
    if first is None:first=i
   elif first is not None:
    lo=rows[first];hi=rows[i-1];nxt=rows[i]if i<len(rows)else None
    r.append(dict(first_frame=lo['frame'],last_sampled_frame=hi['frame'],next_frame=nxt['frame']if nxt else None,first_pts_seconds=lo['pts_seconds'],end_pts_seconds=hi['pts_seconds']+hi['duration_seconds'],duration_seconds=sum(x['duration_seconds']for x in rows[first:i]),sample_count=i-first,vsync_span_to_next=(nxt['frame']-lo['frame'])if nxt else None,host_duration_to_next=(nxt['host_seconds']-lo['host_seconds'])if nxt else None,maximum_channel_max=max(x['channel_max']for x in rows[first:i]),maximum_luma_mean=max(x['luma_mean']for x in rows[first:i])))
    first=None
  return r
 summary=dict(source_video_sha256=a['sha256'],capture_count=len(rows),timebase='source PCM sample offsets / 44100; intervals use next capture PTS',thresholds={'strict_black':{'test':'all RGB channels zero','runs':runs(lambda r:r['channel_max']==0)},'near_black_8':{'test':'all RGB channels <=8/255','runs':runs(lambda r:r['channel_max']<=8)},'near_black_16':{'test':'all RGB channels <=16/255','runs':runs(lambda r:r['channel_max']<=16)},'mean_below_1':{'test':'mean Rec.709 luma <1/255; NOT sufficient to label black','runs':runs(lambda r:r['luma_mean']<1)},'mean_below_3':{'test':'mean Rec.709 luma <3/255; NOT sufficient to label black','runs':runs(lambda r:r['luma_mean']<3)}})
 (out/'dark-intervals.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
 strict=summary['thresholds']['strict_black']['runs'];state_runs=[]
 if strict:
  longest=max(strict,key=lambda r:r['duration_seconds'])
  for r in rows:
   if not longest['first_frame']<=r['frame']<=longest['last_sampled_frame']:continue
   key=(r['vm_opcode'],r['vm_argument'],r['cd_pending'],r['cd_state'])
   if not state_runs or key!=state_runs[-1]['key']:
    state_runs.append(dict(key=key,first_frame=r['frame'],first_pts_seconds=r['pts_seconds'],last_frame=r['frame'],duration_seconds=0,count=0))
   g=state_runs[-1];g['last_frame']=r['frame'];g['duration_seconds']+=r['duration_seconds'];g['count']+=1
  for g in state_runs:
   g['duration_seconds']=round(g['duration_seconds'],8);g['next_frame']=g['last_frame']+2;g['end_pts_seconds']=round(g['first_pts_seconds']+g['duration_seconds'],8)
   key=g.pop('key');g.update(vm_opcode=f'0x{key[0]:02X}',vm_argument=f'0x{key[1]:08X}',cd_pending=key[2],cd_state=key[3])
 (out/'long-black-state-runs.json').write_text(json.dumps(state_runs,indent=2)+'\n')
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');a=p.parse_args();analyze(a.source,a.output)
