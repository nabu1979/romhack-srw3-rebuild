"""Authored synthetic bytes only; no ROM, save, runtime, or game execution."""
from dataclasses import replace
from hashlib import sha256
import unittest
import tape


def setup():
    sources, plans = [], []
    for i, n in enumerate(tape.CAPACITIES):
        data = bytes((j * 13 + 29 + i) & 255 for j in range(n + 32))
        body = data[16:16+n]
        sources.append(tape.Source(data, sha256(data).hexdigest(), len(data), 16,
                                   sha256(body).hexdigest()))
        plans.append(tape.SpanPlan(tape.ADDRESSES[i], n,
                     (tape.Edit(1, body[1:3], bytes(x ^ 0xA5 for x in body[1:3])),)))
    return tuple(sources), tuple(plans)


class CandidateTests(unittest.TestCase):
    def test_exact_auth_and_finite_delta(self):
        sources, plans = setup()
        candidate = tape.compile_candidate(sources, plans)
        self.assertFalse(candidate.runtime_qualified)
        self.assertEqual(candidate.changed_offsets, ((1, 2), (1, 2)))
        for old, new in zip(candidate.originals, candidate.replacements):
            self.assertEqual(old[:1], new[:1])
            self.assertEqual(old[3:], new[3:])
        self.assertRaises(ValueError, tape.require_runtime_tape, candidate)

    def test_every_original_byte_authenticates(self):
        sources, plans = setup()
        for index, source in enumerate(sources):
            for at in range(len(source.content)):
                raw = bytearray(source.content); raw[at] ^= 1
                changed = list(sources); changed[index] = replace(source, content=bytes(raw))
                with self.subTest(index=index, at=at):
                    self.assertRaises(ValueError, tape.compile_candidate, tuple(changed), plans)

    def test_bad_source_shapes(self):
        sources, plans = setup()
        for field, value in (("expected_size", 0), ("expected_size", True),
                             ("expected_size", 1), ("expected_sha256", "0" * 64),
                             ("expected_sha256", "f" * 63), ("expected_span_sha256", "0" * 64),
                             ("span_offset", -1), ("span_offset", 49),
                             ("content", bytearray(sources[0].content))):
            bad = (replace(sources[0], **{field: value}), sources[1])
            self.assertRaises(ValueError, tape.compile_candidate, bad, plans)
        self.assertRaises(ValueError, tape.compile_candidate, sources[:1], plans)
        self.assertRaises(ValueError, tape.compile_candidate, list(sources), plans)
        self.assertRaises(ValueError, tape.compile_candidate, sources, list(plans))

    def test_bad_edit_shapes(self):
        sources, plans = setup()
        edit = plans[0].edits[0]
        edits = [
            (replace(edit, offset=-1),), (replace(edit, offset=True),),
            (replace(edit, offset=279),), (replace(edit, expected=b""),),
            (replace(edit, replacement=b"x"),), (replace(edit, expected=b"zz"),),
            (replace(edit, replacement=edit.expected),), (edit, edit),
            (replace(edit, offset=2), edit), ("untyped",),
            (replace(edit, replacement=bytearray(edit.replacement)),),
        ]
        for bad in edits:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, tape.compile_candidate, sources,
                                  (replace(plans[0], edits=bad), plans[1]))
        for field, value in (("address", plans[0].address + 1), ("capacity", 279), ("edits", [])):
            self.assertRaises(ValueError, tape.compile_candidate, sources,
                              (replace(plans[0], **{field: value}), plans[1]))

    def test_tail_and_complete_mutation_extent(self):
        sources, plans = setup()
        bodies = tuple(s.content[s.span_offset:s.span_offset+n] for s, n in zip(sources, tape.CAPACITIES))
        for i in range(2):
            for at in range(tape.CAPACITIES[i]):
                plan = replace(plans[i], edits=(tape.Edit(at, bodies[i][at:at+1], bytes([bodies[i][at] ^ 1])),))
                changed = list(plans); changed[i] = plan
                candidate = tape.compile_candidate(sources, tuple(changed))
                self.assertEqual(candidate.changed_offsets[i], (at,))


def synthetic_palette(first):
    pairs, count = (2, 16) if first else (4, 8)
    body = bytearray([0xE0, 17, 34, 51, 68, 85, 102, 0xEC, 2])
    for i in range(pairs):
        body.extend([0xE1, 23+i, 0, 3, 0, 77, 8])
    body.extend([0xEC, 1]); site = len(body)
    body.extend([0xF8, count]); body.extend((9-site-2).to_bytes(2, "little", signed=True))
    body.append(0xFF)
    return bytes(body)


def simulate_palette(body):
    pc = delay = counter = 0
    trace = []
    for frame in range(300):
        if delay:
            delay -= 1
            continue
        for _ in range(1024):
            op = body[pc]
            if op < 0xBF:
                delay = (op - 1) & 255; pc += 1
                break
            if op == 0xEC:
                pc += 1
            elif op in (0xE0, 0xE1):
                trace.append(body[pc:pc+7]); pc += 7
            elif op == 0xF8:
                if not counter:
                    counter = body[pc+1]
                counter = (counter - 1) & 255
                pc = pc+2+int.from_bytes(body[pc+2:pc+4], "little", signed=True) if counter else pc+4
            elif op == 0xF5:
                if body[pc+1] != 0x9F:
                    raise ValueError("unknown signal")
                trace.append(b"ack31"); pc += 2
            elif op == 0xFF:
                return frame+1, trace, counter, delay
            else:
                raise ValueError("unknown task opcode")
        else:
            raise ValueError("not bounded within pass")
    raise ValueError("not retired")


class PaletteTests(unittest.TestCase):
    def test_finite_order_and_exact_delta(self):
        for first in (True, False):
            original = synthetic_palette(first)
            kept = tape._palette_body(original, first, False)
            short = tape._palette_body(original, first, True)
            old_result = simulate_palette(kept)
            new_result = simulate_palette(short)
            self.assertEqual(old_result[0], 19 if first else 11)
            self.assertEqual(new_result[0], 4)
            self.assertEqual(old_result[1:], new_result[1:])
            self.assertEqual(len(kept), len(original)+2)
            self.assertEqual(kept[-3:], b"\xf5\x9f\xff")
            self.assertEqual([i for i,(a,b) in enumerate(zip(kept,short)) if a != b], [8,24 if first else 38])
            self.assertEqual(sum(call[:1] == b"\xe1" for call in new_result[1]), 32)
            self.assertEqual(new_result[1][-1], b"ack31")
            zero = bytearray(original); zero[8] = 0
            self.assertGreater(simulate_palette(bytes(zero))[0], 255)

    def test_every_control_byte_rejects_unknown_shape(self):
        for first in (True, False):
            original = synthetic_palette(first)
            sites = [0,7,8,9,16,23,24,25,26,27,28,29] if first else [0,7,8,9,16,23,30,37,38,39,40,41,42,43]
            for at in sites:
                for byte in range(256):
                    if original[at] == byte:
                        continue
                    bad = bytearray(original); bad[at] = byte
                    self.assertRaises(ValueError, tape._palette_body, bytes(bad), first, True)
            self.assertRaises(ValueError, tape._palette_body, original[:-1], first, True)
            self.assertRaises(ValueError, tape._palette_body, original+b"\xff", first, True)

    def test_fake_source_never_qualifies(self):
        for asset_id in (154,57):
            size = tape.ASSET_SPECS[asset_id][0]
            self.assertRaises(ValueError, tape.palette_fragment, bytes(size), asset_id)
        self.assertRaises(ValueError, tape.palette_fragment, b"", 0)

    def test_four_walk_intro_floor(self):
        # Reachable positions are AFTER source7/6/5/4; the final pass performs
        # F7/C4/F9/F6. Test both possible positions in the full task walk.
        for start in range(1,5):
            for intro_first in (False,True):
                cursor = start; settled = ack = False
                last = [7,6,5,4][start-1]
                for frame in range(4):
                    for actor in (("intro","palette") if intro_first else ("palette","intro")):
                        if actor == "palette" and frame == 3:
                            ack = True
                        if actor == "intro" and not settled:
                            if cursor == 4:
                                settled = True
                            else:
                                last = [7,6,5,4][cursor]; cursor += 1
                self.assertTrue(ack and settled and last == 4)


if __name__ == "__main__":
    unittest.main()
