#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read a pre-existing Linux state, never acquire new runtime state or modify it."""
import argparse, hashlib, json, pathlib, struct, zlib
p = argparse.ArgumentParser()
p.add_argument('state', type=pathlib.Path)
a = p.parse_args()
data = a.state.read_bytes()
if not 36 <= len(data) <= 64 * 1024 * 1024:
    raise ValueError('Invalid state format or bounded field')
h = struct.unpack_from('<9I', data)
if not (h[0] == 1347639362 and h[1] == 9 and (0 < h[7] <= 64)):
    raise ValueError('Invalid state format or bounded field')
pos = 36
ram = None
for _ in range(h[7]):
    if not pos + 16 <= len(data):
        raise ValueError('Invalid state format or bounded field')
    tag, flags, n = struct.unpack_from('<IIQ', data, pos)
    pos += 16
    if not (n <= 64 * 1024 * 1024 and pos + n <= len(data)):
        raise ValueError('Invalid state format or bounded field')
    block = data[pos:pos + n]
    pos += n
    if tag != 2:
        continue
    if not ram is None:
        raise ValueError('Invalid state format or bounded field')
    if flags == 1:
        raw = struct.unpack_from('<I', block)[0]
        if not raw == 2 * 1024 * 1024:
            raise ValueError('Invalid state format or bounded field')
        dec = zlib.decompressobj()
        ram = dec.decompress(block[4:], raw + 1)
        if not (len(ram) == raw and dec.eof and (not dec.unused_data)):
            raise ValueError('Invalid state format or bounded field')
    else:
        if not (flags == 0 and len(block) == 2 * 1024 * 1024):
            raise ValueError('Invalid state format or bounded field')
        ram = block
if not (pos == len(data) and ram is not None):
    raise ValueError('Invalid state format or bounded field')

def u(addr, n=1):
    off = addr & 536870911
    if not off + n <= len(ram):
        raise ValueError('Invalid state format or bounded field')
    return int.from_bytes(ram[off:off + n], 'little')
units, robots, pilots = (u(x, 4) for x in (2148777256, 2148777268, 2148777272))
out = {'state_sha256': hashlib.sha256(data).hexdigest(), 'ram_sha256': hashlib.sha256(ram).hexdigest(), 'moment': 'Saved pre-confirmation state7, not the later callsite', 'global_mode_byte': u(2148860817), 'actors': []}
for side in (0, 1):
    slot = u(2148777980 + side)
    ws = u(2148778156 + side)
    if not slot < 128:
        raise ValueError('Invalid state format or bounded field')
    unit = units + slot * 16
    robot = robots + u(unit + 2) * 30
    pilot = pilots + u(robot + 16) * 12
    x, y = (u(unit), u(unit + 1))
    w2, w4, w6 = (u(robot + k, 2) for k in (2, 4, 6))
    out['actors'].append({'side': side, 'map_slot': slot, 'robot_id': u(robot, 2), 'pilot_id': u(pilot, 2), 'level': u(pilot + 2), 'morale': u(pilot + 9), 'position': [x, y], 'movement': u(unit, 4) >> 27 & 3, 'tile': u(u(2148863216, 4) + 64 * y + x), 'status_word': u(unit + 8, 4), 'hp': u(robot + 22, 2), 'en': u(robot + 24, 2), 'variant': w2 >> 9 & 15, 'parts': [u(robot + 18 + i) for i in range(4)], 'mech_stages': {'hp': w2 >> 13 | (w4 & 1) << 3, 'en': w4 >> 1 & 15, 'armor': w4 >> 5 & 15, 'limit': w4 >> 9 & 15, 'dex': w4 >> 13 | (w6 & 1) << 3}, 'weapon_slot': ws, 'weapon_stage': u(robot + 7 + ws // 2) >> (0 if ws & 1 else 4) & 15})
if not hashlib.sha256(a.state.read_bytes()).hexdigest() == out['state_sha256']:
    raise ValueError('Invalid state format or bounded field')
print(json.dumps(out, indent=2))
