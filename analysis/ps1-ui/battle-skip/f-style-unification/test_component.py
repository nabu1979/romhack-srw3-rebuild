# SPDX-License-Identifier: MIT
"""Independent emitted initializer-chain check, not emulator/runtime evidence.

Uses authenticated accepted v1.1 and an already generated candidate component.
No media modification, fixture mutation, or external publication.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import struct
import build_component as b


def run(files, candidate):
    files, candidate = Path(files), Path(candidate)
    blobs, _, _ = b.authenticate(files)
    report = json.loads((candidate/'BUILD.json').read_text())
    core = (candidate/'SKIP.BIN').read_bytes()
    wrapper = (candidate/'SRW3MOD.EXE').read_bytes()
    b.need(b.sha(core) == report['core_sha256'], 'Candidate core identity')
    b.need(b.sha(wrapper) == report['wrapper_sha256'], 'Candidate wrapper identity')
    p = b.UI/'episode-title/index-cache-native/native_model.py'
    s = importlib.util.spec_from_file_location('f_component_init_model', p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    machines = []
    size = report['display_state_bytes']
    b.need(0 < size <= 0x2000 and size % 4 == 0, 'Word-aligned state test bounds')
    for source, entry in ((blobs['SKIP.BIN'], b.OLD_INIT), (core, b.INIT)):
        g = dict(rows=[dict(pc=b.BASE+i, word=struct.unpack_from('<I', source, i)[0])
                       for i in range(0, len(source), 4)], bootstrap_rows=[], labels={})
        c = m.Machine(g, entry, seed=19)
        c.put_bytes(b.BASE, source)
        c.put_bytes(0x80210000, bytes([0xA5])*0x12000)
        before = c.snapshot()
        c.run({before['r'][31]}, limit=100000)
        for r in (16,17,18,19,20,21,22,23,28,29,30,31):
            b.need(c.r[r] == before['r'][r], 'Initializer preserved register '+str(r))
        b.need(c.get_bytes(b.BASE, len(source)) == source, 'Initializer code/payload unchanged')
        machines.append(c)
    old, new = machines
    b.need(old.get_bytes(0x80210000, 0x10000) == new.get_bytes(0x80210000, 0x10000),
           'Every retained external metadata byte identical')
    b.need(new.get_bytes(b.STATE, size) == bytes(size), 'Complete new state clear')
    b.need(new.get_bytes(b.STATE+size, 0x2000-size) == bytes([0xA5])*(0x2000-size),
           'No write beyond new state')
    b.need(new.trace.count(b.OLD_INIT) == 1, 'Actual old init chained once')
    b.need(all((files/n).read_bytes() == data for n,data in blobs.items()), 'Input preservation')
    return dict(schema='srw3-f-style-independent-init-test-v1', passed=True,
                core_sha256=b.sha(core), old_init_instructions=old.step_count,
                new_init_instructions=new.step_count, old_metadata_identical=True,
                new_state_zero=True, adjacent_state_unchanged=True,
                abi_preserved=True, code_payload_unchanged=True,
                old_init_called_once=True, game_runtime_verified=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--files', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    a = p.parse_args(); print(json.dumps(run(a.files, a.candidate), indent=2))
