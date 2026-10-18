// SPDX-License-Identifier: MIT
#pragma once

#include <array>
#include <cstdint>

namespace srw3::sfc_id_mapping_proposal {

// The tag identifies the namespace, never a RAM address or a roster slot.
// Keep uint32 storage so values outside the documented uint16 ID domain are
// rejected rather than truncated into a supported ID.
template<class Tag> struct StatId {
    std::uint32_t value;
    explicit constexpr StatId(std::uint32_t v = 0) noexcept : value(v) {}
    // Reject implicit width/sign/floating conversion at the typed boundary.
    // External parsers must validate before explicitly forming a uint32 value.
    template<class T> explicit StatId(T) = delete;
};
struct Ps1UnitTag {};
struct Ps1PilotTag {};
struct Ps1WeaponTag {};
struct SfcUnitTag {};
struct SfcPilotTag {};
struct SfcWeaponTag {};
using Ps1UnitId = StatId<Ps1UnitTag>;
using Ps1PilotId = StatId<Ps1PilotTag>;
using Ps1WeaponId = StatId<Ps1WeaponTag>;
using SfcUnitId = StatId<SfcUnitTag>;
using SfcPilotId = StatId<SfcPilotTag>;
using SfcWeaponId = StatId<SfcWeaponTag>;

// These identify a documentation corpus. They are NOT an executable verifier:
// choosing a tag does not hash a file or prove an actual runtime's identity.
enum class Ps1EvidenceRevision : std::uint32_t {
    unknown = 0,
    original_slps02530_c15799c0 = 1,
    ui_integrated_2c8fb04e = 2, // Known revision, deliberately unsupported here.
};
enum class SfcEvidenceRevision : std::uint32_t {
    unknown = 0,
    original_1edfef0c = 1,
};
struct EvidenceSourcePair {
    Ps1EvidenceRevision ps1;
    SfcEvidenceRevision sfc;
};

inline constexpr char original_ps1_sha256[] =
    "c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7";
inline constexpr char original_sfc_sha256[] =
    "1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34";
inline constexpr char unsupported_ui_ps1_sha256[] =
    "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";

struct Ps1ActorKey {
    Ps1UnitId unit;
    Ps1PilotId pilot;
    Ps1WeaponId weapon;
};

enum class PilotAbilityIdentity : std::uint32_t {
    unknown = 0,
    one_documented_id = 1,
    multiple_ids_same_ability_record = 2,
};
struct SfcPilotAbilityCandidates {
    std::array<SfcPilotId, 2> ids;
    std::uint32_t count;
    PilotAbilityIdentity identity;
    // Only entries [0,count) are meaningful. This is not a campaign pilot
    // selection. In particular, the enemy's 161/169 aliases stay unresolved.
};
enum class EvidenceRow : std::uint32_t {
    unknown = 0,
    documented_gm_hayato_spray = 1,
    documented_dra_c_soldier_saber = 2,
};
struct DocumentedActorMapping {
    EvidenceRow evidence;
    SfcUnitId unit;
    SfcPilotAbilityCandidates pilots;
    SfcWeaponId weapon;
};

enum class LookupError : std::uint32_t {
    none = 0,
    unsupported_source_revision,
    id_out_of_range,
    undocumented_association,
};

// Exact association lookup only: no independent ID cross-products, fallback,
// name normalization, level/growth/terrain interpretation, or live-state proof.
// Failure leaves output unchanged. No I/O, game data access, or game linkage.
LookupError lookup_documented_actor(const EvidenceSourcePair& sources,
    const Ps1ActorKey& key, DocumentedActorMapping& output) noexcept;

} // namespace srw3::sfc_id_mapping_proposal
