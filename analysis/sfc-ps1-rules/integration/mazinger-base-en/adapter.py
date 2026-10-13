# SPDX-License-Identifier: MIT
"""One SRW3 HOST basic-EN candidate; neither a native writer nor adopted spec.

The same saved PS1 before-state feeds independent PS1-reference and SFC-basic
branches. Never consumes the PS1 after-state. No damage or HP rule is ported.
"""
from dataclasses import asdict, dataclass, fields, replace
from enum import Enum
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import MappingProxyType

HERE = Path(__file__).resolve().parent
SHADOW = 'analysis/sfc-ps1-rules/integration/resource-shadow/'
SFC = 'analysis/sfc-ps1-rules/integration/sfc-positive-en/evidence.json'
SURCHARGE = 'analysis/sfc-ps1-rules/integration/sfc-en-surcharge/'
SOURCE_PINS = MappingProxyType({
    SHADOW + 'resource_shadow.py': '0c4e842b899a07e061e2b3d784308580ba73564206dd09b15ae155a4fb668a1a',
    SHADOW + 'results.json': 'bf73b2ad41e631131f5f1301e610b3cdacaef2fd144f88b24b3c73d89c8331c7',
    SFC: 'd041b4fcb6d346c7e32c378a11beb1d0eb687407fbdd4e9a703f966bda2e10bc',
    SURCHARGE + 'flag-evidence.json': 'd99d195e8f9f0a30ea182acf69fb03ca07cbb7ccc3580790d28b5c1d6014cc75',
    SURCHARGE + 'order-evidence.json': 'f638191dacc5c5519be27fa49c2dbc81c49a6c89f8890b104adb3f9cc820b6e7',
})
MAPPING_SHA256 = '978fdbb9eac53168ec184db30eff176468a60055f66ea487b56917cb25b1accf'
OWNER = ('host-sfc-basic-en-only',)
OBSERVATION = 'fixture:positive-en-handoff:clean-mazinger:commit1'
BRANCH = 'host:sfc-common-mazinger-freeze-beam-basic-en-only'
MAX_REVISION = 2**63 - 1


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def uint(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def token(value):
    return type(value) is str and bool(value.strip())


def same(actual, expected, reason):
    # Preserve integer/bool/float distinctions in saved JSON projections.
    need(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), reason)


def repo_root(value=None):
    if value is not None:
        return Path(value)
    if os.environ.get('BASE_EN_REPO_ROOT'):
        return Path(os.environ['BASE_EN_REPO_ROOT'])
    return HERE.parents[1] / 'repo-candidate' if HERE.parent.name == 'private' else HERE.parents[3]


def _load_shadow(root):
    path = (Path(root) / SHADOW / 'resource_shadow.py').resolve()
    need(sha256(path.read_bytes()).hexdigest() == SOURCE_PINS[SHADOW + 'resource_shadow.py'],
         'Saved PS1 resource contract hash differs')
    name = '_mazinger_base_en_saved_shadow'
    if name in sys.modules:
        module = sys.modules[name]
        need(Path(module.__file__).resolve() == path, 'Conflicting saved resource module')
        return module
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


class Declaration(Enum):
    UNKNOWN = 'unknown'
    HOST_FIXTURE_ONLY = 'explicit_host_fixture_assumption_not_natural_observation'


@dataclass(frozen=True, slots=True)
class Conditions:
    """No default permission: every excluded condition must be explicit."""
    cleared_cost_pair: Declaration = Declaration.UNKNOWN
    no_additional_defense_en: Declaration = Declaration.UNKNOWN
    no_other_en_contributions: Declaration = Declaration.UNKNOWN
    full_ordinary_eligibility_assumed: Declaration = Declaration.UNKNOWN
    no_special_behavior: Declaration = Declaration.UNKNOWN
    one_ordinary_commit: Declaration = Declaration.UNKNOWN

    def validate(self):
        need(all(getattr(self, f.name) is Declaration.HOST_FIXTURE_ONLY for f in fields(self)),
             'UNKNOWN or non-fixture conditions: basic-EN-only host assumptions required')


def declared_host_conditions():
    """Artificial test conditions, never inferred from saved PS1 or SFC tables."""
    return Conditions(*(Declaration.HOST_FIXTURE_ONLY for _ in fields(Conditions)))


@dataclass(frozen=True, slots=True)
class CommonProjection:
    robot_candidates: tuple = (36, 37)
    weapon_id: int = 34
    base_en: int = 5
    # Distinct SFC slots are evidence, never the PS1 selected slot0.
    robot_slots: tuple = ((36, 4), (37, 3))
    mapping_kind: str = 'common_base_en_only_variant_unresolved'

    def validate(self):
        need(type(self.robot_candidates) is tuple and type(self.robot_slots) is tuple
             and all(type(x) is int for x in self.robot_candidates)
             and all(type(row) is tuple and len(row) == 2
                     and all(type(x) is int for x in row) for row in self.robot_slots)
             and uint(self.weapon_id, 65535) and uint(self.base_en, 255)
             and type(self.mapping_kind) is str,
             'Typed common SFC projection required')
        need(self == COMMON, 'No exact variant mapping, arbitrary cost or other SFC weapon is verified')


COMMON = CommonProjection()


@dataclass(frozen=True, slots=True)
class SavedAction:
    """Only identity/success are carried over; damage is deliberately absent."""
    observation_id: str
    result_id: str
    actor: object
    target: object
    action_kind: str

    def validate(self, shadow):
        need(type(self.actor) is shadow.Binding and type(self.target) is shadow.Binding,
             'Saved typed actor and target bindings required')
        self.actor.validate(shadow.Profile.EN5)
        self.target.validate(shadow.Profile.EN5)
        need(all(token(x) for x in (self.observation_id, self.result_id, self.action_kind)),
             'Explicit saved action identity required')


@dataclass(frozen=True, slots=True)
class CandidateState:
    """Independent host state. The unused HP/ammo fields are inert passthrough."""
    branch: str
    revision: int
    entities: tuple
    latest_selection: object
    writer_owners: tuple
    applied_exchange_ids: tuple
    applied_result_ids: tuple
    applied_observation_ids: tuple

    def validate(self, shadow):
        need(type(self.branch) is str and self.branch == BRANCH, 'Wrong candidate branch')
        need(uint(self.revision, MAX_REVISION), 'Explicit bounded host revision required')
        need(type(self.entities) is tuple and len(self.entities) == 2, 'Fixed saved entity pair required')
        for entity in self.entities:
            need(type(entity) is shadow.Entity, 'Typed saved entity required')
            entity.validate(shadow.Profile.EN5)
            need(uint(entity.en, 255), 'Candidate EN must fit the SFC uint8 rule')
        need(tuple(e.binding.side for e in self.entities) == (0, 1), 'Fixed saved side order required')
        need(len({e.binding.entity_token for e in self.entities}) == 2, 'Duplicate entity identity')
        need(tuple((e.hp, e.ammo) for e in self.entities)
             == ((3000, shadow.Ammo.UNMANAGED_FF), (800, shadow.Ammo.UNMANAGED_FF)),
             'HP/ammo are immutable passthrough; no damage rule is ported')
        need(type(self.latest_selection) is shadow.Selection, 'Typed saved selection required')
        self.latest_selection.validate(shadow.Profile.EN5)
        need(type(self.writer_owners) is tuple and self.writer_owners == OWNER
             and all(type(x) is str for x in self.writer_owners),
             'One exclusive host SFC basic-EN writer; original/native/shared writers rejected')
        for ledger in (self.applied_exchange_ids, self.applied_result_ids, self.applied_observation_ids):
            need(type(ledger) is tuple and all(token(x) for x in ledger), 'Explicit host ledger required')
            need(len(set(ledger)) == len(ledger), 'Duplicate ledger ID')


@dataclass(frozen=True, slots=True)
class ENWrite:
    target: object
    before: int
    cost: int
    after: int
    modeled_en_bits: int = 8
    writer: str = 'host-sfc-basic-en-only'


@dataclass(frozen=True, slots=True)
class CandidateReceipt:
    state: CandidateState
    write: ENWrite
    provenance: str = 'conditional_host_candidate_from_saved_ps1_before_and_sfc_common_base_en'
    natural_sfc_observation: bool = False
    natural_total_cost: object = None
    adopted_spec: str = 'not_confirmed'


def _source_action(before, results, provenance):
    return SavedAction(provenance.observation_id, results[0].result_id,
                       before.entities[0].binding, before.entities[1].binding, results[0].action_kind)


def _branch_from(before):
    return CandidateState(BRANCH, before.revision, before.entities, before.latest_selection, OWNER,
                          before.applied_exchange_ids, before.applied_result_ids,
                          before.applied_observation_ids)


def _verify_mapping(evidence):
    same(tuple(evidence[k] for k in ('schema_version', 'new_game_execution',
                                     'new_cpu_execution', 'design_adoption', 'native_adapter_ready')),
         (1, False, False, False, False), 'Mapping scope projection differs')
    same(evidence['source'], dict(sha256='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34',
                                  bytes=1572864, unchanged=True), 'SFC mapping source projection differs')
    same(evidence['ps1_saved_observation'], dict(unit_index=4, raw_index=2, robot_id=30, weapon_slot=0,
         weapon_id=120, base_en=5, robot_name='マジンガーZ', weapon_name='冷凍ビーム',
         current_en_before=175, current_en_after=170, new_ps1_original_read=False),
         'Mapping PS1 actor/weapon/current-EN projection differs')
    weapon = evidence['sfc_weapon']
    same(tuple(weapon[k] for k in ('weapon_id', 'record_file', 'base_ammo', 'base_en_field_offset',
                                  'base_en_cost', 'record9_threshold')),
         (34, '0x233ad', 0, 8, 5, 0), 'SFC selected weapon/base-cost projection differs')
    same((weapon['name_evidence']['name'], weapon['name_evidence']['index']),
         ('冷凍ビーム', 34), 'SFC selected weapon name differs')
    candidates = evidence['sfc_mounted_candidates']
    same(tuple(tuple(row[k] for k in ('robot_id', 'slot', 'weapon_id', 'ammo_group',
            'conditional_tail_bit15', 'natural_runtime_selected', 'mount_file')) for row in candidates),
         ((36, 4, 34, 8, False, None, '0x21580'), (37, 3, 34, 8, False, None, '0x215a2')),
         'Both distinct SFC mounted variants must support the common base-cost projection')
    same(tuple(row['robot_name']['name'] for row in candidates),
         ('マジンガーZ', 'マジンガーZ'), 'SFC selected robot names differ')
    same(evidence['comparison'], dict(same_names_and_mounted_weapon_established=True,
         sfc_robot_id=None, sfc_slot=None, sfc_weapon_id=34, sfc_base_en_cost=5, ps1_base_en_cost=5,
         base_en_agrees_for_both_sfc_robot_candidates=True, robot_variant_correspondence_established=False,
         general_cross_version_id_equivalence=False, natural_sfc_total_en_cost=None),
         'Unresolved variant/natural-total boundary differs')


def _verify_sfc_route(common, flag, order):
    same(tuple(common['chain'][k] for k in ('record_cost_offset', 'preparation', 'clean_pair', 'commit')),
         (8, 'record+8/+9 -> 0EDC; mask low byte; M16 TSB at 0E98 or 0E99',
          'M16 STZ 0E98 clears both cost bytes',
          'M8 SEC/SBC; carry failure sets 0; byte STA 1786+unit_index'),
         'Saved SFC base-cost route/width projection differs')
    # Later surcharge evidence refines the older baseline's meaning and owner.
    # No record0/ability facts from weapon323 are transferred to weapon34.
    same((flag['condition']['defender_current_en_at_least'],
          flag['primary_attack']['cost_owner'], flag['counter_attack']['cost_owner'],
          flag['producer_writes_current_en'], flag['natural_activation_observed'],
          flag['total_battle_en_cost']),
         (20, 'counter participant, the primary target', 'primary participant, the counter target',
          False, False, None), 'Separate defender-side additional EN boundary differs')
    same((order['conditional_complete_entry_model']['natural_reachability_established'],
          order['surcharge_to_prepare_caller_order'], order['weapon323_total_natural_cost']),
         (False, None, None), 'Conditional order model must not become a natural-total claim')


def _verify_ps1_receipt(receipt_file, ps1, shadow):
    profiles = [p for p in receipt_file['profiles'] if p['profile'] == shadow.Profile.EN5.value]
    need(len(profiles) == 1, 'One saved PS1 EN5 receipt required')
    receipt = profiles[0]
    same(receipt['sources'], ps1, 'Saved PS1 receipt/source projection differs')
    en_rows = [w for w in receipt['host_receipt_writes'] if w['writer'].endswith('_en')]
    expected = []
    for loop, side, unit, raw, writer, old, new in (
            (0, 1, 63, 21, 'primary_en', 95, 95),
            (0, 1, 63, 21, 'secondary_en', 95, 95),
            (1, 0, 4, 2, 'primary_en', 175, 170),
            (1, 0, 4, 2, 'secondary_en', 170, 170)):
        expected.append(dict(loop_side=loop, target_side=side, unit_index=unit, raw_row=raw,
                             writer=writer, width=2, before=old, after=new, same_value=old == new))
    same(en_rows, expected, 'Saved PS1 EN receipt target/order/value projection differs')


def verify_sources(root=None, *, evidence_dir=None):
    """Saved self-authored files only; no original ROM/RAM or extractor invocation."""
    root = repo_root(root)
    for path, digest in SOURCE_PINS.items():
        need(sha256((root / path).read_bytes()).hexdigest() == digest,
             'Saved adapter source hash differs: ' + path)
    mapping_file = Path(evidence_dir or HERE) / 'mapping-evidence.json'
    need(sha256(mapping_file.read_bytes()).hexdigest() == MAPPING_SHA256,
         'Saved SFC mapping source hash differs')
    _verify_mapping(json.loads(mapping_file.read_text()))
    shadow = _load_shadow(root)
    ps1 = shadow.verify_sources(root, shadow.Profile.EN5)
    before, results, provenance = shadow.saved_fixture(shadow.Profile.EN5, repo_root=root)
    common = json.loads((root / SFC).read_text())
    flag = json.loads((root / SURCHARGE / 'flag-evidence.json').read_text())
    order = json.loads((root / SURCHARGE / 'order-evidence.json').read_text())
    _verify_sfc_route(common, flag, order)
    _verify_ps1_receipt(json.loads((root / SHADOW / 'results.json').read_text()), ps1, shadow)
    need(before.entities[0].en == 175 and results[0].primary_total_en == 5,
         'PS1 saved before/result differs')
    return dict(saved_ps1_source_files=ps1['verified_files'], adapter_pins=len(SOURCE_PINS) + 1,
                ps1_en_before=175, ps1_en_after=170, sfc_common_base_en=COMMON.base_en,
                sfc_robot_variant=None, natural_sfc_current_en=None, natural_sfc_total_en=None,
                adopted_spec='not_confirmed')


def saved_fixture(*, root=None, source_before=None, evidence_dir=None):
    """Project only the exact untouched PS1 before-state into a separate branch."""
    root = repo_root(root)
    verify_sources(root, evidence_dir=evidence_dir)
    shadow = _load_shadow(root)
    before, results, provenance = shadow.saved_fixture(shadow.Profile.EN5, repo_root=root)
    if source_before is not None:
        need(type(source_before) is shadow.ResourceState, 'Exact original before-state type required')
        source_before.validate(shadow.Profile.EN5)
        need(source_before == before, 'PS1 after-state, altered source or inherited consumption rejected')
    return _branch_from(before), _source_action(before, results, provenance), COMMON


class BaseENHandoff:
    """Finite serial host API; public frozen values and inherited ledger safety.

    Not an adversarial Python boundary, global replay registry, concurrent store,
    save design, native writer suppression or crash-safe transaction.
    """
    __slots__ = ('_before', '_action', '_projection', '_conditions', '_exchange_id',
                 '_shadow', '_receipt')

    @property
    def before(self): return self._before
    @property
    def action(self): return self._action
    @property
    def projection(self): return self._projection
    @property
    def conditions(self): return self._conditions
    @property
    def exchange_id(self): return self._exchange_id
    @property
    def receipt(self): return self._receipt

    def __init__(self, exchange_id, before, action, projection=COMMON, conditions=Conditions(),
                 *, root=None, evidence_dir=None):
        root = repo_root(root)
        expected, saved_action, _ = saved_fixture(root=root, evidence_dir=evidence_dir)
        shadow = _load_shadow(root)
        need(token(exchange_id), 'Explicit host exchange ID required')
        need(type(before) is CandidateState, 'Independent candidate state required; PS1 states rejected')
        before.validate(shadow)
        need(exchange_id not in before.applied_exchange_ids, 'Exchange already applied')
        need(OBSERVATION not in before.applied_observation_ids, 'Saved observation already applied')
        need(type(action) is SavedAction, 'Typed saved action required')
        action.validate(shadow)
        need(action.result_id not in before.applied_result_ids, 'Saved action already applied')
        need(before == expected and action == saved_action, 'Only exact saved before-state/action binding admitted')
        need(type(projection) is CommonProjection, 'Typed common projection required')
        projection.validate()
        need(type(conditions) is Conditions, 'Explicit host-only conditions required')
        conditions.validate()
        need(before.entities[0].en >= projection.base_en, 'Known base EN gate must pass')
        self._exchange_id, self._before, self._action = exchange_id, before, action
        self._projection, self._conditions, self._shadow = projection, conditions, shadow
        self._receipt = None

    def snapshot(self):
        return dict(state=self.before if self.receipt is None else self.receipt.state,
                    receipt=self.receipt)

    def commit(self, current, *, commit_ordinal):
        need(type(commit_ordinal) is int and commit_ordinal == 1, 'Only one primary host commit admitted')
        need(self.receipt is None, 'Duplicate basic EN commit')
        need(type(current) is CandidateState, 'Independent candidate state required; PS1 states rejected')
        current.validate(self._shadow)
        need(current == self.before, 'Stale resource/binding/revision/ownership/ledger rejected')
        actor = current.entities[0]
        need(current.revision < MAX_REVISION and actor.revision < MAX_REVISION, 'Host revision overflow')
        new_en = actor.en - self.projection.base_en
        need(uint(new_en, 255), 'Known sufficient uint8 EN required')
        new_actor = replace(actor, en=new_en, revision=actor.revision + 1)
        after = replace(current, revision=current.revision + 1,
                        entities=(new_actor, current.entities[1]),
                        applied_exchange_ids=current.applied_exchange_ids + (self.exchange_id,),
                        applied_result_ids=current.applied_result_ids + (self.action.result_id,),
                        applied_observation_ids=current.applied_observation_ids + (self.action.observation_id,))
        after.validate(self._shadow)
        receipt = CandidateReceipt(after, ENWrite(actor.binding, actor.en, self.projection.base_en, new_en))
        self._receipt = receipt
        return receipt

    def native_output(self):
        raise self._shadow.MissingEvidence('Native output unavailable: conditional host basic-EN projection only')


def check(root=None, *, evidence_dir=None):
    root = repo_root(root)
    sources = verify_sources(root, evidence_dir=evidence_dir)
    before, action, projection = saved_fixture(root=root, evidence_dir=evidence_dir)
    contract = BaseENHandoff('fixture:mazinger-common-base-en', before, action, projection,
                            declared_host_conditions(), root=root, evidence_dir=evidence_dir)
    receipt = contract.commit(before, commit_ordinal=1)
    shadow = _load_shadow(root)
    ps1_before, _, _ = shadow.saved_fixture(shadow.Profile.EN5, repo_root=root)
    need(before.entities == ps1_before.entities, 'Candidate must branch before original consumption')
    need(tuple(e.hp for e in receipt.state.entities) == tuple(e.hp for e in ps1_before.entities),
         'Candidate must leave all HP unchanged')
    return dict(scope='SRW3 conditional HOST basic-EN-only candidate; no natural SFC battle claim',
                sources=sources, common_projection=asdict(projection),
                assumptions={f.name: getattr(contract.conditions, f.name).value for f in fields(Conditions)},
                comparison=dict(shared_ps1_before_en=175, saved_ps1_receipt_after_en=170,
                                conditional_sfc_candidate_after_en=receipt.state.entities[0].en,
                                independent_branches=True, equality_proves_natural_total=False),
                candidate=dict(en_write=asdict(receipt.write), hp_before=[3000, 800], hp_after=[3000, 800],
                               enemy_en_passthrough=95, enemy_sfc_rule_evaluated=False,
                               commit_count=1, applied_observation_ids=receipt.state.applied_observation_ids),
                original_ps1_profile_modified=False, natural_sfc_current_en=None,
                natural_sfc_total_en=None, adopted_spec=receipt.adopted_spec, native_output_available=False)


if __name__ == '__main__':
    print(json.dumps(check(), ensure_ascii=False, indent=2))
