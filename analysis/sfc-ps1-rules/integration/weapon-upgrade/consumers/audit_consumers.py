# SPDX-License-Identifier: MIT
"""Hash-bound read-only weapon-upgrade consumer survey; no game patch or emulation."""
from pathlib import Path
import argparse, hashlib, json, struct

SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE=0x80010000
SIZE=1228800
CALLS={
 0x800B81A4:[0x8007CD04,0x8007F154,0x8007F1F8,0x800B6E94,0x800C91D0,0x800C9270,0x800C9470,0x800C94F8,0x800C9578,0x800C96A4,0x800C972C,0x800C97AC,0x800C9894,0x800C9904,0x800C9998,0x800C9A24,0x800C9B24,0x800C9B70,0x800C9BBC,0x800C9C08],
 0x800B8A14:[0x800A9A40,0x800A9B74,0x800AE9D4,0x800B8368,0x800B8550,0x800B89A0],
 0x800B84B8:[0x800B82F0,0x800B83AC],
 0x800B8B9C:[0x800B859C],
 0x800B8888:[0x800A9A7C,0x800AEE84],
}
RANGES={
 'list_builder':(0x800B81A4,0x800B84B8),
 'weapon_builder':(0x800B84B8,0x800B8888),
 'special_menu_slot_lookup':(0x800B8888,0x800B8A14),
 'effective_stage_getter':(0x800B8A14,0x800B8A5C),
 'power_add_and_u16_saturation':(0x800B8B9C,0x800B8BE4),
 'raw_to_effective_stage_copy':(0x800B647C,0x800B64A8),
}

def require(ok,message):
    if not ok: raise ValueError(message)

def uint(value,bits):
    require(type(value) is int and 0<=value<(1<<bits),'Unsigned input outside domain')
    return value

def lui_signed_address(high,low):
    uint(high,16); uint(low,16)
    return ((high<<16)+(low-65536 if low&32768 else low))&0xFFFFFFFF

def stage(packed,slot):
    uint(packed,8)
    require(type(slot) is int and 0<=slot<18,'Slot outside 18-slot list')
    return (packed>>(0 if slot&1 else 4))&15

def native_power(base,increments,level):
    uint(base,16)
    require(type(level) is int and 0<=level<=10,'Normal increment table has 10 entries; stage11 is separate')
    require(len(increments)==10 and all(type(x) is int and 0<=x<65536 for x in increments),'Invalid increment series')
    # Original builder narrows the aggregate addition before the mutator.
    gain=sum(increments[:level])&65535
    return min(65535,base+gain) if gain else base

def excluded_power(base):
    return uint(base,16)

def special_entry_allowed(last_observed_stage,flags):
    uint(last_observed_stage,8);uint(flags,8)
    # This is only the 0x80 threshold gate, not the full event/availability parser.
    return not bool(flags&0x80) or last_observed_stage>=11

class Image:
    def __init__(self,path):
        self.raw=Path(path).read_bytes()
        require(hashlib.sha256(self.raw).hexdigest()==SHA,'Wrong original EXE identity')
        require(self.raw[:8]==b'PS-X EXE' and len(self.raw)==SIZE+2048,'Unexpected image layout')
        require(struct.unpack_from('<II',self.raw,0x18)==(BASE,SIZE),'Unexpected load bounds')
    def read(self,a,n):
        require(type(a) is int and type(n) is int and n>=0 and BASE<=a and a+n<=BASE+SIZE,'Out-of-payload read')
        return self.raw[a-BASE+2048:a-BASE+2048+n]
    def u8(self,a):return self.read(a,1)[0]
    def u16(self,a):return int.from_bytes(self.read(a,2),'little')
    def u32(self,a):return int.from_bytes(self.read(a,4),'little')
    def record(self,ptr,i):
        table=self.u32(ptr);a=table+4*i
        return (a+self.u32(a))&0xFFFFFFFF
    def count(self,ptr):
        table=self.u32(ptr);gap=self.u32(table)
        require(gap%4==0 and 0<gap//4<=4096,'Table count inference failed')
        n=gap//4
        addrs=[self.record(ptr,i) for i in range(n)]
        require(min(addrs)==table+gap,'Table first-offset inference failed')
        for a in addrs:self.read(a,1)
        return n

def analyze(path):
    im=Image(path)
    found={k:[] for k in CALLS};literals={k:[] for k in CALLS}
    for pc in range(BASE,BASE+SIZE,4):
        w=im.u32(pc)
        if w>>26 in (2,3):
            target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
            if target in found:found[target].append(pc)
        if w in literals:literals[w].append(pc)
    require(found==CALLS and all(not x for x in literals.values()),'Direct references changed')
    require(lui_signed_address(0x8003,0xBD58)==0x8002BD58,'Signed LUI offset resolver mismatch')
    require(im.u32(0x800B84EC)==0x3C048003 and im.u32(0x800B84F0)==0x8C84BD58,'Weapon pointer anchor changed')
    require(im.u32(0x800B8534)==0x3C108003 and im.u32(0x800B8538)==0x8E103D78,'Gain pointer anchor changed')
    require(im.u32(0x800B833C)==0x2C42000B,'Special list threshold changed')
    require(im.u32(0x800B8BC0)==0x3402FFFE and im.u32(0x800B8BCC)==0x3402FFFF,'Power cap anchor changed')
    require(im.u32(0x800B8A30)==0x90420006 and im.u32(0x800B8A48)==0x90420006,'Effective getter offset changed')
    require(im.u32(0x800B6490)==0x90420007 and im.u32(0x800B6498)==0xA0620006,'Raw/effective copy changed')
    robots=im.count(0x80021458);conditional=0;max_entries=0
    for i in range(robots):
        p=im.record(0x80021458,i)
        for j in range(64):
            a=p+0x30+4*j
            if im.u16(a)==0:break
            conditional+=bool(im.u8(a+2)&0x80)
        else:raise ValueError('Robot weapon list did not terminate')
        max_entries=max(max_entries,j)
    weapons=im.count(0x8002BD58);max_power=0;weapon_addresses=set()
    for i in range(weapons):
        p=im.record(0x8002BD58,i);weapon_addresses.add(p);kind=im.u8(p+8)&15
        inc=[im.u16(im.u32(0x80033D78)+20*kind+2*j) for j in range(10)]
        for level in range(11):max_power=max(max_power,native_power(im.u16(p+5),inc,level))
    result={
      'schema_version':1,'source_sha256':SHA,'no_emulation':True,'game_writes':False,
      'direct_calls':{hex(k):[hex(x) for x in v] for k,v in found.items()},
      'aligned_literal_pointers':{hex(k):v for k,v in literals.items()},
      'reference_scan_limit':'All aligned loaded payload words, not proof of executable reachability or absence of constructed/overlay targets.',
      'range_hashes':{k:{'start':hex(a),'end_exclusive':hex(b),'sha256':hashlib.sha256(im.read(a,b-a)).hexdigest()} for k,(a,b) in RANGES.items()},
      'stage_storage':{'raw_robot_work':'row+7+slot//2','effective_robot':'row+6+slot//2','even_slot':'upper nibble','odd_slot':'lower nibble','raw_stage_values':16,'normal_increment_levels':11,'special_threshold':11,'special_gate_cache':'sp+0x18, initialized0, updated only after a getter call at800B8374; skipped entries do not update it','raw_to_effective_copy':'800B6490 reads +7,800B6498 stores +6,9-byte loop'},
      'power':{'record_base':'weapon_record+5 u16','series_selector':'weapon_record+8 low nibble','series_pointer':'0x80033d78','stride_bytes':20,'addition_argument':'sum of selected gains, narrowed to u16','mutator_saturation':65535,'zero_gain_no_store':True},
      'fixed_robot_list_survey':{'records':robots,'list_offset':'0x30','entry_bytes':4,'all_terminated_under_entries':64,'maximum_entries':max_entries,'flag80_entries':conditional,'scope':'Original fixed robot definitions only; script/custom/runtime lists and natural reachability are not established.'},
      'fixed_weapon_normal_stage_survey':{'indexed_entries':weapons,'unique_records':len(weapon_addresses),'levels':'0..10','maximum_native_power':max_power,'all_below_65000':max_power<65000,'scope':'Original weapon records and gain series only, not arbitrary future inputs or stage11 menu state.'},
      'removal_boundaries':{
        'arithmetic_only':'Suppressing B859C gain alone leaves stage-dependent menus and list selection.',
        'getter_zero_candidate':'Can make six known direct readers observe stage0 while preserving packed source fields; not applied or executed.',
        'purchase_gate_required':'Stage0 reader does not suppress the separate purchase, money, synchronization or preview mutation paths.',
        'machine_upgrades':'Different fields and helpers; not altered by this analysis.',
        'source_weapon_values':'Removing upgrades still leaves native PS1 base values. SFC ID/stat adapter remains separately required.'},
      'previous_model_note':'The earlier fixed two-actor live adapter used 65000 for native weapon-gain saturation. The original weapon mutator saturates at65535; 65000 is the separate later damage cap. Existing 500/420 actor powers and 336/326 reconstruction are unchanged, and this input table survey stays below either cap. Do not reuse that expression for arbitrary weapon inputs.',
    }
    require(hashlib.sha256(Path(path).read_bytes()).hexdigest()==SHA,'Original changed')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('--output');a=p.parse_args()
    text=json.dumps(analyze(a.exe),ensure_ascii=False,indent=2)+'\n'
    if a.output:
        out=Path(a.output)
        require(not out.exists() and not out.is_symlink(),'Output must be new, not a symlink')
        with out.open('x') as f:f.write(text)
    else:print(text,end='')
if __name__=='__main__':main()
