# SPDX-License-Identifier: MIT
"""Decode only the two approved SFC actors at levels 1..4 from a pinned ROM.

This module contains no original payload, expected-damage constants, or combined
direction constants. It reads inputs, derives small stat rows, and optionally
packs those rows in memory. It never writes a source or runs a game/native image.
The fixed PS1/SFC associations are the separately checked name/mount identities;
pilot 161/169 remain record aliases, not a selected campaign identity.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct


ROM_SHA256 = "1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34"
EXE_SHA256 = "c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7"
LEVELS = (1, 2, 3, 4)
PS1_SPACE_SLOT = 3
SFC_SPACE_SLOT = 1
# ps1 robot, pilot, weapon; sfc robot, pilot record aliases, weapon
ACTOR_SPECS = (
    (211, 170, 784, 115, (20,), 178),
    (224, 322, 825, 135, (161, 169), 51),
)
TABLE_LAYOUT = {
    "row_format": "<BBH",
    "row_fields": ["attack_byte", "joint_percent", "defense_value"],
    "row_size": 4,
    "actor_order_ps1_robot_ids": [211, 224],
    "actor_row_offsets": [0, 16],
    "level_order": list(LEVELS),
    "weapon_base_power_format": "<HH",
    "weapon_base_power_offset": 32,
    "weapon_percent_format": "<BB",
    "weapon_percent_offset": 36,
    "total_bytes": 38,
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _uint(value, bits, name):
    _require(type(value) is int and 0 <= value < 1 << bits,
             f"{name} must be uint{bits}")
    return value


def _level(value):
    _require(type(value) is int and value in LEVELS,
             "Only levels 1..4 are approved")
    return value


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _lorom_offset(address):
    bank, low = (address >> 16) & 255, address & 65535
    _require(bank not in (0x7E, 0x7F) and low >= 0x8000,
             "Pointer is outside LoROM ROM space")
    return ((bank & 0x7F) << 15) | (low & 0x7FFF)


class _PinnedROM:
    def __init__(self, data):
        _require(type(data) is bytes, "ROM must be immutable bytes")
        _require(_sha256(data) == ROM_SHA256, "Unsupported SFC ROM hash")
        self.data = data

    def read(self, offset, length):
        _require(type(offset) is int and type(length) is int and
                 offset >= 0 and length >= 0 and offset + length <= len(self.data),
                 "Read outside ROM")
        return self.data[offset:offset + length]

    def u8(self, offset):
        return self.read(offset, 1)[0]

    def u16(self, offset):
        return int.from_bytes(self.read(offset, 2), "little")

    def record(self, kind, ident):
        tables = {"pilot": (0x20000, 0, 192),
                  "robot": (0x20FC2, 1, 208),
                  "weapon": (0x22F21, 0, 368)}
        _require(kind in tables, "Unsupported source record kind")
        table, minimum, end = tables[kind]
        _require(type(ident) is int and minimum <= ident < end,
                 "Source record ID outside checked table")
        result = _lorom_offset(0x040000 | self.u16(table + 2 * ident))
        self.read(result, 1)
        return result


def apply_packed_growth(base, packed, level):
    """Apply L high-nibble-first growth terms, not the PS1 (L - 1) rule."""
    _uint(base, 8, "base")
    _level(level)
    _require(type(packed) is bytes and len(packed) >= (level + 1) // 2,
             "Insufficient packed growth data")
    gain = sum((packed[i // 2] >> (4 if i % 2 == 0 else 0)) & 15
               for i in range(level))
    return min(255, base + gain)


def resolve_alias_record(record_offsets):
    """Accept one shared record; do not silently select among differing aliases."""
    _require(type(record_offsets) is dict and bool(record_offsets),
             "At least one source pilot alias is required")
    for ident, offset in record_offsets.items():
        _uint(ident, 8, "pilot alias ID")
        _uint(offset, 32, "pilot record offset")
    unique = set(record_offsets.values())
    _require(len(unique) == 1, "SFC pilot aliases have different ability records")
    return next(iter(unique))


def defense_value(armor_raw, piloting, reaction, limit):
    for name, value in (("armor_raw", armor_raw), ("piloting", piloting),
                        ("reaction", reaction), ("limit", limit)):
        _uint(value, 8, name)
    return armor_raw * 10 + min(piloting, limit) + min(reaction, limit)


def _stat(source, pilot_record, base_offset, group, shift, level):
    descriptor = source.u16(pilot_record + 0xB)
    pattern = (descriptor >> shift) & 7
    growth = _lorom_offset(0x040000 |
                         source.u16(0x22AB7 + 2 * (group * 8 + pattern)))
    return apply_packed_growth(source.u8(pilot_record + base_offset),
                               source.read(growth, (level + 1) // 2), level)


def _mounted_weapon_ids(source, robot_record):
    result = []
    for index in range(24):
        word = source.u16(robot_record + 0x16 + index * 2)
        if word == 0:
            return result
        _require(word & 0x8000 == 0, "Conditional SFC weapon list is unsupported")
        result.append(word & 0x3FF)
    raise ValueError("SFC weapon list did not terminate within its checked bound")


def _derive_actor(source, spec):
    pr, pp, pw, sr, aliases, sw = spec
    robot = source.record("robot", sr)
    pilot_records = {ident: source.record("pilot", ident) for ident in aliases}
    pilot = resolve_alias_record(pilot_records)
    weapon = source.record("weapon", sw)
    _require(_mounted_weapon_ids(source, robot).count(sw) == 1,
             "Selected SFC weapon is absent or ambiguous in the robot mount list")
    pilot_rank = (source.u16(pilot + 7) >> (3 * SFC_SPACE_SLOT)) & 7
    robot_rank = (source.u16(robot + 8) >> (3 * SFC_SPACE_SLOT)) & 7
    weapon_rank = (source.u16(weapon + 10) >> (3 * SFC_SPACE_SLOT)) & 7
    joint = 30 + 5 * (pilot_rank + robot_rank)
    weapon_percent = (0, 40, 50, 60, 70, 80, 90, 100)[weapon_rank]
    power = source.u8(weapon + 5) * 10
    rows = []
    for level in LEVELS:
        piloting = _stat(source, pilot, 0xD, 0, 12, level)
        attack = _stat(source, pilot, 0xF, 2, 6, level)
        reaction = _stat(source, pilot, 0x10, 3, 3, level)
        rows.append({
            "level": level,
            "attack_byte": attack,
            "defense_value": defense_value(source.u8(robot + 0x11), piloting,
                                            reaction, source.u8(robot + 0x12)),
            "joint_percent": joint,
            "weapon_base_power": power,
            "weapon_percent": weapon_percent,
        })
    return {
        "ps1_robot_id": pr, "ps1_pilot_id": pp, "ps1_weapon_id": pw,
        "sfc_robot_id": sr, "sfc_pilot_alias_ids": list(aliases),
        "sfc_weapon_id": sw,
        "pilot_identity_policy": "shared_record_alias_set",
        "pilot_unique_record_count": len(set(pilot_records.values())),
        "source_record_offsets": {"robot": robot, "pilot": pilot,
                                  "weapon": weapon},
        "space_ranks": {"pilot": pilot_rank, "robot": robot_rank,
                        "weapon": weapon_rank},
        "rows": rows,
    }


def derive_source_stats(rom, exe=None):
    """Return eight source-derived rows; optional EXE only validates its pin.

    Both inputs are immutable byte strings. No source bytes are included in the
    result. Weapon upgrades and native weapon/pilot stats never enter these rows.
    """
    source = _PinnedROM(rom)
    sources = {"sfc_rom": ROM_SHA256}
    if exe is not None:
        _require(type(exe) is bytes and _sha256(exe) == EXE_SHA256,
                 "Unsupported PS1 EXE hash")
        sources["ps1_exe"] = EXE_SHA256
    return {
        "schema_version": 1,
        "source_sha256": sources,
        "levels": list(LEVELS),
        "terrain": {"semantic": "space", "ps1_slot": PS1_SPACE_SLOT,
                    "sfc_slot": SFC_SPACE_SLOT},
        "growth_terms_policy": "L",
        "weapon_upgrade_policy": "excluded",
        "actors": [_derive_actor(source, spec) for spec in ACTOR_SPECS],
        "table_layout": dict(TABLE_LAYOUT),
    }


def row_for(bundle, robot_id, pilot_id, weapon_id, level, terrain="space"):
    """Select an approved live tuple; this does not validate other live gates."""
    _level(level)
    _require(terrain == "space", "Only the checked space semantic is approved")
    for name, value in (("robot_id", robot_id), ("pilot_id", pilot_id),
                        ("weapon_id", weapon_id)):
        _uint(value, 16, name)
    wanted = (robot_id, pilot_id, weapon_id)
    _require(wanted in [spec[:3] for spec in ACTOR_SPECS],
             "Unsupported PS1 robot/pilot/weapon association")
    matches = [a for a in bundle["actors"]
               if (a["ps1_robot_id"], a["ps1_pilot_id"], a["ps1_weapon_id"]) == wanted]
    _require(len(matches) == 1, "Missing or duplicate derived actor")
    rows = [row for row in matches[0]["rows"] if row["level"] == level]
    _require(len(rows) == 1, "Missing or duplicate derived level")
    return dict(rows[0])


def pack_runtime_tables(bundle):
    """Pack 32 stat bytes, two uint16 base powers, then two uint8 coefficients.

    This is a selfcode-generated table, not a ROM payload. Row offset is
    actor_index * 16 + (level - 1) * 4; field order is attack, joint, defense.
    """
    output, powers, percentages = bytearray(), [], []
    for spec in ACTOR_SPECS:
        rows = [row_for(bundle, *spec[:3], level) for level in LEVELS]
        _require(len({r["weapon_base_power"] for r in rows}) == 1 and
                 len({r["weapon_percent"] for r in rows}) == 1,
                 "Weapon scalars must be level-independent")
        for row in rows:
            output.extend(struct.pack("<BBH",
                _uint(row["attack_byte"], 8, "attack_byte"),
                _uint(row["joint_percent"], 8, "joint_percent"),
                _uint(row["defense_value"], 16, "defense_value")))
        powers.append(_uint(rows[0]["weapon_base_power"], 16, "weapon_base_power"))
        percentages.append(_uint(rows[0]["weapon_percent"], 8, "weapon_percent"))
    output.extend(struct.pack("<HHBB", *powers, *percentages))
    _require(len(output) == TABLE_LAYOUT["total_bytes"], "Unexpected table size")
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--exe", type=Path)
    args = parser.parse_args()
    result = derive_source_stats(args.rom.read_bytes(),
                                 args.exe.read_bytes() if args.exe else None)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
