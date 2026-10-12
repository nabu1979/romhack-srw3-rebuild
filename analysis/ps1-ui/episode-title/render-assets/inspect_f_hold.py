# SPDX-License-Identifier: MIT
"""Read-only comparison of one pre-cleanup delay, using existing F evidence."""
import argparse
import json
import os
from pathlib import Path
import struct
from inspect_render_assets import ram_from_snapshot, require, sha

F_EXE_SHA = "8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d"
F_SNAPSHOT_SHA = "22c2d9d94ef34a5c92ddc3e4d146db43f5dad45a731bc93866186bd3b07b724d"


def build(exe_path, snapshot_path, events_path):
    exe, snapshot, event_bytes = [p.read_bytes() for p in (exe_path, snapshot_path, events_path)]
    require(sha(exe) == F_EXE_SHA, "Wrong F executable")
    require(sha(snapshot) == F_SNAPSHOT_SHA, "Wrong existing F title checkpoint")
    ew = lambda a: struct.unpack_from("<I", exe, a - 0x8000f800)[0]
    gates = {0x8005ef9c: 0x2c6200bf, 0x8005efa4: 0x2462ffff,
             0x8005efa8: 0xa2020019, 0x8005efb0: 0x24a50001,
             0x8005b578: 0x9202fff3, 0x8005b584: 0x2442ffff,
             0x8005b58c: 0xa202fff3}
    for a, value in gates.items():
        require(ew(a) == value, "F delay consumer changed: " + hex(a))
    ram = ram_from_snapshot(snapshot)
    rw = lambda a: struct.unpack_from("<I", ram, a & 0x1fffff)[0]
    require(ram[0x5ef68:0x5effc] == exe[0x5ef68 - 0x10000 + 0x800:0x5effc - 0x10000 + 0x800],
            "F snapshot code differs")
    require(ram[0x1c18cb] == 180 and ram[0x1c18cc] == 0xf0, "F hold/cleanup moved")
    root = rw(0x80146900)
    require(root == 0x801862e8 and rw(root + 16) == 0x801c18cc,
            "Checkpoint is not in F root hold")
    require(ram[(root + 25) & 0x1fffff] == 100, "F remaining delay differs")
    events = [json.loads(line) for line in event_bytes.splitlines()]
    milestones = {}
    for name, argument, frame, opcode in [("title_wait_entry", 0x801c178b, 322, 0x69),
                                         ("title_wait_exit", 0x801c178d, 601, 10),
                                         ("title_local_return", 0x801c1790, 621, 8)]:
        rows = [e for e in events if e.get("kind") == "vm_dispatch" and e.get("vm_argument_pc") == argument]
        require(len(rows) == 1 and rows[0]["frame"] == frame and rows[0]["vm_opcode"] == opcode,
                "F runtime milestone differs: " + name)
        milestones[name] = {"frame": frame, "vm_argument_pc": hex(argument)}
    return {"schema": 1, "scope": "One original F root hold; no new game execution",
            "exe_sha256": F_EXE_SHA, "snapshot_sha256": F_SNAPSHOT_SHA,
            "events_sha256": sha(event_bytes), "f_hold_script_pc": "0x801c18cb",
            "f_delay_updates": 180, "f_cleanup_spawn_pc": "0x801c18cc",
            "snapshot_root": hex(root), "snapshot_script_pc": "0x801c18cc",
            "snapshot_remaining_delay": 100,
            "snapshot_context": "Existing run10 final, 450 frames; pixel-identical to run08 frame450",
            "milestones": milestones, "consumer_gate_addresses": [hex(a) for a in gates],
            "third_comparison": {"delay_script_pc": "0x801c1ac5", "original_delay_updates": 102,
                "subsequent_ready_signal_pc": "0x801c1ac6",
                "minimal_duration_candidate": "Change only original 102 delay to 180 (+78 updates)",
                "warning": "Third child entrance overlaps its root delay; equal root delay does not prove equal fully-legible time"},
            "limits": ["Update counts are not converted to real-hardware seconds",
                "No precise first fully-legible-frame breakpoint exists in the saved trace",
                "The 279-frame F wait interval includes entrance, hold and cleanup",
                "No assertion that Third signal14-to-cleanup duration is its entire readable-title duration"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe", type=Path, required=True)
    p.add_argument("--snapshot", type=Path, required=True)
    p.add_argument("--events", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    require(not os.path.lexists(a.output), "Output must be new")
    require(a.output.resolve() not in [p.resolve() for p in (a.exe, a.snapshot, a.events)], "Output aliases input")
    result = build(a.exe, a.snapshot, a.events)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("PASS: existing F 180-update hold confirmed; no execution or game bytes output")


if __name__ == "__main__":
    main()
