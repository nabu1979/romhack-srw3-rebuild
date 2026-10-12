# SPDX-License-Identifier: MIT
"""Self-authored MIPS-I guarded value selectors for the three title fades.

This generator emits bytes in memory only. It does not patch media, reserve RAM,
or claim runtime validation. The proposed code owner is a separate 512-byte
reservation immediately after the existing, unchanged 2048-byte cache owner.
The 360-byte helper fits a separately copied, pre-BSS-clear 400-byte carrier.

Both hooks run inside original handlers after s0-s3/ra have been saved. Only
those saved registers are used as scratch; v0, a0-a2 survive the common guard.
Original phase machines and palette loops remain in place. A failed guard uses
the original instruction values and original display-on branch behavior.
"""
import struct

HELPER = 0x8015E174
MAX_CARRIER_BYTES = 400
REGISTERS = (
    "zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 "
    "s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra"
).split()
R = {name: index for index, name in enumerate(REGISTERS)}

# Original instruction identities, not a blanket global-fade patch.
GATES = {
    0x800D99B4: 0x30820001,  # andi v0,a0,1
    0x800D99B8: 0x10400004,  # beq v0,zero,800D99CC
    0x800D99BC: 0x24A65800,  # original branch delay, copied to new jump delay
    0x800D99D8: 0x34822000,  # ori v0,a0,0x2000
    0x800D99E0: 0x24020100,  # addiu v0,zero,0x100
    0x800D9C28: 0x90430001,  # lbu v1,1(v0)
    0x800D9C2C: 0x94A20002,  # lhu v0,2(a1), retained as jump delay
    0x800D9C58: 0x2403FFFE,  # addiu v1,zero,-2
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Assembler:
    def __init__(self, base):
        require(base % 4 == 0, "Aligned helper base")
        self.base, self.rows, self.labels, self.fixups = base, [], {}, []

    def label(self, name):
        require(name not in self.labels, "Unique label")
        self.labels[name] = self.base + 4 * len(self.rows)

    def emit(self, word, text):
        self.rows.append({"pc": self.base + 4 * len(self.rows),
                          "word": word, "asm": text})

    def immediate(self, opcode, target, source, value, name):
        self.emit(opcode << 26 | R[source] << 21 | R[target] << 16 |
                  (value & 0xFFFF), f"{name} {target},{source},{value}")

    def add(self, target, source, value):
        self.immediate(9, target, source, value, "addiu")

    def lui(self, target, value):
        self.immediate(15, target, "zero", value, "lui")

    def li(self, target, value):
        if -32768 <= value <= 32767:
            self.add(target, "zero", value)
        else:
            self.lui(target, value >> 16)
            self.immediate(13, target, target, value, "ori")

    def load(self, opcode, target, offset, base, name):
        self.immediate(opcode, target, base, offset, name)

    def lw(self, target, offset, base):
        self.load(35, target, offset, base, "lw")

    def lbu(self, target, offset, base):
        self.load(36, target, offset, base, "lbu")

    def rr(self, function, target, left, right, name):
        self.emit(R[left] << 21 | R[right] << 16 | R[target] << 11 |
                  function, f"{name} {target},{left},{right}")

    def branch(self, opcode, left, right, label):
        self.fixups.append((len(self.rows), label, "branch"))
        self.emit(opcode << 26 | R[left] << 21 | R[right] << 16,
                  f"{'beq' if opcode == 4 else 'bne'} {left},{right},{label}")

    def jump(self, target, link=False):
        if isinstance(target, str):
            self.fixups.append((len(self.rows), target, "jump"))
            address = 0
        else:
            address = target
        self.emit((3 if link else 2) << 26 | (address >> 2 & 0x3FFFFFF),
                  f"{'jal' if link else 'j'} {target}")

    def jr(self):
        self.emit(R["ra"] << 21 | 8, "jr ra")

    def nop(self):
        self.emit(0, "nop")

    def finish(self):
        for index, label, kind in self.fixups:
            row, target = self.rows[index], self.labels[label]
            if kind == "branch":
                value = (target - row["pc"] - 4) // 4
                require(-32768 <= value <= 32767, "Branch range")
                row["word"] |= value & 0xFFFF
            else:
                require((target ^ (row["pc"] + 4)) & 0xF0000000 == 0,
                        "Jump region")
                row["word"] |= target >> 2 & 0x3FFFFFF
        return b"".join(struct.pack("<I", row["word"]) for row in self.rows)


def generate(base=HELPER):
    a = Assembler(base)

    # 46 phase zero only. Original a0 flags and a1/a2 addresses are still live.
    a.label("shim46")
    a.jump("guard", link=True)
    a.li("s2", 0)  # Required VM depth; zero also identifies handler46.
    a.branch(5, "s0", "zero", "fast46")
    a.li("s2", 0x2000)
    a.immediate(12, "v0", "a0", 1, "andi")
    a.branch(4, "v0", "zero", "start46")
    a.li("s3", 0x100)
    a.jump(0x800D99C0)  # Original already-visible early-return path.
    a.nop()
    a.label("fast46")
    a.li("s2", 1)
    a.li("s3", 0x10)
    a.label("start46")
    a.jump(0x800D99CC)  # Original bank-first clearing and palette rebuilding.
    a.nop()

    # 47 phase zero/one, after original coefficient load in hook delay slot.
    a.label("shim47")
    a.jump("guard", link=True)
    a.li("s2", 3)  # Required VM depth; three also identifies handler47.
    a.branch(5, "s0", "zero", "fast47")
    a.li("s2", -2)
    a.lui("s1", 0x8014)
    a.lw("s1", -0x4088, "s1")
    a.nop()
    a.lbu("v1", 1, "s1")  # Exact original script operand on any guard miss.
    a.jump(0x800D9C30)
    a.nop()
    a.label("fast47")
    a.li("v1", 0x100)
    a.jump(0x800D9C30)
    a.li("s2", -1)

    # Guard uses only saved s0-s3. It deliberately keeps v0 unchanged.
    a.label("guard")
    a.lui("s1", 0x8014)
    a.lw("s0", -0x4088, "s1")  # VM argument pointer8013BF78.
    a.lw("s3", -0x4068, "s1")  # VM depth8013BF98.
    a.nop()
    a.branch(5, "s3", "s2", "fail")
    a.nop()
    a.branch(5, "s2", "zero", "site47")
    a.lui("s3", 0x8001)
    a.immediate(13, "s3", "s3", 0x0C7E, "ori")
    a.branch(4, "s0", "s3", "site_ok")
    a.add("s3", "s3", 0x12)
    a.branch(5, "s0", "s3", "fail")
    a.nop()
    a.jump("site_ok")
    a.nop()
    a.label("site47")
    a.li("s3", 0x801C182F)
    a.branch(5, "s0", "s3", "fail")
    a.nop()

    # Pointer membership was checked before reading its three command bytes.
    a.label("site_ok")
    a.lbu("s3", -1, "s0")
    a.li("s1", 0x70)
    a.branch(5, "s3", "s1", "fail")
    a.lbu("s3", 1, "s0")
    a.li("s1", 0x10)
    a.branch(5, "s3", "s1", "fail")
    a.lbu("s3", 0, "s0")
    a.li("s1", 0x46)
    a.emit(R["s2"] << 16 | R["s0"] << 11 | 1 << 6 | 2,
           "srl s0,s2,1")  # Required depth0/3 maps to subcommand46/47.
    a.rr(33, "s1", "s1", "s0", "addu")
    a.branch(5, "s3", "s1", "fail")
    a.nop()

    # Validate the pointer before reading selector/map from its structure.
    a.lui("s1", 0x8014)
    a.lw("s0", -0x42C4, "s1")  # state pointer8013BD3C.
    a.li("s3", 0x8019B9C0)
    a.branch(5, "s0", "s3", "fail")
    a.nop()
    a.lbu("s3", 0x10, "s0")
    a.lbu("s0", 0x12, "s0")
    a.li("s1", 1)
    a.branch(5, "s3", "s1", "fail")
    a.nop()
    a.branch(5, "s0", "s1", "fail")
    a.nop()

    a.lui("s1", 0x8015)
    a.lw("s0", 0x0D54, "s1")  # CD pending must be0.
    a.lw("s3", 0x0D50, "s1")  # CD state must be2.
    a.branch(5, "s0", "zero", "fail")
    a.add("s3", "s3", -2)
    a.branch(5, "s3", "zero", "fail")
    a.lw("s0", 0x03D8, "s1")  # Native map bit must be set.
    a.lbu("s3", 0x7B23, "s1")
    a.immediate(12, "s0", "s0", 1, "andi")
    a.branch(4, "s0", "zero", "fail")
    a.lbu("s0", 0x7C4F, "s1")
    a.immediate(12, "s3", "s3", 1, "andi")
    a.immediate(12, "s0", "s0", 1, "andi")
    a.rr(37, "s0", "s0", "s3", "or")
    a.branch(5, "s0", "zero", "fail")
    a.nop()
    a.jr()
    a.li("s0", 1)
    a.label("fail")
    a.jr()
    a.li("s0", 0)

    helper = a.finish()
    require(len(helper) == 360, "Exact reviewed instruction budget")
    require(len(helper) <= MAX_CARRIER_BYTES, "Bounded old-BSS carrier")
    patches = {
        0x800D99B4: 0x08000000 | (a.labels["shim46"] >> 2 & 0x3FFFFFF),
        0x800D99B8: 0x24A65800,
        0x800D99D8: R["a0"] << 21 | R["s2"] << 16 | R["v0"] << 11 | 37,
        0x800D99E0: R["s3"] << 21 | R["v0"] << 11 | 33,
        0x800D9C28: 0x08000000 | (a.labels["shim47"] >> 2 & 0x3FFFFFF),
        0x800D9C58: R["s2"] << 21 | R["v1"] << 11 | 33,
    }
    return {
        "helper": helper, "labels": a.labels, "rows": a.rows,
        "patch_words": patches, "original_gates": dict(GATES),
        "carrier_bytes": len(helper), "carrier_budget_bytes": MAX_CARRIER_BYTES,
        "extra_stack_bytes": 0,
        "guard_preserved_registers": ["v0", "v1", "a0", "a1", "a2", "a3"],
        "limits": [
            "No English sprite hide implementation is included.",
            "No runtime ordering/history latch for prior title-root completion.",
            "Build must retain original title job, hold and cleanup protocol.",
            "Helper copy, FlushCache, code ownership and heap reservation need validation.",
            "Instruction/model/IRQ/runtime equivalence is not established by generation.",
        ],
    }


if __name__ == "__main__":
    result = generate()
    print(f"helper={len(result['helper'])}B, instructions={len(result['rows'])}, "
          f"EXE patch words={len(result['patch_words'])}")
