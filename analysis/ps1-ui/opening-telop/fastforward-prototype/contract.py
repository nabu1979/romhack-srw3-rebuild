# SPDX-License-Identifier: MIT
"""Bounded six-byte opening narration redirect, never an original-file patcher."""
import hashlib
import struct

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
DISC_SHA = 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7'
BIOS_SHA = '23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'
APP_SHA = 'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec'
BASE = 0x8018F060
BEGIN, END = 0x3251, 0x32B8
WINDOW_SHA = 'c8f152ea02dfb360ae84462069ce55e65969e4090f26bbda43c8a6cedc17f0d7'
PATCH = [(0x3276 + 2*i, 14 + 6*i, 19 + 6*i) for i in range(6)]
GATES = {
  0x8011DC14:0x80069D60, 0x8011DC50:0x8006A23C,
  0x800104A4:0x80069BFC, 0x800104A8:0x80069C48,
  0x800104C4:0x80069CFC, 0x800104CC:0x80069D28,
  0x8006A23C:0x9382040D, 0x8006A244:0x00021040, 0x8006A24C:0x34425000,
  0x80069D94:0x3402F000, 0x800DCF64:0x24026004,
  0x80123574:0x800DD070, 0x8012391C:0x800EF85C, 0x80123920:0x800EF838,
  0x800DD078:0x0C015504, 0x800DD07C:0x3C040E00,
  0x800EF840:0x2404000F, 0x800EF844:0x0C01A5D6,
  0x800EF848:0x00002821, 0x800EF850:0x3402D001,
  0x800EF888:0xA023C0FD, 0x800EAEE4:0xAC620A28,
  0x800E9804:0xAC800A28, 0x800EA770:0x944257E2,
  0x800EA778:0x00441024, 0x800EA77C:0x14400003,
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def validate(exe, sce):
    require(sha(exe) == EXE_SHA, 'Wrong established EXE hash')
    require(sha(sce) == SCE_SHA, 'Wrong established scenario hash')
    for address, expected in GATES.items():
        require(struct.unpack_from('<I', exe, address - 0x8000F800)[0] == expected,
                'Instruction gate: '+hex(address))
    return validate_window(sce[BEGIN:END])

def validate_window(window):
    require(len(window) == END-BEGIN, 'Wrong scene-window length')
    require(sha(window) == WINDOW_SHA, 'Wrong scene-window hash')
    for i, (slot, old, new) in enumerate(PATCH):
        require(struct.unpack_from('<h', window, slot-BEGIN)[0] == old, 'Table slot')
        target = slot + old
        require(window[target-BEGIN:target-BEGIN+5] == bytes([0x62,0,0x7a,1,i+1]),
                'Only the six established narration requests')
        require(window[target-BEGIN+5] == 3, 'Expected original return branch')
        arg = target+6
        require(arg+struct.unpack_from('<h',window,arg-BEGIN)[0] == 0x3268,
                'Original one-tick poll return')
        require(slot+new == target+5, 'Redirect landing')
    require(window[0x32b4-BEGIN:] == bytes([0x62,4,0xa2,4]), 'Required cleanup')
    return True

def redirect_copy(window):
    """Pure bounded buffer copy. Callers must never write this over an input."""
    validate_window(window)
    out = bytearray(window)
    for slot, old, new in PATCH:
        out[slot-BEGIN] = new
    require([BEGIN+i for i,(a,b) in enumerate(zip(window,out)) if a != b] == [p[0] for p in PATCH],
            'Changed bytes outside six slots')
    return bytes(out)

def model_case(window, index, stack_depth=3):
    """Local VM boundary model only; not a general scenario interpreter."""
    require(type(index) is int and 0 <= index <= 7, 'Signal outside table')
    slot=0x3274+2*index
    target=slot+struct.unpack_from('<h',window,slot-BEGIN)[0]
    if index in (0,7):
        require(target==0x32b4 and window[target-BEGIN:target-BEGIN+4]==bytes([0x62,4,0xa2,4]), 'Cleanup target')
        return {'cleanup':True,'target':target,'stack_depth':stack_depth}
    voice=False
    p=target
    if window[p-BEGIN] == 0x62:
        require(window[p-BEGIN:p-BEGIN+5] == bytes([0x62,0,0x7a,1,index]), 'Unexpected voice')
        voice=True
        p+=5 # opcode fetch + return6004 from argument pointer
    require(window[p-BEGIN]==3, 'Return branch missing')
    branch_argument=p+1
    destination=branch_argument+struct.unpack_from('<h',window,branch_argument-BEGIN)[0]
    require(destination==0x3268, 'Poll return mismatch')
    require(window[destination-BEGIN:destination-BEGIN+3]==bytes([0x0a,1,0]), 'Wait contract')
    return {'voice':voice,'branch_opcode':p,'branch_argument':branch_argument,
            'stack_depth':stack_depth,'poll':destination,'yield_argument':0x326c,'yield_opcode':0xa2}

# Narrow inner update gates; rendering starts after UPDATE_END.
UPDATE_BEGIN=0x800e97fc
UPDATE_END=0x800e9890
FAST_MASK=8
GATES.update({0x800e97fc:0x8f840374,0x800e9800:0x3c028015,
0x800e9830:0x84820000,0x800e9878:0x0c03a74b,0x800e9880:0x0c03a6b4,
0x800e9888:0x0c03a793,0x800e9890:0x8f830374,0x800e9904:0x0c03b88d,
0x800ea818:0x00441024,0x800ea5c4:0x00832024})
CASES={
'natural':[],
'r1-held':[(30,'R1',True),(5600,'R1',False)],
'r1-toggle':[(300,'R1',True),(600,'R1',False),(1800,'R1',True),(2100,'R1',False)],
'start-conflict':[(30,'R1',True),(800,'START',True),(815,'START',False),(1000,'R1',False)],
'circle-conflict':[(30,'R1',True),(1800,'CIRCLE',True),(1815,'CIRCLE',False),(2000,'R1',False)],
}
