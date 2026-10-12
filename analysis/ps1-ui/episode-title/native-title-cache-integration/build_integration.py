# SPDX-License-Identifier: MIT
"""Fresh, same-size native title/cache integration builder.

The default CLI prints a source-only layout. Only --execute writes a new private
build-01 and its separate sanitized public summary. Never launches an emulator.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys

from native_fades import GATES, generate as generate_fades, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIVATE = HERE.parent / "private"
BASE = ROOT / "episode-title/index-cache-native/private/build-02"
TITLE_BASE = ROOT / "episode-title/native-map-overlay/private/build-01"
OUTPUT = PRIVATE / "build-01"
PUBLIC_SUMMARY = HERE / "media-summary-01.json"
TITLE_SOURCE = 0x8013BE70
TITLE_OWNER = 0x8015E174
TITLE_BYTES = 400
TITLE_END = TITLE_OWNER + TITLE_BYTES
HEAP_BASE, HEAP_SIZE, HEAP_END = 0x8015E304, 0x99D00, 0x801F8004
BOOT_LBA, JOB_LBA = 230042, 232428
BOOT_BYTES, JOB_BYTES = 1232896, 53889
JOB_PATCHES = ((0x1BCE, 0xC3, 0xC4), (0x1CA8, 0xC3, 0xC4))
PIN = {
    "exe": "fd5c1f41350d4a80105d60e7f1a1915515f904d83e0da4a400534067635cea90",
    "disc": "d4552dacf004503443ca5d679494c48da752f917f981de0b6a65f3a86207bcc2",
    "cue": "461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0",
    "base_manifest": "5a3d763dcf969818658d1824deba78aeb0296d742d2faedccfe6af5dad2169f0",
    "job": "c221549fe2bd45003858b33aa56a53c2ca1ac80d19134cc7991de0b1f63bc7a1",
    "cache_source": "4fecb919ca95a50b64ea9d781ea1d181c01c9f1971dd88a6716d088b73bd2e96",
    "fade_source": "abc3ea1b255d283df9c6feeecdebbf217f53b8b9c50bf103d6a4839de4357b5e",
    "disc_helper": "250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b",
    "disc_reference": "fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            result.update(block)
    return result.hexdigest()


def load_module(path, name, expected=None):
    path = Path(path)
    require(path.is_file() and path.resolve() == path, "Unaliased source module")
    if expected is not None:
        require(digest(path) == expected, "Pinned module " + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def paths():
    return {
        "exe": BASE / "boot.exe", "disc": BASE / "srw3.bin",
        "cue": BASE / "srw3.cue", "base_manifest": BASE / "build.json",
        "job": TITLE_BASE / "MAP_EFF.BIN",
        "cache_source": ROOT / "episode-title/index-cache-native/public/native_cache.py",
        "fade_source": HERE / "native_fades.py",
        "disc_helper": ROOT / "opening-telop/native-disc-patch/patch_disc.py",
        "disc_reference": ROOT / "opening-telop/native-disc-patch/test_patch_disc.py",
        "iso_helper": ROOT / "episode-title/index-cache-native-plan/public/inspect_native_plan.py",
        "builder": Path(__file__).resolve(),
    }


def generated():
    n = load_module(paths()["cache_source"], "integration_native_cache", PIN["cache_source"])
    require(digest(HERE / "native_fades.py") == PIN["fade_source"], "Pinned fade source")
    old = n.generate()
    fade = generate_fades(TITLE_OWNER)
    require(len(old["helper"]) == 1832 and len(fade["helper"]) == 360,
            "Exact unchanged cache and reviewed fade sizes")
    require(TITLE_SOURCE + TITLE_BYTES == n.CARRIER and TITLE_END == HEAP_BASE,
            "Carrier and destination ownership")
    require(HEAP_BASE + HEAP_SIZE == HEAP_END, "Unchanged heap upper bound")

    # Recreate the original prefix byte for byte, including every copy-loop PC.
    a = n.Assembler(n.CARRIER)
    a.label("bootstrap_entry")
    a.add("sp", "sp", -24)
    a.sw("ra", 20, "sp")
    a.li("t0", n.CARRIER + 128)
    a.li("t1", n.HELPER)
    a.li("t2", 1920)
    a.label("copy_begin")
    a.lw("t3", 0, "t0")
    a.add("t0", "t0", 4)
    a.sw("t3", 0, "t1", n.HELPER, 1920)
    a.add("t2", "t2", -4)
    a.b(5, "t2", "zero", "copy_begin")
    a.add("t1", "t1", 4)
    a.label("copy_end")

    a.label("title_copy_setup")
    a.li("t0", TITLE_SOURCE)
    a.li("t1", TITLE_OWNER)
    a.li("t2", TITLE_BYTES)
    a.label("title_copy_begin")
    a.lw("t3", 0, "t0")
    a.add("t0", "t0", 4)
    a.sw("t3", 0, "t1", TITLE_OWNER, TITLE_BYTES)
    a.add("t2", "t2", -4)
    a.b(5, "t2", "zero", "title_copy_begin")
    a.add("t1", "t1", 4)
    a.label("title_copy_end")
    a.label("flush_call")
    a.j(0x8010B140, True)
    a.nop()
    a.label("flush_return")
    a.lw("ra", 20, "sp")
    a.add("sp", "sp", 24)
    a.j(0x80054274)
    a.nop()
    bootstrap = a.finish()
    old_prefix = old["labels"]["copy_end"] - n.CARRIER
    require(old_prefix == 52 and bootstrap[:old_prefix] == old["bootstrap"][:old_prefix],
            "Original cache-copy instructions and PCs unchanged")
    require(len(bootstrap) == 120 and len(bootstrap) <= 128, "Bootstrap fixed budget")
    require(a.labels["copy_end"] == 0x8013C034 and a.labels["flush_call"] == 0x8013C060,
            "Exact shifted bootstrap boundaries")
    labels = dict(old["labels"])
    labels.update(a.labels)
    cache_policies = [p for p in old["access_policy"] if p["pc"] < n.CARRIER or
                      p["pc"] >= n.CARRIER + 128]
    return {
        "helper": old["helper"], "bootstrap": bootstrap,
        "carrier": bootstrap.ljust(128, b"\0") + old["carrier"][128:],
        "title_carrier": fade["helper"].ljust(TITLE_BYTES, b"\0"),
        "rows": old["rows"], "bootstrap_rows": a.rows,
        "labels": labels, "access_policy": cache_policies + a.policy,
        "functions": old["functions"], "metadata": old["metadata"],
        "fade": fade, "original_cache": old,
    }


def at(data, address, size):
    offset = address - 0x8000F800
    require(0 <= offset <= len(data) - size, "Loaded EXE address range")
    return data[offset:offset + size]


def word(data, address):
    return struct.unpack("<I", at(data, address, 4))[0]


def patch_exe(old, data):
    require(sha(old) == PIN["exe"] and len(old) == BOOT_BYTES, "Pinned native-cache EXE")
    require(old[-2048:] == data["original_cache"]["carrier"], "Existing native cache carrier")
    require(at(old, TITLE_SOURCE, TITLE_BYTES) == bytes(TITLE_BYTES),
            "Exact zero pre-BSS-clear carrier")
    require(word(old, 0x800542C8) == 0x2484E170, "Current heap-base operand")
    for address, expected in GATES.items():
        require(word(old, address) == expected, "Original fade gate " + hex(address))
    patch_words = {0x800542C8: 0x2484E300, **data["fade"]["patch_words"]}
    new = bytearray(old)
    allowed = set()
    for address, value in patch_words.items():
        offset = address - 0x8000F800
        struct.pack_into("<I", new, offset, value)
        allowed.update(range(offset, offset + 4))
    for address, replacement in ((TITLE_SOURCE, data["title_carrier"]),
                                 (0x8013C000, data["bootstrap"].ljust(128, b"\0"))):
        offset = address - 0x8000F800
        new[offset:offset + len(replacement)] = replacement
        allowed.update(range(offset, offset + len(replacement)))
    changed = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    require(set(changed) <= allowed, "EXE bounded exact diff")
    require(len(new) == len(old) and new[:2048] == old[:2048], "EXE header and length unchanged")
    require(new[-1920:] == old[-1920:], "Existing cache helper and88-byte padding unchanged")
    return bytes(new), patch_words, changed


def patch_job(old, patches=JOB_PATCHES):
    require(tuple(patches) == JOB_PATCHES, "Only the two approved job operations")
    require(len(old) == JOB_BYTES and sha(old) == PIN["job"], "Pinned native title job")
    new = bytearray(old)
    for offset, before, after in patches:
        require(new[offset] == before, "Original job instruction gate")
        new[offset] = after
    require([i for i, (a, b) in enumerate(zip(old, new)) if a != b] ==
            [p[0] for p in JOB_PATCHES], "Exactly two title-job byte changes")
    require(new[0x1AC5] == old[0x1AC5] == 180, "Original adopted180-update hold")
    return bytes(new)


def fresh(path):
    path = Path(os.path.abspath(path))
    require(path.resolve() == path and not os.path.lexists(path), "Fresh unaliased output")
    return path


def write_new(path, data):
    with Path(path).open("xb") as stream:
        stream.write(data)


def write_json(path, data):
    write_new(path, (json.dumps(data, indent=2, sort_keys=True) + "\n").encode())


def build(*, execute=False, model=None):
    require(execute is True, "Media creation requires explicit --execute")
    model = Path(model or HERE / "static-validation-01.json").resolve()
    ps = paths()
    ps["fade_model"] = model
    for path in ps.values():
        require(path.is_file() and path.resolve() == path, "Unaliased protected input")
    before = {key: digest(path) for key, path in ps.items()}
    for key, value in PIN.items():
        require(before[key] == value, "Pinned source " + key)
    evidence = json.loads(model.read_text())
    require(evidence.get("passed") is True and evidence.get("normal_optimized_json_byte_equal") is True,
            "Reviewed fade model passed in normal and optimized modes")
    require(evidence["native_source_sha256"] == before["fade_source"], "Fade model source identity")
    data = generated()
    old_exe, old_job = ps["exe"].read_bytes(), ps["job"].read_bytes()
    new_exe, patch_words, changed = patch_exe(old_exe, data)
    new_job = patch_job(old_job)
    manifest = json.loads(ps["base_manifest"].read_text())
    require(manifest["candidate"]["sha256"] == {key: before[key] for key in ("exe", "disc", "cue")},
            "Base build manifest candidate identities")
    d = load_module(ps["disc_helper"], "integration_disc", PIN["disc_helper"])
    sys.modules["patch_disc"] = d  # Existing reference imports the canonical helper name.
    ref = load_module(ps["disc_reference"], "integration_ecc", PIN["disc_reference"])
    iso = load_module(ps["iso_helper"], "integration_iso")
    output, public_summary = fresh(OUTPUT), fresh(PUBLIC_SUMMARY)
    require(PRIVATE in output.parents and output == OUTPUT, "Dedicated private build-01 only")
    sectors, raw_diffs = {}, {}
    targets = [("SLPS_025.30", BOOT_LBA, old_exe, new_exe),
               ("THIRD/MAP_EFF.BIN", JOB_LBA, old_job, new_job)]
    with d.read_regular(ps["disc"]) as original:
        entries, volume = iso.iso_entries(original)
        require(volume == 246255 and len(entries) == 25, "Pinned ISO inventory")
        require((entries["SYSTEM.CNF"]["lba"], entries["SYSTEM.CNF"]["size"]) == (232455, 61),
                "Existing SYSTEM relocation retained")
        for name, start, old, new in targets:
            entry = entries[name]
            require((entry["lba"], entry["size"]) == (start, len(old)) and len(new) == len(old),
                    "Unchanged target extent and size " + name)
            require(d.payload(original, start, len(old)) == old, "Embedded whole source " + name)
            end_lba = start + (len(old) + 2047) // 2048
            for other, row in entries.items():
                if other != name:
                    require(end_lba <= row["lba"] or row["lba"] + (row["size"] + 2047) // 2048 <= start,
                            "Target extent does not alias " + other)
            for offset in range(0, len(old), 2048):
                end = min(offset + 2048, len(old))
                if old[offset:end] == new[offset:end]:
                    continue
                lba = start + offset // 2048
                source = d.read_sector(original, lba)
                d.validate_sector(source, lba)
                changed_sector = bytearray(source)
                changed_sector[24:24 + end - offset] = new[offset:end]
                changed_sector = d.regenerated(changed_sector)
                require(source[:24] == changed_sector[:24] and
                        source[24 + end - offset:2072] == changed_sector[24 + end - offset:2072],
                        "Sector headers, subheaders and payload padding unchanged")
                require(source == ref.reference_sector(lba, source[24:2072], source[18]) and
                        changed_sector == ref.reference_sector(lba, changed_sector[24:2072], source[18]),
                        "Independent source and output EDC/P/Q")
                require(lba not in sectors, "No duplicate target sector")
                sectors[lba] = changed_sector
                raw_diffs[lba] = [i for i, (x, y) in enumerate(zip(source, changed_sector)) if x != y]
        require(22 not in sectors and 232455 not in sectors, "Directory and SYSTEM sectors untouched")
        for name, entry in entries.items():
            if name not in {target[0] for target in targets}:
                require(not set(range(entry["lba"], entry["lba"] + (entry["size"] + 2047) // 2048)) & set(sectors),
                        "All other files' raw sectors untouched")
        PRIVATE.mkdir(parents=True, exist_ok=True)
        output.mkdir()
        for filename, contents in (("boot.exe", new_exe), ("MAP_EFF.BIN", new_job),
                                   ("srw3.cue", ps["cue"].read_bytes()),
                                   ("helper.bin", data["helper"]),
                                   ("carrier.bin", data["carrier"]),
                                   ("title-helper.bin", data["fade"]["helper"]),
                                   ("title-carrier.bin", data["title_carrier"])):
            write_new(output / filename, contents)
        with (output / "srw3.bin").open("xb") as result:
            original.seek(0)
            for lba in range(d.IMAGE_SIZE // 2352):
                source = original.read(2352)
                require(len(source) == 2352, "Original image length")
                result.write(sectors.get(lba, source))
            require(not original.read(1), "No trailing original bytes")
        with (output / "srw3.bin").open("rb") as result:
            verification = d.verify_streams(original, result, sectors)
            new_entries, new_volume = iso.iso_entries(result)
            require(new_entries == entries and new_volume == volume, "Whole ISO inventory unchanged")
            for name, start, _, expected in targets:
                require(d.payload(result, start, len(expected)) == expected, "Embedded whole output " + name)
    after = {key: digest(path) for key, path in ps.items()}
    require(after == before, "All protected input hashes unchanged")
    candidate = {key: str(output / filename) for key, filename in
                 (("exe", "boot.exe"), ("disc", "srw3.bin"), ("cue", "srw3.cue"))}
    candidate["sha256"] = {key: digest(Path(candidate[key])) for key in ("exe", "disc", "cue")}
    original_manifest = copy.deepcopy(manifest)
    manifest.update({
        "schema": "srw3-native-title-cache-integration-build-v1",
        "control": {"exe": str(ps["exe"]), "disc": str(ps["disc"]), "cue": str(ps["cue"]),
                    "sha256": {key: before[key] for key in ("exe", "disc", "cue")}},
        "candidate": candidate, "base_manifest_sha256": before["base_manifest"],
        "input_sha256": before, "after_sha256": after, "inputs_unchanged": True,
        "bootstrap": {"address": 0x8013C000, "bytes": len(data["bootstrap"]),
                      "sha256": sha(data["bootstrap"])},
        "observer": {"labels": data["labels"], "access_policy": data["access_policy"],
                     "functions": data["functions"], "metadata": data["metadata"],
                     "title_labels": data["fade"]["labels"]},
        "patch_words": {**manifest["patch_words"], **{str(k): v for k, v in patch_words.items()}},
        "integration_patch_words": patch_words,
        "title": {"source": TITLE_SOURCE, "address": TITLE_OWNER, "bytes": 360,
                  "copy_bytes": TITLE_BYTES, "sha256": sha(data["fade"]["helper"]),
                  "copied_sha256": sha(data["title_carrier"]), "zero_tail_bytes": 40},
        "heap": {"base": HEAP_BASE, "size": HEAP_SIZE, "end": HEAP_END,
                 "additional_reserved_bytes": TITLE_BYTES},
        "english_job_patches": [{"offset": o, "before": b, "after": a} for o, b, a in JOB_PATCHES],
        "job_sha256": sha(new_job), "exe_changed_offsets": changed,
        "exe_changed_bytes_before_append": len(changed), "appended_bytes": 0,
        "raw_changed_sectors": sorted(sectors), "raw_changed_byte_offsets": raw_diffs,
        "disc_verification": verification, "all_iso_records_unchanged": True,
        "unchanged_other_file_count": len(entries) - len(targets),
        "unchanged_volume_sectors": volume, "unchanged_cue": True,
        "cache_helper_metadata_tail_contract_unchanged": True,
        "gates": {"fade_static_model_pass": True, "media_integrity_pass": True,
                  "runtime_pass": False},
        "builder_sha256": before["builder"], "native_source_sha256": before["cache_source"],
        "fade_source_sha256": before["fade_source"],
        "base_build_metadata": original_manifest,
        "limits": ["Static/media verification only; no game process was launched.",
                   "New code owner and English job changes still require runtime validation."],
    })
    write_json(output / "build.json", manifest)
    summary = {
        "schema": "srw3-native-title-cache-media-summary-v1", "media_integrity_pass": True,
        "runtime_pass": False, "game_processes": 0, "appended_bytes": 0,
        "cache_helper_bytes": 1832, "cache_copy_bytes": 1920,
        "cache_owner_bytes": 2048, "title_helper_bytes": 360, "title_owner_bytes": 400,
        "bootstrap_bytes": 120, "heap_base": HEAP_BASE, "heap_size": HEAP_SIZE,
        "heap_end": HEAP_END, "exe_bytes": len(new_exe), "exe_changed_bytes": len(changed),
        "job_changed_bytes": 2, "raw_changed_sectors": sorted(sectors),
        "raw_changed_bytes": sum(map(len, raw_diffs.values())),
        "input_sha256": before, "output_sha256": {**candidate["sha256"], "job": sha(new_job)},
        "title_helper_sha256": sha(data["fade"]["helper"]),
        "bootstrap_sha256": sha(data["bootstrap"]), "inputs_unchanged": True,
        "all_iso_records_unchanged": True, "all_other_sectors_identical": True,
        "independent_edc_p_q": True,
    }
    write_json(public_summary, summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="Create fresh private/build-01 media")
    parser.add_argument("--model", type=Path, default=HERE / "static-validation-01.json")
    args = parser.parse_args()
    if args.execute:
        result = build(execute=True, model=args.model)
    else:
        data = generated()
        result = {"mode": "source-only layout; no files written", "execute_required": True,
                  "bootstrap_bytes": len(data["bootstrap"]), "title_bytes": TITLE_BYTES,
                  "cache_helper_bytes": len(data["helper"]), "heap_base": HEAP_BASE,
                  "heap_size": HEAP_SIZE, "copy_end": data["labels"]["copy_end"],
                  "flush_call": data["labels"]["flush_call"]}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
