#include "scene1_actor_mapping.hpp"

namespace srw3::scene1_actor_mapping {

LookupError lookup_scene1_actor(const Scene1LookupRequest& request,
                               SfcCombatSource& output) noexcept {
    const auto& sources = request.sources;
    if ((sources.ps1 != Ps1SourceRevision::original_slps02530_c15799c0 &&
         sources.ps1 != Ps1SourceRevision::ui_integrated_2c8fb04e) ||
        sources.sfc != SfcSourceRevision::original_1edfef0c) {
        return LookupError::unsupported_source_revision;
    }

    const auto& actor = request.actor;
    if (actor.scene.value() > maximum_numeric_field ||
        actor.robot.value() > maximum_numeric_field ||
        actor.pilot.value() > maximum_numeric_field ||
        actor.weapon.value() > maximum_numeric_field ||
        actor.mount_slot.value() > maximum_numeric_field) {
        return LookupError::numeric_field_out_of_range;
    }
    if (actor.scene.value() != 1U || actor.robot.value() != 1U ||
        actor.pilot.value() != 181U) {
        return LookupError::undocumented_tuple;
    }

    // No independent ID aliasing or general PS1/SFC mount-slot equivalence.
    // These three paired weapon/slot matches are the entire admitted set.
    if (actor.weapon.value() == 1U && actor.mount_slot.value() == 0U) {
        output = {sources.sfc, SfcScenarioIndex{0U}, SfcUnitStatId{39U},
                  SfcPilotStatId{3U}, SfcWeaponStatId{52U}, SfcMountSlot{0U},
                  DocumentedCorrespondence::scene1_gundam_amuro_beam_saber};
        return LookupError::none;
    }
    if (actor.weapon.value() == 2U && actor.mount_slot.value() == 1U) {
        output = {sources.sfc, SfcScenarioIndex{0U}, SfcUnitStatId{39U},
                  SfcPilotStatId{3U}, SfcWeaponStatId{56U}, SfcMountSlot{1U},
                  DocumentedCorrespondence::scene1_gundam_amuro_beam_rifle};
        return LookupError::none;
    }
    if (actor.weapon.value() == 3U && actor.mount_slot.value() == 2U) {
        output = {sources.sfc, SfcScenarioIndex{0U}, SfcUnitStatId{39U},
                  SfcPilotStatId{3U}, SfcWeaponStatId{362U}, SfcMountSlot{2U},
                  DocumentedCorrespondence::scene1_gundam_amuro_vulcan};
        return LookupError::none;
    }
    return LookupError::undocumented_tuple;
}

} // namespace srw3::scene1_actor_mapping
