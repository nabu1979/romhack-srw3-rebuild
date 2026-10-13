#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only arithmetic on saved title pacing evidence; never repairs clocks."""
import argparse,csv,json,math,statistics
from pathlib import Path
CLOCK=33868800
HSYNC=2146
PERIOD=HSYNC*263
RATE=44100
def need(x,m):
 if not x:raise ValueError(m)
def read_jsonl(p):return [json.loads(x) for x in p.read_text().splitlines() if x]
def spread(v):return max(v)-min(v)
def dist(v):
 v=sorted(v)
 def q(p):
  f=(len(v)-1)*p;i=int(f);a=f-i
  return v[i]*(1-a)+v[min(i+1,len(v)-1)]*a
 return {'min':v[0],'p50':q(.5),'p95':q(.95),'p99':q(.99),'max':v[-1],'sum':sum(v)}
def metrics(rows,marks):
 need(len(rows)>=2 and len(marks)>=2,'Enough clock observations')
 need(all(b['vsync']==a['vsync']+1 for a,b in zip(rows,rows[1:])),'Contiguous VSync sequence')
 need(all(b['cycles']>a['cycles'] and b['host_before_ns']>a['host_before_ns'] for a,b in zip(rows,rows[1:])),'Strict guest/host order')
 need(all(m['host_after_ns']>=m['host_before_ns'] and m['bytes']==m['sample_frame']*8 for m in marks),'PCM mark brackets and byte alignment')
 need(all(b['sample_frame']>=a['sample_frame'] for a,b in zip(marks,marks[1:])),'PCM monotonicity')
 first,last=rows[0],rows[-1]
 G=(last['cycles']-first['cycles'])/CLOCK;H=(last['host_before_ns']-first['host_before_ns'])/1e9
 need(G>0 and H>0,'Positive duration')
 am0,am1=marks[0],marks[-1]
 P=(am1['sample_frame']-am0['sample_frame'])/RATE
 GA=(am1['cycles']-am0['cycles'])/CLOCK
 HA=(am1['host_before_ns']+am1['host_after_ns']-am0['host_before_ns']-am0['host_after_ns'])/2e9
 need(P>0 and GA>0 and HA>0,'Positive marked durations')
 residual_cycles=[r['cycles']-first['cycles']-(r['vsync']-first['vsync'])*PERIOD for r in rows]
 drift=[(m['sample_frame']-am0['sample_frame'])/RATE-(m['cycles']-am0['cycles'])/CLOCK for m in marks]
 brackets=[(m['host_after_ns']-m['host_before_ns'])/1e9 for m in marks]
 windows=[]
 for i in range(0,len(rows)-300,300):
  a,b=rows[i],rows[i+300];g=(b['cycles']-a['cycles'])/CLOCK;h=(b['host_before_ns']-a['host_before_ns'])/1e9
  windows.append({'first_vsync':a['vsync'],'last_vsync':b['vsync'],'guest_seconds':g,'host_seconds':h,'guest_per_wall':g/h})
 gates={
  'fixed_guest_clock_within_one_scanline':max(map(abs,residual_cycles))<=HSYNC,
  'guest_vs_wall_within_one_percent':abs(G/H-1)<=.01,
  'guest_vs_pcm_within_one_percent':abs(GA/P-1)<=.01,
  'pcm_vs_wall_within_one_percent':abs(P/HA-1)<=.01,
  'pcm_guest_drift_within_20ms_plus_brackets':spread(drift)<=.02+2*max(brackets)}
 return {'first_vsync':first['vsync'],'last_vsync':last['vsync'],'interval_vsyncs':last['vsync']-first['vsync'],
 'guest_seconds':G,'host_seconds':H,'marked_pcm_seconds':P,'marked_guest_seconds':GA,'marked_host_seconds':HA,
 'guest_per_wall':G/H,'guest_per_pcm':GA/P,'pcm_per_wall':P/HA,
 'observed_vsync_per_wall':(last['vsync']-first['vsync'])/H,'observed_vsync_per_pcm':(am1['vsync']-am0['vsync'])/P,
 'ideal_vsync_hz':CLOCK/PERIOD,'fixed_guest_cycle_residual':dist(residual_cycles),
 'pcm_minus_guest_drift_seconds':dist(drift),'pcm_guest_drift_peak_to_peak_seconds':spread(drift),
 'audio_mark_bracket_seconds':dist(brackets),'wall_vsync_gap_seconds':dist([(b['host_before_ns']-a['host_before_ns'])/1e9 for a,b in zip(rows,rows[1:])]),
 'capture_seconds':dist([r['screenshot_ns']/1e9 for r in rows]),'enqueue_seconds':dist([r['enqueue_ns']/1e9 for r in rows]),
 'five_second_guest_windows':windows,'gates':gates,'clock_gates_passed':all(gates.values()),
 'audio_underflow_count':'not exposed by pinned Lua API','sample_exact_event_sync_proven':False}
def analyze(work):
 work=Path(work)
 run=json.loads((work/'run.json').read_text());stop=json.loads((work/'stop.json').read_text())
 rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader((work/'timeline.csv').open())]
 rows=[r for r in rows if r['vsync']>=9000]
 all_marks=read_jsonl(work/'audio-marks.jsonl')
 start=next(i for i,m in enumerate(all_marks) if m['kind']=='capture_start')
 end=next(i for i,m in enumerate(all_marks) if m['kind']=='capture_end')
 marks=all_marks[start:end+1]
 m=metrics(rows,marks)
 need(rows[-1]['vsync']==stop['vsync'] and rows[0]['vsync']==9000,'Complete bounded interval')
 expectedbytes=sum(r['raw_bytes'] for r in rows)
 shots=[r for r in rows if r['raw_bytes']]
 if run['capture']:
  need(len(shots)==len(rows) and len(shots)==stop['shot_count'],'One recorded raw frame per VSync')
  need((work/'frames.raw').stat().st_size==expectedbytes==stop['raw_bytes'],'Exact closed raw byte count')
  need(all(b['raw_offset']==a['raw_offset']+a['raw_bytes'] for a,b in zip(shots,shots[1:])),'Contiguous raw offsets')
  need(len({(r['width'],r['height'],r['bpp']) for r in shots})==1,'Stable raw format')
 else:need(not shots and expectedbytes==0 and stop['shot_count']==0,'OFF captured no frames')
 size=(work/'game-audio.f32le').stat().st_size;need(size%8==0 and size>=marks[-1]['bytes'],'Closed PCM includes last mark')
 terminal=run['returncode']==0 and not run['timed_out'] and stop['code']==0 and run['inputs_unchanged'] and run['sources_unchanged']
 m.update(media_label=run['media_label'],capture=run['capture'],terminal_passed=terminal,source_pcm_total_sample_frames=size//8,raw_frame_count=len(shots),raw_bytes=expectedbytes,events=read_jsonl(work/'events.jsonl'),natural_speed_and_coarse_clock_passed=terminal and m['clock_gates_passed'])
 (work/'clock-analysis.json').write_text(json.dumps(m,indent=2)+'\n')
 print(json.dumps({k:v for k,v in m.items() if k not in ['events','five_second_guest_windows']},indent=2));return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();analyze(a.run)
