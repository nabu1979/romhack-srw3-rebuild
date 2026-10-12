"""Use saved aggregate facts and the previous pure fixture; no original inputs."""
from pathlib import Path
import ast,hashlib,json,sys
from handoff import Handoff,HPResult,ShadowState,MissingEvidence,UNRESOLVED_NATIVE
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
PURE=HERE.parent/'amuro-pure-fixture'
sys.path.insert(0,str(PURE))
from fixture import EXPECTED_SAMPLE,CONTROL_VALUES,run_named_fixture

PATHS={'hp_model':'ps1/battle-handoff/battle_contract.py','handoff_report':'ps1/battle-handoff/REPORT.md','adapter_evidence':'integration/combat-boundary/live-adapter/evidence.json','ownership_proposal':'integration/AB_PROTOTYPE_PROPOSAL.md','pure_results':'integration/amuro-pure-fixture/results.json','pure_fixture':'integration/amuro-pure-fixture/fixture.py','pure_model':'integration/amuro-pure-fixture/pure_model.py'}

def require(ok,why):
    if not ok:raise ValueError(why)

def sources():
    pins=json.loads((HERE/'source-pins.json').read_text());out={}
    require({k:v['path'] for k,v in pins['sources'].items()}==PATHS,'Source allowlist')
    for k,v in pins['sources'].items():
        p=ROOT/v['path'];require(not p.is_symlink() and p.resolve().is_relative_to(ROOT.resolve()),'Source path')
        b=p.read_bytes();require(hashlib.sha256(b).hexdigest()==v['sha256'],'Source sha256 '+k)
        require(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==v['git_blob_sha'],'Source blob '+k);out[k]=b.decode()
    old={n.name:n for n in ast.parse(out['hp_model']).body if isinstance(n,ast.FunctionDef)}
    new={n.name:n for n in ast.parse((HERE/'display_math.py').read_text()).body if isinstance(n,ast.FunctionDef)}
    for name in ['require','enqueue','drain']:require(ast.dump(old[name])==ast.dump(new[name]),'Display model changed')
    return out

def synthetic_pair(*,defend=False,heat=False):
    r=run_named_fixture(EXPECTED_SAMPLE,CONTROL_VALUES,hit=True,defend=defend,heat=heat,natural_critical=False)
    d,f=r['final']['damage_result'],r['final']['result_flags']
    return (HPResult('attack','right',1500,d,'sfc_ordinary',f,'named_synthetic_fixture'),
            HPResult('counter','left',1500,d,'sfc_ordinary',f,'named_synthetic_fixture'))

def complete_display(h):
    steps=[]
    for r in h.results:
        h.queue(r);count=0
        while h.snapshot()['active'] is not None:
            h.tick_display();count+=1
            require(h.snapshot()['shadow']==h.before,'Shadow HP changed while displaying')
            require(count<=65535,'Finite positive residual domain exceeded')
        steps.append(count)
    return steps

def run_checks():
    src=sources();saved=json.loads(src['pure_results'])['named_resolved_hit_cases'];runs=[]
    for i,(defend,heat) in enumerate([(False,False),(True,False),(False,True),(True,True)]):
        pair=synthetic_pair(defend=defend,heat=heat)
        require(pair[0].final_damage==saved[i]['damage'] and pair[0].flags==saved[i]['flags'],'Pure fixture result changed')
        before=ShadowState(0,(1500,1500));h=Handoff('L8-'+str(i),before,pair)
        steps=complete_display(h);after=h.commit_shadow(before)
        require(after.hp==(1500-pair[0].final_damage,)*2,'Shadow commit')
        require(h.snapshot()['commit_amounts']==(pair[0].final_damage,)*2,'Commit amount consumed')
        runs.append({'resolved_defend':defend,'resolved_heat':heat,'damage_each':pair[0].final_damage,'display_steps_each':steps,'shadow_hp_after':list(after.hp),'shadow_commit_count':1})
    # Existing PS1 numbers are a separate HP projection, never an SFC expectation.
    report=src['handoff_report']
    for anchor in ['900→564','800→474','flagsはそれぞれ3 / 2','21 step']:require(anchor in report,'Observed fact anchor absent')
    observed=(HPResult('observed-attack','right',900,336,'ps1_observed',3,'saved_ps1_observation'),HPResult('observed-counter','left',800,326,'ps1_observed',2,'saved_ps1_observation'))
    before=ShadowState(0,(800,900));h=Handoff('old-PS1-projection',before,observed);steps=complete_display(h);after=h.commit_shadow(before)
    require(after.hp==(474,564) and steps==[21,21],'Historical HP projection')
    evidence=json.loads(src['adapter_evidence']);require(evidence['live_sfc_adapter_ready'] is False,'Do not silently advance readiness')
    natural=[]
    for c in evidence['sfc_partial_exchanges']:
        require(c['final_damage'] is None and c['final_hit_miss'] is None,'Missing result unexpectedly supplied')
        natural.append({'core_damage':c['sfc_expected_damage_core'],'core_hit':c['sfc_expected_hit_core'],'final_damage':None,'hit_miss':None,'admitted':False})
    try:h.native_output()
    except MissingEvidence:rejected=True
    else:rejected=False
    require(rejected,'Unexpected native output')
    return {'scope':'HP-only host shadow contract; no native adapter, new original analysis or game execution',
        'synthetic_exchanges':runs,'historical_ps1_hp_projection':{'damage':[336,326],'shadow_hp_after':[474,564],'display_steps':[21,21],'new_observation':False},
        'saved_sfc_natural_candidates':natural,'native_output_rejected':True,'unresolved_native_domains':list(UNRESOLVED_NATIVE),'new_game_runs':0}

if __name__=='__main__':print(json.dumps(run_checks(),ensure_ascii=False,indent=2))
