// Private authored candidate. Pure classification; never writes guest state.
#pragma once
#include <array>
#include <cstdint>
namespace srw3::map_presentation {
enum class Profile { unsupported, pair, lethal, guard };
struct ResultProfile {
 std::array<std::uint16_t,2> actions{},flags{},damage{},hp{};
};
struct Admission { Profile profile{Profile::unsupported};unsigned sides{},zero_mask{}; };
// Zero feedback requires explicit renderer readiness at the branch decision.
// Damage==0 alone cannot distinguish hit, miss, or absent counter.
inline Admission admit_profile(const ResultProfile&p,bool zero_renderer_ready=false)noexcept {
 const bool pair=p.actions[0]==1&&p.actions[1]==2&&p.flags[0]==3&&(p.flags[1]==2||p.flags[1]==6);
 const bool lethal=p.actions[0]==3&&p.actions[1]==0xfb&&p.flags[0]==0x0a&&p.flags[1]==0&&p.damage[1]==0;
 const bool guard=p.actions[0]==1&&p.actions[1]==0xfc&&p.flags[0]==0x23&&p.flags[1]==0&&p.damage[1]==0;
 if(pair){
  if(!p.hp[0]||!p.hp[1]||p.damage[0]>=p.hp[0]||p.damage[1]>=p.hp[1])return {};
  const unsigned z=(!p.damage[0]?1u:0u)|(!p.damage[1]?2u:0u);
  if(z&&!zero_renderer_ready)return {};
  return {Profile::pair,2,z};
 }
 if(lethal&&p.hp[0]&&p.damage[0]==p.hp[0])return {Profile::lethal,1,0};
 // Do not broaden guard or special classifications while adding the pair case.
 if(guard&&p.damage[0]&&p.damage[0]<p.hp[0])return {Profile::guard,1,0};
 return {};
}
}
