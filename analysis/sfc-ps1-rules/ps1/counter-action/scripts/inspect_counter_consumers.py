# SPDX-License-Identifier: MIT
"""Verify selected original consumer instructions; emit addresses and hashes only."""
import argparse,hashlib,json,sys
p=argparse.ArgumentParser();p.add_argument('exe');p.add_argument('inspector_directory');a=p.parse_args()
sys.path.insert(0,a.inspector_directory)
from inspect_srw3_rules import Image
from mips_scan import decode
im=Image(a.exe)
checks={
 0x8007c65c:'ori s0, a0, 0x80',0x8007c680:'jal 0x8007b17c',
 0x8007c694:'jal 0x8007b598',0x8007c6a8:'lhu a1, 22(v1)',
 0x8007c6b0:'sltu v0, v1, a1',0x8007c6bc:'sltiu v0, a0, 76',
 0x8007c6c4:'sltiu v0, a0, 65',0x8007c6cc:'addiu v1, zero, 252',
 0x8007c6e8:'divu v0, a1',0x8007c700:'sltiu v0, v0, 71',
 0x8007c70c:'addiu v1, zero, 253',
 0x8007b184:'andi s6, a0, 0x80',0x8007b18c:'andi s4, a0, 0x7f',
 0x8007b528:'beq v0, zero, 0x8007b534',0x8007b530:'sra s0, v0, 17',
 0x8007b534:'beq s6, zero, 0x8007b540',0x8007b53c:'sra s0, v0, 17',
 0x8007b548:'slti v0, v0, 101',0x8007b554:'and v0, v1, v0',
 0x8007b564:'addiu v0, zero, 100',
 0x8007b59c:'andi t0, a0, 0x80',0x8007b5e0:'sb t0, 984(sp)',
 0x8007bacc:'lbu t0, 984(sp)',0x8007bad4:'beq t0, zero, 0x8007bae0',
 0x8007badc:'sra s1, s1, 1',
 0x80094594:'addiu v0, zero, 252',0x80094598:'beq v1, v0, 0x800945b4',
 0x800945a0:'addiu v0, zero, 253',0x800945a4:'beq v1, v0, 0x800945d0',
 0x800945cc:'ori v0, v0, 0x20',0x800945e0:'ori v0, v0, 0x30',
 0x8009515c:'addiu a1, zero, 253',0x80095180:'bne v0, a1, 0x80095190',
 0x8009518c:'ori a0, a0, 0x80',0x800951bc:'jal 0x8007b17c',
 0x8009527c:'jal 0x8007b598',0x80095304:'andi v1, a0, 0x30',
 0x80095308:'addiu v0, zero, 32',0x8009530c:'bne v1, v0, 0x80095318',
 0x80095314:'srl s2, s2, 1',
}
for pc,s in checks.items():assert decode(im.u32(pc),pc)==s,hex(pc)
callers=[]
for pc in range(0x80054274,0x8011d000,4):
 w=im.u32(pc)
 if w>>26==3 and (((w&0x3ffffff)<<2)|0x80000000)==0x8007c654:callers.append(hex(pc))
assert callers==['0x80093f48','0x80093fe8','0x80094098','0x80094138','0x80094154']
ranges=[('choice',0x8007c654,0x8007c730),('choice_runtime_block',0x8007c69c,0x8007c730),
        ('hit_runtime_tail',0x8007b500,0x8007b598),('normal_defense_half',0x80095304,0x80095318)]
print(json.dumps(dict(source_sha256=im.sha256,instruction_checks=len(checks),
 instruction_addresses=[hex(p) for p in checks],
 choice_callers=callers,action_array='0x8013c0ac',action_codes={'defend':252,'evade':253,'unable':251},
 functions=[dict(role=r,start=hex(s),end_exclusive=hex(e),sha256=hashlib.sha256(im.read(s,e-s)).hexdigest()) for r,s,e in ranges],
 limits='All direct choice-helper calls lie inside80093C88. This is not a proof that no indirect callers exist. Runtime verifies only two declared blocks.'),ensure_ascii=False,indent=2))
