#!/usr/bin/env python3
"""Read-only checks of bounded UI BOOT control-flow facts. Executes no guest code."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EVIDENCE = json.loads((HERE / 'source-evidence.json').read_text())
for name, expected in EVIDENCE['files'].items():
    actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit('source mismatch: ' + name)
boot = (ROOT / EVIDENCE['boot_path']).read_bytes()
base = 0x80010000 - 0x800
checks = []

def check(name, ok):
    if not ok:
        raise SystemExit('FAIL: ' + name)
    checks.append(name)

def u8(a):
    return boot[a-base]

def u32(a):
    return struct.unpack_from('<I', boot, a-base)[0]

def rel(a, size=2):
    return a + int.from_bytes(boot[a-base:a-base+size], 'little', signed=True)

def ins(a, opcode, rs=None, rt=None, immediate=None):
    w = u32(a)
    return (w >> 26 == opcode and
            (rs is None or (w >> 21) & 31 == rs) and
            (rt is None or (w >> 16) & 31 == rt) and
            (immediate is None or w & 65535 == immediate))

def jal(a, target):
    return u32(a) >> 26 == 3 and ((a & 0xf0000000) | ((u32(a) & 0x3ffffff) << 2)) == target

def branch(a, target):
    w = u32(a)
    n = (w & 65535) - (65536 if w & 0x8000 else 0)
    return w >> 26 in (4, 5, 6, 7) and a + 4 + n * 4 == target

def vm_edge(opcode_pc, opcode, target, size=2):
    return u8(opcode_pc) == opcode and rel(opcode_pc+1, size) == target

def vm_result(operand, result):
    # Only the two verified VM return classes, not a guest interpreter.
    kind, offset = result >> 12, result & 0xfff
    if kind == 5:
        return rel(operand + offset)
    if kind == 6:
        return operand + offset
    raise ValueError('unreviewed return class')

check('PS-X EXE load address', u32(0x8000f818) == 0x80010000)
for span in EVIDENCE['boot_spans']:
    a, z = int(span['start'], 16), int(span['end_exclusive'], 16)
    check('span ' + span['name'], hashlib.sha256(boot[a-base:z-base]).hexdigest() == span['sha256'])
for opcode, target in ((0x03,0x80069d60),(0x04,0x80069d98),(0x05,0x80069de0),
                       (0x06,0x80069e40),(0x08,0x80069f18),(0x0d,0x8006bc78),
                       (0x11,0x8006a21c),(0x12,0x8006a23c),(0x51,0x8006a5cc),
                       (0x52,0x8006b608),(0xbf,0x800ba230)):
    check('primary dispatch ' + hex(opcode), u32(0x8011dc08+opcode*4) == target)
for opcode,target in ((7,0x8006c1bc),(0x11,0x8006c508),(0x12,0x8006c530),
                      (0x13,0x8006c5a4),(0x14,0x8006c9c0),(0x19,0x8006d3ac)):
    check('card dispatch ' + hex(opcode), u32(0x8011e06c+opcode*4) == target)
check('VM result-class 5 branch', u32(0x80010490+5*4) == 0x80069bfc)
check('VM result-class 6 advance', u32(0x80010490+6*4) == 0x80069c48)
check('result flag writer', ins(0x8006a230,40,28,2,1037))
check('result flag reader', ins(0x8006a23c,36,28,2,1037))
check('script call pushes return after relative16', ins(0x80069e04,9,4,2,2))
check('SYS route caller', vm_edge(0x80016db0,5,0x8001699d))
check('SYS caller return opcode', u8(0x80016db3) == 0x12)
check('SYS caller no-load outcome', vm_result(0x80016db4,0x5000) == 0x80016e02)
check('SYS caller applied outcome', vm_result(0x80016db4,0x5002) == 0x80016db8)
check('adjacent numbered-data caller', vm_edge(0x80016d7c,5,0x8001670a))
check('menu branch index 3 selects SYS route', rel(0x80016d29+3*2) == 0x80016dac)
check('SYS read opcode and selector', u8(0x80016a0f) == 0x0d and u8(0x80016a10) == 7 and u8(0x80016a11) == 0)
check('validated file is not apply completion', vm_result(0x80016a10,0x6006) == 0x80016a16)
check('read I/O-error branch', vm_result(0x80016a10,0x5002) == 0x80016a1e)
check('read checksum-error branch', vm_result(0x80016a10,0x5004) == 0x80016a29)
check('mode0 apply caller', u8(0x80016a16) == 0x0d and u8(0x80016a17) == 0x13 and u8(0x80016a18) == 0)
check('mode0 apply accepted edge', vm_result(0x80016a17,0x6004) == 0x80016a1b)
check('mode0 apply rejected edge', vm_result(0x80016a17,0x5002) == 0x80016a3d)
check('success writes logical 1 then returns', u8(0x80016a1b) == 0x11 and u8(0x80016a1c) == 1 and u8(0x80016a1d) == 8)
check('different mode1 apply caller', u8(0x80016982) == 0x0d and u8(0x80016983) == 0x13 and u8(0x80016984) == 1)
check('apply class guard before copies', ins(0x8006c5bc,11,3,2,0xfe) and branch(0x8006c5c0,0x8006c5f0))
check('mode0 FE rejected before copies', branch(0x8006c5e8,0x8006c9a8))
check('mode1 FE reports non-success after copies', ins(0x8006c9a4,9,0,2,0x5002))
check('full file reader target', jal(0x8006c2a4,0x80057850))
check('file length comparison', branch(0x800578d8,0x800578e4))
check('read checksum helper', jal(0x8006c2c8,0x80057f20))
check('read validated code', ins(0x8006c2f8,9,0,2,0x6006))
check('retry exhaustion error dialog call', vm_edge(0x80016a23,5,0x80016b30))
check('error dialog shared entry', vm_edge(0x80016b34,3,0x80016bbf))
check('cancel prompt opcode51 mode0', u8(0x80016bd2) == 0x51 and u8(0x80016bd3) == 1 and u8(0x80016bd4) == 0)
check('Circle first branch code', ins(0x8006a7ac,12,16,2,0x20) and ins(0x8006a7bc,9,0,2,0x5002))
check('Cross branch code', ins(0x8006a7c0,12,16,2,0x40) and ins(0x8006a7c8,9,0,2,0x5004))
check('Cross leads to shared no-load reply', vm_result(0x80016bd3,0x5004) == 0x80016bf5)
check('confirm leads to semantic choice', vm_result(0x80016bd3,0x5002) == 0x80016be4)
check('semantic choice1 is shared no reply', vm_result(0x80016be5,0x5003) == 0x80016bf5)
check('shared no reply writes zero', u8(0x80016bfb) == 0x11 and u8(0x80016bfc) == 0)
check('shared prompt returns', u8(0x80016c00) == 8)
check('error dialog caller joins outcome branch', vm_edge(0x80016a26,3,0x800169d2))
check('no reply leaves SYS callee', vm_result(0x800169d3,0x5000) == 0x800169c3)
check('SYS no-load writes zero and returns', u8(0x800169c3) == 0x11 and u8(0x800169c4) == 0 and u8(0x800169c5) == 8)
check('success first calls scenario loader', u8(0x80016db8) == 0xbf and u8(0x80016db9) == 1 and u32(0x80122b94) == 0x800ba2b0)
check('scenario selector read from progress plus18 decimal', ins(0x800ba2c0,36,2,4,18))
check('scenario loader call', jal(0x800ba2c4,0x800b2198))
check('scenario loader status overwritten by handler success', ins(0x800ba2d0,9,0,2,0x6001))
check('scenario archive group14', ins(0x800b21a4,9,0,4,14))
check('scenario archive call', jal(0x800b21b8,0x80058fe8))
check('first rebuild script', vm_edge(0x80016dbd,6,0x800137de,4))
check('second postload helper script', vm_edge(0x80016dc5,5,0x800164d0))
check('resumed-map entry jump', vm_edge(0x80016dc8,4,0x80010b8d,4))
check('resumed-map entry sets logical1', u8(0x80010b8d) == 0x11 and u8(0x80010b8e) == 1)
check('conditional candidate bypasses new-map initializer', vm_result(0x80010bba,0x5002) == 0x80010cf9)
check('conditional map-input helper', vm_edge(0x80010cf9,5,0x80012dba))
check('candidate map-input opcode only', u8(0x80010d04) == 0x52)
check('serializer actor table file offset', ins(0x8006caac,9,20,7,0x5f8))
check('serializer robot table file offset', ins(0x8006caf4,9,20,7,0x1008))
check('serializer ammo compressed file offset', ins(0x8006cd2c,9,20,18,0x314))
check('serializer ammo row stride', ins(0x8006cdec,9,19,19,18))
check('serializer ammo row count', ins(0x8006cdf4,10,17,2,74))
check('load ammo clear size', ins(0x8006c894,9,0,6,0x534))
check('load ammo destination progress offset', ins(0x8006c89c,9,4,4,0x10a))
check('load ammo FF separator', ins(0x8006c8a8,9,0,6,255))
check('load ammo row stride', ins(0x8006c8c4,9,5,5,18))
# Original game save and cached OpenBIOS TOC behavior; no guest code executes.
check('new SYS helper caller from map save', vm_edge(0x80016e70,5,0x80016abb))
check('new SYS uses mode0 serializer', bytes(boot[0x80016afe-base:0x80016b01-base]) == bytes((13,20,0)))
check('new SYS success skips mode1 map serializer', vm_result(0x80016e74,0x5002) == 0x80016ef1)
check('ordinary map save uses mode1 serializer', bytes(boot[0x80016ee0-base:0x80016ee3-base]) == bytes((13,20,1)))
check('mode0 serializer conditionally marks no-map FE', ins(0x8006ca10,9,0,2,0xfe) and ins(0x8006ca20,40,3,2,16))
check('writer enumerates filenames', jal(0x8006c3d4,0x80057704))
check('writer tests matching filename', jal(0x8006c3e0,0x800577d0))
check('absent filename takes create branch', branch(0x8006c3e8,0x8006c434))
check('existing filename passes create0', ins(0x8006c40c,43,29,0,24))
check('absent filename passes create1', ins(0x8006c448,9,0,2,1) and ins(0x8006c454,43,29,2,24))
check('create flag skips creation open when not1', branch(0x8005798c,0x800579bc))
check('creation open includes 0200', jal(0x80057998,0x8010b280) and ins(0x8005799c,13,5,5,0x200))
check('ordinary data open is mode2', jal(0x800579bc,0x8010b280) and ins(0x800579c0,9,0,5,2))
check('map wait is pending counter read', ins(0x800ddb98,35,2,2,4))
check('map wait requires count0', branch(0x800ddba0,0x800ddbbc))
check('map wait requires state2', ins(0x800ddbac,9,0,2,2) and branch(0x800ddbb0,0x800ddbbc))
check('map wait returns advance', ins(0x800ddbb8,9,0,2,0x6001))
check('postapply script helper is immediate return', vm_edge(0x80016dba,5,0x80016e09) and u8(0x80016e09)==8)
check('map input sub0 table target', u32(0x8011e054)==0x8006b64c)
check('map input exact selector mode and mask', bytes(boot[0x80010d04-base:0x80010d08-base]) == bytes((0x52,0,1,0x7f)))
check('battle primary89 dispatch identity', u32(0x8011dc08+0x89*4)==0x800934f4)
check('owned battle admission table', u32(0x80122770)==0x8009426c and u32(0x80122774)==0x800957a8)
bios = (ROOT/EVIDENCE['bios_path']).read_bytes()
def bi(a, op, rs=None, rt=None, imm=None):
    w = struct.unpack_from('<I',bios,a-0xbfc00000)[0]
    return (w>>26==op and (rs is None or (w>>21)&31==rs) and
            (rt is None or (w>>16)&31==rt) and (imm is None or w&65535==imm))
def bj(a,t):
    w=struct.unpack_from('<I',bios,a-0xbfc00000)[0]
    return w>>26==3 and ((a&0xf0000000)|((w&0x3ffffff)<<2))==t
for span in EVIDENCE['bios_spans']:
    a,z=int(span['start'],16),int(span['end_exclusive'],16)
    check('BIOS span '+span['name'],hashlib.sha256(bios[a-0xbfc00000:z-0xbfc00000]).hexdigest()==span['sha256'])
check('BIOS enumeration cached TOC base',bi(0xbfc01ad0,9,17,17,0x4e28))
check('BIOS enumeration requires occupied first block',bi(0xbfc01ae4,9,0,22,0x51))
check('BIOS existing open searches cached TOC',bj(0xbfc01ecc,0xbfc01a84))
check('BIOS create writes TOC',bj(0xbfc01da4,0xbfc0175c))
check('BIOS device init checks header M',bi(0xbfc01960,9,0,2,0x4d))
check('BIOS device init checks header C',bi(0xbfc01968,9,0,2,0x43))
for name, expected in EVIDENCE['files'].items():
    check('unchanged ' + name, hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected)
print(json.dumps({'schema':'srw-continue-static-checks-v1','passed':len(checks),'checks':checks,
                  'guest_executed':False,'live_hook_ready':False,'full_rebuild_proven':False,
                  'scope':'source identity, bounded dispatch/branch facts; not whole-program proof'},indent=2))
