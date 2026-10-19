#!/usr/bin/env python3
# Private authored graph consistency checks; no new license grant.
import hashlib, importlib.util, json, re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def verify():
    import diagnostic_recipe
    diagnostic_recipe.verify()
    checks=0
    def need(ok,label):
        nonlocal checks
        checks+=1
        if not ok:raise ValueError(label)
    pins=json.loads((HERE/'source-pins.json').read_text())
    for name,digest in pins['files'].items():need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,'source identity '+name)
    for name in pins['files']:
        if name.endswith('/artifact-manifest.json'):
            manifest=ROOT/name
            for file,digest in json.loads(manifest.read_text())['files'].items():need(hashlib.sha256((manifest.parent/file).read_bytes()).hexdigest()==digest,'frozen dependency '+file)
    boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
    need(hashlib.sha256(boot).hexdigest()=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','BOOT identity')
    p=ROOT/'public/sfc-normal-attack-selection-plan/verify_sources.py'
    spec=importlib.util.spec_from_file_location('attack_source',p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    where,asset=module.read_map_effect(ROOT/'private/decoded/SRW3_UI_20261013.bin')
    need(where==(232428,53889) and hashlib.sha256(asset).hexdigest()=='77adaac8dac57fc89dd36d74dfbdb856a16b45acbc9f7dde3545402d281106b2','resource identity')
    def data(a,n):
        if 0x8015dd00<=a and a+n<=0x8015ddf4:return boot[0x12cbcc+a-0x8015dd00:0x12cbcc+a-0x8015dd00+n]
        source,base=(asset,0x801c0000) if a>=0x801c0000 else (boot,0x8000f800)
        need(base<=a and n>=0 and a-base+n<=len(source),'bounds')
        return source[a-base:a-base+n]
    def relative(a,width=2):return a+int.from_bytes(data(a,width),'little',signed=True)
    text=(HERE/'action_token.cpp').read_text()+(HERE/'attack_nodes.inc').read_text()
    nodes={}
    for m in re.finditer(r'\{(0x[0-9a-f]+),(0x[0-9a-f]+|0),(0x[0-9a-f]+|0)(?:,Kind::(\w+))?\}',text):
        a,nxt,raw=int(m[1],16),int(m[2],16),int(m[3],16)
        need(a not in nodes,'unique node');nodes[a]=(nxt,raw,m[4] or 'fixed')
    for span in pins['current_ram_spans']:
        need(hashlib.sha256(data(int(span['begin'],16),span['size'])).hexdigest()==span['sha256'],'current RAM source span')
    for a,(nxt,raw,kind) in nodes.items():
        op=data(a,1)[0];operand=a+1
        if kind in ('call','jump'):
            need(op in ((5,6) if kind=='call' else (3,4)),'original call/jump opcode')
            need(raw==0xf000 and relative(operand,4 if op in (4,6) else 2)==nxt,'original call/jump target')
        elif kind=='ret':need(op==8 and raw==0xf000,'original return')
        elif kind in ('input_branch','input_bits'):
            need(op==0x52,'input dispatcher')
        elif kind in ('menu_input','weapon_input'):
            need(tuple(data(a,3))==(0x51,1,0),'menu input')
        elif kind=='target_role':
            need(tuple(data(a,2))==(0x85,1),'target role')
            for r in (0x5001,0x5005,0x5007):need(relative(operand+(r&4095))==nxt,'non-player role target')
        elif kind=='viewport':
            need(tuple(data(a,2))==(0x85,0x14),'viewport')
            need(relative(operand+1)==0x801c033a and relative(operand+3)==0x801c0341,'viewport branches')
        elif kind=='effect_branch':
            need(tuple(data(a,2))==(0x81,1),'effect dispatcher')
            need(relative(operand+13)==nxt and relative(operand+15)==nxt,'effect3 branches')
            need(relative(operand+3)==0x801c02ce,'effect terminal continuation')
        else:
            delta=2 if kind=='menu_build' else 1 if kind in ('menu_constructor','speed','operand_advance') or a==0x80011c2c else 0
            post=operand+delta
            if raw>>12==5:actual=relative(post+(raw&4095))
            elif raw>>12 in (6,8,13):actual=post+(raw&4095)
            else:raise ValueError('unsupported raw node '+hex(a))
            need(actual==nxt,'arity/branch target '+hex(a)+' actual '+hex(actual)+' expected '+hex(nxt))
        if nxt:need(nxt in nodes or nxt==0x80011dca,'bounded next node')
    # Specific nonstandard return contracts must not be inferred from display length.
    def imm(a,op,rs,rt,v):
        w=int.from_bytes(data(a,4),'little');need((w>>26,w>>21&31,w>>16&31,w&65535)==(op,rs,rt,v&65535),'handler return '+hex(a))
    imm(0x80088404,9,3,2,1);imm(0x8008840c,43,1,2,-16520);imm(0x80088484,9,0,2,0x6001)
    imm(0x800a4e88,9,0,2,0x6003);imm(0x800a5b04,13,0,2,0xd002)
    imm(0x800ddce0,13,0,2,0xd001);imm(0x800ded4c,9,0,2,0x6007);imm(0x800ded68,13,0,2,0xd007)
    imm(0x8008c564,9,3,2,1);imm(0x8008c56c,43,1,2,-16520)
    imm(0x8008c638,9,0,2,0x6001)
    imm(0x8008c588,35,2,3,4);imm(0x8008c58c,9,0,4,-3);imm(0x8008c598,43,2,3,4)
    imm(0x8008c604,36,4,3,6);imm(0x8008c618,35,2,2,-17112)
    imm(0x8008c628,15,0,4,0x200);imm(0x8008c630,43,3,2,0)
    need(int.from_bytes(data(0x8008c62c,4),'little')==0x00441025,'exact actor OR, not ignored bit')
    imm(0x8008fbd0,9,0,2,0x6001) # 92/0A followed by independent 11/00.
    imm(0x80091f98,9,3,2,1);imm(0x80091fa0,43,1,2,-16520)
    imm(0x800925a0,13,2,2,0x5001) # target success uses postoperand+3.
    imm(0x8006984c,13,0,2,0x8000)
    imm(0x8006b20c,9,0,2,0x6002) # 51/06 split-function epilogue.
    imm(0x80091510,9,0,2,0x6002);imm(0x80091544,9,0,2,0x6002) # 88/01 split epilogue.
    imm(0x800ba448,9,0,2,0xdfff) # sign-extended flag-clear mask, not a return.
    imm(0x800ba490,9,0,2,0x6002)
    need(int.from_bytes(data(0x80122bb8,4),'little')==0x800ba420,'BF/0A table')
    need(int.from_bytes(data(0x800104c4,4),'little')==0x80069cfc,'D dispatcher')
    need(int.from_bytes(data(0x800104a8,4),'little')==0x80069c48,'6 dispatcher')
    for a,(nxt,raw,kind) in nodes.items():
        if tuple(data(a,2))==(0x7c,0):
            need(bool(data(a+5,1)[0]&0x80) and raw==0xd007 and kind=='fixed','source-selected 7C yield, not either nibble')
    spec=importlib.util.spec_from_file_location('return_contracts',HERE/'return_contracts.py');contracts=importlib.util.module_from_spec(spec);spec.loader.exec_module(contracts)
    for key,(raw,sites) in contracts.CONSTANTS.items():
        for a in sites:
            w=int.from_bytes(data(a,4),'little')
            need((w>>26) in (9,13) and (w>>21&31)==0 and (w>>16&31)==2 and (w&65535)==raw,'reviewed final return '+hex(a))
    for a,(nxt,raw,kind) in nodes.items():
        op=data(a,1)[0];key=(op,data(a+1,1)[0] if op>=0x50 and op not in (0x53,0x69) else None)
        need(key in contracts.CONSTANTS or key in contracts.DYNAMIC,'all-node return review coverage')
        if key in contracts.CONSTANTS:need(raw==contracts.CONSTANTS[key][0],'node constant return identity')
    # Every new raw/operand/next tuple is compared with the independent original
    # instruction evaluation, not a second hand-written fixture.
    movement=json.loads((ROOT/'public/sfc-normal-move-action-source/evaluation.json').read_text())['nodes']
    excluded={0x80011ae4,0x80011b0d,0x80011b12,0x80011b17,0x80011b1a,0x80011b1d,0x80011b22,0x80011b27,0x80011b2a,0x80011235}
    expected=[]
    for row in movement:
        if int(row['script'],16) in excluded:continue
        for c in row['cases']:expected.append((int(row['script'],16),int(c['raw'],16),c['operand_delta'],int(c['next'],16)))
    actual=[(int(m[1],16),int(m[2],16),int(m[3]),int(m[4],16)) for m in re.finditer(r'\{(0x[0-9a-f]+),(0x[0-9a-f]+),(-?\d+),(0x[0-9a-f]+)\}',(HERE/'move_cases.inc').read_text())]
    need(actual==expected,'exact source-derived movement case composition')
    need(len({(x[0],x[1]) for x in actual})==len(actual),'unique movement raw cases')
    for pc,raw,delta,nxt in actual:
        need(bool(data(pc,1)) and bool(data(nxt,1)),'movement script/source bounds')
        if raw==0:need(delta==0 and nxt==pc,'movement wait stays on same command')
    return {'schema':'normal-attack-token-source-v5','checks':checks,'stationary_nodes':len(nodes),'movement_nodes':len({x[0] for x in actual}),'movement_cases':len(actual),'guest_execution':False,'native_ready':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
