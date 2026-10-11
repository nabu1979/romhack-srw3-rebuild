"""Read only exact owned SFC ROM; output hashes/selected operands, never ROM dumps."""
from pathlib import Path
from hashlib import sha256
import argparse,json,struct
ROM_SHA256='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
SPANS={
 'weapon_prepare':(0x1c66,0x1cc9), 'prepared_core':(0x1d1e,0x1e1b), 'caller_core_action_hit_order':(0x1510c,0x1515d),
 'defend_half':(0x156c2,0x156cc), 'normal_full_resolution':(0x15a6c,0x15be2),
 'critical_decision':(0x15ad4,0x15b1f), 'critical_double_cap':(0x15b1f,0x15b39),
 'hit_minimum_one':(0x15b39,0x15b43), 'special_hp_cap':(0x15ba4,0x15be2),
 'counter_critical_and_tail':(0x15c4a,0x15d3b),
 'heat_setter':(0x169bd,0x169d6), 'rng':(0x2dcf,0x2e5a),
 'multiply8':(0x31b7,0x31d1),'multiply16x8':(0x31d1,0x31ff),
 'multiply16x16':(0x3241,0x32a5),'divide32x16':(0x3410,0x3444),
 'divide100':(0x3444,0x3476),'selected_weapon_pointer':(0x22f91,0x22f93),
 'selected_weapon_record':(0x234b5,0x234c1),
 'joint_terrain_coefficients':(0x1b98,0x1ba7),
 'weapon_terrain_coefficients':(0x1cc9,0x1cd1),'size_coefficients':(0x1c5e,0x1c66)}
ANCHORS={
 'weapon_id_mask':(0x1c66,'29 ff 03'),
 'weapon_power_from_record':(0x1cab,'a0 05 00 b7 00 29 ff 00 85 04 0a 0a 65 04 0a 8d e2 0e'),
 'defend_floor':(0x156c2,'4e 92 0e'), 'heat_test':(0x15ad7,'b9 87 13 29 40 d0 41'),
 'critical_double':(0x15b26,'0e 92 0e b0 08'),
 'critical_cap_compare':(0x15b2e,'c9 0f 27'),
 'minimum_zero_only':(0x15b3b,'ad 92 0e d0 03 ee 92 0e'),
 'hp_compare':(0x15bc0,'d9 06 18 90 0c'),
 'hp_cap_store':(0x15bc5,'b9 06 18 8d 92 0e'),
 'heat_set_bit':(0x169ca,'09 00 40 99 86 13')}

def load_rom(path):
 d=Path(path).read_bytes()
 if len(d)!=1572864 or sha256(d).hexdigest()!=ROM_SHA256:raise ValueError('Wrong source ROM revision/hash')
 return d

def cpu(off):return (off//0x8000)<<16|0x8000|(off&0x7fff)
def extract(d):
 if sha256(d).hexdigest()!=ROM_SHA256:raise ValueError('Wrong source hash')
 anchors={}
 for name,(off,h) in ANCHORS.items():
  raw=bytes.fromhex(h)
  if d[off:off+len(raw)]!=raw:raise ValueError('Unexpected anchor '+name)
  anchors[name]={'file':hex(off),'cpu':hex(cpu(off)),'hex':h}
 u=lambda o:struct.unpack_from('<H',d,o)[0]
 if u(0x168b5+8*2)!=0xe9bd or u(0x374ff)!=0xf578:raise ValueError('Heat definition pointer mismatch')
 glyphs=[]
 for c in (0x1b4,0x1fc):
  o=0x80856+c*32-0x1000;glyphs.append({'glyph_code':hex(c),'file':hex(o),'length':32,'sha256':sha256(d[o:o+32]).hexdigest()})
 return {'source_sha256':ROM_SHA256,'source_bytes':len(d),'anchors':anchors,
  'spans':{k:{'file_start':hex(a),'file_end_exclusive':hex(b),'cpu_start':hex(cpu(a)),
      'length':b-a,'sha256':sha256(d[a:b]).hexdigest()} for k,(a,b) in SPANS.items()},
  'heat':{'spirit_id':8,'name':'熱血','name_cpu':'0x06f578','name_file':'0x037578',
   'name_glyph_codes':['0x1b4','0x1fc'],'name_sha256':sha256(d[0x37578:0x3757d]).hexdigest(),
   'setter_cpu':'0x02e9bd','status_word_bit':'0x4000','glyphs':glyphs,
   'label_basis':'Two original font glyphs rendered privately and visually read; no live game UI claim'},
  'coefficients':{'joint_rank_sum':list(d[0x1b98:0x1ba7]),'weapon_rank':list(d[0x1cc9:0x1cd1]),
   'size':list(struct.unpack_from('<4H',d,0x1c5e))},
  'state_contract':{'core_damage':'WRAM 0EE7 -> 0E92 u16','working_hit':'0E96 u8',
   'attacker_slot':'0E8C u8','defender_slot':'0E8D u8','weapon_id':'0E8E & 03FF',
   'current_hp':'1806+defender_slot u16','max_hp':'1886+defender_slot u16',
   'reaction':'1A06+slot u8','limit':'1A86+slot u8','heat':'1386+attacker_slot word bit4000',
   'critical_delta_half_flag':'1306+attacker_slot word bit0100 (UI meaning not newly established)',
   'result':'0E92 u16 and 0E84 flags; HP has not been committed'},
  'limits':['ordinary hit/miss path only; neutral capability flags and no weapon special result',
   'defend selection supplied; complete AI/forecast/mapping and natural game reachability are not covered',
   'current-HP cap is resolution output, not HP write/animation/display verification']}

def write_new_json(path,data):
 p=Path(path)
 if p.is_symlink() or p.exists():raise FileExistsError('Refusing an existing output')
 with p.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 write_new_json(a.output,extract(load_rom(a.rom)))
