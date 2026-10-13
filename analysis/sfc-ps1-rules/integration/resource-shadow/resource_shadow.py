"""Finite, saved-evidence HOST shadow. No ROM/RAM adapter or native output.

All tokens, revisions, ledgers and ownership declarations below are self-authored
fixture concepts, not PS1 fields, a save design, or runtime writer suppression.
"""
from dataclasses import asdict, dataclass, replace
from enum import Enum
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys

SOURCE_PINS = {
    'analysis/sfc-ps1-rules/ps1/resource-handoff/evidence.json':
        '8b03815f6cb9fc6a448140fe596cd6959d119835b1e857ff1f5c661fce79f170',
    'analysis/sfc-ps1-rules/ps1/resource-handoff/REPORT.md':
        'cec2d6029771a6e0747dfee4dc01e61663fbf87a897e6926737e2d65096c9af7',
    'analysis/sfc-ps1-rules/integration/shadow-handoff/handoff.py':
        '30381e18cf55fe2949ae3eaa4bdbba3df1c14b02476079521839608a531afe99',
    'analysis/sfc-ps1-rules/integration/shadow-handoff/display_math.py':
        '96f6d72386adde65610598c8e99112c9f4cf55eed7fb6ea81f3803f6c67009e5',
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def uint(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def token(value):
    return type(value) is str and bool(value.strip())


def _load_hp():
    directory = Path(os.environ.get('RESOURCE_SHADOW_HP_DIR',
                     Path(__file__).resolve().parent.parent / 'shadow-handoff')).resolve()
    for name in ('handoff.py', 'display_math.py'):
        key = 'analysis/sfc-ps1-rules/integration/shadow-handoff/' + name
        need(sha256((directory / name).read_bytes()).hexdigest() == SOURCE_PINS[key],
             'HP dependency differs from pinned self-authored source')
    # The existing module imports display_math by name. Refuse a name collision.
    for name in ('handoff', 'display_math'):
        if name in sys.modules:
            need(Path(sys.modules[name].__file__).resolve() == directory / (name + '.py'),
                 'Conflicting HP dependency module')
    sys.path.insert(0, str(directory))
    try:
        return importlib.import_module('handoff')
    finally:
        sys.path.pop(0)


hp_contract = _load_hp()
MissingEvidence = hp_contract.MissingEvidence
MAX_REVISION = 2**63 - 1


class Ammo(Enum):
    # Explicitly known absent ammo storage. None would mean unknown and is rejected.
    UNMANAGED_FF = 'observed_unmanaged_ff'


@dataclass(frozen=True, slots=True)
class Provenance:
    source_kind: str
    source_path: str
    source_sha256: str
    observation_id: str

    def validate(self):
        need(all(type(x) is str for x in (
            self.source_kind, self.source_path, self.source_sha256, self.observation_id)),
            'Explicit string provenance required')
        need(self == SAVED_PROVENANCE, 'Only the pinned saved ordinary exchange is admitted')


SAVED_PROVENANCE = Provenance(
    'saved_ps1_observation',
    'analysis/sfc-ps1-rules/ps1/resource-handoff/evidence.json',
    SOURCE_PINS['analysis/sfc-ps1-rules/ps1/resource-handoff/evidence.json'],
    'fixture:resource-handoff:battle31-map-return:commit1',
)


@dataclass(frozen=True, slots=True)
class Binding:
    side: int
    entity_token: str
    unit_index: int
    raw_row: int
    weapon_slot: int
    ammo_mapping: int
    raw_robot_word: int
    pilot_row_index: int

    def validate(self):
        need(token(self.entity_token), 'Explicit fixture entity token required')
        need(all(uint(x, 255) for x in (
            self.side, self.unit_index, self.raw_row, self.weapon_slot, self.ammo_mapping, self.pilot_row_index))
             and uint(self.raw_robot_word, 65535),
            'Resolved integer actor/row/slot/mapping/robot/pilot binding required')
        need((self.side, self.unit_index, self.raw_row, self.weapon_slot, self.ammo_mapping,
              self.raw_robot_word, self.pilot_row_index)
             in ((0, 62, 22, 1, 255, 224, 22), (1, 7, 9, 2, 1, 211, 9)),
             'Binding differs from the observed pair')


@dataclass(frozen=True, slots=True)
class Entity:
    binding: Binding
    revision: int
    hp: int
    en: int
    ammo: object

    def validate(self):
        need(type(self.binding) is Binding, 'Typed binding required')
        self.binding.validate()
        need(uint(self.revision, MAX_REVISION), 'Explicit fixture entity revision required')
        need(uint(self.hp, 65535) and uint(self.en, 65535), 'Resolved halfword HP/EN required')
        if self.binding.ammo_mapping == 255:
            need(self.ammo is Ammo.UNMANAGED_FF, 'FF is absent storage, not zero or unknown ammo')
        else:
            need(uint(self.ammo, 255), 'Resolved byte ammo required')


@dataclass(frozen=True, slots=True)
class Selection:
    """Latest global selection; informational, never a commit destination."""
    units: tuple
    raw_rows: tuple
    slots: tuple

    def validate(self):
        for values in (self.units, self.raw_rows, self.slots):
            need(type(values) is tuple and len(values) == 2
                 and all(uint(x, 255) for x in values), 'Explicit global selection required')
        need((self.units, self.raw_rows, self.slots) in (
            ((62, 7), (22, 9), (1, 2)), ((63, 8), (21, 10), (1, 2))),
            'Only the initial and final saved global selections are modeled')


INITIAL_SELECTION = Selection((62, 7), (22, 9), (1, 2))
LATE_SELECTION = Selection((63, 8), (21, 10), (1, 2))


@dataclass(frozen=True, slots=True)
class ResourceState:
    revision: int
    entities: tuple
    latest_selection: Selection
    writer_owners: tuple
    applied_exchange_ids: tuple
    applied_result_ids: tuple
    applied_observation_ids: tuple

    def validate(self):
        need(uint(self.revision, MAX_REVISION), 'Explicit fixture resource revision required')
        need(type(self.entities) is tuple and len(self.entities) == 2, 'Two fixed entities required')
        for entity in self.entities:
            need(type(entity) is Entity, 'Typed entity required')
            entity.validate()
        need(tuple(e.binding.side for e in self.entities) == (0, 1), 'Unique side order required')
        need(len({e.binding.entity_token for e in self.entities}) == 2, 'Duplicate entity token')
        need(type(self.latest_selection) is Selection, 'Typed latest selection required')
        self.latest_selection.validate()
        need(type(self.writer_owners) is tuple and self.writer_owners == ('host-shadow',)
             and all(type(x) is str for x in self.writer_owners),
             'One exclusive host-shadow HP/ammo/EN writer required; no original/native co-owner')
        for ledger in (self.applied_exchange_ids, self.applied_result_ids, self.applied_observation_ids):
            need(type(ledger) is tuple and all(token(x) for x in ledger), 'Explicit fixture ledger required')
            need(len(set(ledger)) == len(ledger), 'Duplicate ledger ID')


@dataclass(frozen=True, slots=True)
class Result:
    result_id: str
    acting_side: int
    target_side: int
    action_kind: str
    damage: int
    flags: int
    # Saved actor-descriptor values. All are zero here; nonzero ownership is unproved.
    primary_total_en: int
    primary_extra_en: int
    secondary_total_en: int
    secondary_extra_en: int
    helper_argument: int

    def validate(self):
        need(token(self.result_id), 'Result ID required')
        need(all(uint(x, 65535) for x in (
            self.acting_side, self.target_side, self.damage, self.flags,
            self.primary_total_en, self.primary_extra_en,
            self.secondary_total_en, self.secondary_extra_en, self.helper_argument)),
            'All result/cost/side fields must be resolved integers; no bool/float/null')
        need(type(self.action_kind) is str and self.action_kind == 'ordinary_successful_hit',
             'Miss/cancel/defend/special actions are not observed here')
        need((self.acting_side, self.target_side, self.damage, self.flags, self.helper_argument)
             in ((0, 1, 336, 3, 129), (1, 0, 326, 2, 130)),
             'Only the two saved successful ordinary results are admitted')
        need((self.primary_total_en, self.primary_extra_en,
              self.secondary_total_en, self.secondary_extra_en) == (0, 0, 0, 0),
             'Positive/unknown EN consumption is not supported by this observation')


def _hp_result(result):
    return hp_contract.HPResult(result.result_id, ('left', 'right')[result.target_side],
        (800, 900)[result.target_side], result.damage, 'ps1_observed', result.flags,
        'saved_ps1_observation')


@dataclass(frozen=True, slots=True)
class Write:
    loop_side: int
    target: Binding
    writer: str
    width: int
    before: int
    after: int

    @property
    def same_value(self):
        return self.before == self.after


@dataclass(frozen=True, slots=True)
class AbsentWriter:
    loop_side: int
    target: Binding
    writer: str
    reason: str


@dataclass(frozen=True, slots=True)
class Counts:
    hp_stores: int
    ammo_stores: int
    primary_en_stores: int
    secondary_en_stores: int
    helper_en_stores: int
    changing_stores: int
    same_value_en_stores: int
    absent_ammo_writers: int
    absent_helper_en_writers: int


@dataclass(frozen=True, slots=True)
class Receipt:
    state: ResourceState
    events: tuple
    counts: Counts


def _plan(current, results, exchange_id, provenance):
    """Prepare immutable host state and an ordered account of the saved writers."""
    events = []
    entities = list(current.entities)
    for result in results:
        actor = entities[result.acting_side]
        target = entities[result.target_side]
        events.append(Write(result.acting_side, target.binding, 'commit_hp', 2,
                            target.hp, target.hp - result.damage))
        entities[result.target_side] = replace(target, hp=target.hp - result.damage)
        if actor.ammo is Ammo.UNMANAGED_FF:
            events.append(AbsentWriter(result.acting_side, actor.binding, 'ammo', 'unmanaged_ff'))
        else:
            events.append(Write(result.acting_side, actor.binding, 'ammo', 1, actor.ammo, actor.ammo - 1))
            entities[result.acting_side] = replace(actor, ammo=actor.ammo - 1)
        events.append(AbsentWriter(result.acting_side, actor.binding, 'helper_en', 'flag80_suppressed'))
        # The two descriptor writers target opposing j, not the helper's acting i.
        for writer in ('primary_en', 'secondary_en'):
            events.append(Write(result.acting_side, target.binding, writer, 2, target.en, target.en))
    after = replace(current, revision=current.revision + 1,
        entities=tuple(replace(e, revision=e.revision + 1) for e in entities),
        applied_exchange_ids=current.applied_exchange_ids + (exchange_id,),
        applied_result_ids=current.applied_result_ids + tuple(r.result_id for r in results),
        applied_observation_ids=current.applied_observation_ids + (provenance.observation_id,))
    after.validate()
    writes = tuple(e for e in events if type(e) is Write)
    absent = tuple(e for e in events if type(e) is AbsentWriter)
    count = lambda label: sum(e.writer == label for e in writes)
    counts = Counts(count('commit_hp'), count('ammo'), count('primary_en'), count('secondary_en'),
        count('helper_en'), sum(not e.same_value for e in writes),
        sum(e.writer in ('primary_en', 'secondary_en') and e.same_value for e in writes),
        sum(e.writer == 'ammo' for e in absent), sum(e.writer == 'helper_en' for e in absent))
    return Receipt(after, tuple(events), counts)


class ResourceHandoff:
    """Serial host API: immutable bindings, presentation, then one resource commit.

    Not a security boundary against writes to private Python attributes, not a
    concurrent/crash-safe transaction, and not evidence of native atomicity.
    """
    __slots__ = ('_exchange_id', '_before', '_results', '_provenance', '_hp', '_receipt')

    @property
    def exchange_id(self): return self._exchange_id
    @property
    def before(self): return self._before
    @property
    def results(self): return self._results
    @property
    def provenance(self): return self._provenance
    @property
    def bindings(self): return tuple(e.binding for e in self._before.entities)
    @property
    def receipt(self): return self._receipt

    def __init__(self, exchange_id, before, results, provenance):
        need(token(exchange_id), 'Exchange ID required')
        need(type(provenance) is Provenance, 'Typed saved provenance required')
        provenance.validate()
        need(type(before) is ResourceState, 'Typed immutable resource state required')
        before.validate()
        need(exchange_id not in before.applied_exchange_ids, 'Exchange already applied')
        need(provenance.observation_id not in before.applied_observation_ids, 'Saved observation already applied')
        need(tuple((e.hp, e.en, e.ammo) for e in before.entities)
             == ((800, 91, Ammo.UNMANAGED_FF), (900, 80, 8)), 'Only the saved initial resources are admitted')
        need(type(results) is tuple and len(results) == 2, 'One ordinary two-result exchange required')
        for result in results:
            need(type(result) is Result, 'Typed result required')
            result.validate()
            need(result.result_id not in before.applied_result_ids, 'Result already applied')
        need(len({r.result_id for r in results}) == 2, 'Duplicate result ID')
        need(tuple(r.acting_side for r in results) == (0, 1), 'Original attack/counter order required')
        hp_before = hp_contract.ShadowState(before.revision, tuple(e.hp for e in before.entities),
                                           before.applied_exchange_ids)
        self._hp = hp_contract.Handoff(exchange_id, hp_before, tuple(_hp_result(r) for r in results))
        self._exchange_id, self._before, self._results = exchange_id, before, results
        self._provenance, self._receipt = provenance, None

    def snapshot(self):
        return {'hp': self._hp.snapshot(), 'resources': self.before if self.receipt is None else self.receipt.state,
                'receipt': self.receipt}

    def queue(self, payload):
        need(type(payload) is Result, 'Exact typed resource result required')
        payload.validate()
        next_index = self._hp.snapshot()['next']
        need(next_index < len(self.results) and payload == self.results[next_index],
             'Resource payload/order mismatch')
        self._hp.queue(_hp_result(payload))

    def tick_display(self):
        return self._hp.tick_display()

    def commit_shadow(self, current, *, commit_ordinal):
        need(type(commit_ordinal) is int and commit_ordinal == 1, 'Only the single observed commit is modeled')
        need(self.receipt is None, 'Duplicate resource commit')
        need(type(current) is ResourceState, 'Typed resource state required')
        current.validate()
        # Selection reuse is independent of bound identity, revision and values.
        need(replace(current, latest_selection=self.before.latest_selection) == self.before,
             'Stale bound entity, resource, revision, ownership or ledger')
        receipt = _plan(current, self.results, self.exchange_id, self.provenance)
        hp_current = hp_contract.ShadowState(current.revision, tuple(e.hp for e in current.entities),
                                            current.applied_exchange_ids)
        # All resource validation is finished before the HP model can change.
        self._hp.commit_shadow(hp_current)
        self._receipt = receipt
        return receipt

    def native_output(self):
        raise MissingEvidence('Native output always unavailable: this is one host-only saved fixture; '
            'positive EN, SFC resource rules, other actions, flags/RNG, SP/morale/rewards/events/save, '
            'native storage and exclusive native writer replacement remain unverified')


def saved_fixture():
    """Explicit saved numbers plus self-authored IDs/revisions, never guessed defaults."""
    before = ResourceState(0, (
        Entity(Binding(0, 'fixture:enemy62:row22', 62, 22, 1, 255, 224, 22), 0, 800, 91, Ammo.UNMANAGED_FF),
        Entity(Binding(1, 'fixture:gm7:row9', 7, 9, 2, 1, 211, 9), 0, 900, 80, 8)),
        INITIAL_SELECTION, ('host-shadow',), (), (), ())
    results = (
        Result('fixture:enemy-attack', 0, 1, 'ordinary_successful_hit', 336, 3, 0, 0, 0, 0, 129),
        Result('fixture:gm-counter', 1, 0, 'ordinary_successful_hit', 326, 2, 0, 0, 0, 0, 130))
    return before, results, SAVED_PROVENANCE


def verify_sources(repo_root):
    """Read only the four saved self-authored dependencies. No original bytes."""
    root = Path(repo_root)
    for path, expected in SOURCE_PINS.items():
        need(sha256((root / path).read_bytes()).hexdigest() == expected, 'Saved source hash mismatch: ' + path)
    evidence = json.loads((root / SAVED_PROVENANCE.source_path).read_text())
    window = evidence['resource_windows']['battle31-map-return']
    need(window['point_counts']['commit_entry'] == 1 and window['open_commit'] is False,
         'Expected one completed saved commit')
    before, results, provenance = saved_fixture()
    before.validate()
    for result in results:
        result.validate()
    projected = _plan(before, results, 'fixture:source-check', provenance)
    entry = next(p for p in window['points'] if p['label'] == 'commit_entry')
    returned = next(p for p in window['points'] if p['label'] == 'commit_return_instruction')
    for entity, actor, helper, result, final in zip(before.entities, window['initial_actors'],
            window['helpers'], results, returned['actors']):
        binding, row = entity.binding, actor['row']
        need((actor['side'], row['unit_index'], row['raw_index'], actor['weapon_slot'],
              row['robot_id'], row['pilot_index'])
             == (binding.side, binding.unit_index, binding.raw_row, binding.weapon_slot,
                 binding.raw_robot_word, binding.pilot_row_index),
             'Saved binding projection mismatch')
        need((row['hp'], row['en']) == (entity.hp, entity.en), 'Saved starting resources mismatch')
        need((helper['unit_index'], helper['weapon_slot'], helper['mapped_index'], helper['entry_a1'])
             == (binding.unit_index, binding.weapon_slot, binding.ammo_mapping, result.helper_argument)
             and helper['flag80'] is True, 'Saved acting helper projection mismatch')
        need(helper['ammo_before'] == (None if entity.ammo is Ammo.UNMANAGED_FF else entity.ammo),
             'Saved initial ammo mismatch')
        saved_result = entry['results'][binding.side]
        need((saved_result['side'], saved_result['damage'], saved_result['flags'], saved_result['remaining'])
             == (result.acting_side, result.damage, result.flags, 0), 'Saved result projection mismatch')
        for role, total, extra in (('primary', result.primary_total_en, result.primary_extra_en),
                                   ('secondary', result.secondary_total_en, result.secondary_extra_en)):
            descriptor = next(d for d in entry['descriptors'] if d['side'] == binding.side and d['role'] == role)
            need((descriptor['total_en_u16'], descriptor['extra_en_u8']) == (total, extra),
                 'Saved zero-cost descriptor projection mismatch')
        end = projected.state.entities[binding.side]
        need((final['row']['hp'], final['row']['en']) == (end.hp, end.en), 'Saved fixed final resources mismatch')
    need(tuple(a['unit_index_low7'] for a in window['final_actors']) == LATE_SELECTION.units
         and tuple(a['row']['raw_index'] for a in window['final_actors']) == LATE_SELECTION.raw_rows
         and tuple(a['weapon_slot'] for a in window['final_actors']) == LATE_SELECTION.slots,
         'Saved late global selection mismatch')
    writes = tuple(e for e in projected.events if type(e) is Write)
    need(len(writes) == len(window['stores']), 'Saved store count mismatch')
    for planned, saved in zip(writes, window['stores']):
        side = saved['helper']['unit_index'] if saved['label'] == 'ammo' else saved['target_actor_sides'][0]
        owner = planned.target.unit_index if planned.writer == 'ammo' else planned.target.side
        need((saved['label'], saved['width'], saved['before'], saved['after'], side,
              saved['iteration'], saved['same_value_write'])
             == (planned.writer, planned.width, planned.before, planned.after, owner,
                 planned.loop_side + 1, planned.same_value), 'Saved writer order/owner/value mismatch')
        final = evidence['final_selected_resources'][hex(saved['address'])]
        need(final['at_final_map'] == planned.after, 'Saved original fixed target lost its final value')
    absent = tuple(e for e in projected.events if type(e) is AbsentWriter)
    need(tuple((e.writer, e.loop_side + 1, e.target.unit_index) for e in absent)
         == tuple((e['label'], e['iteration'], e['helper']['unit_index']) for e in window['skip_joins']),
         'Saved absent writer projection mismatch')
    return {'verified_files': len(SOURCE_PINS), 'observation_id': SAVED_PROVENANCE.observation_id,
            'source_sha256': SAVED_PROVENANCE.source_sha256, 'counts': asdict(projected.counts),
            'final_fixed_resources': [{'unit_index': e.binding.unit_index, 'hp': e.hp, 'en': e.en,
                'ammo': e.ammo.value if type(e.ammo) is Ammo else e.ammo} for e in projected.state.entities]}
