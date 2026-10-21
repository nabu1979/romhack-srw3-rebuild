// Private authored candidate; not enabled in the runtime.
#pragma once
#include "metadata_lease.h"
#include "hit_metadata_lease.h"
namespace srw3::map_presentation {
// The hit descriptors and digit/palette regions are disjoint. Never leave the
// first lease installed when authentication of the optional second lease fails.
class CombinedMetadataLease {
 MetadataLease base_;
 HitMetadataLease hit_;
 bool held_{},need_hit_{};
public:
 bool active()const noexcept{return held_;}
 bool begin(unsigned char* ram,std::size_t size,const unsigned char* cache,
            std::size_t cache_size,const unsigned char* glyphs,std::size_t glyph_size,
            bool need_hit,const unsigned char* hit_pixels,std::size_t hit_size)noexcept {
  if(held_)return false;
  if(!base_.begin(ram,size,cache,cache_size,glyphs,glyph_size))return false;
  if(need_hit&&!hit_.begin(ram,size,cache,cache_size,hit_pixels,hit_size)){
   // No external code runs between the two authentication operations.
   // A failed base rollback must not be misreported as a clean rejection.
   if(!base_.restore()){held_=true;return false;}
   return false;
  }
  need_hit_=need_hit;held_=true;return true;
 }
 bool unchanged()const noexcept {
  return held_&&base_.unchanged()&&(!need_hit_||hit_.unchanged());
 }
 bool restore()noexcept {
  // Validate every region before mutating any region during retirement.
  if(!unchanged())return false;
  if(need_hit_&&!hit_.restore())return false;
  if(!base_.restore())return false;
  held_=false;need_hit_=false;return true;
 }
};
}
