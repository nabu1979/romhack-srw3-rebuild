"""Independent read-only numeric/source/output-safety review. No CPU execution."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import struct
import sys
import tempfile
import argparse

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DEPS = HERE.parent / 'dependencies'
RULES = HERE.parents[2]

def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok, message):
    if not ok: raise RuntimeError(message)
def u16(b,o): return struct.unpack_from('<H', b, o)[0]
def u32(b,o): return struct.unpack_from('<I', b, o)[0]
def lorom(bank, address):
    require(address >= 0x8000, 'Not ROM high half')
    return (bank & 0x7f) * 0x8000 + address - 0x8000

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--rom',required=True);parser.add_argument('--exe',required=True);args=parser.parse_args()
    ROM,EXE=Path(args.rom),Path(args.exe)
    before = {'sfc': h(ROM), 'ps1_exe': h(EXE)}
    saved = json.loads((DEPS/'paired-input.json').read_text())
    require(before == saved['source_sha256_before'], 'Source revision mismatch')
    b = ROM.read_bytes(); e = EXE.read_bytes()
    pilot = lorom(4,u16(b,0x20000+3*2)); desc=u16(b,pilot+11)
    actual=[]; field_evidence=[]
    for off,group,shift in [(13,0,12),(14,1,9),(15,2,6),(16,3,3),(17,4,0)]:
        pattern=(desc>>shift)&7
        p=lorom(4,u16(b,0x22ab7+2*(group*8+pattern)))
        terms=[(b[p+i//2]>>(4 if i%2==0 else 0))&15 for i in range(8)]
        value=min(255,b[pilot+off]+sum(terms));actual.append(value)
        field_evidence.append({'record_offset':hex(off),'group':group,'pattern':pattern,'base':b[pilot+off], 'growth_terms':terms, 'L8':value})
    require(actual==[47,77,34,73,86], 'SFC growth differs')
    unit=lorom(4,u16(b,0x20fc2+39*2));weapon=lorom(4,u16(b,0x22f21+56*2))
    limit=b[unit+18];intuition=b[pilot+10];armor=b[unit+17]*10;power=b[weapon+5]*10;whit=b[weapon+6]
    require((u16(b,unit+20),b[unit+19],limit,armor,power,whit,intuition)==(1500,100,145,120,550,100,200),'SFC raw fields differ')
    prep={'pilot_attack_scaled':actual[2]*10,'defense_value':armor+min(actual[0],limit)+min(actual[3],limit),'attacker_accuracy':min(actual[1],limit)+intuition,'defender_evasion':min(actual[0],limit)+min(actual[3],limit)+intuition}
    require(all(saved['sfc_prepared_core_input'][k]==v for k,v in prep.items()), 'Prepared SFC inputs differ')
    for key in ['weapon_terrain_percent','attack_terrain_percent','attack_morale','defense_terrain_percent','defense_morale','tile_damage_percent','size_percent','tile_hit_percent']:
        require(saved['sfc_prepared_core_input'][key]==100,'Coefficient not explicit neutral injection')
    core={'damage_core':prep['pilot_attack_scaled']+power-prep['defense_value'], 'hit_core':whit+prep['attacker_accuracy']-prep['defender_evasion']}
    require(core==saved['expected_sfc_core']=={'damage_core':650,'hit_core':57},'Core differs')
    def eo(a): return a-0x80010000+0x800
    def r32(a): return u32(e,eo(a))
    def r16(a): return u16(e,eo(a))
    def r8(a): return e[eo(a)]
    def rel(t,i): return (t+4*i+r32(t+4*i))&0xffffffff
    pp=rel(r32(0x80027e6c),181);pu=rel(r32(0x80021458),1);pw=rel(r32(0x8002bd58),2)
    offsets=(11,12,13,19,15,21,17);psvalues=[];psgains=[]
    for i,off in enumerate(offsets):
        base=r8(pp+off) if i<2 else r16(pp+off)
        mode=(r8(pp+5+i//2)>>(((i+1)&1)*4))&15
        growth=rel(rel(r32(0x80032a80),i),mode)
        gain=sum(r8(growth+n) for n in range(7));psgains.append(gain)
        psvalues.append(min(255 if i<2 else 999,base+gain))
    require(psvalues==[94,100,126,125,139,174,61],'PS1 L8 growth differs')
    selector=(r8(pw+1)>>4)&1; require(selector==1,'PS1 selected attack differs')
    signed_hit=(r8(pw+7)+128)%256-128
    psdamage=r16(pw+5)*psvalues[selector]//100-r16(pu+0x1c)
    lim=r16(pu+0x20);dex=r16(pu+0x1e)
    pshit=min(lim,psvalues[2]+dex)+min(lim,psvalues[5])+100+signed_hit-min(lim,psvalues[4]+dex)-min(lim,psvalues[5])
    require((psdamage,pshit)==(430,87),'PS1 diagnostic differs')
    spec=importlib.util.spec_from_file_location('reviewed_builder',DEPS/'build_pair.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
    require(builder.make_pair(ROM,EXE)==saved,'Regeneration differs')
    checks=[]
    # Confine every new or alias test artifact to this review directory.
    with tempfile.TemporaryDirectory(prefix='safety-',dir=HERE) as name:
        temp=Path(name);bad=temp/'wrong-input';bad.write_bytes(b'not a game image')
        for label,loader in [('SFC revision gate',builder.sfc.load_rom),('PS1 revision gate',builder.ps.Image)]:
            try: loader(bad)
            except ValueError: checks.append({'check':label,'result':'rejected'})
            else: raise RuntimeError(label+' accepted wrong bytes')
        builder.HERE=temp
        source=temp/'sentinel';source.write_text('preserve original')
        link=temp/'symlink';link.symlink_to(source)
        hard=temp/'hardlink';os.link(source,hard)
        for label,out in [('existing file',source),('symlink alias',link),('hardlink alias',hard),('actual ROM as output',ROM),('actual EXE as output',EXE)]:
            argv=sys.argv;sys.argv=['build_pair.py','--rom',str(ROM),'--exe',str(EXE),'--output',str(out)]
            try:
                try: builder.main()
                except ValueError: checks.append({'check':label,'result':'rejected'})
                else: raise RuntimeError(label+' was not rejected')
            finally: sys.argv=argv
        require(source.read_text()=='preserve original','Output alias test modified its input')
    bs=json.loads((RULES/'sfc/core-runtime/bsnes_results.json').read_text())
    require(bs['source_sha256']==before['sfc'],'Stored bsnes source differs')
    span_checks=[]
    for label,span in bs['spans'].items():
        digest=hashlib.sha256(b[int(span['start'],16):int(span['end_exclusive'],16)]).hexdigest()
        require(span['unchanged'] and digest==span['source_sha256']==span['fixture_sha256'],'Stored bsnes span mismatch: '+label)
        span_checks.append(label)
    for case in bs['cases']:
        require(case['expected']==case['actual_bsnes'],'Stored independent case mismatch')
    after={'sfc':h(ROM),'ps1_exe':h(EXE)};require(before==after,'Original changed')
    out={'status':'pass','no_emulator_execution':True,'source_sha256_before':before,'source_sha256_after':after,'sfc_growth':field_evidence,'prepared_fields':prep,'sfc_expected_core':core,'ps1_selector':selector,'ps1_L8_values':psvalues,'ps1_L8_gains':psgains,'ps1_diagnostic_only':{'damage':psdamage,'hit':pshit},'source_and_output_checks':checks,'stored_bsnes_evidence':{'total_cases':len(bs['cases']),'verified_spans':span_checks,'scope':'Existing independent cases; this exact paired 650/57 case was not newly run.'},'limits':['All terrain, tile, size and morale coefficients are injected, not decoded from natural state.','Selected PS1 record identity is explicit, not proof of live scenario variant or deployment.','Ability names are semantic labels; exact record offsets and consumers are the arithmetic contract.','Published generator uses relative repository imports and explicit source arguments. New output paths are allowed, but existing files and symlink/hardlink aliases are rejected.']}
    print(json.dumps(out,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
