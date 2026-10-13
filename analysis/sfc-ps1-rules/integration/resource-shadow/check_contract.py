"""Read saved self-authored sources, run one finite host case, print its summary."""
from dataclasses import asdict, replace
import json
import os
from pathlib import Path

from resource_shadow import LATE_SELECTION, MissingEvidence, ResourceHandoff, saved_fixture, verify_sources


def check(repo_root):
    sources = verify_sources(repo_root)
    before, results, provenance = saved_fixture()
    contract = ResourceHandoff('fixture:checked-exchange', before, results, provenance)
    display_steps = []
    for result in results:
        contract.queue(result)
        steps = 0
        while contract.snapshot()['hp']['active'] is not None:
            contract.tick_display()
            steps += 1
        display_steps.append(steps)
    receipt = contract.commit_shadow(replace(before, latest_selection=LATE_SELECTION), commit_ordinal=1)
    try:
        contract.native_output()
    except MissingEvidence:
        pass
    else:
        raise ValueError('Native output must remain unavailable')
    return {
        'scope': 'host-only saved ordinary GM/Hayato exchange; observation regression, not adopted design',
        'sources': sources,
        'display_steps': display_steps,
        'bound_units_after_commit': [e.binding.unit_index for e in receipt.state.entities],
        'latest_selected_units': list(receipt.state.latest_selection.units),
        'writer_counts': asdict(receipt.counts),
        'native_output_available': False,
        'sfc_resource_rules_ported': False,
    }


if __name__ == '__main__':
    root = os.environ.get('RESOURCE_SHADOW_REPO_ROOT')
    print(json.dumps(check(Path(root) if root else Path(__file__).resolve().parents[4]),
                     ensure_ascii=False, indent=2))
