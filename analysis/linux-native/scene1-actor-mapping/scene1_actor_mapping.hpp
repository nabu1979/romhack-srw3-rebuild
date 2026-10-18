#pragma once

#include <cstdint>

namespace srw3::scene1_actor_mapping {

// Distinct version AND field-role tags prevent accidental identity/slot mixing.
// Keep all uint32 bits until lookup validates the value. This wrapper does not
// silently narrow a wide value into a documented ID. It is not a game parser.
template<class Tag> class NumericField {
public:
    constexpr NumericField() noexcept : value_(0) {}
    explicit constexpr NumericField(std::uint32_t value) noexcept
        : value_(value) {}
    template<class T> explicit NumericField(T) = delete;
    constexpr std::uint32_t value() const noexcept { return value_; }
private:
    std::uint32_t value_;
};

struct Ps1SceneSelectorTag {};
struct Ps1RobotStatIdTag {};
struct Ps1PilotStatIdTag {};
struct Ps1WeaponStatIdTag {};
struct Ps1MountSlotTag {};
struct SfcScenarioIndexTag {};
struct SfcUnitStatIdTag {};
struct SfcPilotStatIdTag {};
struct SfcWeaponStatIdTag {};
struct SfcMountSlotTag {};
using Ps1SceneSelector = NumericField<Ps1SceneSelectorTag>;
using Ps1RobotStatId = NumericField<Ps1RobotStatIdTag>;
using Ps1PilotStatId = NumericField<Ps1PilotStatIdTag>;
using Ps1WeaponStatId = NumericField<Ps1WeaponStatIdTag>;
using Ps1MountSlot = NumericField<Ps1MountSlotTag>;
using SfcScenarioIndex = NumericField<SfcScenarioIndexTag>;
using SfcUnitStatId = NumericField<SfcUnitStatIdTag>;
using SfcPilotStatId = NumericField<SfcPilotStatIdTag>;
using SfcWeaponStatId = NumericField<SfcWeaponStatIdTag>;
using SfcMountSlot = NumericField<SfcMountSlotTag>;

// Caller-declared documentation namespaces, NOT actual hash authentication.
// Lookup never opens, hashes, identifies, or verifies a game/executable/ROM.
enum class Ps1SourceRevision : std::uint32_t {
    unknown = 0,
    original_slps02530_c15799c0 = 1,
    ui_integrated_2c8fb04e = 2,
};
enum class SfcSourceRevision : std::uint32_t {
    unknown = 0,
    original_1edfef0c = 1,
};
inline constexpr char original_ps1_sha256[] =
    "c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7";
inline constexpr char current_ui_ps1_sha256[] =
    "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
inline constexpr char original_sfc_sha256[] =
    "1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34";

struct EvidenceSourcePair {
    Ps1SourceRevision ps1;
    SfcSourceRevision sfc;
};
struct Ps1ActorKey {
    Ps1SceneSelector scene;
    Ps1RobotStatId robot;
    Ps1PilotStatId pilot;
    Ps1WeaponStatId weapon;
    Ps1MountSlot mount_slot;
};
struct Scene1LookupRequest {
    EvidenceSourcePair sources;
    Ps1ActorKey actor;
};

enum class DocumentedCorrespondence : std::uint32_t {
    unknown = 0,
    scene1_gundam_amuro_beam_saber = 1,
    scene1_gundam_amuro_beam_rifle = 2,
    scene1_gundam_amuro_vulcan = 3,
};

// SFC source-selection metadata only. No PS1 identity writeback, saved-game
// actor identity, combat values, legality claim, or counter-choice policy.
struct SfcCombatSource {
    SfcSourceRevision revision;
    SfcScenarioIndex scenario;
    SfcUnitStatId unit;
    SfcPilotStatId pilot;
    SfcWeaponStatId weapon;
    SfcMountSlot mount_slot;
    DocumentedCorrespondence evidence;
};

// A conservative public API domain, not a claim about a game's native field
// width, valid ID count, maximum mount count, or scenario count. Every value
// in this domain still has to match one complete documented tuple.
inline constexpr std::uint32_t maximum_numeric_field = 65535U;

enum class LookupError : std::uint32_t {
    none = 0,
    unsupported_source_revision,
    numeric_field_out_of_range,
    undocumented_tuple,
};

// Exact conditional lookup: both revisions + scene + robot + pilot + weapon
// + explicit mount slot. It does not establish that this actor was spawned.
// Error precedence: revisions, numeric domain, complete tuple membership.
// Every failure leaves output unchanged; request is never modified.
// Pure: no allocation, I/O, RNG, mutable globals, game data, or game linkage.
LookupError lookup_scene1_actor(const Scene1LookupRequest& request,
                               SfcCombatSource& output) noexcept;

} // namespace srw3::scene1_actor_mapping
