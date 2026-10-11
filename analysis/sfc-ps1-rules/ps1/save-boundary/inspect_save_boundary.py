# SPDX-License-Identifier: MIT
"""Bounded static save/state connection. No card access or save-file editing."""
from pathlib import Path
import argparse,hashlib,json,struct
from effective_address import lui_memory_address
SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
GATES = {
    0x8006c9c8: 0x3c14801c,
    0x8006c9d4: 0x36946000,
    0x8006ca34: 0x0c0429f8,
    0x8006ca38: 0x24061e80,
    0x8006caa4: 0x3c068014,
    0x8006caa8: 0x8cc6bd28,
    0x8006caac: 0x268705f8,
    0x8006cab0: 0x24c804a0,
    0x8006cad8: 0x14c8fff6,
    0x8006cadc: 0x24e70010,
    0x8006cae0: 0x3c068014,
    0x8006cae4: 0x8cc6bd34,
    0x8006caf4: 0x26871008,
    0x8006caf8: 0x24c80d90,
    0x8006ccd8: 0x3c068014,
    0x8006ccdc: 0x8cc6bd3c,
    0x8006cce0: 0x26870208,
    0x8006cce4: 0x24c80100,
    0x8006cd0c: 0x14c8fff6,
    0x8006cd10: 0x24e70010,
    0x8006cd14: 0x8cc20000,
    0x8006cd18: 0x8cc30004,
    0x8006cd1c: 0x8cc40008,
    0x8006cd20: 0xace20000,
    0x8006cd24: 0xace30004,
    0x8006cd28: 0xace40008,
    0x8006cd2c: 0x26920314,
    0x8006cd70: 0x3c028014,
    0x8006cd74: 0x8c42bd3c,
    0x8006cde0: 0x0c0429f4,
    0x8006cde4: 0x24a5010a,
    0x8006cde8: 0xa2550000,
    0x8006cdec: 0x26730012,
    0x8006cdf4: 0x2a22004a,
    0x8006ce08: 0x24061e80,
    0x8006ce0c: 0x0c015fc8,
    0x8006ce10: 0x36870200,
    0x8006ce18: 0x3c038014,
    0x8006ce1c: 0x8c63bd3c,
    0x8006ce24: 0x94820200,
    0x8006ce30: 0xac620000,
    0x8006ce34: 0x2a220004,
    0x8006c5a4: 0x3c03801c,
    0x8006c5f0: 0x3c078014,
    0x8006c5f4: 0x8ce7bd3c,
    0x8006c5f8: 0x3c06801c,
    0x8006c5fc: 0x34c60208,
    0x8006c600: 0x3c08801c,
    0x8006c604: 0x35080308,
    0x8006c62c: 0x14c8fff6,
    0x8006c630: 0x24e70010,
    0x8006c634: 0x8cc20000,
    0x8006c638: 0x8cc30004,
    0x8006c63c: 0x8cc40008,
    0x8006c640: 0xace20000,
    0x8006c644: 0xace30004,
    0x8006c648: 0xace40008,
    0x8006c3f8: 0x3c07801c,
    0x8006c400: 0x34e76000,
    0x8006c408: 0xafb00014,
    0x8006c418: 0x0c015e47,
    0x8006c450: 0xafb00014,
    0x8006c460: 0x0c015e47,
    0x80057964: 0x3c058001,
    0x80057968: 0x24a50108,
    0x800579f0: 0x0c042cac,
    0x800579f4: 0x02403021,
    0x8010b2b0: 0x240a00b0,
    0x8010b2b4: 0x01400008,
    0x8010b2b8: 0x24090035,
    0x80057f34: 0xa4e00000,
    0x80057f38: 0xa4e20002,
    0x80057f3c: 0xa4e00004,
    0x80057f44: 0xa4e20006,
    0x80057f58: 0x01224821,
    0x80057f78: 0x01425026,
    0x80057f80: 0xa4e20002,
    0x80057f88: 0xa4e90000,
    0x80057f8c: 0xa4ea0004,
    0x80057f94: 0xa4e20006,
}

def signed16(n):
    n &= 65535
    return n-65536 if n&32768 else n


def checksum_model(data,offset=0x200):
    d=bytearray(data)
    if offset<0 or offset+8>len(d):raise ValueError('Invalid checksum slot')
    d[offset:offset+8]=struct.pack('<4H',0,65535,0,65535)
    total=sum(d)&65535; xor=0
    for v in d:xor^=v
    d[offset:offset+8]=struct.pack('<4H',total,total^65535,xor,xor^65535)
    return bytes(d)

def inspect(path):
    b=Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError('Revision mismatch')
    def u(a):return struct.unpack_from('<I',b,a-0x8000f800)[0]
    for a,w in GATES.items():assert u(a)==w,hex(a)
    pairs=[(0x8006ccd8,0x8006ccdc,0x8013bd3c),(0x8006c5f0,0x8006c5f4,0x8013bd3c),(0x8006caa4,0x8006caa8,0x8013bd28),(0x8006cae0,0x8006cae4,0x8013bd34),(0x8006ce18,0x8006ce1c,0x8013bd3c),(0x8006cd70,0x8006cd74,0x8013bd3c)]
    audit=[]
    for a,c,v in pairs:
        assert c==a+4 # No intervening instruction can overwrite base
        actual=lui_memory_address([u(a),u(c)]);assert actual==v
        audit.append(dict(lui=hex(a),memory=hex(c),effective_address=hex(actual)))
    save_base=((u(0x8006c9c8)&65535)<<16)|(u(0x8006c9d4)&65535)
    assert save_base==0x801c6000
    length=signed16(u(0x8006cce4))+12
    assert length==0x10c and signed16(u(0x8006cce0))==0x208
    selector=0x208+0x12;flag68=0x208+0xa8
    assert selector==0x21a and flag68==0x2b0
    return dict(source_sha256=SHA,static_instruction_gates=len(GATES),cpu_runtime_cases=0,
      pack_function='0x8006c9c0',unpack_function='0x8006c5a4',
      save_buffer=hex(save_base),save_pack_clear_length=0x1e80,
      direct_state_copy=dict(source_pointer='0x8013bd3c',output_offset=0x208,length=length,selector12_file_offset=hex(selector),flag68_file_offset=hex(flag68),pack='0x8006ccd8..0x8006cd28',unpack='0x8006c5f0..0x8006c648'),
      additional_copies=[dict(source_pointer='0x8013bd28',output_offset=0x5f8,length=0x4a0),dict(source_pointer='0x8013bd34',output_offset=0x1008,length=0xd98,loop_length=0xd90,tail_length=8,tail='0x8006cb80..0x8006cb9c',correction_evidence='../battle-handoff/observation-audit.json#save_copy_paths')],
      variable_tail=dict(source='state+0x10a',rows=0x4a,stride=0x12,output_offset=0x314,terminator=255,condition='row id != 255 and row flags & 0x10000000 == 0; trailing zero trimming'),
      checksum=dict(function='0x80057f20',offset=0x200,length=0x1e80,model='seed four halfwords 0/FFFF/0/FFFF, sum16 and xor8 over entire buffer, write sum/complement/xor/complement',post_pack_side_effect='four halfwords promoted into first four words of live state'),
      io_boundary=dict(handler='0x8006c310',data_pointer='0x801c6000',callee='0x8005791c',bios_call='B0/35',stub='0x8010b2b0',buffer_write='0x800579f0 with original length in delay slot'),
      lui_address_audit=audit,
      scope=['Static representative pack/unpack and write boundary only','No card or retail save opened or written','Caller selection and all save types not enumerated','No complete schema, compatibility or successful roundtrip claim'])

def protect_output(output, inputs):
    """Reject path, symlink and hardlink aliases of immutable inputs before reading."""
    if output is None:
        return
    target = Path(output)
    for item in inputs:
        source = Path(item)
        if target.resolve() == source.resolve() or (target.exists() and source.exists() and target.samefile(source)):
            raise ValueError('Refusing to overwrite an input file')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('--output',type=Path);a=p.parse_args();protect_output(a.output,[a.exe]);s=json.dumps(inspect(a.exe),ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(s)
    else:print(s,end='')
