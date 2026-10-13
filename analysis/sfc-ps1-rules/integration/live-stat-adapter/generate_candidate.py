# SPDX-License-Identifier: MIT
"""Finite live-stat adapter: in-memory layout measurement, never a patch emitter.

An over-capacity layout is abstract host code, never an installation address plan.
Original input files are read-only. No game, native CPU, media, or helper body runs.
"""
from pathlib import Path
import hashlib, importlib.util, json, os, struct, sys

HERE = Path(__file__).resolve().parent

def require(ok, message):
    if not ok: raise ValueError(message)

def input_root(variable):
    value = os.environ.get(variable)
    require(bool(value), 'Missing explicit ' + variable)
    return Path(value).expanduser().resolve()

def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

OLD = input_root('PHASE65_REPO') / 'analysis/sfc-ps1-rules/integration/gm-diagnostic-gate'
base = load_module(OLD / 'generate_candidate.py', 'live_stat_previous_generator')
for name in ('START','CORE','TAIL','END','EXE_SHA','RAM_SHA','R','REGS','Asm','sha','original','private_file','repo_file','relocate'):
    globals()[name] = getattr(base, name)
SOURCE = None

def source_bundle():
    global SOURCE
    if SOURCE is None:
        module = load_module(HERE / 'source_stats.py', 'bounded_source_stats')
        rom = private_file('inputs/sfc-original.sfc').read_bytes()
        exe = private_file('inputs/ps1-original.exe').read_bytes()
        bundle = module.derive_source_stats(rom, exe)
        SOURCE = (module, bundle, module.pack_runtime_tables(bundle))
    return SOURCE

# Runtime field ownership: t6/t7 hold GM/enemy row pointers; t8/t9 live morale.
# Only temporary registers are modified before the complete profile accepts.
def make_added(start, table_address):
    a = Asm(start); checks = []; a.sections=[]
    def mark(name,category):
        if a.sections:a.sections[-1]['bytes']=a.pc-a.sections[-1]['start']
        a.sections.append(dict(name=name,category=category,start=a.pc))
    def eqreg(reg, value, name=''):
        a.li('v0', value); a.branch(5, reg, 'v0', 'fallback'); a.nop()
        checks.append(dict(name=name, kind='register', register=reg, value=value))
    def eqload(base_reg, off, width, value, name, mask=None):
        a.i({1:36,2:37,4:35}[width], 'v0', base_reg, off)
        a.li('v1', value)
        if mask is not None: a.i(12, 'v0', 'v0', mask)
        a.branch(5, 'v0', 'v1', 'fallback'); a.nop()
        checks.append(dict(name=name, kind='memory', base=base_reg, offset=off, width=width, value=value, mask=mask))
    a.label('guard'); mark('saved_actual_caller','required_native_selection')
    eqload('sp', 0x404, 4, 0x80095284, 'saved_original_caller')
    # Only this actual caller owns sp+5D0 and a saved result pointer.
    mark('direction_slot_result_weapon_setup','required_native_selection')
    a.li('v0',62); a.branch(4,'fp','v0','enemy'); a.nop()
    eqreg('fp',7,'attacker'); eqreg('s5',62,'defender'); eqreg('s4',2,'weapon_slot')
    a.li('t0',0x8013c108); a.li('t1',2); a.li('t2',784)
    a.jump('direction_ready')
    a.label('enemy')
    eqreg('s5',7,'defender'); eqreg('s4',1,'weapon_slot')
    a.li('t0',0x8013c110); a.li('t1',3); a.li('t2',825)
    a.label('direction_ready')
    mark('saved_result_pointer','previous_native_diagnostic')
    a.i(35,'v0','sp',0x3ec); a.nop(); a.branch(5,'v0','t0','fallback'); a.nop()
    mark('half_linked_neutrality','previous_observer_profile')
    eqload('sp',0x3d8,1,0,'prediction_half')
    eqload('sp',0x5d0,1,255,'actual_caller_linked_local')
    mark('result_flags','previous_native_diagnostic')
    a.i(37,'v0','t0',0); a.nop(); a.branch(5,'v0','t1','fallback'); a.nop()
    mark('selected_weapon_id','required_native_selection')
    a.i(37,'v0','s3',44); a.nop(); a.branch(5,'v0','t2','fallback'); a.nop()
    # The original builder already uses these live bases. The exact map row,
    # robot row and pilot row must match before the next dependent row is read.
    mark('existing_live_base_loads','required_native_selection')
    a.li('t0',0x80140000)
    a.i(35,'t3','t0',0xbd28-65536)
    a.i(35,'t4','t0',0xbd34-65536)
    a.i(35,'t5','t0',0xbd38-65536)
    for side,u,r,p,row,rid,pid,rawflags,unitword,lvreg,morreg,tableoff in [
        ('enemy',62*16,22*30,22*12,22,224,322,8,0x2b161303,'t7','t9',16),
        ('gm',7*16,9*30,9*12,9,211,170,1,0x0f091403,'t6','t8',0)]:
        mark(side+'_packed_actor_row_and_space','required_native_selection')
        eqload('t3',u,4,unitword,side+'_packed_unit')
        mark(side+'_neutral_status','previous_observer_profile')
        eqload('t3',u+8,4,65535,side+'_neutral_status')
        mark(side+'_robot_id_and_zero_variant_hp','required_native_selection')
        if r%4==0:
            eqload('t4',r,4,rid|(rawflags<<16),side+'_robot_id_variant_hp_upgrade')
        else:
            eqload('t4',r,2,rid,side+'_robot_id')
            eqload('t4',r+2,2,rawflags,side+'_variant_hp_upgrade')
        mark(side+'_zero_other_upgrades_and_parts','required_native_selection')
        a.i(37,'v0','t4',r+4); a.i(36,'v1','t4',r+6)
        a.i(37,'t0','t4',r+18); a.i(12,'v1','v1',1)
        a.r(37,'v0','v0','v1'); a.i(37,'v1','t4',r+20)
        a.r(37,'v0','v0','t0'); a.r(37,'v0','v0','v1')
        a.branch(5,'v0','zero','fallback'); a.nop()
        checks.append(dict(name=side+'_zero_upgrades_parts',kind='aggregate',base='t4',offsets=[r+4,r+6,r+18,r+20]))
        mark(side+'_pilot_row_and_id','required_native_selection')
        eqload('t4',r+16,2,0xff00|row,side+'_pilot_row')
        eqload('t5',p,2,pid,side+'_pilot_id')
        mark(side+'_level_range','required_native_selection')
        a.i(36,lvreg,'t5',p+2); a.li('v1',4)
        a.i(9,lvreg,lvreg,-1); a.r(43,'v0',lvreg,'v1')
        a.branch(4,'v0','zero','fallback'); a.nop()
        checks.append(dict(name=side+'_level_1_through_4',kind='range',base='t5',offset=p+2,width=1))
        mark(side+'_level_row_address','prepared_stat_lookup')
        a.shift(0,lvreg,lvreg,2); a.li('v1',table_address+tableoff)
        a.r(33,lvreg,lvreg,'v1')
        mark(side+'_live_morale_domain','bounded_source_numeric_domain')
        a.i(36,morreg,'t5',p+9); a.li('v1',201)
        a.r(43,'v0',morreg,'v1'); a.branch(4,'v0','zero','fallback'); a.nop()
        checks.append(dict(name=side+'_morale_0_through_200',kind='range',base='t5',offset=p+9,width=1))
    mark('space_mode_tile_and_factor','required_native_selection')
    a.li('t0',0x80150000); eqload('t0',0x391,1,9,'space_mode',15)
    eqreg('s1',24,'prepared_defender_tile'); eqreg('s7',100,'prepared_tile_factor')
    # Select live prepared-stat rows and morale by the supported actor identity.
    mark('attacker_defender_row_selection','prepared_stat_lookup')
    a.li('v0',62); a.branch(4,'fp','v0','enemy_prepared'); a.nop()
    a.move('a0','t6'); a.move('a1','t7'); a.move('a2','t8'); a.move('a3','t9')
    a.li('t0',table_address+32); a.jump('prepared_ready')
    a.label('enemy_prepared')
    a.move('a0','t7'); a.move('a1','t6'); a.move('a2','t9'); a.move('a3','t8')
    a.li('t0',table_address+34)
    a.label('prepared_ready')
    mark('prepared_raw_morale_agreement','previous_observer_profile')
    a.i(36,'v0','sp',0x379); a.i(36,'v1','sp',0x3a9)
    a.branch(5,'v0','a2','fallback'); a.nop()
    a.branch(5,'v1','a3','fallback'); a.nop()
    # All fail-closed input checks precede this boundary. No prepared values or
    # results are injected from the host. ROM-derived table has scalar stats.
    a.label('sfc'); mark('sfc_scalar_arithmetic','arithmetic')
    a.i(36,'t1','a0',0); a.i(36,'t2','a0',1)
    a.shift(0,'v0','t1',2); a.r(33,'v0','v0','t1'); a.shift(0,'v0','v0',1)
    a.i(37,'t3','t0',0); a.i(37,'t4','a1',2)
    a.r(33,'v0','v0','t3'); a.i(36,'t5','a1',1)
    a.md(25,'v0','t2'); a.mf('v0')
    a.li('s2',0x51eb851f)  # Two instructions separate MFLO from next MULTU.
    a.md(25,'v0','a2'); a.mf('v0')
    a.li('t0',10000); a.nop()
    a.md(25,'t4','t5'); a.mf('v1')
    a.nop(); a.nop()
    a.md(25,'v1','a3'); a.mf('v1')
    a.r(43,'t1','v0','v1'); a.branch(4,'t1','zero','divide_core'); a.r(35,'s1','v0','v1')
    a.move('s1','zero')
    a.label('divide_core'); a.md(27,'s1','t0'); a.mf('s1'); a.jump('tail')
    a.sections[-1]['bytes']=a.pc-a.sections[-1]['start']
    return a, checks

def added(start=CORE):
    # Exact legacy-preserving compacted function without added adapter is1408B.
    provisional, checks = make_added(start, 0x80000000)
    table_address = START + 1408 + 4*len(provisional.rows)
    a, checks = make_added(start, table_address)
    require(len(a.rows)==len(provisional.rows), 'Address materialization changed layout')
    a.table_address=table_address
    return a, checks

def generate():
    source_module, bundle, table = source_bundle()
    require(len(table)==38, 'Prepared data contract changed')
    require(all(row['weapon_percent']==100 for actor in bundle['actors'] for row in actor['rows']),
            'This bounded space specialization requires source weapon percent100')
    previous = base.added
    try:
        base.added=added
        g=base.generate()
    finally:
        base.added=previous
    require(START+g['active_bytes']==g['asm'].table_address, 'Data placement mismatch')
    g['code_bytes']=g['active_bytes']
    g['table_bytes']=table+bytes((-len(table))%4)
    g['table_address']=g['asm'].table_address
    g['payload']=g['payload'][:g['code_bytes']]+g['table_bytes']
    g['active_bytes']+=len(g['table_bytes'])
    g['padding_bytes']=max(0,(END-START)-g['active_bytes'])
    g['payload']+=bytes(g['padding_bytes'])
    g['data_source_bytes']=len(table)
    g['source_bundle']=bundle
    return g

def summary():
    g=generate(); a=g['asm']; size=len(g['payload'])
    return dict(schema_version=1,status='FAIL_CAPACITY' if size>END-START else 'STATIC_HOST_ONLY',
        function_capacity_bytes=END-START,code_bytes=g['code_bytes'],data_bytes=len(g['table_bytes']),
        data_source_bytes=g['data_source_bytes'],complete_candidate_bytes=size,excess_bytes=max(0,size-(END-START)),
        compacted_builder_bytes=788,native_guard_and_lookup_bytes=a.labels['sfc']-a.start,
        sfc_core_bytes=a.pc-a.labels['sfc'],original_fallback_bytes=312,compacted_tail_bytes=308,
        candidate_sha256=sha(g['payload']),new_stores=0,new_stack_bytes=0,new_persistent_state_bytes=0,
        supported_levels=[1,2,3,4],supported_space_mode=9,source_sha256=g['source_sha'],
        candidate_fits=size<=END-START,installable_candidate_emitted=False,exe_media_writes=0,native_runs=0,
        abstract_layout_only=True,table_formats=['8 rows: u8 attack,u8 joint,u16 defense','2 u16 weapon base power','2 u8 weapon percent','2 bytes alignment'],
        byte_sections=a.sections,
        labels={k:hex(v) for k,v in g['labels'].items()})

if __name__=='__main__': print(json.dumps(summary(),indent=2))
