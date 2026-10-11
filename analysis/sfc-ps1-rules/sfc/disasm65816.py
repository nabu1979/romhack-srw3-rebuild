"""Small, dependency-free 65816 linear decoder. No P-code or control-flow claims.
M/X state must be supplied at entry; REP/SEP update widths, PLP/RTI are flagged.
"""
from pathlib import Path
ROWS = '''
BRK:b ORA:di COP:b ORA:s TSB:d ORA:d ASL:d ORA:dl PHP:i ORA:m ASL:a PHD:i TSB:w ORA:w ASL:w ORA:l
BPL:r ORA:dy ORA:dn ORA:sy TRB:d ORA:dx ASL:dx ORA:dly CLC:i ORA:wy INC:a TCS:i TRB:w ORA:wx ASL:wx ORA:lx
JSR:w AND:di JSL:l AND:s BIT:d AND:d ROL:d AND:dl PLP:i AND:m ROL:a PLD:i BIT:w AND:w ROL:w AND:l
BMI:r AND:dy AND:dn AND:sy BIT:dx AND:dx ROL:dx AND:dly SEC:i AND:wy DEC:a TSC:i BIT:wx AND:wx ROL:wx AND:lx
RTI:i EOR:di WDM:b EOR:s MVP:bm EOR:d LSR:d EOR:dl PHA:i EOR:m LSR:a PHK:i JMP:w EOR:w LSR:w EOR:l
BVC:r EOR:dy EOR:dn EOR:sy MVN:bm EOR:dx LSR:dx EOR:dly CLI:i EOR:wy PHY:i TCD:i JML:l EOR:wx LSR:wx EOR:lx
RTS:i ADC:di PER:rr ADC:s STZ:d ADC:d ROR:d ADC:dl PLA:i ADC:m ROR:a RTL:i JMP:wi ADC:w ROR:w ADC:l
BVS:r ADC:dy ADC:dn ADC:sy STZ:dx ADC:dx ROR:dx ADC:dly SEI:i ADC:wy PLY:i TDC:i JMP:wix ADC:wx ROR:wx ADC:lx
BRA:r STA:di BRL:rr STA:s STY:d STA:d STX:d STA:dl DEY:i BIT:m TXA:i PHB:i STY:w STA:w STX:w STA:l
BCC:r STA:dy STA:dn STA:sy STY:dx STA:dx STX:ddy STA:dly TYA:i STA:wy TXS:i TXY:i STZ:w STA:wx STZ:wx STA:lx
LDY:x LDA:di LDX:x LDA:s LDY:d LDA:d LDX:d LDA:dl TAY:i LDA:m TAX:i PLB:i LDY:w LDA:w LDX:w LDA:l
BCS:r LDA:dy LDA:dn LDA:sy LDY:dx LDA:dx LDX:ddy LDA:dly CLV:i LDA:wy TSX:i TYX:i LDY:wx LDA:wx LDX:wy LDA:lx
CPY:x CMP:di REP:b CMP:s CPY:d CMP:d DEC:d CMP:dl INY:i CMP:m DEX:i WAI:i CPY:w CMP:w DEC:w CMP:l
BNE:r CMP:dy CMP:dn CMP:sy PEI:dn CMP:dx DEC:dx CMP:dly CLD:i CMP:wy PHX:i STP:i JML:wl CMP:wx DEC:wx CMP:lx
CPX:x SBC:di SEP:b SBC:s CPX:d SBC:d INC:d SBC:dl INX:i SBC:m NOP:i XBA:i CPX:w SBC:w INC:w SBC:l
BEQ:r SBC:dy SBC:dn SBC:sy PEA:w SBC:dx INC:dx SBC:dly SED:i SBC:wy PLX:i XCE:i JSR:wix SBC:wx INC:wx SBC:lx
'''
OPS=[s.split(':') for s in ROWS.split()]
assert len(OPS)==256

def rom_to_cpu(off): return ((off // 0x8000) << 16) | 0x8000 | (off & 0x7fff)

def decode(data, start, end, m8=False, x8=False):
    pc=start
    while pc<end:
        op=data[pc]; name,mode=OPS[op]
        n=0 if mode in ('i','a') else (1 if mode=='m' and m8 or mode=='x' and x8 else 2 if mode in ('m','x','w','wx','wy','wi','wix','wl','rr','bm') else 3 if mode in ('l','lx') else 1)
        raw=data[pc:pc+n+1]; v=int.from_bytes(raw[1:],'little'); addr=rom_to_cpu(pc)
        fmt={'i':'','a':'A','m':f'#${v:0{n*2}X}','x':f'#${v:0{n*2}X}','b':f'#${v:02X}',
             'd':f'${v:02X}','dx':f'${v:02X},X','ddy':f'${v:02X},Y','di':f'(${v:02X},X)','dy':f'(${v:02X}),Y','dn':f'(${v:02X})','dl':f'[${v:02X}]','dly':f'[${v:02X}],Y','s':f'${v:02X},S','sy':f'(${v:02X},S),Y',
             'w':f'${v:04X}','wx':f'${v:04X},X','wy':f'${v:04X},Y','wi':f'(${v:04X})','wix':f'(${v:04X},X)','wl':f'[${v:04X}]','l':f'${v:06X}','lx':f'${v:06X},X','bm':f'${v&255:02X},${v>>8:02X}'}
        if mode in ('r','rr'):
            signed=int.from_bytes(raw[1:],'little',signed=True)
            operand=f'${(addr&0xff0000)|((addr+n+1+signed)&65535):06X}'
        else: operand=fmt[mode]
        annotation=' ; status pulled, widths must be re-established' if name in ('PLP','RTI') else ''
        yield f'{pc:06X} {addr:06X}  {raw.hex(" "):<12} {name} {operand}{annotation}'.rstrip()
        if name=='REP':
            if v&0x20:m8=False
            if v&0x10:x8=False
        if name=='SEP':
            if v&0x20:m8=True
            if v&0x10:x8=True
        pc+=n+1

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('start',type=lambda s:int(s,0));p.add_argument('end',type=lambda s:int(s,0));p.add_argument('--m8',action='store_true');p.add_argument('--x8',action='store_true');a=p.parse_args()
    print('\n'.join(decode(Path(a.rom).read_bytes(),a.start,a.end,a.m8,a.x8)))
