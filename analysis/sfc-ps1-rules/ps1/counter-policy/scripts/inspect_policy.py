# SPDX-License-Identifier: MIT
"""Read-only instruction gates for PS1 packed policy and primary/fallback branches."""
import argparse,hashlib,json,sys
p=argparse.ArgumentParser();p.add_argument('exe');p.add_argument('inspector_directory');a=p.parse_args();sys.path.insert(0,a.inspector_directory)
from inspect_srw3_rules import Image
from mips_scan import decode
im=Image(a.exe)
checks={
 0x80093e24:'beq v0, zero, 0x80093e60',0x80093e28:'addiu s0, zero, 1',
 0x80093e50:'lw v0, 436(sp)',0x80093e58:'andi v0, v0, 0x20',0x80093e5c:'sltiu s0, v0, 1',
 0x80093e6c:'lbu a1, -16387(a1)',0x80093e74:'lw v1, -17112(v1)',
 0x80093e78:'sll v0, a1, 4',0x80093e80:'lw v1, 0(v0)',0x80093e84:'lw v0, 4(v0)',
 0x80093e88:'srl v1, v1, 31',0x80093e8c:'andi v0, v0, 0x1',0x80093e90:'sll v0, v0, 1',0x80093e94:'or v1, v0, v1',
 0x80093e9c:'beq v1, v0, 0x80093ff8',0x80093eac:'beq v1, v0, 0x80093ed0',
 0x80093eb4:'j 0x80094164',0x80093ec0:'beq v1, v0, 0x80094148',
 0x80093edc:'jal 0x8007b17c',0x80093ee8:'beq v0, zero, 0x80093f58',0x80093f04:'jal 0x8007b598',
 0x80093f18:'lhu v1, 22(v1)',0x80093f20:'sltu v0, v0, v1',0x80093f24:'bne v0, zero, 0x80093f58',
 0x80093f2c:'beq s0, zero, 0x80093f58',0x80093f48:'jal 0x8007c654',
 0x80093f88:'jal 0x8007c33c',0x80093fa0:'bne s0, v0, 0x80094248',0x80093fb4:'jal 0x8007c33c',
 0x80093fc8:'bne v0, s0, 0x80094248',0x80093fe8:'jal 0x8007c654',
 0x80094004:'jal 0x8007b17c',0x80094010:'beq v0, zero, 0x8009405c',0x8009402c:'jal 0x8007b598',
 0x80094040:'lhu v1, 22(v1)',0x80094048:'sltu v0, v0, v1',0x8009404c:'bne v0, zero, 0x8009405c',
 0x80094054:'bne s0, zero, 0x80094080',0x80094068:'lbu v1, 2(v0)',0x8009406c:'lbu v0, 450(sp)',
 0x80094074:'sltu v0, v0, v1',0x80094078:'beq v0, zero, 0x800940a8',0x80094098:'jal 0x8007c654',
 0x800940d8:'jal 0x8007c33c',0x800940f0:'bne s0, v0, 0x80094248',0x80094104:'jal 0x8007c33c',
 0x80094118:'bne v0, s0, 0x80094248',0x80094138:'jal 0x8007c654',
 0x80094154:'jal 0x8007c654',0x80094194:'jal 0x8007c33c',0x800941ac:'bne v0, v1, 0x80094248',
 0x800941c0:'jal 0x8007c33c',0x800941cc:'sb v0, -16211(at)',
}
for pc,expected in checks.items():assert decode(im.u32(pc),pc)==expected,hex(pc)
fragments=[('mode1_post_damage',0x80093f0c,0x80093f34),('mode2_post_damage_and_level',0x80094034,0x80094080)]
print(json.dumps(dict(exe_sha256=im.sha256,instruction_assertions=len(checks),instruction_addresses=[hex(pc) for pc in checks],
 packed_policy={'base':'[8013BD28]+16*byte[8013BFFD]','formula':'(u32(base)>>31) | ((u32(base+4)&1)<<1)'},
 mode_entries={'0':'0x80094164','1':'0x80093ed0','2':'0x80093ff8','3':'0x80094148'},
 fragments=[dict(name=n,start=hex(s),end_exclusive=hex(e),sha256=hashlib.sha256(im.read(s,e-s)).hexdigest()) for n,s,e in fragments],
 special_gate='S0 defaults1; when attack weapon effective+32 bit9 set, rebuild target robot and set S0 iff target effective+1A4 bit5 clear; field semantics not named here',
 fallback='Modes1/2 call choice after both weapon selector attempts returnFB; mode0 retainsFB',
 scope='Static policy decode and edges; runtime tests only declared post-calculation/level slices, not full selection or weapon AI'),indent=2))
