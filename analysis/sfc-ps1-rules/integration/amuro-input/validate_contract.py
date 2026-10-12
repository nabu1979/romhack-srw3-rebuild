"""Validate saved-document transcription only; no original input or game execution."""
from pathlib import Path
import hashlib
import json

SOURCE_PATHS = {
    'integration/named-unit-comparison.json', 'sfc/evidence.json',
    'ps1/name-mapping/name-evidence.json', 'integration/weapon-hit-encoding/evidence.json',
    'integration/combat-port/dependencies/paired-input.json',
    'sfc/name-mapping/REPORT_ja.md', 'integration/combat-boundary/sfc-final/REPORT_ja.md',
    'integration/combat-port/input-review/REVIEW.md', 'integration/LEVEL_BASELINE_REPORT.md',
    'integration/combat-boundary/REPORT.md', 'integration/COMBAT_PORT_SCOPE.md',
}
CLASSES = {'saved_static_result', 'saved_explanation', 'saved_synthetic_fixture', 'saved_cpu_result', 'user_decision'}
HERE = Path(__file__).resolve().parent
RULE_ROOT = HERE.parent.parent

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pointer(value, path):
    require(isinstance(path, str) and path.startswith('/'), 'JSON pointer required')
    for key in path[1:].split('/'):
        key = key.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value

def source_bytes(document):
    require({s['path'] for s in document['sources'].values()} == SOURCE_PATHS, 'source allowlist changed')
    result = {}
    for key, source in document['sources'].items():
        p = RULE_ROOT / source['path']
        require(p.resolve().is_relative_to(RULE_ROOT.resolve()), 'source escaped root')
        require(not p.is_symlink(), 'source symlink')
        result[key] = p.read_bytes()
    return result

def validate(document, contents=None):
    require(document['schema_version'] == 1 and document['kind'] == 'saved_evidence_input_sheet', 'schema')
    require(document['evidence_commit'] == '4c2c3b0df65ab6a5f0bdcd49f17260503627611a', 'evidence revision')
    scope = document['scope']
    require(scope == {'pilot':'アムロ', 'unit':'ガンダム', 'weapons':['ビームサーベル','ビームライフル','バルカン'], 'new_original_analysis':False,'new_game_execution':False,'natural_integration_proven':False}, 'scope')
    require({s['path'] for s in document['sources'].values()} == SOURCE_PATHS, 'source allowlist changed')
    if contents is None:
        contents = source_bytes(document)
    require(set(contents) == set(document['sources']), 'source keys')
    for key, info in document['sources'].items():
        raw = contents[key]
        require(hashlib.sha256(raw).hexdigest() == info['sha256'], 'source sha256 ' + key)
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        require(blob == info['git_blob_sha'], 'source blob ' + key)
    ids = set()
    for fact in document['facts']:
        require(fact['id'] not in ids, 'duplicate fact')
        ids.add(fact['id'])
        require(fact['status'] == 'confirmed_in_saved_evidence', 'fact status')
        require(fact['evidence_class'] in CLASSES and bool(fact['meaning']), 'fact classification')
        raw = contents[fact['source']]
        require(('json_pointer' in fact) != ('text_anchor' in fact), 'one evidence locator')
        if 'json_pointer' in fact:
            value = pointer(json.loads(raw), fact['json_pointer'])
            require(type(value) is type(fact['value']) and value == fact['value'], 'transcription ' + fact['id'])
        else:
            require(fact['value'] == fact['text_anchor'] and fact['value'] in raw.decode(), 'text anchor ' + fact['id'])
    facts = {f['id']: f for f in document['facts']}
    required = {'sfc_pilot_id','ps1_named_candidates','ps1_zero_base_candidate','global_variant_mapping_selected','sfc_robot_id','ps1_robot_id','weapon_upgrade_exclusion','L8_synthetic_controls','L8_sfc_data_for_both_sides','L8_sfc_prepared_core_input','L8_expected_sfc_core','L8_original_ps1_stripped_diagnostic','L8_original_sfc_execution'}
    for weapon in ['beam_saber','beam_rifle','vulcan']:
        required.update(weapon + '_' + x for x in ['name','sfc_stat_id','ps1_stat_id','sfc_base_power','ps1_base_power','sfc_unsigned_accuracy','ps1_signed_correction','ps1_weapon_term_with_constant_100'])
    require(required <= ids, 'missing required fact')
    require(facts['global_variant_mapping_selected']['value'] is False, 'variant merged')
    require(facts['weapon_upgrade_exclusion']['evidence_class'] == 'user_decision', 'settled weapon policy')
    for key in ['L8_synthetic_controls','L8_sfc_data_for_both_sides','L8_sfc_prepared_core_input','L8_expected_sfc_core','L8_original_ps1_stripped_diagnostic']:
        require(facts[key]['evidence_class'] == 'saved_synthetic_fixture', 'fixture attribution')
    gap_ids = set()
    for gap in document['gaps']:
        require(gap['id'] not in gap_ids and gap['id'] not in ids, 'duplicate gap')
        gap_ids.add(gap['id'])
        require(gap['status'] in {'unconfirmed','decision_pending'} and gap['value'] is None and bool(gap['reason']), 'gap guessed')
    require(gap_ids == {'amuro_live_identity','pilot_role_crosswalk','amuro_real_terrain','saber_vulcan_prepared_inputs','status_rng_and_result','effective_storage_save','weapon_exclusion_implementation','initial_level_machine_stage','machine_upgrade_policy','peripheral_and_unmatched_policy'}, 'gap coverage')
    return {'sources':len(contents), 'facts':len(ids), 'gaps':len(gap_ids), 'checks':'document integrity only', 'new_original_execution':False}

if __name__ == '__main__':
    print(json.dumps(validate(json.loads((HERE/'input-contract.json').read_text())), ensure_ascii=False))
