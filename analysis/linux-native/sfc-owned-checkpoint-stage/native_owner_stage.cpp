#include "native_owner_stage.hpp"
namespace srw3::sfc_owned_checkpoint_stage {
namespace {
bool allowed(const codec::State& s) noexcept {
    if(s.profile!=codec::Profile::native_fixed_mixed_v1&&
       s.profile!=codec::Profile::native_fixed_post_enemy_once_v1)return false;
    if(s.phase==codec::Phase::idle)return true;
    return s.phase==codec::Phase::terminal&&
        (s.terminal==codec::Terminal::two_owned_complete||
         (s.terminal==codec::Terminal::owned_death&&s.owned_enemy_retired&&s.retired.present));
}
}
Error capture_native(const runtime::State& s,const codec::Digest& implementation,
                     const Boundary& b,codec::Bytes& out) noexcept {
    if(b.visual_scope_active||!b.exact_checkpoint_verified)return Error::unsafe_boundary;
    if(s.commit.active||s.cleanup.phase!=runtime::cleanup::Phase::absent)return Error::active_owner;
    codec::State value{};
    if(codec::capture_native(s.model,s.retired_enemy,implementation,b.machine,value)!=codec::Error::none)
        return Error::codec_rejected;
    if(!allowed(value))return Error::unsupported_terminal;
    codec::Bytes next{};
    if(codec::encode(value,next)!=codec::Error::none)return Error::codec_rejected;
    out=next;return Error::none;
}
Error prepare_native(const std::uint8_t* p,std::size_t size,const codec::Expected& expected,
                     runtime::State& out) noexcept {
    codec::State decoded{};
    if(codec::decode(p,size,expected,decoded)!=codec::Error::none)return Error::codec_rejected;
    if(!allowed(decoded))return Error::unsupported_terminal;
    codec::NativeStage stage{};
    if(codec::stage_native(decoded,expected,stage)!=codec::Error::none)return Error::codec_rejected;
    runtime::State next{};next.model=stage.model;next.retired_enemy=stage.retired;
    out=next;return Error::none;
}
} // namespace srw3::sfc_owned_checkpoint_stage
