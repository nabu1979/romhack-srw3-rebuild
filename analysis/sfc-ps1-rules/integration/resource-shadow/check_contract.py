"""Verify saved evidence and run exactly two finite HOST profiles. No game IO."""
from dataclasses import asdict, replace
import json
import os
from pathlib import Path

from resource_shadow import (LATE_SELECTION, MissingEvidence, Profile, ResourceHandoff,
                             Write, saved_fixture, verify_sources)


def check_profile(repo_root, profile):
    sources = verify_sources(repo_root, profile)
    before, results, provenance = saved_fixture(profile, repo_root=repo_root)
    contract = ResourceHandoff('fixture:checked-exchange:' + profile.value, before, results, provenance)
    display_steps = []
    for result in results:
        contract.queue(result)
        steps = 0
        while contract.snapshot()['hp']['active'] is not None:
            contract.tick_display()
            steps += 1
        display_steps.append(steps)
    # Only EN0 has a saved late-global tuple. Do not invent one for EN5.
    current = replace(before, latest_selection=LATE_SELECTION) if profile is Profile.EN0 else before
    receipt = contract.commit_shadow(current, commit_ordinal=1)
    try:
        contract.native_output()
    except MissingEvidence:
        pass
    else:
        raise ValueError('Native output must remain unavailable')
    return {
        'profile': profile.value,
        'sources': sources,
        'display_steps': display_steps,
        'bound_units_after_commit': [e.binding.unit_index for e in receipt.state.entities],
        'latest_selected_units': list(receipt.state.latest_selection.units),
        'writer_counts': asdict(receipt.counts),
        'host_receipt_writes': [dict(loop_side=e.loop_side, target_side=e.target.side,
            unit_index=e.target.unit_index, raw_row=e.target.raw_row, writer=e.writer,
            width=e.width, before=e.before, after=e.after, same_value=e.same_value)
            for e in receipt.events if type(e) is Write],
        'native_output_available': False,
    }


def check(repo_root):
    return {
        'scope': 'Two exact saved HOST observation profiles; regression receipts, not adopted SFC design',
        'profiles': [check_profile(repo_root, profile) for profile in (Profile.EN0, Profile.EN5)],
        'sfc_resource_rules_ported': False,
        'general_positive_en_admitted': False,
        'native_output_available': False,
    }


if __name__ == '__main__':
    root = os.environ.get('RESOURCE_SHADOW_REPO_ROOT')
    print(json.dumps(check(Path(root) if root else Path(__file__).resolve().parents[4]),
                     ensure_ascii=False, indent=2))
