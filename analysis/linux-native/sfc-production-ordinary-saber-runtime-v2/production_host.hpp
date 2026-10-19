#pragma once
// Private prototype additions; no new license grant.
#include "../sfc-profile-boot-posix/boot_runtime.hpp"
#include "../sfc-production-host/card_owner_bridge.hpp"
#include "../sfc-ordinary-saber-owner-v2/saber_endpoint.hpp"
#include <memory>
#include <string>
#include <utility>
#include <vector>
namespace srw3::ordinary_saber_host_v2 {
constexpr bool native_ready=false;
using Options=std::vector<std::pair<std::string,std::string>>;
enum class Error {none,config,source,root,allocation,phase,storage,cache};
struct Status {
 Error error=Error::none;
 profile_boot_posix::Status storage{};
 explicit operator bool()const noexcept{return error==Error::none;}
};
class Config {
 bool valid_=false;
 std::string root_,rom_,boot_;
 friend Error parse_config(const Options&,Config&)noexcept;
 friend class Host;
};
// Mandatory explicit mode/policy/root/source paths. Every unknown SRW_SFC_ key,
// including any prototype/fixture selector, rejects even if its value is empty.
// Automatic PSX_LOAD_SLOT and old PSX_SRW_VISUAL_ options also reject.
// Other process environment keys are irrelevant. Rejection preserves output.
Error parse_config(const Options&,Config&)noexcept;
enum class Stage {empty,prepared,booted,ready,failed};
enum class Hook {
 admission,evasion,barrier,publication,producer_finish,commit_enter,commit_finish,
 test_bootstrap,restore_request,restore_begin,restore_applied,restore_commit,restore_abort,host_reset,
 original_decision,cleanup_scan_enter,cleanup_scan_finish,cleanup_pop_enter,cleanup_pop_finish,vm_decode_finish,
 card_before,card_after
};
enum class Route {not_ready,reject_unsupported_battle,reject_prototype,reject_restore,nonowning_notification,ordinary_card,ordinary_battle};
class Host {
 // Runtime outlives the borrowing card core (members destroyed in reverse).
 profile_boot_posix::Runtime runtime_{};
 std::unique_ptr<production_card_bridge::Bridge> cards_;
 std::unique_ptr<ordinary_saber_endpoint_v2::Endpoint> endpoint_;
 card_rng::Source source_{};
 int root_=-1;
 Stage stage_=Stage::empty;
public:
 Host()noexcept=default;~Host();
 Host(const Host&)=delete;Host& operator=(const Host&)=delete;
 Host(Host&&)=delete;Host& operator=(Host&&)=delete;
 Stage stage()const noexcept{return stage_;}
 const profile_session_production::Lifetime& lifetime()const noexcept{return runtime_.session();}
 bool restart_required()const noexcept{return runtime_.restart_required();}
 // Reads exact source files and validates root, but opens NO seed record or
 // pending/lock file. All card-source allocation completes here before start.
 Status prepare(const Config&)noexcept;
 // All startup failures make Host terminal. No automatic retries/reseeding.
 Status start(const profile_boot_posix::Hooks& = {})noexcept;
 // Main's every-entry seam, before guest reset. Exactly one entry is allowed.
 Status enter_guest_boot()noexcept;
 Route route(Hook)const noexcept;
 production_card_bridge::Bridge* cards()noexcept{return stage_==Stage::ready?cards_.get():nullptr;}
 ordinary_saber_endpoint_v2::Endpoint* endpoint()noexcept{return stage_==Stage::ready?endpoint_.get():nullptr;}
 // Under the same card lease, erase progress-derived selection/owner caches.
 // This is also done at card begin, before any original progress writer.
 Status invalidate_progress_caches()noexcept;
 // Exact apply/write/operation gate remains the unchanged card core's contract.
 Status acknowledge_progress_caches(std::uint64_t operation)noexcept;
};
}
