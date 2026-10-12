# SPDX-License-Identifier: MIT
"""Read-only finite native title/cache runtime acceptance and A/B accounting.

No game or media builder is launched. Full differences are counted, never
discarded as a safety exception. A is the immutable cache candidate07; B must
have finished its own natural cold boot and all read-only observer contracts.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIVATE = HERE.parent / "private"
REFERENCE = ROOT / "episode-title/index-cache-native/private/candidate-07"
BOUNDARIES = ("background-entry", "before-title", "title-return", "event-call",
              "event-return", "loop-setup", "final")
GAMEPLAY = (0x19A218, 0x19C000)
ARENA, HELPER, TAIL, TITLE = 0x8015D974, 0x8015D9B4, 0x8015E134, 0x8015E174
TABLE = 0x8011D0FC


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for data in iter(lambda: stream.read(1 << 20), b""):
            h.update(data)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def select(events, kind):
    return [event for event in events if event["kind"] == kind]


def one(events, kind, predicate=lambda event: True):
    found = [event for event in events if event["kind"] == kind and predicate(event)]
    need(len(found) == 1, "Exactly one " + kind)
    return found[0]


def fetch(events, address):
    return one(events, "selected_vm_fetch", lambda event: event["fetch_pc"] == address)


def project(events, kind, fields):
    return [tuple(event[field] for field in fields) for event in select(events, kind)]


def word(data, address):
    return struct.unpack_from("<I", data, address & 0x1FFFFF)[0]


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def accepted_reference(directory):
    source = ROOT / "episode-title/index-cache-native/public/analyze_native_experiment.py"
    sys.path.insert(0, str(source.parent))
    module = load_module(source, "integration_reference_analyzer")
    return module.validate_run(directory, True)


def original_event_contract(events, reference):
    source = ROOT / "episode-title/fade-control/public/check_runtime.py"
    text = source.read_text()
    old = "final['injected_write_bytes']==6"
    need(text.count(old) == 1, "Single inherited geometry-write condition")
    derived = text.replace(old, "final['injected_write_bytes']==0")
    # Only original function definitions are compiled. Imports/path defaults and
    # the original source file are not changed. Every other event check remains.
    tree = ast.parse(derived, filename=str(source))
    functions = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)],
                           type_ignores=[])
    namespace = {"need": need, "Path": Path, "json": json, "hashlib": hashlib,
                 "struct": struct, "digest": digest}
    exec(compile(functions, str(source), "exec"), namespace)
    result = namespace["check_events"](events, reference)
    return result, {"source_sha256": sha(text.encode()), "derived_source_sha256": sha(derived.encode()),
                    "only_condition_change": "geometry host-write count6 to0"}


def compare_bytes(left, right):
    need(len(left) == len(right), "Equal byte-comparison lengths")
    count = sum(a != b for a, b in zip(left, right))
    return {"bytes": len(left), "different_bytes": count, "equal": count == 0,
            "reference_sha256": sha(left), "candidate_sha256": sha(right)}


def pixel_compare(left, right):
    ma, mb = read_json(left.with_suffix(".json")), read_json(right.with_suffix(".json"))
    geometry = lambda m: (m["width"], m["height"], m["bpp"])
    need(geometry(ma) == geometry(mb), "Matched capture geometry")
    width, height, bpp = geometry(ma)
    a, b = left.with_suffix(".pixels").read_bytes(), right.with_suffix(".pixels").read_bytes()
    need(bpp in (0, 1), "Known capture encoding")
    need(len(a) == len(b) == width * height * (2 if bpp == 0 else 3), "Whole capture length")
    if bpp == 0:
        x = np.frombuffer(a, dtype="<u2").reshape(height, width)
        y = np.frombuffer(b, dtype="<u2").reshape(height, width)
        mask = (x & 0x7FFF) != (y & 0x7FFF)
    else:
        x = np.frombuffer(a, dtype="u1").reshape(height, width, 3)
        y = np.frombuffer(b, dtype="u1").reshape(height, width, 3)
        mask = np.any(x != y, axis=2)
    ys, xs = np.nonzero(mask)
    box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
    result = {"reference_frame": ma["frame"], "candidate_frame": mb["frame"],
              "width": width, "height": height, "rgb_equal": not len(xs),
              "different_rgb_pixels": int(len(xs)), "difference_bbox_exclusive": box,
              "raw_equal": a == b, "reference_sha256": sha(a), "candidate_sha256": sha(b)}
    for suffix, name in ((".map-palette", "map_palette"), (".title-palette", "title_palette")):
        result[name] = compare_bytes(left.with_suffix(suffix).read_bytes(), right.with_suffix(suffix).read_bytes())
    return result


def title_pixels(a_dir, b_dir, a_start, b_start):
    def captures(directory, start):
        result = {}
        for path in sorted(directory.glob("video-*.pixels")):
            metadata = read_json(path.with_suffix(".json"))
            relative = metadata["frame"] - start
            need(relative >= 0 and relative not in result, "Unique title-relative frame")
            result[relative] = path.with_suffix("")
        return result
    a, b = captures(a_dir, a_start), captures(b_dir, b_start)
    common = sorted(set(a) & set(b))
    need(common and common[0] == 0, "Title entry plus common two-frame captures")
    for observed in (a, b):
        keys = sorted(observed)
        need(all(y - x == 2 for x, y in zip(keys, keys[1:])), "Continuous two-VSync title sampling")
    comparisons = [{"title_relative_vsync": frame, **pixel_compare(a[frame], b[frame])} for frame in common]
    return {"matched_frames": len(common), "rgb_exact_matches": sum(item["rgb_equal"] for item in comparisons),
            "rgb_different_frames": sum(not item["rgb_equal"] for item in comparisons),
            "unmatched_reference_relative_frames": sorted(set(a) - set(b)),
            "unmatched_candidate_relative_frames": sorted(set(b) - set(a)),
            "comparisons": comparisons,
            "comparison_scope": "Whole rendered images and full captured palette spans; no crop or difference mask exemption",
            "japanese_title_only_pixel_region_inferred": False}


def timing(events, summary):
    armed, complete = one(events, "observer_armed"), one(events, "complete")
    start, end = one(events, "cache_window_start"), one(events, "cache_window_end")
    focus = one(events, "main_vm_fetch", lambda event: event["fetch_pc"] == 0x80010C46)
    title_start, title_end = fetch(events, 0x80010C87), fetch(events, 0x80010C8C)
    need(armed["cycles"] < start["cycles"] < focus["cycles"] < end["cycles"] < complete["cycles"],
         "Finite measured phase order")
    result = {}
    for name, first, last in (("cold_boot_to_stop", armed, complete), ("cache_window", start, end),
                              ("black_focus", start, focus), ("post_focus_sound_wait", focus, end),
                              ("title", title_start, title_end)):
        result[name] = {"first_guest_cycle": first["cycles"], "last_guest_cycle": last["cycles"],
                        "guest_cycles": last["cycles"] - first["cycles"],
                        "first_vsync": first["frame"], "last_vsync": last["frame"],
                        "vsyncs": last["frame"] - first["frame"]}
    reads = select(events, "cache_cd_read")
    result["cache_read_calls"] = len(reads)
    result["cache_read_sectors"] = sum(event["sectors"] for event in reads)
    result["bootstrap_markers"] = summary["bootstrap_markers"]
    result["helper_metrics"] = {name: {key: metric.get(key, 0) for key in
        ("calls", "guest_cycles", "maximum_guest_cycles", "maximum_stack_bytes", "bios_k0_updates")}
        for name, metric in summary["helper_metrics"].items()}
    return result


def audio_and_continuity(directory):
    path = directory / "game-audio.f32le"
    need(path.stat().st_size > 0 and path.stat().st_size % 8 == 0, "Aligned actual stereo PCM")
    samples = np.fromfile(path, dtype="<f4")
    need(np.isfinite(samples).all(), "All captured PCM samples finite")
    nonzero = int(np.count_nonzero(samples))
    need(nonzero > 10000 and float(np.max(np.abs(samples))) > 0.005, "Non-silent actual captured audio")
    captures = sorted(directory.glob("continuous-*.pixels"))
    need(len(captures) > 500, "Continuous briefing/title/placement capture coverage")
    frames = []
    for path in captures:
        metadata = read_json(path.with_suffix(".json"))
        need(metadata["bpp"] in (0, 1), "Known continuous capture encoding")
        need(path.stat().st_size == metadata["width"] * metadata["height"] * (2 if metadata["bpp"] == 0 else 3),
             "Complete continuous screenshot")
        frames.append(metadata["frame"])
    need(all(right - left == 2 for left, right in zip(frames, frames[1:])), "No continuous capture sampling gaps")
    return {"pcm_bytes": samples.nbytes, "pcm_sha256": digest(directory / "game-audio.f32le"),
            "sample_frames": len(samples) // 2, "duration_seconds": len(samples) / 2 / 44100,
            "peak": float(np.max(np.abs(samples))), "rms": float(np.sqrt(np.mean(samples.astype("f8") ** 2))),
            "nonzero_samples": nonzero, "continuous_captures": len(captures),
            "first_capture_vsync": frames[0], "last_capture_vsync": frames[-1]}


def analyze(run, reference=REFERENCE):
    run, reference = Path(run).resolve(), Path(reference).resolve()
    need(run.parent == PRIVATE.resolve() and run.name.startswith("candidate-"), "Dedicated private candidate run")
    need(reference == REFERENCE.resolve(), "Immutable original cache candidate07 reference")
    ar, a, a_summary, _ = accepted_reference(reference)
    br = read_json(run / "run.json")
    need(br["schema"] == "srw3-native-title-cache-run-v1" and br["mode"] == "candidate", "Integration run schema")
    need(br["returncode"] == 0 and not br["timed_out"] and not br["launch_error"] and br["emulator_launch_count"] == 1,
         "One successful natural integration cold boot")
    need(br["inputs_unchanged"] and br["source_freeze_unchanged"] and all(br["card_copies_unchanged"].values()),
         "Frozen inputs/source cards and private card copies unchanged")
    need(br["pc_or_gpr_writes"] == br["host_cache_code_or_data_writes"] == br["host_display_writes"] == 0 and
         not br["snapshot_restore"], "Zero host PC/GPR/cache/display writes and no state restore")
    frozen = PRIVATE / ("frozen-%02d" % br["revision"])
    freeze = read_json(frozen / "freeze.json")
    need(freeze["revision"] == br["revision"] and freeze["input_sha256"] == br["input_sha256"] == br["after_sha256"],
         "Matched freeze/run identities")
    for name, expected in br["frozen_source_sha256"].items():
        need(digest(frozen / name) == expected == freeze["frozen_source_sha256"][name], "Exact frozen source " + name)
    for name, path in freeze["paths"].items():
        need(digest(path) == br["input_sha256"][name], "Protected current input identity " + name)
    for name, expected in freeze["run_setup_sha256"].items():
        need(digest(run / name) == expected, "Original copied run setup unchanged " + name)
    for number in (1, 2):
        need(digest(run / ("card%d.mcd" % number)) == br["input_sha256"]["card%d" % number],
             "Current private memory-card copy unchanged")
    for name in ("app", "bios", "card1", "card2", "original_disc", "original_exe", "opening_observer"):
        need(ar["input_sha256"][name] == br["input_sha256"][name], "Same reference/candidate environment " + name)
    need((reference / "config.lua").read_bytes() == (run / "config.lua").read_bytes(), "Identical fixed controller/capture configuration")
    need((reference / "opening/config.lua").read_bytes() == (run / "opening/config.lua").read_bytes(),
         "Identical opening controller configuration")
    b = rows(run / "events.jsonl")
    timeline, inherited = original_event_contract(b, a)
    complete = one(b, "complete")
    need(complete["fade_word_write_operations"] == complete["fade_changed_byte_operations"] ==
         complete["fade_byte_write_operations"] == complete["injected_write_bytes"] == 0, "No host title/fade stores")
    need(complete["host_circle_override_cleared"] and complete.get("pending_placement") is None, "Released input and no pending placement")
    need(not select(b, "fade_patch_applied") and not select(b, "english_sprite_patch"), "No host display patch events")

    build = read_json(frozen / "native-build.json")
    need(build["schema"] == "srw3-native-title-cache-integration-build-v1", "Native integrated build schema")
    need(build["inputs_unchanged"] and build["all_iso_records_unchanged"] and build["gates"]["media_integrity_pass"],
         "Verified source/media build contract")
    need(all(build["candidate"]["sha256"][key] == br["input_sha256"]["candidate_" + key]
             for key in ("exe", "disc", "cue")), "Frozen candidate media matches complete verified build")
    expected_exe = Path(build["candidate"]["exe"]).read_bytes()[2048:]
    loaded_exe = (run / "loaded-exe.payload").read_bytes()
    need(loaded_exe == expected_exe == (run / "expected-exe.payload").read_bytes(), "Whole naturally loaded EXE payload")
    need(one(b, "native_exe_verified")["payload_bytes"] == len(loaded_exe), "Whole native payload byte count")
    loaded_job = (run / "loaded-job.bin").read_bytes()
    need(loaded_job == (run / "expected-job.bin").read_bytes() and sha(loaded_job) == build["job_sha256"],
         "Whole naturally loaded native title job")
    a_job = (reference / "loaded-job.bin").read_bytes()
    need(len(a_job) == len(loaded_job) == 53889, "Title job whole-file length")
    need([i for i, (x, y) in enumerate(zip(a_job, loaded_job)) if x != y] == [0x1BCE, 0x1CA8] and
         all(a_job[i] == 0xC3 and loaded_job[i] == 0xC4 for i in (0x1BCE, 0x1CA8)), "Exactly two approved native job opcodes")
    need(loaded_job[0x1AC5] == 180, "Adopted root hold retained")

    summary = one(b, "cache_summary")
    need(summary["candidate"] and summary["window_ended"] and summary["filled"] == 1, "One completed native cache window")
    need(summary["host_word_writes"] == summary["global_table_writes"] == 0, "Cache host/global-table stores zero")
    need(summary["successful_cache_jobs"] == summary["attempts"] == 3 and summary["pair_reads"] == 24,
         "Three successful native cache hits and exact pair reads")
    need(summary["helper_intact"] and summary["tail_guard_intact"] and summary["bootstrap_copy_word_stores"] == 480,
         "Original cache helper/padding/tail contract")
    need(summary["title_code_bytes"] == 360 and summary["title_owner_bytes"] == 400 and
         summary["title_copy_stores"] == summary["title_carrier_reads"] == summary["title_carrier_clears"] == 100 and
         summary["title_owner_intact"] and summary["title_carrier_released"], "Exact native400-byte copy/lifetime")
    released = one(b, "cache_title_carrier_released")
    need(released["bytes"] == 400 and released["copied_words"] == released["read_words"] == released["cleared_words"] == 100,
         "Carrier copied/read/cleared before release")
    heap = one(b, "cache_heap_arguments")
    need(heap["base"] == 0x8015E304 and heap["size"] == 0x99D00 and heap["base"] + heap["size"] == 0x801F8004,
         "Actual native heap arguments and original upper bound")
    markers = summary["bootstrap_markers"]
    need(markers["bootstrap_entry"] <= markers["copy_begin"] < markers["copy_end"] <= markers["title_copy_begin"] <
         markers["title_copy_end"] == markers["flush_call"] < markers["flush_stub"] < markers["flush_return"] <=
         markers["original_entry"] < released["cycles"] < markers["init_return"], "Both copy/FlushCache/BSS/init order")
    need(summary["mdec_epochs"] == summary["mdec_epoch_uploads"] == summary["mdec_epoch_completions"] == 2 and
         summary["mdec_table_uploads"] == summary["mdec_table_completions"] == 4 and
         not summary["mdec_pending_at_cleanup"] and not summary["mdec_armed_at_cleanup"], "Original MDEC owner transactions")
    need(summary["bios_system_reads"] == summary["bios_header_reads"] == summary["bios_payload_reads"] == 1,
         "Whole natural SYSTEM/header/BOOT payload read contracts")
    need(one(b, "cache_bios_system_verified")["lba"] == 232455 and
         one(b, "cache_bios_boot_header_verified")["lba"] == 230042 and
         one(b, "cache_bios_boot_payload_verified")["sectors"] == 601, "Existing native-cache media extents")
    for function in build["observer"]["functions"]:
        need(summary["helper_metrics"][function["name"]]["maximum_stack_bytes"] <= function["max_stack_bytes"],
             "Observed helper stack bound " + function["name"])
    for name, expected_calls in (("title46", 2), ("title47", 1)):
        need(summary["helper_metrics"][name]["calls"] == expected_calls and
             summary["helper_metrics"][name]["maximum_stack_bytes"] == 0,
             "Native title value-selector calls and zero extra stack " + name)

    for name, expected_length, expected_hash in (("native-helper-copied.bin", 1832, build["helper"]["sha256"]),
                                                ("native-title-helper-copied.bin", 400, build["title"]["copied_sha256"])):
        raw = (run / name).read_bytes()
        need(len(raw) == expected_length and sha(raw) == expected_hash, "Native copy complete hash " + name)
        need(raw == (run / name.replace("copied", "after-bss")).read_bytes(), "Copied code survives original BSS")
    need((run / "native-title-helper-copied.bin").read_bytes() == (run / "native-title-helper-final.bin").read_bytes(),
         "Title code owner intact through finish")
    need((run / "native-arena-final.bin").read_bytes() == (reference / "native-arena-final.bin").read_bytes(),
         "Whole original2048-byte cache owner equals reference at finish")
    hits = select(b, "cache_local_pointer_selected")
    need([hit["index"] for hit in hits] == [179, 180, 181] and
         all(hit["wrapper"] == "async" and hit["global_table"] == 0xFFFFFFFF for hit in hits), "Exact native cache hit order")

    fade_result = []
    for address, sub, calls, phases in ((0x80010C7E, 0x46, 3, [0, 1, 2]),
                                       (0x801C182F, 0x47, 2, [0, 2]),
                                       (0x80010C90, 0x46, 3, [0, 1, 2])):
        entries = [event for event in select(b, "native_fade_handler_enter") if event["site"] == address]
        returns = [event for event in select(b, "native_fade_handler_return") if event["site"] == address]
        need(len(entries) == len(returns) == calls and [event["phase"] for event in entries] == phases,
             "Exact scoped native fade call/phase count")
        need(all(event["sub"] == sub for event in entries + returns), "Matching fade handlers")
        need([event["return_value"] for event in returns] == [0] * (calls - 1) + [0x6002] and
             all(event["flags"] & 0x2001 == 1 for event in returns), "Original yield protocol and display-on flags")
        original = [event for event in select(a, "fade_handler_return") if event["site"] == address]
        fields = ("phase", "call", "return_value", "flags", "coefficient")
        need([tuple(event[key] for key in fields) for event in returns] ==
             [tuple(event[key] for key in fields) for event in original], "Native fade values equal adopted host prototype")
        fade_result.append({"site": address, "calls": calls, "phases": phases})
    need(len(select(b, "native_fade_handler_enter")) == len(select(b, "native_fade_handler_return")) ==
         len(select(b, "native_fade_call_closed")) == 8, "No extra native fade invocation")
    need(complete["fade_completed"] == {str(address): True for address in (0x80010C7E, 0x801C182F, 0x80010C90)},
         "All three bounded native fades completed")

    english = one(b, "english_native_summary")
    need(english["creation_count"] == english["toggles"] == english["committed"] == 15 and
         english["draw_passes"] == 0 and english["render_decisions"] > 0 and english.get("pending") is None,
         "All15 English objects remain non-drawing through native C4")
    creations, toggles = select(b, "english_creation_nondrawing"), select(b, "english_c4")
    need(len(creations) == len(toggles) == 15 and all(event["flags"] & 3 == 1 for event in creations + toggles),
         "Individual English creation/toggle observations")
    need(all(event["index"] in (13, 22, 24) and event["script"] in (0x801C1BCE, 0x801C1CA8) for event in toggles),
         "Only intended English descriptors at two C4 operations")
    verified = one(b, "english_native_job_verified")
    need(verified["geometry_changed_bytes"] == verified["host_write_bytes"] == 0 and verified["job_changed_bytes"] == 2,
         "Native visibility without geometry writes")
    definitions = (run / "sprite-definitions-before.bin").read_bytes()
    need(len(definitions) == 65 * 14 and definitions == (run / "sprite-definitions-after.bin").read_bytes() ==
         (reference / "sprite-definitions-before.bin").read_bytes(), "All65 original definitions unchanged")
    for index, width in ((13, 16), (22, 80), (24, 112)):
        need(struct.unpack_from("<H", definitions, index * 14 + 2)[0] == 2 and
             definitions[index * 14 + 6:index * 14 + 8] == bytes((width, 24)), "All six original English geometry bytes")

    need(len(select(a, "title_job_node")) == len(select(b, "title_job_node")) == 95 and
         project(a, "title_job_node", ("job_pc", "object", "object_script", "opcode", "argument")) ==
         project(b, "title_job_node", ("job_pc", "object", "object_script", "opcode", "argument")), "Original95 root/job nodes identity and order")
    need(len(select(a, "job_enqueue")) == len(select(b, "job_enqueue")) == 36, "Original36 job enqueues")
    for kind in ("job_enqueue", "bgm_sequence_play", "bgm_sequence_volume"):
        fields = ("a0", "a1", "a2", "a3", "ra") if kind == "job_enqueue" else ("a0", "a1", "a2")
        need([tuple(event["gpr"][key] for key in fields) for event in select(a, kind)] ==
             [tuple(event["gpr"][key] for key in fields) for event in select(b, kind)], "Original dispatch order " + kind)
    need(project(a, "main_vm_fetch", ("fetch_pc", "opcode")) == project(b, "main_vm_fetch", ("fetch_pc", "opcode")),
         "Original main VM command order")
    need(project(a, "sound_enqueue", ("command", "a1", "ra")) == project(b, "sound_enqueue", ("command", "a1", "ra")),
         "All non-title sound queue commands and origins")
    one(b, "title_root_ended")

    decoded = []
    a_decode, b_decode = sorted(reference.glob("decode-*.bin")), sorted(run.glob("decode-*.bin"))
    need(len(a_decode) == len(b_decode) == 12, "Exactly12 captured decoder outputs")
    for left, right in zip(a_decode, b_decode):
        need(left.name == right.name, "Decoder capture identity")
        item = compare_bytes(left.read_bytes(), right.read_bytes())
        need(item["equal"], "Every captured decoded byte equal " + left.name)
        decoded.append({"id": left.stem, **item})
    decoded_bytes = sum(item["bytes"] for item in decoded)
    need(decoded_bytes == 277353, "Measured exact total decoded bytes")
    need(project(a, "cache_decode_complete", ("source", "destination", "input_bytes", "output_bytes")) ==
         project(b, "cache_decode_complete", ("source", "destination", "input_bytes", "output_bytes")), "Decoder argument/order equality")
    for kind in ("cache_cd_read", "cache_outside_window_cd_read"):
        need(project(a, kind, ("return_pc", "sectors", "destination", "mode", "lba", "sector_offset")) ==
             project(b, kind, ("return_pc", "sectors", "destination", "mode", "lba", "sector_offset")), "Native cache read requests equal " + kind)

    ram_results, gameplay, boundary_pixels, state_differences = [], [], [], []
    hook_spans = [(int(address) & 0x1FFFFF, (int(address) & 0x1FFFFF) + 4) for address in build["integration_patch_words"]]
    classifications = [("permanent_integration_hook_words", hook_spans),
                       ("title_code_owner400", [(TITLE & 0x1FFFFF, (TITLE & 0x1FFFFF) + 400)]),
                       ("existing_cache_owner2048", [(ARENA & 0x1FFFFF, (ARENA & 0x1FFFFF) + 2048)]),
                       ("checked_gameplay_region", [GAMEPLAY]),
                       ("remaining_heap_owner_unclassified", [(0x15E304, 0x1F8004)]),
                       ("other_unclassified", [(0, 0x200000)])]
    for boundary in BOUNDARIES:
        x, y = (reference / (boundary + ".ram")).read_bytes(), (run / (boundary + ".ram")).read_bytes()
        need(len(x) == len(y) == 0x200000, "Whole2MiB RAM checkpoints")
        need(word(x, TABLE) == word(y, TABLE) == 0xFFFFFFFF, "Global cache table remains original")
        need(word(y, 0x800542C8) == 0x2484E300, "Permanent integration heap instruction")
        for address, value in build["integration_patch_words"].items():
            need(word(y, int(address)) == value, "Permanent native title patch identity at boundary")
        need(y[HELPER & 0x1FFFFF:TAIL & 0x1FFFFF] == x[HELPER & 0x1FFFFF:TAIL & 0x1FFFFF], "Original cache code/padding unchanged")
        need(not any(y[TAIL & 0x1FFFFF:(TAIL & 0x1FFFFF) + 64]), "Original cache tail guard remains zero")
        need(y[TITLE & 0x1FFFFF:(TITLE & 0x1FFFFF) + 400] == (run / "native-title-helper-copied.bin").read_bytes(),
             "Separate native title owner exact at every boundary")
        differences = np.flatnonzero(np.frombuffer(x, dtype="u1") != np.frombuffer(y, dtype="u1"))
        counts = {name: 0 for name, _ in classifications}
        for offset in differences:
            for name, spans in classifications:
                if any(lo <= int(offset) < hi for lo, hi in spans):
                    counts[name] += 1
                    break
        need(sum(counts.values()) == len(differences), "Every whole-RAM difference retained")
        ram_results.append({"boundary": boundary, "different_bytes": len(differences),
                            "reference_sha256": sha(x), "candidate_sha256": sha(y), "category_counts": counts,
                            "source_palette8192": compare_bytes(x[0x19C000:0x19E000], y[0x19C000:0x19E000]),
                            "derived_palette8192": compare_bytes(x[0x19E000:0x1A0000], y[0x19E000:0x1A0000])})
        if boundary in ("event-call", "event-return", "loop-setup", "final"):
            item = compare_bytes(x[GAMEPLAY[0]:GAMEPLAY[1]], y[GAMEPLAY[0]:GAMEPLAY[1]])
            need(item["equal"] and item["bytes"] == 7656, "Whole gameplay boundary bytes equal")
            gameplay.append({"boundary": boundary, **item})
        ma, mb = read_json(reference / (boundary + ".json")), read_json(run / (boundary + ".json"))
        need(ma["state"]["bgm"] == mb["state"]["bgm"], "BGM state at every semantic boundary")
        state_differences.append({"boundary": boundary, "different_field_names": [key for key in sorted(set(ma["state"]) | set(mb["state"]))
                                  if ma["state"].get(key) != mb["state"].get(key)]})
        boundary_pixels.append({"boundary": boundary, **pixel_compare(reference / boundary, run / boundary)})
    final = (run / "final.ram").read_bytes()
    need(word(final, ARENA) == 0x43495831 and word(final, ARENA + 4) == 2 and
         word(final, ARENA + 24) == 0 and word(final, ARENA + 60) == 0x5AC3A53C, "Native cache one-shot ended/invalid")
    shared_frame = min(one(a, "complete")["frame"], complete["frame"])
    need(project([event for event in a if event["frame"] <= shared_frame], "controller", ("button", "down", "frame")) ==
         project([event for event in b if event["frame"] <= shared_frame], "controller", ("button", "down", "frame")),
         "Same fixed-frame input schedule through common interval")
    pixels = title_pixels(reference, run, fetch(a, 0x80010C87)["frame"], fetch(b, 0x80010C87)["frame"])
    a_timing, b_timing = timing(a, a_summary), timing(b, summary)
    deltas = {key: {field: a_timing[key][field] - b_timing[key][field] for field in ("guest_cycles", "vsyncs")}
              for key in ("cold_boot_to_stop", "cache_window", "black_focus", "post_focus_sound_wait", "title")}
    audio = {"reference": audio_and_continuity(reference), "candidate": audio_and_continuity(run),
             "sample_exact_equivalence_claimed": False, "subjective_listening_claimed": False}
    return {
        "schema": "srw3-native-title-cache-integration-runtime-v1", "passed": True,
        "verdict": "PASS finite native-media route and observer contracts; visual differences separately disclosed",
        "reference": {"run_sha256": digest(reference / "run.json"), "events_sha256": digest(reference / "events.jsonl")},
        "candidate": {"revision": br["revision"], "run_sha256": digest(run / "run.json"),
                      "events_sha256": digest(run / "events.jsonl"), "freeze_sha256": digest(frozen / "freeze.json"),
                      "build_sha256": digest(frozen / "native-build.json"),
                      "frozen_source_sha256": br["frozen_source_sha256"]},
        "analyzer_source_sha256": digest(Path(__file__).resolve()), "inherited_event_contract": inherited,
        "native": {"native_exe_verified": True, "native_job_verified": True, "native_permanent_patch": True,
                   "host_display_write_bytes": 0, "host_cache_code_or_data_writes": 0, "pc_or_gpr_writes": 0,
                   "job_patch_bytes": 2, "original_cache_owner_bytes": 2048, "title_owner_bytes": 400,
                   "title_copy_words": 100, "title_bss_clear_words": 100, "single_flush_after_both_copies": True,
                   "cache_owner_final_equal_to_reference": True, "fade_sites": fade_result,
                   "english_creation_count": 15, "english_c4_commits": 15, "english_draw_passes": 0,
                   "english_renderer_decisions": english["render_decisions"], "original_sprite_geometry_preserved": True},
        "equivalence": {"decode_count": len(decoded), "decode_bytes": decoded_bytes, "decode_bytes_equal": True,
                        "decoded_outputs": decoded, "root_job_nodes": 95, "job_enqueues": 36,
                        "decoded_outputs_compared_from_both_runs": True,
                        "whole_job_bytes_separately_compared": 53889,
                        "whole_job_changed_offsets": [0x1BCE, 0x1CA8],
                        "whole_job_opcode_changes": [{"offset": offset, "before": 0xC3, "after": 0xC4}
                                                     for offset in (0x1BCE, 0x1CA8)],
                        "hold_updates": 180, "hold_decrements": 179, "unit_placements": 25,
                        "gameplay_bytes_per_boundary": 7656, "gameplay_boundaries": gameplay,
                        "vm_sound_bgm_unit_order_equal": True, "full_ram_equal": all(item["different_bytes"] == 0 for item in ram_results),
                        "full_ram_differences": ram_results, "unclassified_differences_retained": True,
                        "classification_is_not_safety_exemption": True},
        "timeline": timeline, "performance": {"reference": a_timing, "candidate": b_timing,
            "reference_minus_candidate": deltas, "prior_cache48_vsync_result_reused_as_native_title_measurement": False},
        "visual": {"title_relative": pixels, "boundaries": boundary_pixels,
                   "semantic_state_field_differences": state_differences, "all_screen_equality_assumed": False},
        "audio": audio,
        "limits": ["Finite first-episode cold-boot route only; no reset/reload/all-scene/retail-BIOS/hardware guarantee.",
                   "All whole-RAM differences remain counted, including unclassified heap and other bytes.",
                   "Frame alignment is title-relative or explicit boundary alignment, not an inferred Japanese-only crop.",
                   "Palette animation and timing can produce real image differences; those are reported without masking.",
                   "Guest-cycle totals include scheduling/input phase and are not a loader-only or real-hardware speed claim.",
                   "PCM presence and finite RMS do not establish sample-exact or subjective audio equivalence."]
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = Path(os.path.abspath(args.output or args.run / "analysis.json"))
    need(output.resolve() == output and not os.path.lexists(output), "Fresh unaliased analysis output")
    need(output.parent == HERE or output.is_relative_to(PRIVATE), "Dedicated public/private analysis destination")
    result = analyze(args.run, args.reference)
    with output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"passed": result["passed"], "candidate_revision": result["candidate"]["revision"],
                      "decode_count": result["equivalence"]["decode_count"], "decode_bytes": result["equivalence"]["decode_bytes"],
                      "native_host_display_writes": 0, "visual_exact_title_frames": result["visual"]["title_relative"]["rgb_exact_matches"],
                      "visual_compared_title_frames": result["visual"]["title_relative"]["matched_frames"]}, indent=2))
