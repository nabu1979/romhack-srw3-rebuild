# SPDX-License-Identifier: MIT
"""Hash-gated, read-only comparison of three already name-linked weapons.
No patching; command gates are static evidence, not emulator observations.
"""
import argparse, hashlib, json
from pathlib import Path
SFC_SHA='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
PS1_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SAMPLES=[('ビームサーベル',52,1,0x23485,0x8002d228),('ビームライフル',56,2,0x234b5,0x8002d239),('バルカン',362,3,0x242e9,0x8002d24a)]
SFC_GATES={0x9CBD:('a00600','LDY #6'),0x9CC0:('b700','LDA [$00],Y'),0x9CC2:('29ff00','AND #255'),0x9CC5:('8de40e','STA $0EE4'),0x9DCF:('ade40e','LDA $0EE4'),0x9DD2:('29ff00','AND #255'),0x9DD5:('18','CLC'),0x9DD6:('6dc80e','ADC $0EC8'),0x9DD9:('38','SEC'),0x9DDA:('edd40e','SBC $0ED4')}
PS1_GATES={0x800B8744:(0x92620007,'lbu v0,7(s3)'),0x800B8748:(0,'nop; load delay'),0x800B874C:(0xa202003a,'sb v0,0x3a(s0)'),0x8007B368:(0x26030064,'addiu v1,s0,100'),0x8007B36C:(0x9042004a,'lbu v0,0x4a(v0)'),0x8007B370:(0x97a401e2,'lhu a0,0x1e2(sp); fills delay'),0x8007B374:(0x00021600,'sll v0,v0,24'),0x8007B378:(0x00021603,'sra v0,v0,24'),0x8007B37C:(0x00438021,'addu s0,v0,v1'),0x8009A72C:(0x8045003a,'lb a1,0x3a(v0)'),0x8009A730:(0x0c01c782,'jal 0x80071e08')}
def s8(value):
    if not 0<=value<=255: raise ValueError('not a byte')
    return value if value<128 else value-256

def encode_equivalent_weapon_term(sfc_u8):
    """Arithmetic representability only, not a complete hit-formula conversion."""
    if not 0<=sfc_u8<=255: raise ValueError('not SFC u8')
    delta=sfc_u8-100
    if not -128<=delta<=127: raise ValueError('not representable by native PS1 signed correction')
    return delta & 255

def ps1_offset(address): return address-0x80010000+0x800

def build(sfc,ps1):
    assert hashlib.sha256(sfc).hexdigest()==SFC_SHA, 'SFC input hash mismatch'
    assert hashlib.sha256(ps1).hexdigest()==PS1_SHA, 'PS1 input hash mismatch'
    gates=[]
    for addr,(expected,meaning) in SFC_GATES.items():
        observed=sfc[addr-0x8000:addr-0x8000+len(bytes.fromhex(expected))].hex()
        assert observed==expected,hex(addr)
        gates.append({'platform':'SFC','cpu_address':f'{addr:06x}','meaning':meaning,'matches':True})
    for addr,(word,meaning) in PS1_GATES.items():
        off=ps1_offset(addr);assert int.from_bytes(ps1[off:off+4],'little')==word,hex(addr)
        gates.append({'platform':'PS1','ram_address':f'{addr:08x}','meaning':meaning,'matches':True})
    rows=[]
    for name,sid,pid,expected_so,expected_pa in SAMPLES:
        ptr=int.from_bytes(sfc[0x22f21+sid*2:0x22f23+sid*2],'little')
        so=0x20000+(ptr&0x7fff);assert so==expected_so
        entry=0x8002bd5c+pid*4; eo=ps1_offset(entry)
        pa=entry+int.from_bytes(ps1[eo:eo+4],'little');assert pa==expected_pa
        a=sfc[so+6]; b=ps1[ps1_offset(pa)+7]
        rows.append({'name':name,'sfc_id':sid,'ps1_id':pid,'sfc_record_file':hex(so),'ps1_record_ram':hex(pa),'sfc_unsigned_accuracy':a,'ps1_raw_accuracy_byte':b,'ps1_signed_correction':s8(b),'ps1_weapon_term_with_constant_100':100+s8(b),'selected_weapon_terms_equal':a==100+s8(b),'hypothetical_sfc_byte_copied_to_ps1_term':100+s8(a),'equivalent_encoded_byte':encode_equivalent_weapon_term(a)})
    return {'scope':'Three names linked independently by original name and weapon-list consumers; static field encoding proof, not full-battle replay','input_sha256':{'sfc':SFC_SHA,'ps1':PS1_SHA},'samples':rows,'instruction_gates':gates,'native_ps1_weapon_term_range':[-28,227],'sfc_unsigned_field_range':[0,255],'sfc_values_not_representable_by_native_ps1_term':[228,255],'actual_weapon_search_for_unrepresentable_values':'not performed','caveats':['The last range is a mathematical representability limit, not a claim that a provided weapon uses it.','Equal selected weapon terms do not imply equal hit formulas, terrain, range, ammunition or final probability.','Original routines were statically inspected here; no new independent emulator cases are claimed.','Use a semantic conversion or the eventual SFC formula representation, not a raw record-byte copy.']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--sfc',required=True);p.add_argument('--ps1',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    result=build(Path(a.sfc).read_bytes(),Path(a.ps1).read_bytes())
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('PASS: three weapon fields and 21 original instruction gates')
if __name__=='__main__':main()
