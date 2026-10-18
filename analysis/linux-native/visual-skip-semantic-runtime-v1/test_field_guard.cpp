#include "field_guard.hpp"

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <new>

using namespace srw_semantic_fields;
void* operator new(std::size_t) { std::abort(); }
void* operator new[](std::size_t) { std::abort(); }
void operator delete(void*) noexcept {}
void operator delete[](void*) noexcept {}
void operator delete(void*, std::size_t) noexcept {}
void operator delete[](void*, std::size_t) noexcept {}

namespace {
constexpr std::uint32_t origin = 0x80000000;
constexpr std::uint32_t scene = 0x80156CB8;
constexpr std::uint32_t controls = 0x80182A1C;
constexpr std::uint32_t texts = 0x80182C1C;
std::array<std::uint8_t, 0x200000> memory{}, before{};
unsigned queries{}, checks{};
#define CHECK(condition) do { ++checks; if (!(condition)) { \
 std::fprintf(stderr, "FAIL %s:%d: %s\n", __func__, __LINE__, #condition); std::exit(1); \
} } while (false)

struct Fixture {
 std::array<std::uint32_t, 32> g{};
 mutable unsigned reads{};
 unsigned fail_read{};
 std::uint32_t deny{};
 static void put(std::uint32_t address, std::uint32_t value, unsigned size=4) {
  CHECK(address>=origin && address-origin<=memory.size()-size);
  for (unsigned i=0;i<size;++i) memory[address-origin+i]=static_cast<std::uint8_t>(value>>(8*i));
 }
 Fixture() {
  memory.fill(0);
  g[28]=0x8013BCF0;g[29]=0x801F8000;g[31]=0x800D4708;
  put(0x8013BF78,0x8001845F);put(0x8013BF98,7);put(g[29]+16,0x80069AF4);
  for (unsigned i=0;i<7;++i) put(0x80150D08+4*i,0x80010000+i);
  put(0x80150D20,0x80011E61);
  put(0x8013C110,3,2);put(0x8013C108,2,2);
  for (auto a:{0x8013C112u,0x8013C114u}) put(a,325,2);
  for (auto a:{0x8013C10Au,0x8013C10Cu}) put(a,357,2);
  for (unsigned stream=0;stream<4;++stream) put(controls+128*stream,0xFFFF,2);
 }
 static bool read(const void* context,std::uint32_t address,std::uint8_t* dst,std::size_t size) {
  const auto& f=*static_cast<const Fixture*>(context);
  ++f.reads;
  CHECK(size>=1 && size<=4);
  CHECK(address>=origin && std::uint64_t(address)+size<=std::uint64_t(origin)+memory.size());
  if (f.reads==f.fail_read || (f.deny>=address && std::uint64_t(f.deny)<std::uint64_t(address)+size)) return false;
  std::copy_n(memory.data()+(address-origin),size,dst);
  return true;
 }
 Result run() const {
  ++queries;before=memory;const auto old_g=g;
  const auto result=qualify({this,read},g.data());
  CHECK(before==memory && old_g==g);
  return result;
 }
 void record(unsigned stream=0,std::uint32_t command=16,unsigned off=0) {
  const auto c=controls+128*stream+off;
  put(c,command,2);put(c+4,0,2);put(c+6,texts+256*stream);
  if(off+12<=128) put(c+10,0xFFFF,2);
  put(texts+256*stream,255,1);
 }
};

void owner_and_stack() {
 Fixture base;CHECK(base.run());CHECK(qualify({},base.g.data()).reason==Reject::unreadable);
 CHECK(qualify({&base,Fixture::read},nullptr).reason==Reject::vm_owner);
 for (unsigned reg:{0u,28u,31u}) {Fixture f;++f.g[reg];CHECK(f.run().reason==Reject::vm_owner);CHECK(f.reads==0);}
 for (auto address:{0x8013BF78u,0x8013BF98u}) {Fixture f;Fixture::put(address,0);CHECK(f.run().reason==Reject::vm_owner);}
 for (auto sp:{0u,0x801EFFFFu,0x801F0001u,0x801FFFD4u,0xFFFFFFFCu}) {
  Fixture f;f.g[29]=sp;CHECK(f.run().reason==Reject::stack);
 }
 for (auto sp:{0x801F0000u,0x801FFFD0u}) {
  Fixture f;f.g[29]=sp;Fixture::put(sp+16,0x80069AF4);CHECK(f.run());
 }
 {Fixture f;Fixture::put(f.g[29]+16,0);CHECK(f.run().reason==Reject::stack);}
 {Fixture f;Fixture::put(0x80150D20,0x80011E60);CHECK(f.run().reason==Reject::stack);}
 for(unsigned frame=0;frame<6;++frame) for(auto value:{0x8000FFFFu,0x80200000u,0xFFFFFFFFu,
     0x801606DAu,0x801607F1u,0x801636DAu,0x8016381Bu}) {
  Fixture f;Fixture::put(0x80150D08+4*frame,value);CHECK(f.run().reason==Reject::stack);
 }
 // Outer frames are opaque preserved values. The earlier BOOT-only cutoff
 // rejected valid canonical RAM; exact half-open owned-span edges still matter.
 for(unsigned frame=0;frame<6;++frame) for(auto value:{0x80010000u,0x8004FFFFu,0x80050000u,
     0x80191638u,0x801606D9u,0x801607F2u,0x801636D9u,0x8016381Cu,0x801FFFFFu}) {
  Fixture f;Fixture::put(0x80150D08+4*frame,value);CHECK(f.run());
 }
}

void scalar_conditions() {
 for(unsigned bit=0;bit<32;++bit) {Fixture f;Fixture::put(0x80151450,1u<<bit);CHECK(bool(f.run())==((0x19Eu&(1u<<bit))==0));}
 {Fixture f;Fixture::put(scene,0x100000);CHECK(f.run().reason==Reject::profile);}
 {Fixture f;Fixture::put(scene+1543,1,1);CHECK(f.run().reason==Reject::profile);}
 for(auto a:{0x8013C110u,0x8013C108u,0x8013C112u,0x8013C114u,0x8013C10Au,0x8013C10Cu}) {
  Fixture f;Fixture::put(a,0,2);CHECK(f.run().reason==Reject::publication);
 }
 for(auto a:{0x8015A428u,0x8015D948u}) {
  for(unsigned bit=0;bit<8;++bit) {Fixture f;Fixture::put(a,1u<<bit);CHECK(bool(f.run())==(bit<3));}
  {Fixture f;Fixture::put(a+24,1,2);CHECK(f.run().reason==Reject::descriptor);}
  {Fixture f;Fixture::put(a+27,1,1);CHECK(f.run().reason==Reject::descriptor);}
 }
 for(auto a:{0x801557C0u,0x80156278u}) {Fixture f;Fixture::put(a+6,1,2);CHECK(f.run().reason==Reject::descriptor);}
 for(unsigned i=0;i<3;++i) {
  {Fixture f;Fixture::put(scene+1904+2*i,1,2);CHECK(f.run().reason==Reject::publication);}
  {Fixture f;Fixture::put(scene+1910+i,1,1);CHECK(f.run().reason==Reject::publication);}
 }
 for(unsigned i=0;i<16;++i) {Fixture f;Fixture::put(scene+2090+2*i,1,2);CHECK(f.run().reason==Reject::publication);}
}

void control_boundaries() {
 for(unsigned stream=0;stream<4;++stream) {
  for(auto command:{16u,17u}) {Fixture f;f.record(stream,command);CHECK(f.run());}
  for(auto command:{0u,14u,18u,19u,0xFFFEu}) {
   Fixture f;Fixture::put(controls+128*stream,command,2);CHECK(f.run().reason==Reject::text_encoding);
  }
  {Fixture f;for(unsigned off=0;off<128;off+=4) Fixture::put(controls+128*stream+off,15,2);CHECK(f.run().reason==Reject::text_encoding);}
  {Fixture f;for(unsigned off=0;off<124;off+=4) Fixture::put(controls+128*stream+off,15,2);Fixture::put(controls+128*stream+124,0xFFFF,2);CHECK(f.run());}
  // 29 four-byte records + one ten-byte record place the terminator at126.
  {Fixture f;for(unsigned off=0;off<116;off+=4) Fixture::put(controls+128*stream+off,15,2);f.record(stream,16,116);CHECK(f.run());}
  {Fixture f;for(unsigned off=0;off<120;off+=4) Fixture::put(controls+128*stream+off,15,2);Fixture::put(controls+128*stream+120,16,2);CHECK(f.run().reason==Reject::text_encoding);}
  // A four-byte record at126 must not read through the stream boundary.
  {Fixture f;for(unsigned off=0;off<116;off+=4) Fixture::put(controls+128*stream+off,15,2);f.record(stream,16,116);Fixture::put(controls+128*stream+126,15,2);CHECK(f.run().reason==Reject::text_encoding);}
 }
 {Fixture f;for(unsigned stream=0;stream<4;++stream)f.record(stream);CHECK(f.run());}
}

void text_boundaries_and_escapes() {
 for(unsigned stream=0;stream<4;++stream) {
  const auto lo=texts+256*stream,hi=lo+256;
  for(auto pointer:{0u,lo-1,hi,0xFFFFFFFFu}) {Fixture f;f.record(stream);Fixture::put(controls+128*stream+6,pointer);CHECK(f.run().reason==Reject::text_pointer);}
  {Fixture f;f.record(stream);Fixture::put(controls+128*stream+6,hi-1);Fixture::put(hi-1,255,1);CHECK(f.run());}
  {Fixture f;f.record(stream);std::fill_n(memory.data()+(lo-origin),256,0);CHECK(f.run().reason==Reject::text_encoding);}
  for(unsigned code=235;code<=245;++code) {
   {Fixture f;f.record(stream);Fixture::put(controls+128*stream+6,hi-1);Fixture::put(hi-1,code,1);CHECK(f.run().reason==Reject::text_encoding);}
   {Fixture f;f.record(stream);Fixture::put(controls+128*stream+6,hi-2);Fixture::put(hi-2,code,1);Fixture::put(hi-1,255,1);CHECK(f.run().reason==Reject::text_encoding);}
   {Fixture f;f.record(stream);Fixture::put(controls+128*stream+6,hi-3);Fixture::put(hi-3,code,1);Fixture::put(hi-2,255,1);Fixture::put(hi-1,255,1);CHECK(f.run());}
  }
 }
 for(unsigned code=0;code<256;++code) {
  Fixture f;f.record();Fixture::put(texts,code,1);Fixture::put(texts+1,255,1);Fixture::put(texts+2,255,1);CHECK(f.run());
 }
}

void metadata_boundaries() {
 constexpr auto last_row=(0x8013C7FBu-0x8010C610u)/5;
 static_assert(last_row<0xFFFF,"positive rejection boundary exists");
 for(auto row:{0u,last_row,last_row+1,0xFFFFu}) {
  Fixture f;f.record();Fixture::put(0x8010C304,row,2);
  CHECK(bool(f.run())==(row<=last_row));
 }
 // The sixteen-bit record field's high nine bits are a bounded512-way index.
 // Table membership/identity, including index392, is an adapter obligation.
 for(auto index:{0u,391u,392u,511u}) {
  Fixture f;f.record();Fixture::put(controls+4,(index<<7)|127,2);
  Fixture::put(0x8010C304+2*index,1,2);CHECK(f.run());
 }
 for(auto offset:{0u,1u,4u}) {
  Fixture f;f.record();f.deny=0x8010C610+offset;CHECK(f.run().reason==Reject::unreadable);
 }
 {Fixture f;f.record();f.deny=0x8010C304;CHECK(f.run().reason==Reject::unreadable);}
}

void every_read_failure() {
 Fixture good;for(unsigned s=0;s<4;++s)good.record(s);CHECK(good.run());const auto count=good.reads;
 for(unsigned call=1;call<=count;++call) {
  Fixture f;for(unsigned s=0;s<4;++s)f.record(s);f.fail_read=call;
  CHECK(f.run().reason==Reject::unreadable);
  CHECK(f.reads==call); // Sticky failure must not call the reader again.
 }
}
} // namespace

int main() {
 owner_and_stack();scalar_conditions();control_boundaries();text_boundaries_and_escapes();
 metadata_boundaries();every_read_failure();
 std::printf("PASS %u synthetic queries, %u checks; read-only field guard\n",queries,checks);
}
