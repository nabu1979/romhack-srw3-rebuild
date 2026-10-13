#!/usr/bin/env python3
"""Audit encoded presentation timestamps; does not infer guest performance."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import subprocess


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(metadata, frames, digest, size):
    video = [s for s in metadata['streams'] if s['codec_type'] == 'video']
    audio = [s for s in metadata['streams'] if s['codec_type'] == 'audio']
    require(len(video) == len(audio) == 1, 'expected one video and one audio stream')
    timestamps = [float(f['best_effort_timestamp_time']) for f in frames]
    require(len(timestamps) >= 2, 'need at least two frames')
    deltas = [(b-a)*1000 for a,b in zip(timestamps, timestamps[1:])]
    require(all(d > 0 for d in deltas), 'non-increasing presentation timestamps')
    hist = collections.Counter(round(d, 3) for d in deltas)
    keys = ('codec_name','width','height','r_frame_rate','avg_frame_rate','time_base','duration','nb_frames')
    return {
        'schema': 'encoded-video-pacing-audit-v1', 'sha256': digest, 'bytes': size,
        'video': {k: video[0].get(k) for k in keys},
        'audio': {k: audio[0].get(k) for k in ('codec_name','sample_rate','channels','duration')},
        'frame_count': len(timestamps), 'first_pts_seconds': timestamps[0],
        'last_pts_seconds': timestamps[-1],
        'interval_ms_histogram': {str(k): hist[k] for k in sorted(hist)},
        'strictly_increasing_pts': True,
        'scope': 'Encoded video timestamps only. Nominal r_frame_rate is not measured game fps.'
    }


def audit(path):
    probe = subprocess.run(['ffprobe','-v','error','-show_streams','-of','json',str(path)], check=True, capture_output=True, text=True)
    frames = subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)], check=True, capture_output=True, text=True)
    return summarize(json.loads(probe.stdout), json.loads(frames.stdout)['frames'], hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(audit(args.video), ensure_ascii=False, indent=2)+'\n')
