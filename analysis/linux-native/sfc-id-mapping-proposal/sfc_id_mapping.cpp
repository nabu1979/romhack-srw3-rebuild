// SPDX-License-Identifier: MIT
#include "sfc_id_mapping.hpp"

namespace srw3::sfc_id_mapping_proposal {

LookupError lookup_documented_actor(const EvidenceSourcePair& sources,
    const Ps1ActorKey& key, DocumentedActorMapping& output) noexcept {
    if (sources.ps1 != Ps1EvidenceRevision::original_slps02530_c15799c0 ||
        sources.sfc != SfcEvidenceRevision::original_1edfef0c) {
        return LookupError::unsupported_source_revision;
    }
    if (key.unit.value > 65535 || key.pilot.value > 65535 || key.weapon.value > 65535) {
        return LookupError::id_out_of_range;
    }

    // Static evidence: live-adapter/REPORT_ja.md section 4 and evidence.json
    // sfc_partial_actors; source_stats.py ACTOR_SPECS. Those programs are not
    // executed or linked. Accept neither an independently recombined tuple nor
    // a campaign-identity inference from these ability-record correspondences.
    if (key.unit.value == 211 && key.pilot.value == 170 && key.weapon.value == 784) {
        output = {EvidenceRow::documented_gm_hayato_spray, SfcUnitId{115U},
            {{{SfcPilotId{20U}, SfcPilotId{0U}}}, 1,
             PilotAbilityIdentity::one_documented_id}, SfcWeaponId{178U}};
        return LookupError::none;
    }
    if (key.unit.value == 224 && key.pilot.value == 322 && key.weapon.value == 825) {
        output = {EvidenceRow::documented_dra_c_soldier_saber, SfcUnitId{135U},
            {{{SfcPilotId{161U}, SfcPilotId{169U}}}, 2,
             PilotAbilityIdentity::multiple_ids_same_ability_record}, SfcWeaponId{51U}};
        return LookupError::none;
    }
    return LookupError::undocumented_association;
}

} // namespace srw3::sfc_id_mapping_proposal
