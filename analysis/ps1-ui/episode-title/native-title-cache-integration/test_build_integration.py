# SPDX-License-Identifier: MIT
"""Read-only layout, input-bound and synthetic bootstrap checks.

Run with PYTHONDONTWRITEBYTECODE=1 under normal Python and Python -O; compare
stdout byte for byte. This never calls build(execute=True), launches a game,
or writes a binary, manifest, or media image.
"""
import hashlib
import json
from pathlib import Path

import build_integration as b


def must_fail(callback, message):
    try:
        callback()
    except ValueError:
        return
    raise ValueError("Negative control did not reject: " + message)


def main():
    data = b.generated()
    cache = data["original_cache"]
    require = b.require
    model_path = b.ROOT / "episode-title/index-cache-native/public/native_model.py"
    model = b.load_module(model_path, "integration_bootstrap_model")
    checked_inputs = {"builder": Path(b.__file__).resolve(),
                      "test": Path(__file__).resolve(), "model": model_path,
                      "cache_source": b.paths()["cache_source"],
                      "fade_source": b.paths()["fade_source"],
                      "exe": b.paths()["exe"], "job": b.paths()["job"]}
    before_hashes = {name: b.digest(path) for name, path in checked_inputs.items()}
    checks = []

    require(len(data["bootstrap"]) == 120 and len(data["carrier"]) == 2048,
            "Fixed carrier/bootstrap sizes")
    require(data["carrier"][128:] == cache["carrier"][128:],
            "Existing1920-byte cache helper/padding source exact")
    require(data["title_carrier"][:360] == data["fade"]["helper"] and
            data["title_carrier"][360:] == bytes(40), "Separate400-byte title source")
    require(data["labels"]["copy_begin"] == cache["labels"]["copy_begin"] and
            data["labels"]["copy_end"] == cache["labels"]["copy_end"],
            "Original cache-copy PC boundaries")
    require(data["bootstrap"][:52] == cache["bootstrap"][:52], "Original copy prefix exact")
    require(data["labels"]["flush_call"] - cache["labels"]["flush_call"] == 44 and
            data["labels"]["flush_return"] - cache["labels"]["flush_return"] == 44,
            "Flush boundaries shifted by the second copy only")
    require(0x8015E174 + 400 == b.HEAP_BASE and b.HEAP_BASE + b.HEAP_SIZE == b.HEAP_END,
            "New exact owner and unchanged heap end")
    require(0x80140000 - 0x4190 == b.TITLE_SOURCE and
            b.TITLE_SOURCE + b.TITLE_BYTES == 0x8013C000,
            "Signed original BSS/carrier boundary")
    checks.append("fixed_owner_and_bootstrap_layout")

    # Read-only actual-input patch planning: all resulting bytes stay in memory.
    old_exe = checked_inputs["exe"].read_bytes()
    old_job = checked_inputs["job"].read_bytes()
    new_exe, words, changed = b.patch_exe(old_exe, data)
    new_job = b.patch_job(old_job)
    require(len(new_exe) == len(old_exe) == b.BOOT_BYTES, "No EXE growth")
    require(new_exe[:2048] == old_exe[:2048], "Complete EXE header unchanged")
    require(new_exe[-1920:] == old_exe[-1920:], "Cache helper and padding unchanged")
    require(b.at(new_exe, b.TITLE_SOURCE, 400) == data["title_carrier"], "Embedded title carrier")
    require(b.at(new_exe, 0x8013C000, 128) == data["bootstrap"].ljust(128, b"\0"),
            "Embedded new bootstrap")
    require(b.word(new_exe, 0x800542C8) == 0x2484E300, "Heap operand E300")
    require(len(words) == 7 and all(b.word(new_exe, address) == word for address, word in words.items()),
            "One heap and six fade patch words")
    require([index for index, (left, right) in enumerate(zip(old_job, new_job)) if left != right] ==
            [0x1BCE, 0x1CA8], "Only two approved native English job bytes")
    require(new_job[0x1AC5] == 180, "Title hold retained")
    checks.append("private_input_patch_bounds")
    must_fail(lambda: b.build(execute=False), "Build without --execute")
    must_fail(lambda: b.patch_job(old_job, ((0x1BCE, 0xC3, 0xC4),)), "Partial/different job patch list")
    bad_job = bytearray(old_job)
    bad_job[0x1BCE] ^= 1
    must_fail(lambda: b.patch_job(bytes(bad_job)), "Changed job identity")
    bad_exe = bytearray(old_exe)
    bad_exe[b.TITLE_SOURCE - 0x8000F800] = 1
    must_fail(lambda: b.patch_exe(bytes(bad_exe), data), "Changed source-carrier identity")
    checks.append("four_fail_closed_negative_controls")

    # Native bootstrap model includes the actual generated branch/load delays.
    # The FlushCache callee is an adversarial ABI stub, not an emulated BIOS.
    cache_base, cache_helper, cache_tail = 0x8015D974, 0x8015D9B4, 0x8015E134
    cases = []
    for seed in range(12):
        current = model.Machine(data, "bootstrap_entry", seed=seed)
        baseline = model.Machine(cache, "bootstrap_entry", seed=seed)
        for machine, carrier in ((current, data["carrier"]), (baseline, cache["carrier"])):
            machine.put_bytes(0x8013C000, carrier)
            machine.put_bytes(cache_helper, bytes([0xA5]) * 1920)
            machine.put_bytes(cache_base, bytes([0x67]) * 64)
            machine.put_bytes(cache_tail, bytes([0x89]) * 64)
        current.put_bytes(b.TITLE_SOURCE, data["title_carrier"])
        current.put_bytes(b.TITLE_OWNER, bytes([0xB6]) * b.TITLE_BYTES)
        current.put_bytes(b.TITLE_END, bytes([0x9A]) * 16)
        before = current.snapshot()

        def at_flush(machine):
            require(machine.get_bytes(cache_helper, 1920) == cache["helper"].ljust(1920, b"\0"),
                    "Cache copied before the single FlushCache")
            require(machine.get_bytes(b.TITLE_OWNER, 400) == data["title_carrier"],
                    "Title copied before the single FlushCache")
            require(machine.r[29] == before["r"][29] - 24, "Original temporary stack frame")

        current.flush_hook = at_flush
        current.run([0x80054274])
        baseline.run([0x80054274])
        require(current.r == baseline.r and current.hi == baseline.hi and current.lo == baseline.lo,
                "Same terminal registers/HI/LO as original bootstrap with same ABI stub")
        require(current.r[29] == before["r"][29] and current.r[31] == before["r"][31],
                "Incoming loader SP/RA restored")
        require(current.min_sp == before["r"][29] - 24 and len(current.calls) == 1,
                "One FlushCache and no larger stack frame")
        require(current.get_bytes(cache_base, 64) == bytes([0x67]) * 64 and
                current.get_bytes(cache_tail, 64) == bytes([0x89]) * 64,
                "Cache metadata and tail untouched by both copies")
        require(current.get_bytes(b.TITLE_END, 16) == bytes([0x9A]) * 16, "Title copy exact upper bound")
        cache_writes = [write for write in current.writes if cache_helper <= write[1] < cache_helper + 1920]
        title_writes = [write for write in current.writes if b.TITLE_OWNER <= write[1] < b.TITLE_END]
        require([write[1] for write in cache_writes] == list(range(cache_helper, cache_helper + 1920, 4)),
                "Exactly480 unchanged cache-copy stores")
        require([write[1] for write in title_writes] == list(range(b.TITLE_OWNER, b.TITLE_END, 4)),
                "Exactly100 title-copy stores")
        require(len(current.writes) == 581, "Only580 copy stores and one original RA spill")
        require(current.get_bytes(b.TITLE_SOURCE, 400) == data["title_carrier"], "Copy source remains intact")
        # Model the later original BSS clear only after return to original entry.
        current.put_bytes(0x8013BE70, bytes(0x8015D970 - 0x8013BE70))
        require(current.get_bytes(cache_helper, 1920) == cache["helper"].ljust(1920, b"\0") and
                current.get_bytes(b.TITLE_OWNER, 400) == data["title_carrier"],
                "Both copied code owners survive subsequent original BSS clear")
        cases.append({"seed": seed, "instructions": current.step_count,
                      "cache_stores": len(cache_writes), "title_stores": len(title_writes),
                      "flush_calls": len(current.calls), "temporary_stack_bytes": 24})
    checks.append("twelve_load_delay_bootstrap_cases")
    after_hashes = {name: b.digest(path) for name, path in checked_inputs.items()}
    require(before_hashes == after_hashes, "Protected inputs unchanged")
    print(json.dumps({
        "schema": "srw3-native-title-cache-build-model-v1", "passed": True,
        "checks": checks, "bootstrap_cases": cases,
        "input_sha256": before_hashes, "inputs_unchanged": True,
        "bootstrap_bytes": len(data["bootstrap"]), "bootstrap_sha256": b.sha(data["bootstrap"]),
        "title_carrier_bytes": len(data["title_carrier"]),
        "title_carrier_sha256": b.sha(data["title_carrier"]),
        "planned_exe_sha256": b.sha(new_exe), "planned_job_sha256": b.sha(new_job),
        "planned_exe_changed_bytes": len(changed),
        "media_builds": 0, "game_processes": 0,
        "limits": ["Synthetic FlushCache ABI stub; BIOS/hardware behavior not proven.",
                   "No media serialization, runtime owner observation, audio or video test."]
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
