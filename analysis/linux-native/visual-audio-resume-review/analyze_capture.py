#!/usr/bin/env python3
"""Offline measurement of normal SDL device PCM; no game or guest-state reads."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / 'private/owned-visual-audio-v1'
RATE = 44100

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(x):
    return {'frames':len(x),'nonzero_stereo_frames':int(np.any(x != 0,axis=1).sum()),
            'rms_int16':float(np.sqrt(np.mean(x.astype(np.float64)**2))) if len(x) else 0,
            'peak_abs_int16':int(np.abs(x.astype(np.int32)).max()) if len(x) else 0,
            'full_scale_samples':int(((x==32767)|(x==-32768)).sum())}
def runs(mask):
    d=np.diff(np.r_[False,mask,False].astype(np.int8))
    return [(int(a),int(b)) for a,b in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1))]
def bracket(m): return [m['previous_poll'][1]//4,m['pcm_bytes_at_observation']//4]
def analyze(name):
    d=CAPTURE/name; r=json.loads((d/'result.json').read_text()); p=d/'host-output-s16-stereo.raw'
    assert r['success'] and r['pcm_sha256']==digest(p) and p.stat().st_size%4==0
    x=np.fromfile(p,dtype='<i2').reshape(-1,2); zero=np.all(x==0,axis=1)
    out={'pcm_bytes':p.stat().st_size,'pcm_sha256':digest(p),'duration_seconds':len(x)/RATE,
         'lifecycle_counts':r['scope'],'wait_applications':r['wait_applications'],
         'publications':r['publications'],'commit_completions':r['commit_completions'],
         'exit_code':r['exit_code'],'disk_driver_confirmed':r['disk_driver_confirmed'],
         'protected_inputs_unchanged':r['protected_inputs_unchanged'],
         'quit_ack':r['quit_ack'],'whole_capture':stats(x),
         'zero_runs':[{'begin_frame':a,'end_frame_exclusive':b,'duration_seconds':(b-a)/RATE} for a,b in runs(zero)]}
    c=next(m for m in r['markers'] if m['name']=='commit_complete'); lo,hi=bracket(c)
    out['commit_marker_file_position_bracket_frames']=[lo,hi]
    out['post_commit_20s_from_upper_marker']=stats(x[hi:hi+20*RATE]); assert len(x[hi:hi+20*RATE])==20*RATE
    if r['square']:
        b=next(m for m in r['markers'] if m['name']=='scope_1_0_0'); blo,bhi=bracket(b)
        out['begin_marker_file_position_bracket_frames']=[blo,bhi]
        out['conservative_hidden_interior_frames']=[bhi,lo]
        out['conservative_hidden_interior']=stats(x[bhi:lo]); assert not np.any(x[bhi:lo])
        first=hi+int(np.flatnonzero(~zero[hi:])[0]);out['first_nonzero_after_end_frame']=first
        out['resume_delay_from_marker_bracket_seconds']=[(first-hi)/RATE,(first-lo)/RATE]
        out['all_remaining_after_resume']=stats(x[first:]); assert not zero[first:].any()
    return out

def main():
    protected=json.loads((CAPTURE/'protected-inputs.json').read_text())
    assert all(digest(ROOT/p)==h for p,h in protected.items())
    out={'schema':'srw-visual-audio-measurements-v1','date':'2026-10-18',
      'format':{'sample_rate_hz_assumed':RATE,'channels':2,'sample_encoding':'signed 16-bit little-endian','bytes_per_stereo_frame':4,
      'basis':'Runtime defaults request 44100 Hz S16SYS stereo with 1024 frames; no binary-dir settings.toml exists; little-endian host; installed SDL disk driver confirmed by each run log. Device have.freq was not independently queried.'},
      'alignment':'Observed log/poll file positions, with callback and file buffering uncertainty; these are not exact guest event or physical-device timestamps.',
      'listened':False,'new_guest_logging':False,'internal_spu_reads':False,
      'normal':analyze('normal001'),'square':analyze('square001'),
      'protected_input_count':len(protected),'all_protected_inputs_unchanged':True,
      'limits':['One fixed synthetic RNG exchange per mode.','Normal end only; cancellation source-reviewed, not dynamically captured.',
      'Nonzero resumed output does not identify its BGM/voice content or prove retained CD input freshness.','No physical-device or listening validation.']}
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
