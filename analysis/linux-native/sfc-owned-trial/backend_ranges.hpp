// SPDX-License-Identifier: MIT
#pragma once
namespace srw_owned_trial {
// Physical {start, byte length} pairs. Caller, descriptor, result, commit and
// link-reader bodies plus the conservative transitive static CPS-call closure
// of both effective builders and the nonlethal original commit's dependencies.
// Includes conditionally unused builder paths; kill-only 95DAC is excluded.
inline constexpr unsigned native_ranges[]={
 0x9426c,0xa04, 0x94c70,0x49c, 0x9510c,0x688, 0x957a8,0x604,
 0x817ec,0x60,
 0x934f4,0x44, 0x79fc4,0x10c, 0x7cc54,0xd4, 0x7cea4,0x538,
 0x697bc,0x1c, 0x697f8,0x34, 0x7d9cc,0x98,
 0xb21e4,0x48, 0xb2270,0x20, 0xb3d48,0x140, 0xb3e90,0x820,
 0xb46c0,0xbc, 0xb61d4,0xf5c, 0xb81a4,0x6e4, 0xb8a14,0x264,
 0xba528,0x44
};
inline constexpr unsigned native_range_count=
 static_cast<unsigned>(sizeof(native_ranges)/sizeof(native_ranges[0])/2);
inline constexpr bool forced_native_overlap(unsigned lo,unsigned hi) noexcept {
 for(unsigned k=0;k<2*native_range_count;k+=2)
  if(lo<native_ranges[k]+native_ranges[k+1]&&hi>native_ranges[k])return true;
 return false;
}
}
