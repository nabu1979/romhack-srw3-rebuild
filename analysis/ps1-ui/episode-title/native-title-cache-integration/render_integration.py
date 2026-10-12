#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Encode one analyzed native integration run without modifying its evidence.

Adapted from fade-control/public/render_av.py. The only clock used for picture
durations is the same run's observed SDL PCM file offset; no VSync rate is
assumed. Every output is new and confined to a dedicated directory in that run.
This program does not start an emulator, repair a run, or rerun its analyzer.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parent / 'private'
RATE = 44100
FRAME_BYTES = 8
CALLBACK_FRAMES = 441


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value):
    with Path(path).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2,
                                allow_nan=False) + '\n')


def one(rows, kind):
    matches = [row for row in rows if row['kind'] == kind]
    need(len(matches) == 1, 'Exactly one event: ' + kind)
    return matches[0]


class Evidence:
    """Remember every input read and reject mutation before declaring PASS."""
    def __init__(self):
        self.hashes = {}

    def pin(self, path, expected=None):
        path = Path(path).resolve(strict=True)
        need(path.is_file(), 'Regular evidence file: ' + str(path))
        digest = sha(path)
        if expected is not None:
            need(digest == expected, 'Evidence hash mismatch: ' + str(path))
        if path in self.hashes:
            need(digest == self.hashes[path], 'Evidence changed: ' + str(path))
        self.hashes[path] = digest
        return digest

    def unchanged(self):
        for path, digest in self.hashes.items():
            need(sha(path) == digest, 'Input changed during rendering: ' + str(path))


def local_file(directory, name):
    path = directory / name
    need(path.resolve(strict=True).parent == directory,
         'Evidence must be directly in the selected run: ' + name)
    need(not path.is_symlink(), 'No symlink capture/evidence: ' + name)
    return path


def pcm_metrics(path, start, end):
    need(0 <= start < end, 'Nonempty PCM sample interval')
    count = nonzero = 0
    square_sum = peak = 0.0
    remaining = (end - start) * FRAME_BYTES
    with path.open('rb') as stream:
        stream.seek(start * FRAME_BYTES)
        while remaining:
            block = stream.read(min(remaining, FRAME_BYTES * 262144))
            need(block and len(block) % FRAME_BYTES == 0, 'Complete stereo PCM frames')
            samples = np.frombuffer(block, dtype='<f4')
            need(np.isfinite(samples).all(), 'Finite actual PCM samples')
            samples64 = samples.astype('f8')
            square_sum += float(np.dot(samples64, samples64))
            peak = max(peak, float(np.max(np.abs(samples64))))
            nonzero += int(np.count_nonzero(samples))
            count += len(samples)
            remaining -= len(block)
    rms = math.sqrt(square_sum / count)
    need(nonzero > 10000 and peak > .005 and rms > 0,
         'Actual non-silent game PCM, without substituted or generated music')
    return {'input_format': 'f32le', 'sample_rate': RATE, 'channels': 2,
            'sample_frames': count // 2, 'duration_seconds': (end - start) / RATE,
            'finite': True, 'peak': peak, 'rms': rms, 'nonzero_samples': nonzero}


def capture(directory, name, evidence, total):
    meta_path = local_file(directory, name + '.json')
    pixels_path = local_file(directory, name + '.pixels')
    meta_sha = evidence.pin(meta_path)
    pixels_sha = evidence.pin(pixels_path)
    meta = read_json(meta_path)
    need((meta['width'], meta['height']) == (320, 232), 'Original 320x232 image')
    need(meta['bpp'] in (0, 1), 'RGB555 or RGB24 screenshot')
    expected_bytes = 320 * 232 * (2 if meta['bpp'] == 0 else 3)
    need(pixels_path.stat().st_size == expected_bytes, 'Complete screenshot pixels')
    before, after = meta['audio_before'], meta['audio_after']
    for mark in (before, after):
        need(type(mark['sample_frame']) is int and type(mark['bytes']) is int,
             'Integer PCM sample offsets')
        need(0 <= mark['sample_frame'] <= total
             and mark['bytes'] == mark['sample_frame'] * FRAME_BYTES,
             'Observed PCM offset inside the same source stream')
        need(mark['sample_frame'] % CALLBACK_FRAMES == 0,
             'Observed offsets align to the negotiated441-frame callback period')
        need(type(mark['host_monotonic_ns']) is int and mark['host_monotonic_ns'] >= 0,
             'Nonnegative monotonic bracket timestamp')
    need(before['sample_frame'] <= after['sample_frame']
         and before['host_monotonic_ns'] <= after['host_monotonic_ns'],
         'Screenshot bracket order')
    return {'stem': name, 'vsync': meta['frame'],
            'sample_frame': before['sample_frame'],
            'after_sample_frame': after['sample_frame'],
            'host_ns': before['host_monotonic_ns'],
            'after_host_ns': after['host_monotonic_ns'],
            'bracket_ns': after['host_monotonic_ns'] - before['host_monotonic_ns'],
            'pixels_sha256': pixels_sha, 'metadata_sha256': meta_sha,
            'bpp': meta['bpp'], 'state': meta['state']}


def rgb(directory, frame):
    raw = (directory / (frame['stem'] + '.pixels')).read_bytes()
    if frame['bpp'] == 0:
        values = np.frombuffer(raw, dtype='<u2').reshape(232, 320)
        return np.stack([((values >> shift) & 31) * 255 // 31
                         for shift in (0, 5, 10)], axis=2).astype('u1')
    return np.frombuffer(raw, dtype='u1').reshape(232, 320, 3)


def identical_pixels(directory, left, right):
    return (left['bpp'] == right['bpp']
            and left['pixels_sha256'] == right['pixels_sha256']
            and (directory / (left['stem'] + '.pixels')).read_bytes()
            == (directory / (right['stem'] + '.pixels')).read_bytes())


def capture_identity(frame):
    return {key: frame[key] for key in ('stem', 'vsync', 'sample_frame',
                                       'pixels_sha256', 'metadata_sha256')}


def validate(directory, analysis, evidence):
    run_path = local_file(directory, 'run.json')
    event_path = local_file(directory, 'events.jsonl')
    run = read_json(run_path)
    need(run['schema'] == 'srw3-native-title-cache-run-v1'
         and run['mode'] == 'candidate', 'Native integration candidate B only')
    revision = run['revision']
    need(type(revision) is int and 1 <= revision <= 5
         and directory.name == 'candidate-%02d' % revision,
         'Bounded matching candidate run revision')
    need(run['returncode'] == 0 and run['timed_out'] is False
         and run['emulator_launch_count'] == 1 and not run['launch_error'],
         'One completed successful natural boot')
    need(run['inputs_unchanged'] is True and run['source_freeze_unchanged'] is True
         and run['card_copies_unchanged'] == {'1': True, '2': True},
         'Frozen inputs, sources and card copies unchanged')
    need(run['host_display_writes'] == run['host_cache_code_or_data_writes']
         == run['pc_or_gpr_writes'] == 0 and run['snapshot_restore'] is False,
         'Zero host display/cache/register writes and no state restore')
    need(run['audio_format'] == 'f32le stereo 44100', 'Source PCM format contract')
    evidence.pin(run_path)
    evidence.pin(event_path)
    evidence.pin(analysis)
    report = read_json(analysis)
    need(report['schema'] == 'srw3-native-title-cache-integration-runtime-v1'
         and report['passed'] is True, 'Passing native integration analyzer required')
    candidate = report['candidate']
    evidence.pin(run_path, candidate['run_sha256'])
    evidence.pin(event_path, candidate['events_sha256'])
    evidence.pin(HERE / 'analyze_integration.py', report['analyzer_source_sha256'])
    equivalence = report['equivalence']
    need(equivalence['decode_count'] == 12 and equivalence['decode_bytes'] == 277353
         and equivalence['decode_bytes_equal'] is True,
         'Analyzer verified all twelve complete decoded byte strings')
    native = report['native']
    need(native['host_display_write_bytes'] == 0 and native['job_patch_bytes'] == 2
         and native['native_permanent_patch'] is True
         and native['native_exe_verified'] is True
         and native['native_job_verified'] is True,
         'Analyzer native media and zero host display-write gates')

    frozen = (PRIVATE / ('frozen-%02d' % revision)).resolve(strict=True)
    need(frozen.parent == PRIVATE.resolve(strict=True), 'Dedicated frozen source directory')
    freeze_path = frozen / 'freeze.json'
    evidence.pin(freeze_path, candidate['freeze_sha256'])
    freeze = read_json(freeze_path)
    need(freeze['schema'] == 'srw3-native-title-cache-freeze-v1'
         and freeze['revision'] == revision, 'Matching native source freeze')
    need(freeze['host_display_writes'] == freeze['host_cache_writes'] == 0,
         'Read-only observer freeze')
    need(run['input_sha256'] == run['after_sha256'] == freeze['input_sha256'],
         'The run used exactly the frozen media, source and reference inputs')
    paths = {name: Path(path) for name, path in freeze['paths'].items()}
    need(set(paths) == set(freeze['input_sha256']), 'Complete protected input inventory')
    for name, path in paths.items():
        evidence.pin(path, freeze['input_sha256'][name])
    source_hashes = freeze['frozen_source_sha256']
    need(source_hashes == run['frozen_source_sha256'] == candidate['frozen_source_sha256'],
         'Analyzer and run name identical frozen source hashes')
    for name, digest in source_hashes.items():
        need(Path(name).name == name, 'Frozen source is a direct child')
        evidence.pin(local_file(frozen, name), digest)
    for name, digest in freeze['run_setup_sha256'].items():
        path = directory / name
        need(path.resolve(strict=True).is_relative_to(directory), 'Contained run setup file')
        evidence.pin(path, digest)
    evidence.pin(paths['build'], candidate['build_sha256'])
    evidence.pin(frozen / 'native-build.json', candidate['build_sha256'])
    build = read_json(paths['build'])
    need(build['schema'] == 'srw3-native-title-cache-integration-build-v1'
         and build['inputs_unchanged'] is True and build['all_iso_records_unchanged'] is True
         and build['gates']['media_integrity_pass'] is True
         and build['disc_verification']['all_sector_comparison_passed'] is True
         and build['disc_verification']['all_undeclared_bytes_identical'] is True,
         'Frozen complete native media build and sector verification')
    for name in ('exe', 'disc', 'cue'):
        need(paths['candidate_' + name].resolve() == Path(build['candidate'][name]).resolve(),
             'Run uses built native ' + name)
        evidence.pin(paths['candidate_' + name], build['candidate']['sha256'][name])
    need(len(build['english_job_patches']) == 2
         and all(p['before'] == 0xc3 and p['after'] == 0xc4
                 for p in build['english_job_patches']), 'Two native C3-to-C4 job bytes')
    evidence.pin(paths['job'], build['job_sha256'])
    for expected, loaded in [('expected-exe.payload', 'loaded-exe.payload'),
                             ('expected-job.bin', 'loaded-job.bin')]:
        digest = evidence.pin(local_file(directory, expected))
        evidence.pin(local_file(directory, loaded), digest)
    need((directory / 'expected-exe.payload').read_bytes()
         == paths['candidate_exe'].read_bytes()[2048:], 'Whole naturally loaded native EXE')
    evidence.pin(directory / 'expected-job.bin', build['job_sha256'])
    reference = paths['reference_run'].resolve(strict=True).parent
    need(reference == HERE.parents[1] / 'index-cache-native/private/candidate-07',
         'Immutable cache07 reference A')
    decode_names = ['decode-%02d.bin' % i for i in range(1, 13)]
    need(sorted(p.name for p in directory.glob('decode-*.bin')) == decode_names
         and sorted(p.name for p in reference.glob('decode-*.bin')) == decode_names,
         'Exactly twelve native decoder outputs in both runs')
    decode_bytes = 0
    decode_hashes = {}
    for name in decode_names:
        expected = evidence.pin(local_file(reference, name))
        decode_hashes[name] = evidence.pin(local_file(directory, name), expected)
        need((directory / name).read_bytes() == (reference / name).read_bytes(),
             'Every decoded byte equals immutable A: ' + name)
        decode_bytes += (directory / name).stat().st_size
    need(decode_bytes == 277353, 'All 277353 decoded bytes reverified before encoding')

    rows = [json.loads(line) for line in event_path.read_text().splitlines() if line.strip()]
    need(not any(row['kind'] == 'observer_error' for row in rows), 'No observer error')
    complete = one(rows, 'complete')
    need(rows[-1] == complete
         and complete['reason'] == 'first map-loop setup plus one VSync'
         and complete['native_exe_verified'] is True
         and complete['native_job_verified'] is True
         and complete.get('pending_placement') is None,
         'Native full-media completion at the requested boundary')
    need(all(complete[key] == 0 for key in ('injected_write_bytes',
             'fade_word_write_operations', 'fade_byte_write_operations',
             'fade_changed_byte_operations')), 'Completion confirms zero host display stores')
    english = one(rows, 'english_native_job_verified')
    need(english['host_write_bytes'] == english['geometry_changed_bytes'] == 0
         and english['job_changed_bytes'] == 2, 'Native English visibility job verification')
    loop = one(rows, 'first_map_loop_setup')
    need(complete['frame'] == loop['frame'] + 1, 'One observed VSync after map setup')
    placements = [row for row in rows if row['kind'] == 'placement_committed']
    need(len(placements) == 25 and all(row['actual'] == row['value'] for row in placements),
         'All twenty-five placements committed')
    return run, rows, complete, decode_hashes


def render(run, analysis=None, output_label='av-integration-01'):
    directory = Path(run).resolve(strict=True)
    need(directory.parent == PRIVATE.resolve(strict=True)
         and re.fullmatch(r'candidate-\d{2}', directory.name),
         'Select a dedicated private native integration candidate run')
    need(re.fullmatch(r'av-integration-\d{2}', output_label), 'Bounded output directory label')
    output = directory / output_label
    need(not output.exists() and not output.is_symlink(), 'Fresh output directory only')
    evidence = Evidence()
    evidence.pin(Path(__file__))
    analysis = Path(analysis).resolve(strict=True) if analysis else directory / 'analysis.json'
    manifest, rows, complete, decode_hashes = validate(directory, analysis, evidence)
    log_path = local_file(directory, 'runtime.log')
    evidence.pin(log_path)
    log = log_path.read_text(errors='replace')
    need('format=F32LE channels=2 freq=44100' in log
         and 'Audio: driver disk, 44100 Hz, 441 frames per period' in log,
         'Actual SDL negotiation: F32LE stereo 44100, 441-frame callback period')
    pcm_path = local_file(directory, 'game-audio.f32le')
    source_pcm_sha = evidence.pin(pcm_path)
    pcm_bytes = pcm_path.stat().st_size
    need(pcm_bytes > 0 and pcm_bytes % FRAME_BYTES == 0, 'Complete source stereo PCM')
    total = pcm_bytes // FRAME_BYTES
    need(total % CALLBACK_FRAMES == 0, 'Complete observed SDL callback periods')
    full_metrics = pcm_metrics(pcm_path, 0, total)
    names = sorted(p.stem for p in directory.glob('continuous-*.pixels'))
    need(len(names) > 500 and all(re.fullmatch(r'continuous-\d{5}', n) for n in names),
         'Full continuous capture window, not a selection of screenshots')
    frames = [capture(directory, name, evidence, total) for name in names]
    need(frames[0]['vsync'] == 9000, 'Continuous briefing capture starts at observed VSync9000')
    for index, frame in enumerate(frames):
        need(frame['vsync'] == int(frame['stem'].split('-')[1]), 'Capture name/frame identity')
        if index:
            prior = frames[index - 1]
            need(frame['vsync'] == prior['vsync'] + 2, 'No missing continuous capture')
            need(frame['sample_frame'] >= prior['sample_frame']
                 and frame['host_ns'] >= prior['after_host_ns'], 'Nondecreasing observed PCM order')
            if frame['sample_frame'] == prior['sample_frame']:
                need(identical_pixels(directory, prior, frame),
                     'Equal-PCM neighboring captures must have exactly identical raw pixels')
    final = capture(directory, 'final', evidence, total)
    need(final['vsync'] == complete['frame']
         and 0 <= final['vsync'] - frames[-1]['vsync'] <= 1,
         'Continuous capture reaches the actual final boundary')
    need(final['host_ns'] >= frames[-1]['after_host_ns']
         and final['sample_frame'] >= frames[-1]['sample_frame'], 'Final capture clock order')
    source_frames = [dict(frame) for frame in frames] + [dict(final)]
    final_added = final['sample_frame'] > frames[-1]['sample_frame']
    final_handling = {'capture': capture_identity(final), 'encoded_separately': final_added}
    if final_added:
        frames.append(final)
    else:
        need(identical_pixels(directory, frames[-1], final),
             'Equal-clock final capture must not hide a different picture')
        final_handling.update(retained_capture=capture_identity(frames[-1]),
                              reason='Same PCM offset and exactly identical raw pixels')
    start, end = frames[0]['sample_frame'], total
    need(end > frames[-1]['sample_frame']
         and (end - frames[-1]['sample_frame']) / RATE < .5,
         'Source audio closes after final image with a bounded actual hold')
    landmarks = {name: capture(directory, name, evidence, total)
                 for name in ('background-entry', 'before-title', 'title-return',
                              'event-call', 'event-return', 'loop-setup')}
    need(frames[0]['vsync'] < landmarks['background-entry']['vsync']
         <= landmarks['before-title']['vsync'] < landmarks['title-return']['vsync']
         <= landmarks['event-call']['vsync'] <= landmarks['event-return']['vsync']
         <= landmarks['loop-setup']['vsync'] < complete['frame'],
         'Continuous briefing, map/title, placements and first-loop coverage')
    landmark_samples = [f['sample_frame'] for f in landmarks.values()]
    need(start <= landmark_samples[0]
         and landmark_samples == sorted(landmark_samples)
         and landmark_samples[-1] <= final['sample_frame'] < end,
         'Landmark PCM times remain ordered inside the uninterrupted source interval')
    title_frames = [f for f in frames if landmarks['before-title']['vsync']
                    < f['vsync'] < landmarks['title-return']['vsync']]
    need(title_frames and all(f['state']['map'] == 1
         and f['state']['map_flags'] & 1
         and f['state']['overlay_enable0'] == f['state']['overlay_enable1'] == 0
         for f in title_frames), 'Native title interval retains the first map background')
    # Sampling-gap, clock, coverage and state checks above used every raw capture.
    # Equal-clock identical pictures span no PCM time, so one encoded picture can
    # represent them without removing time or inventing a duration for a zero span.
    encoded_frames, coalesced = [], []
    for frame in frames:
        if encoded_frames and frame['sample_frame'] == encoded_frames[-1]['sample_frame']:
            retained = encoded_frames[-1]
            need(identical_pixels(directory, retained, frame),
                 'Coalescing requires exact raw-pixel equality at the same PCM offset')
            coalesced.append({'retained_capture': capture_identity(retained),
                              'coalesced_capture': capture_identity(frame),
                              'sample_frame': frame['sample_frame'],
                              'omitted_sample_frames': 0})
        else:
            encoded_frames.append(frame)
    frames = encoded_frames
    need(all(a['sample_frame'] < b['sample_frame'] for a, b in zip(frames, frames[1:])),
         'Strictly positive durations after exact equal-PCM duplicate coalescing')
    clip_metrics = pcm_metrics(pcm_path, start, end)
    ffmpeg = Path(shutil.which('ffmpeg') or '')
    ffprobe = Path(shutil.which('ffprobe') or '')
    need(ffmpeg.is_file() and ffprobe.is_file(), 'Existing ffmpeg and ffprobe required')
    ffmpeg_sha, ffprobe_sha = evidence.pin(ffmpeg), evidence.pin(ffprobe)
    evidence.unchanged()

    # No output directory or encoder process exists until all preceding gates pass.
    output.mkdir(exist_ok=False)
    process_env = os.environ.copy()
    process_env.pop('FFREPORT', None)
    process_env['TMPDIR'] = str(output)
    concat = ['ffconcat version 1.0']
    for index, frame in enumerate(frames):
        frame['image'] = '%05d.png' % index
        following = frames[index + 1]['sample_frame'] if index + 1 < len(frames) else end
        frame['duration_sample_frames'] = following - frame['sample_frame']
        with (output / frame['image']).open('xb') as stream:
            Image.fromarray(rgb(directory, frame)).save(stream, format='PNG')
        # Each observed offset was verified to be a multiple of441 samples.
        # 100Hz is therefore an exact PCM callback tick, not an assumed VSync rate.
        concat += ["file '" + frame['image'] + "'", 'option framerate 100',
                   'duration %.12f' % (frame['duration_sample_frames'] / RATE)]
    concat += ["file '" + frames[-1]['image'] + "'", 'option framerate 100']
    with (output / 'frames.ffconcat').open('x') as stream:
        stream.write('\n'.join(concat) + '\n')
    write_json(output / 'frame-audio-timeline.json', frames)
    write_json(output / 'source-capture-timeline.json', source_frames)
    write_json(output / 'coalesced-captures.json',
               {'continuous_captures': coalesced, 'final_capture_handling': final_handling})
    clip = output / 'clip.f32le'
    with pcm_path.open('rb') as source, clip.open('xb') as target:
        source.seek(start * FRAME_BYTES)
        remaining = (end - start) * FRAME_BYTES
        while remaining:
            block = source.read(min(remaining, 1024 * 1024))
            need(block, 'Source PCM must not truncate during copy')
            target.write(block)
            remaining -= len(block)
    need(clip.stat().st_size == (end - start) * FRAME_BYTES, 'Exact source interval copied')
    movie = output / 'briefing-map-japanese-title-placements-native-game-audio.mp4'
    command = [str(ffmpeg), '-nostdin', '-hide_banner', '-loglevel', 'warning', '-n',
               '-f', 'concat', '-safe', '0', '-i', str(output / 'frames.ffconcat'),
               '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', str(clip),
               '-map', '0:v:0', '-map', '1:a:0', '-vf', 'scale=960:696:flags=neighbor',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-bf', '0',
               '-pix_fmt', 'yuv420p', '-fps_mode', 'vfr', '-level:v', '4.2',
               '-enc_time_base', '1:44100',
               '-video_track_timescale', str(RATE), '-c:a', 'aac', '-b:a', '192k',
               '-movflags', '+faststart', str(movie)]
    with (output / 'av-encode.log').open('xb') as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=600, cwd=output, env=process_env)
    probe_command = [str(ffprobe), '-v', 'error', '-show_streams', '-show_format',
                     '-of', 'json', str(movie)]
    probe = json.loads(subprocess.check_output(probe_command, timeout=60,
                                              cwd=output, env=process_env))
    write_json(output / 'ffprobe.json', probe)
    videos = [s for s in probe['streams'] if s['codec_type'] == 'video']
    audios = [s for s in probe['streams'] if s['codec_type'] == 'audio']
    need(len(probe['streams']) == 2 and len(videos) == len(audios) == 1, 'Exactly one AV pair')
    video, audio = videos[0], audios[0]
    need(video['codec_name'] == 'h264' and (video['width'], video['height']) == (960, 696)
         and video['pix_fmt'] == 'yuv420p', 'Expected native-pixel-scaled video stream')
    need(audio['codec_name'] == 'aac' and int(audio['sample_rate']) == RATE
         and audio['channels'] == 2, 'Actual game audio encoded as stereo44100 AAC')
    duration = (end - start) / RATE
    vd, ad = float(video['duration']), float(audio['duration'])
    need(all(math.isfinite(v) and v > 0 for v in (duration, vd, ad)), 'Finite AV durations')
    need(abs(vd - ad) < .05 and abs(vd - duration) < .05 and abs(ad - duration) < .05,
         'Video, audio and observed PCM interval agree within 50ms')
    packet_command = [str(ffprobe), '-v', 'error', '-select_streams', 'v:0',
                      '-show_packets', '-show_entries', 'packet=pts_time',
                      '-of', 'json', str(movie)]
    packets = json.loads(subprocess.check_output(packet_command, timeout=60,
                                                cwd=output, env=process_env))
    write_json(output / 'ffprobe-video-packets.json', packets)
    pts = [float(packet['pts_time']) for packet in packets['packets']]
    intended = [(frame['sample_frame'] - start) / RATE for frame in frames] + [duration]
    need(len(pts) == len(intended), 'Every actual image and terminal hold marker encoded once')
    timestamp_error = max(abs(a - b) for a, b in zip(pts, intended))
    need(timestamp_error <= 1 / RATE + .000001,
         'Encoded presentation timestamps follow observed PCM offsets within one sample tick')
    decode_command = [str(ffmpeg), '-nostdin', '-hide_banner', '-v', 'error', '-xerror',
                      '-err_detect', 'explode', '-i', str(movie), '-map', '0:v:0',
                      '-map', '0:a:0', '-f', 'null', '-']
    with (output / 'av-decode.log').open('xb') as log:
        subprocess.run(decode_command, stdout=subprocess.DEVNULL, stderr=log,
                       check=True, timeout=180, cwd=output, env=process_env)
    need((output / 'av-decode.log').stat().st_size == 0, 'Full AV decode without errors')
    evidence.unchanged()
    steps = [b['sample_frame'] - a['sample_frame'] for a, b in zip(frames, frames[1:])]
    report = {
        'schema': 'srw3-native-title-cache-integration-av-v1', 'result': 'PASS', 'passed': True,
        'video': movie.name, 'sha256': sha(movie), 'source_run': str(directory),
        'source_run_sha256': sha(directory / 'run.json'),
        'source_events_sha256': sha(directory / 'events.jsonl'),
        'source_analysis_sha256': sha(analysis), 'source_pcm_sha256': source_pcm_sha,
        'source_frozen_sha256': manifest['frozen_source_sha256'],
        'renderer_source_sha256': sha(Path(__file__)),
        'continuous_capture_count': len(names), 'original_continuous_capture_count': len(names),
        'source_capture_count_including_final': len(source_frames),
        'coalesced_continuous_capture_count': len(coalesced),
        'encoded_continuous_capture_count': len(frames) - int(final_added),
        'encoded_capture_count': len(frames), 'coalesced_captures': coalesced,
        'final_capture_handling': final_handling,
        'source_capture_timeline': 'source-capture-timeline.json',
        'first_vsync': frames[0]['vsync'], 'last_vsync': final['vsync'],
        'sample_start': start, 'sample_end_exclusive': end,
        'pcm_duration_seconds': duration, 'video_duration_seconds': vd,
        'audio_duration_seconds': ad, 'video_audio_duration_difference_seconds': vd - ad,
        'source_pcm': full_metrics,
        'audio': dict(clip_metrics, source='Same-run SDL disk output, Redux SPU/CD mix',
                      codec=audio['codec_name'], synthesized_or_added_music=False,
                      clip_sha256=sha(clip), sample_exact_pcm_equivalence_claim=False),
        'timing': {
            'method': 'VFR durations from successive fflush-bracketed actual PCM byte offsets',
            'assumed_vsync_hz': None, 'continuous_capture_stride_vsyncs': 2,
            'demuxer_tick_sample_frames': CALLBACK_FRAMES, 'backend_period_sample_frames': 441,
            'backend_period_seconds': .01, 'sample_offset_step_min': min(steps),
            'sample_offset_step_max': max(steps),
            'max_encoded_pts_error_seconds': timestamp_error,
            'max_screenshot_bracket_seconds': max(f['bracket_ns'] for f in source_frames) / 1e9,
            'max_screenshot_bracket_samples': max(f['after_sample_frame'] - f['sample_frame']
                                                  for f in source_frames),
            'observed_host_interval_seconds': (frames[-1]['host_ns'] - frames[0]['host_ns']) / 1e9,
            'observed_pcm_interval_seconds': (frames[-1]['sample_frame'] - start) / RATE,
            'last_frame_hold_seconds': (end - frames[-1]['sample_frame']) / RATE,
            'accuracy_limit': 'Output-clock alignment has 10ms callback granularity and the '
                              'measured screenshot brackets. Guest-to-mixer latency and host '
                              'scheduling are not strictly bounded. AAC is lossy; no '
                              'sample-exact game-event sync or cross-run PCM equivalence is claimed.'},
        'presentation': {'sequence': 'briefing -> Japanese title on map -> placements',
                         'source_dimensions': [320, 232], 'output_dimensions': [960, 696],
                         'scale': '3x nearest neighbor', 'cuts_within_clip': 0,
                         'coalesced_zero_duration_identical_captures': len(coalesced),
                         'omitted_pcm_sample_frames': 0,
                         'synthetic_or_interpolated_frames': False, 'vfr': True,
                         'last_capture_repeated_once_to_encode_its_hold_duration': True},
        'all_long_black_frames_retained': True, 'native_permanent_patch': True,
        'host_display_writes': 0, 'host_display_write_bytes': 0, 'job_patch_bytes': 2,
        'ram_sprite_geometry_write_bytes': 0, 'runtime_fade_instruction_patch': False,
        'all_12_decoded_bytes_verified': True, 'decode_bytes': 277353,
        'decoded_sha256': decode_hashes, 'native_full_media_verified': True,
        'original_inputs_unchanged': True, 'all_source_evidence_unchanged': True,
        'decode_validation': 'ffmpeg full video and audio decode exited0 with empty error log',
        'ffmpeg_sha256': ffmpeg_sha, 'ffprobe_sha256': ffprobe_sha,
        'command': command, 'probe_command': probe_command, 'decode_command': decode_command,
        'landmarks': {name: {'vsync': f['vsync'], 'sample_frame': f['sample_frame'],
                             'pixels_sha256': f['pixels_sha256']} for name, f in landmarks.items()}}
    write_json(output / 'source-evidence-sha256.json',
               {str(path): digest for path, digest in evidence.hashes.items()})
    # This is the last file written; failures never leave a misleading PASS report.
    write_json(output / 'av-validation.json', report)
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--analysis', type=Path)
    parser.add_argument('--output-label', default='av-integration-01')
    render(**vars(parser.parse_args()))
