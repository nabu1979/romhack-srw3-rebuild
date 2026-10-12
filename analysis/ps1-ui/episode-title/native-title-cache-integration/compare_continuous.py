# SPDX-License-Identifier: MIT
"""Compare every admitted continuous A/B capture; output aggregate facts only.

No per-frame rows, raw pixels, crops, or exclusion masks enter the report.
Normal Python and Python -O produce the same deterministic JSON.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIVATE = HERE.parent / "private"
REFERENCE = ROOT / "episode-title/index-cache-native/private/candidate-07"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def interval_audio(directory):
    """The same observed capture9000-to-PCM-EOF interval in each source run."""
    metadata_path = directory / "continuous-09000.json"
    metadata_sha = digest(metadata_path)
    start = json.loads(metadata_path.read_text())["audio_before"]["sample_frame"]
    pcm_path = directory / "game-audio.f32le"
    source_sha = digest(pcm_path)
    byte_count = pcm_path.stat().st_size
    need(byte_count > 0 and byte_count % 8 == 0, "Whole stereo source PCM")
    end = byte_count // 8
    need(type(start) is int and 0 <= start < end, "Observed9000 capture PCM interval")
    with pcm_path.open("rb") as source:
        source.seek(start * 8)
        raw = source.read()
    need(len(raw) == (end - start) * 8, "Exact observed PCM interval through EOF")
    samples = np.frombuffer(raw, dtype="<f4")
    need(np.isfinite(samples).all(), "Finite actual interval samples")
    rms = float(np.sqrt(np.mean(samples.astype("f8") ** 2)))
    need(rms > 0, "Non-silent actual interval")
    need(digest(pcm_path) == source_sha and digest(metadata_path) == metadata_sha,
         "PCM and interval boundary source unchanged")
    return {"sample_start": start, "sample_end_exclusive": end,
            "stereo_sample_frames": end - start, "individual_channel_samples": len(samples),
            "sha256": hashlib.sha256(raw).hexdigest(), "rms": rms}


def compare(run):
    run = Path(run).resolve()
    need(run.parent == PRIVATE.resolve() and run.name.startswith("candidate-"), "Dedicated candidate run")
    analysis = json.loads((run / "analysis.json").read_text())
    need(analysis["schema"] == "srw3-native-title-cache-integration-runtime-v1" and analysis["passed"] is True,
         "Completed finite runtime analysis")
    for directory, key in ((REFERENCE, "reference"), (run, "candidate")):
        need(digest(directory / "events.jsonl") == analysis[key]["events_sha256"] and
             digest(directory / "run.json") == analysis[key]["run_sha256"], "Analysis-bound completed run")
    left, right = sorted(REFERENCE.glob("continuous-*.pixels")), sorted(run.glob("continuous-*.pixels"))
    need(len(left) == len(right) == 1603 and [path.name for path in left] == [path.name for path in right],
         "All1603 paired captures, no subset")
    inventories = [hashlib.sha256(), hashlib.sha256()]
    identities = []
    raw_different = rgb_different = total_pixels = maximum_pixels = 0
    first_frame = last_frame = None
    difference_ranges = []
    aggregate_bbox = None
    dimensions = None
    for a_path, b_path in zip(left, right):
        metadata, pixels = [], []
        for index, path in enumerate((a_path, b_path)):
            need(path.resolve() == path and path.with_suffix(".json").resolve() == path.with_suffix(".json"),
                 "Unaliased capture and metadata")
            data, meta = path.read_bytes(), path.with_suffix(".json").read_bytes()
            pixels.append(data)
            metadata.append(json.loads(meta))
            for item, contents in ((path, data), (path.with_suffix(".json"), meta)):
                fingerprint = hashlib.sha256(contents).hexdigest()
                identities.append((item, fingerprint))
                inventories[index].update((item.name + "\0" + fingerprint + "\n").encode())
        ma, mb = metadata
        shape = lambda m: (m["width"], m["height"], m["bpp"], m["frame"])
        need(shape(ma) == shape(mb), "Same whole image geometry and observed frame")
        width, height, bpp, frame = shape(ma)
        need((width, height) == (320, 232) and bpp in (0, 1), "Native capture format")
        need(a_path.stem == "continuous-%05d" % frame, "Capture filename matches observed frame")
        need(last_frame is None or frame == last_frame + 2, "Every two-VSync capture retained")
        if first_frame is None:
            first_frame = frame
        last_frame = frame
        dimensions = [width, height]
        a, b = pixels
        need(len(a) == len(b) == width * height * (2 if bpp == 0 else 3), "Complete capture bytes")
        if a == b:
            continue
        raw_different += 1
        if bpp == 0:
            x, y = np.frombuffer(a, dtype="<u2"), np.frombuffer(b, dtype="<u2")
            difference = ((x & 0x7FFF) != (y & 0x7FFF)).reshape(height, width)
        else:
            x = np.frombuffer(a, dtype="u1").reshape(height, width, 3)
            y = np.frombuffer(b, dtype="u1").reshape(height, width, 3)
            difference = np.any(x != y, axis=2)
        ys, xs = np.nonzero(difference)
        count = len(xs)
        if not count:
            continue
        rgb_different += 1
        total_pixels += count
        maximum_pixels = max(maximum_pixels, count)
        box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        if aggregate_bbox is None:
            aggregate_bbox = box
        else:
            aggregate_bbox = [min(aggregate_bbox[0], box[0]), min(aggregate_bbox[1], box[1]),
                              max(aggregate_bbox[2], box[2]), max(aggregate_bbox[3], box[3])]
        if difference_ranges and frame == difference_ranges[-1][1] + 2:
            difference_ranges[-1][1] = frame
        else:
            difference_ranges.append([frame, frame])
    need((first_frame, last_frame) == (9000, 12204), "Complete admitted continuous interval")
    for path, expected in identities:
        need(digest(path) == expected, "Capture input unchanged during complete comparison")
    audio = {"format": "44100Hz f32le stereo", "interval": "Each run's capture9000 audio_before offset through its PCM EOF",
             "reference": interval_audio(REFERENCE), "candidate": interval_audio(run),
             "waveform_realignment_performed": False, "sample_exact_equivalence_claimed": False,
             "subjective_audio_equivalence_inferred": False}
    return {
        "schema": "srw3-native-title-cache-continuous-aggregate-v1", "passed": True,
        "source_sha256": digest(Path(__file__).resolve()), "analysis_sha256": digest(run / "analysis.json"),
        "reference_run_sha256": analysis["reference"]["run_sha256"],
        "candidate_run_sha256": analysis["candidate"]["run_sha256"],
        "reference_events_sha256": analysis["reference"]["events_sha256"],
        "candidate_events_sha256": analysis["candidate"]["events_sha256"],
        "reference_capture_inventory_sha256": inventories[0].hexdigest(),
        "candidate_capture_inventory_sha256": inventories[1].hexdigest(),
        "compared_frames": len(left), "first_vsync": first_frame, "last_vsync": last_frame,
        "capture_stride_vsyncs": 2, "dimensions": dimensions,
        "raw_exact_matches": len(left) - raw_different, "raw_different_frames": raw_different,
        "rgb_exact_matches": len(left) - rgb_different, "rgb_different_frames": rgb_different,
        "total_different_rgb_pixels": total_pixels, "maximum_different_pixels_in_one_frame": maximum_pixels,
        "different_frame_ranges_inclusive": difference_ranges, "aggregate_difference_bbox_exclusive": aggregate_bbox,
        "all_capture_inputs_unchanged": True, "every_capture_compared": True,
        "no_crops_or_difference_exclusion_masks": True, "per_frame_rows_in_report": False,
        "sample_exact_audio_equivalence_claimed": False,
        "actual_continuous_interval_pcm": audio,
        "limits": ["This compares captured video frames only, not unobserved frames or PCM samples.",
                   "Pixel equality does not turn whole-RAM differences into a safety exemption."]
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = Path(os.path.abspath(args.output))
    need(output.resolve() == output and not os.path.lexists(output), "Fresh unaliased aggregate output")
    need(output.parent == HERE or output.is_relative_to(PRIVATE), "Dedicated aggregate destination")
    report = compare(args.run)
    with output.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({key: report[key] for key in
          ("passed", "compared_frames", "raw_exact_matches", "rgb_exact_matches", "rgb_different_frames")},
          indent=2, sort_keys=True))
