// SPDX-License-Identifier: MIT
#include "sfc_rng_wire.hpp"
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <limits>
using namespace srw3;
using namespace srw3::sfc_rng_wire;
static std::uint64_t checks;
#define CHECK(x) do { ++checks; if(!(x)) { std::cerr << "failure line " << __LINE__ << '\n'; std::exit(1); } } while(false)
static bool equal(const sfc_resolution::RngState& a,const sfc_resolution::RngState& b) {
    return a.words==b.words && a.byte_pointer==b.byte_pointer;
}
static void rejected(const std::uint8_t* p,std::size_t n,Error e) {
    sfc_resolution::RngState out{}; out.words.fill(0xace1);out.byte_pointer=88;
    std::array<unsigned char,sizeof(out)> before{};std::memcpy(before.data(),&out,sizeof(out));
    CHECK(decode(p,n,out)==e);CHECK(std::memcmp(before.data(),&out,sizeof(out))==0);
}
int main() {
    sfc_resolution::RngState state{};state.byte_pointer=126;
    for(std::size_t i=0;i<64;++i)state.words[i]=static_cast<std::uint16_t>(0x1234u+i*257u);
    Bytes bytes{};CHECK(encode(state,bytes)==Error::none);
    const std::array<std::uint8_t,8> expected_magic{{0x53,0x52,0x57,0x33,0x52,0x4e,0x47,0}};
    CHECK(std::memcmp(bytes.data(),expected_magic.data(),8)==0);
    CHECK(bytes[8]==1&&bytes[9]==0&&bytes[10]==32&&bytes[11]==0);
    CHECK(bytes[12]==160&&bytes[13]==0&&bytes[14]==0&&bytes[15]==0);
    CHECK(bytes[16]==1&&bytes[17]==0&&bytes[18]==0&&bytes[19]==0);
    CHECK(bytes[20]==126&&bytes[21]==0&&bytes[22]==0&&bytes[23]==0);
    CHECK(bytes[32]==0x34&&bytes[33]==0x12&&bytes[34]==0x35&&bytes[35]==0x13);
    for(std::size_t i=24;i<32;++i)CHECK(bytes[i]==0);
    sfc_resolution::RngState restored{};CHECK(decode(bytes.data(),bytes.size(),restored)==Error::none);CHECK(equal(state,restored));
    rejected(nullptr,wire_size,Error::null_data);
    const std::uint8_t one=0;rejected(&one,1,Error::wrong_size);
    std::array<std::uint8_t,wire_size+1> unaligned{};
    std::memcpy(unaligned.data()+1,bytes.data(),wire_size);
    CHECK(decode(unaligned.data()+1,wire_size,restored)==Error::none);CHECK(equal(state,restored));
    for(std::size_t size=0;size<wire_size;++size)rejected(bytes.data(),size,Error::wrong_size);
    rejected(bytes.data(),wire_size+1,Error::wrong_size);
    rejected(bytes.data(),std::numeric_limits<std::size_t>::max(),Error::wrong_size);
    // Every single bit of the fixed header must reject, except valid pointer bits.
    for(std::size_t offset=0;offset<32;++offset)for(unsigned bit=0;bit<8;++bit) {
        if(offset>=20&&offset<24)continue;
        auto bad=bytes;bad[offset]^=static_cast<std::uint8_t>(1u<<bit);
        const auto err=offset<8?Error::wrong_magic:offset<10?Error::unsupported_version:
            offset<12?Error::wrong_header_size:offset<16?Error::wrong_total_size:
            offset<20?Error::unsupported_algorithm:Error::nonzero_reserved;
        rejected(bad.data(),bad.size(),err);
    }
    for(std::uint32_t p=0;p<1024;++p) {
        auto source=state;source.byte_pointer=p;Bytes out{};out.fill(0xaa);const auto old=out;
        if(p<=126&&!(p&1u)) {
            CHECK(encode(source,out)==Error::none);CHECK(decode(out.data(),out.size(),restored)==Error::none);CHECK(equal(source,restored));
        } else {CHECK(encode(source,out)==Error::invalid_pointer);CHECK(out==old);}
        auto raw=bytes;for(std::size_t j=0;j<4;++j)raw[20+j]=static_cast<std::uint8_t>(p>>(8*j));
        if(p<=126&&!(p&1u)) {CHECK(decode(raw.data(),raw.size(),restored)==Error::none);CHECK(restored.byte_pointer==p);}
        else rejected(raw.data(),raw.size(),Error::invalid_pointer);
    }
    for(auto p:{0x10000u,0x80000000u,0xfffffffeu,0xffffffffu}) {
        auto bad=bytes;for(std::size_t j=0;j<4;++j)bad[20+j]=static_cast<std::uint8_t>(p>>(8*j));
        rejected(bad.data(),bad.size(),Error::invalid_pointer);
        auto invalid=state;invalid.byte_pointer=p;auto out=bytes;CHECK(encode(invalid,out)==Error::invalid_pointer);CHECK(out==bytes);
    }
    // All u16 values in each of the 64 positions; varied pointer and neighbours.
    for(std::size_t slot=0;slot<64;++slot)for(std::uint32_t value=0;value<65536;++value) {
        auto input=state;input.byte_pointer=static_cast<std::uint32_t>(slot*2);input.words[slot]=static_cast<std::uint16_t>(value);
        Bytes encoded{};CHECK(encode(input,encoded)==Error::none);
        CHECK(encoded[32+slot*2]==(value&255u)&&encoded[33+slot*2]==(value>>8u));
        CHECK(decode(encoded.data(),encoded.size(),restored)==Error::none);CHECK(equal(input,restored));
    }
    // Zero state is representable, not an implicit new-campaign seed policy.
    sfc_resolution::RngState zero{};CHECK(encode(zero,bytes)==Error::none);CHECK(decode(bytes.data(),bytes.size(),restored)==Error::none);CHECK(equal(zero,restored));
    // Serialize, restore and consume the actual ring implementation in parallel.
    auto a=state,b=state;
    for(unsigned i=0;i<512;++i) {
        CHECK(encode(a,bytes)==Error::none);CHECK(decode(bytes.data(),bytes.size(),b)==Error::none);
        sfc_resolution::RngDraw da{},db{};
        CHECK(sfc_resolution::step_rng(a,da)==sfc_resolution::Error::none);
        CHECK(sfc_resolution::step_rng(b,db)==sfc_resolution::Error::none);
        CHECK(equal(a,b));CHECK(da.raw_word==db.raw_word&&da.pointer_after==db.pointer_after);
    }
    std::cout<<"PASS "<<checks<<" checks; 4194304 word/slot round trips; 512 restored ring continuations. No runtime or file I/O.\n";
}
