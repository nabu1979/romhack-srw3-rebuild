"""Test-only small 65816 interpreter for the extracted upgrade/growth routines.
Not a general emulator. Decimal mode is off; DBR/DPR are zero. Hardware multiply
is modeled with exact unsigned multiplication, without cycle-level timing.
Unimplemented opcodes fail closed. The input cartridge is never modified.
"""
from sfc_rules import cpu_to_rom

class RoutineCPU:
    def __init__(self,rom):
        self.rom=rom;self.ram=bytearray(0x10000);self.a=self.x=self.y=0;self.m8=self.x8=False;self.c=False;self.z=False;self.calls=[];self.stack=[];self.pc=0;self.insns=0
    def r8(self,a):
        a&=0xffffff
        if a&0xffff>=0x8000:return self.rom[cpu_to_rom(a)]
        if a>>16 not in (0,1,4,0x7e):raise ValueError(f'Unsupported RAM bank {a:06x}')
        return self.ram[a&65535]
    def r(self,a,n=2):return sum(self.r8(a+i)<<(8*i) for i in range(n))
    def w(self,a,v,n=2):
        if a>>16 or a&65535>=0x8000:raise ValueError(f'Unsupported write {a:06x}')
        for i in range(n):self.ram[a+i]=(v>>(8*i))&255
        if a==0x4203:self.w(0x4216,self.ram[0x4202]*self.ram[0x4203])
    def fetch(self,n=1):v=self.r(self.pc,n);self.pc+=n;return v
    def aset(self,v):
        mask=255 if self.m8 else 65535;v&=mask
        self.a=((self.a&0xff00)|v) if self.m8 else v;self.z=v==0
    def run(self,pc,limit=100000):
        self.pc=pc
        while self.insns<limit:
            self.insns+=1; at=self.pc; op=self.fetch();n=1 if self.m8 else 2;mask=(1<<(8*n))-1;xn=1 if self.x8 else 2
            if op==0x29:self.aset(self.a&self.fetch(n))
            elif op==0x0a:self.c=bool(self.a&(1<<(8*n-1)));self.aset(self.a<<1)
            elif op==0xaa:self.x=self.a&((1<<(8*xn))-1);self.z=self.x==0
            elif op==0xbf:self.aset(self.r((self.fetch(3)+self.x)&0xffffff,n))
            elif op==0x85:self.w(self.fetch(),self.a,n)
            elif op==0x86:self.w(self.fetch(),self.x,xn)
            elif op==0xa9:self.aset(self.fetch(n))
            elif op==0x8d:self.w(self.fetch(2),self.a,n)
            elif op==0xa5:self.aset(self.r(self.fetch(),n))
            elif op in (0x22,0x20):
                target=self.fetch(3 if op==0x22 else 2);self.calls.append(self.pc);self.pc=target if op==0x22 else (at&0xff0000)|target
            elif op==0xa0:self.y=self.fetch(xn);self.z=self.y==0
            elif op==0xa2:self.x=self.fetch(xn);self.z=self.x==0
            elif op==0xa6:self.x=self.r(self.fetch(),xn);self.z=self.x==0
            elif op==0xad:self.aset(self.r(self.fetch(2),n))
            elif op==0xb9:self.aset(self.r((self.fetch(2)+self.y)&65535,n))
            elif op==0xac:self.y=self.r(self.fetch(2),xn);self.z=self.y==0
            elif op==0x8c:self.w(self.fetch(2),self.y,xn)
            elif op==0x5a:self.stack.append(self.y)
            elif op==0x7a:self.y=self.stack.pop();self.z=self.y==0
            elif op==0x18:self.c=False
            elif op==0x38:self.c=True
            elif op in (0x77,0x6d,0x65):
                if op==0x77:addr=(self.r(self.fetch(),3)+self.y)&0xffffff
                else:addr=self.fetch(2 if op==0x6d else 1)
                v=(self.a&mask)+self.r(addr,n)+int(self.c);self.c=v>mask;self.aset(v)
            elif op in (0x90,0xb0,0xf0,0xd0,0x80):
                delta=self.fetch();delta=delta if delta<128 else delta-256
                if op==0x90 and not self.c or op==0xb0 and self.c or op==0xf0 and self.z or op==0xd0 and not self.z or op==0x80:self.pc+=delta
            elif op in (0x60,0x6b):
                if not self.calls:return self.a
                self.pc=self.calls.pop()
            elif op==0x46:
                addr=self.fetch();v=self.r(addr,n);self.c=bool(v&1);self.w(addr,v>>1,n);self.z=v>>1==0
            elif op==0x4a:self.c=bool(self.a&1);self.aset((self.a&mask)>>1)
            elif op==0xb7:self.aset(self.r((self.r(self.fetch(),3)+self.y)&0xffffff,n))
            elif op in (0xc9,0xcd):
                v=self.fetch(n) if op==0xc9 else self.r(self.fetch(2),n);self.c=(self.a&mask)>=v;self.z=(self.a&mask)==v
            elif op in (0xe9,0xed):
                v=self.fetch(n) if op==0xe9 else self.r(self.fetch(2),n);v=(self.a&mask)-v-(not self.c);self.c=v>=0;self.aset(v)
            elif op==0x2e:
                addr=self.fetch(2);v=self.r(addr,n);carry=self.c;self.c=bool(v&(1<<(8*n-1)));v=((v<<1)|carry)&mask;self.w(addr,v,n);self.z=v==0
            elif op==0xee:
                addr=self.fetch(2);v=(self.r(addr,n)+1)&mask;self.w(addr,v,n);self.z=v==0
            elif op in (0xe2,0xc2):
                v=self.fetch();on=op==0xe2
                if v&0x20:self.m8=on
                if v&0x10:
                    self.x8=on
                    if on:self.x&=255;self.y&=255
            elif op==0x9c:self.w(self.fetch(2),0,n)
            elif op==0xca:self.x=(self.x-1)&((1<<(8*xn))-1);self.z=self.x==0
            elif op==0xc8:self.y=(self.y+1)&((1<<(8*xn))-1);self.z=self.y==0
            elif op==0x88:self.y=(self.y-1)&((1<<(8*xn))-1);self.z=self.y==0
            elif op==0xea:pass
            else:raise NotImplementedError(f'opcode {op:02X} at {at:06X}')
        raise RuntimeError('Instruction budget exhausted')
