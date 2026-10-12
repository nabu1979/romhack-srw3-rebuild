"""Finite HP-only shadow contract. Never emits native records or writes game state."""
from dataclasses import dataclass, replace
from display_math import enqueue, drain

UNRESOLVED_NATIVE = (
    'sfc_to_ps1_result_flags', 'live_input_and_special_rules',
    'hit_critical_rng_ownership', 'en_ammo_sp_morale_consumption',
    'experience_funds_and_other_unit_pilot_updates',
    'event_and_save_connection', 'native_writer_and_storage_contract',
)

class MissingEvidence(ValueError):
    pass

def need(ok,reason):
    if not ok:raise ValueError(reason)

def number(value,maximum):
    return type(value) is int and 0<=value<=maximum

@dataclass(frozen=True)
class HPResult:
    result_id: str
    target: str
    initial_hp: int
    final_damage: int
    flags_domain: str
    flags: int
    source_kind: str

    def validate(self):
        need(type(self.result_id) is str and bool(self.result_id),'Result ID required')
        need(self.target in ('left','right'),'Symbolic target required, not a live slot')
        need(number(self.initial_hp,65535) and number(self.final_damage,65535),'Resolved HP and final damage required')
        need(0<self.final_damage<self.initial_hp,'Only positive, nonlethal ordinary result admitted')
        need(number(self.flags,65535),'Resolved flags required')
        need((self.source_kind,self.flags_domain) in (('named_synthetic_fixture','sfc_ordinary'),('saved_ps1_observation','ps1_observed')),'Source/flag domain required')
        if self.flags_domain=='sfc_ordinary':
            need(self.flags in (0,16,256,272),'SFC ordinary hit only; no guessed extra flags')
            need(self.initial_hp==1500 and self.final_damage=={0:650,16:1300,256:325,272:650}[self.flags],'Only four documented named fixture outcomes')
        else:
            need((self.target,self.initial_hp,self.final_damage,self.flags) in (('right',900,336,3),('left',800,326,2)),'Only the recorded PS1 pair; no inferred flag translation')

@dataclass(frozen=True)
class ShadowState:
    revision: int
    hp: tuple
    applied_exchange_ids: tuple = ()

    def validate(self):
        need(number(self.revision,2**63-1),'Revision required')
        need(type(self.hp) is tuple and len(self.hp)==2 and all(number(x,65535) for x in self.hp),'Explicit left/right HP required')
        need(type(self.applied_exchange_ids) is tuple and all(type(x) is str for x in self.applied_exchange_ids),'Fixture ledger required')

class Handoff:
    """Serialized model: result amounts, display state and shadow HP are separate.
    The fixture-only revision/ledger is not a proposed PS1 save format.
    """
    __slots__ = ('_exchange_id','_before','_results','_commit_amounts','_d4','_display','_residual','_next','_active','_committed','_after')

    @property
    def exchange_id(self): return self._exchange_id
    @property
    def before(self): return self._before
    @property
    def results(self): return self._results
    @property
    def commit_amounts(self): return self._commit_amounts

    def __init__(self,exchange_id,before,results):
        need(type(exchange_id) is str and bool(exchange_id),'Exchange ID required')
        need(type(before) is ShadowState,'Shadow state required');before.validate()
        need(exchange_id not in before.applied_exchange_ids,'Exchange already applied')
        need(type(results) is tuple and len(results)==2,'One two-target exchange required')
        for r in results:
            need(type(r) is HPResult,'Typed resolved result required');r.validate()
            need(r.initial_hp==before.hp[('left','right').index(r.target)],'Initial HP mismatch')
        need(len({r.result_id for r in results})==2 and {r.target for r in results}=={'left','right'},'Duplicate result/target')
        need(len({r.source_kind for r in results})==1,'Do not mix observed and synthetic results')
        need(tuple(r.target for r in results)==('right','left'),'Attack then counter target order required')
        self._exchange_id=exchange_id;self._before=before;self._results=results
        self._commit_amounts=tuple(r.final_damage for r in results)
        self._d4=list(self.commit_amounts);self._display=list(before.hp)
        self._residual=0;self._next=0;self._active=None;self._committed=False
        self._after=None

    def snapshot(self):
        return {'commit_amounts':self.commit_amounts,'untransferred':tuple(self._d4),
            'display_hp':tuple(self._display),'residual':self._residual,'next':self._next,
            'active':self._active,'committed':self._committed,
            'shadow':self.before if self._after is None else self._after}

    def queue(self,payload):
        need(type(payload) is HPResult,'Exact HPResult payload required');payload.validate()
        need(not self._committed and self._active is None,'Previous display not complete')
        need(self._next<len(self.results),'No remaining result')
        need(payload==self.results[self._next],'Result/target/order/payload mismatch')
        i=self._next
        # Only the one-installment case observed on both sides is modeled.
        q=enqueue(self._d4[i],self._residual,0,1)
        need(not q['skipped'] and q['d4']==0 and q['transferred']==self.commit_amounts[i],'Enqueue contract')
        self._d4[i]=q['d4'];self._residual=q['residual'];self._active=i

    def tick_display(self):
        need(not self._committed and self._active is not None,'No active display')
        target=('left','right').index(self.results[self._active].target)
        r=drain(self._residual,self._display[target])
        self._residual=r['residual'];self._display[target]=r['hp']
        if self._residual==0:self._active=None;self._next+=1
        return r['step']

    def commit_shadow(self,current):
        need(not self._committed,'Duplicate commit')
        need(type(current) is ShadowState,'Shadow state required');current.validate()
        need(current==self.before,'Stale state or external HP/ledger change')
        need(self._next==2 and self._active is None and self._residual==0 and self._d4==[0,0],'Presentation incomplete')
        hp=list(current.hp)
        for r,damage in zip(self.results,self.commit_amounts):
            hp[('left','right').index(r.target)]-=damage
        need(tuple(hp)==tuple(self._display),'Display/result mismatch')
        after=replace(current,revision=current.revision+1,hp=tuple(hp),
            applied_exchange_ids=current.applied_exchange_ids+(self.exchange_id,))
        after.validate()  # Finish all validation before changing this fixture object.
        self._after=after;self._committed=True
        return after

    def native_output(self):
        # No native encoder exists. Unknown effects are not filled with zero/no-op.
        raise MissingEvidence('Native output unavailable: '+', '.join(UNRESOLVED_NATIVE))
