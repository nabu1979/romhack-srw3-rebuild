#include "field_guard.hpp"
#include <initializer_list>
namespace srw_semantic_fields { namespace {
struct View {Reader r;bool ok=true;
 std::uint32_t u(std::uint32_t a,unsigned n=4)noexcept {std::uint8_t b[4]{};if(!ok||!r.read||!n||n>4||a<0x80000000u||a>0x80200000u-n||!r.read(r.context,a,b,n)){ok=false;return 0;}std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(b[i])<<(8*i);return v;}};
}
Result qualify(const Reader& reader,const std::uint32_t* g)noexcept {
 View m{reader};const auto fail=[&](Reject r){return Result{m.ok?r:Reject::unreadable};};
 if(!g||g[0]||g[28]!=0x8013bcf0||g[31]!=0x800d4708||m.u(0x8013bf78)!=0x8001845f||m.u(0x8013bf98)!=7)return fail(Reject::vm_owner);
 if((g[29]&3)||g[29]<0x801f0000||g[29]>0x801fffd0||m.u(g[29]+16)!=0x80069af4||m.u(0x80150d20)!=0x80011e61)return fail(Reject::stack);
 // These six outer frames are retained opaque values, not BOOT-only code.
 // Their source-proven lifetime is below the loaded frame until restoration.
 for(unsigned i=0;i<6;++i){const auto a=m.u(0x80150d08+4*i);if(a<0x80010000||a>=0x80200000||(a>=0x801606da&&a<0x801607f2)||(a>=0x801636da&&a<0x8016381c))return fail(Reject::stack);}
 constexpr std::uint32_t S=0x80156cb8;
 if((m.u(0x80151450)&0x19e)!=0||(m.u(S)&0x100000)!=0||m.u(S+1543,1)!=0)return fail(Reject::profile);
 if(m.u(0x8013c110,2)!=3||m.u(0x8013c108,2)!=2||m.u(0x8013c112,2)!=325||m.u(0x8013c10a,2)!=357||m.u(0x8013c114,2)!=325||m.u(0x8013c10c,2)!=357)return fail(Reject::publication);
 for(auto a:{0x8015a428u,0x8015d948u})if((m.u(a)&0xf8)!=0||m.u(a+24,2)!=0||m.u(a+27,1)!=0)return fail(Reject::descriptor);
 for(auto a:{0x801557c0u,0x80156278u})if(m.u(a+6,2)!=0)return fail(Reject::descriptor);
 for(unsigned i=0;i<3;++i)if(m.u(S+1904+2*i,2)||m.u(S+1910+i,1))return fail(Reject::publication);
 for(unsigned i=0;i<16;++i)if(m.u(S+2090+2*i,2))return fail(Reject::publication);
 // D3108 owns four separate 256-byte text buffers. D3DEC passes the
 // record+6 pointer to 74818 -> 72ACC(mode0); EB..F5 consume one operand.
 // Validate precisely that bounded scanner, including escaped FF operands.
 for(unsigned stream=0;stream<4;++stream){const auto base=0x80182a1cu+128*stream;bool ended=false;
  for(unsigned off=0;off+2<=128;){const auto cmd=m.u(base+off,2);if(cmd==0xffff){ended=true;break;}if(cmd==15){if(off+4>128)return fail(Reject::text_encoding);off+=4;continue;}
   if((cmd!=16&&cmd!=17)||off+10>128)return fail(Reject::text_encoding);
   const auto ptr=m.u(base+off+6);const auto lo=0x80182c1cu+256*stream,hi=lo+256;
   if(ptr<lo||ptr>=hi)return fail(Reject::text_pointer);
   bool terminal=false;for(auto p=ptr;p<hi;){const auto c=m.u(p++,1);if(c==255){terminal=true;break;}if(c>=235&&c<=245){if(p>=hi)return fail(Reject::text_encoding);(void)m.u(p++,1);}}
   if(!terminal)return fail(Reject::text_encoding);
   // Original timer addressing: record field>>7 indexes halfwords, then
   // five-byte records. Require every read inside the pinned BOOT image;
   // exact referenced bytes are independently checked by the adapter.
   const auto index=m.u(base+off+4,2)>>7;
   const auto row=m.u(0x8010c304+2*index,2);if(0x8010c610u+5*row>0x8013c7fbu)return fail(Reject::metadata);
   (void)m.u(0x8010c610+5*row,1);(void)m.u(0x8010c611+5*row,1);(void)m.u(0x8010c614+5*row,1);
   off+=10;
  }if(!ended)return fail(Reject::text_encoding);
 }
 return m.ok?Result{}:Result{Reject::unreadable};
}
}
