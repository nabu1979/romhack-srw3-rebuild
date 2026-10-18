#pragma once
// Private prototype additions; no new license grant.
#include "../sfc-profile-session-production/profile_session.hpp"
#include <cstdint>
namespace srw3::profile_boot_posix {
namespace lifetime=profile_session_production;
namespace candidate=card_rng;
enum class Error {
 none, already_started, restart_required, source, policy, directory, root_access, lock,
 stale_pending, record_io, record_invalid, entropy, prepare,
 temporary, write, file_sync, replace, durability_uncertain
};
struct Status {
 Error error=Error::none;
 candidate::Error detail=candidate::Error::none;
 explicit operator bool()const noexcept{return error==Error::none;}
};
enum class Step { directory,lock,read_record,pending_check,entropy,prepare,temporary,write,file_sync,replace,directory_sync };
struct Hooks {
 void* context=nullptr;
 // Test-only phase injection. False stops before the named phase/syscall.
 bool (*allow)(void*,Step) noexcept=nullptr;
 // Test-only entropy injection. Null uses Linux getrandom, only on ENOENT.
 bool (*entropy_word)(void*,std::uint16_t&) noexcept=nullptr;
};
// Owns the ONE running Lifetime and its successful root lock together. No
// reseed/reset, PreparedBoot injection, ring setter or alternate live Session.
// Serialized emulation-thread use; destruction requires adapters to be gone.
class Runtime {
 lifetime::Lifetime lifetime_{};
 int directory_=-1,lock_=-1;
 bool uncertain_=false;
public:
 Runtime()noexcept=default;
 ~Runtime();
 Runtime(const Runtime&)=delete;Runtime& operator=(const Runtime&)=delete;
 Runtime(Runtime&&)=delete;Runtime& operator=(Runtime&&)=delete;
 lifetime::Lifetime& session()noexcept{return lifetime_;}
 const lifetime::Lifetime& session()const noexcept{return lifetime_;}
 bool root_locked()const noexcept{return directory_>=0&&lock_>=0;}
 bool restart_required()const noexcept{return uncertain_;}
 // Existing caller-owned directory FD, owner-only directory permissions,
 // explicit known Linux policy and verified SFC source. No path defaults.
 // Failures leave Lifetime unchanged. Runtime also stays unchanged except
 // post-rename uncertainty permanently marks restart_required (no retry).
 // Pre-rename preserves old record;
 // directory-sync failure is uncertainty, NOT unchanged disk or rollback.
 // Unknown files, symlinks, hard links and stale pending artifacts are retained.
 Status start_once(int directory_fd,const candidate::Source&,candidate::Policy,const Hooks& = {})noexcept;
};
}
