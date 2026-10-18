// SPDX-License-Identifier: MIT
#include "reset_seed.hpp"
#include <cstring>
#include <cstdlib>
#include <iostream>
#include "synthetic_reset_vectors.hpp"
using namespace srw3::sfc_seed;
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)) { std::cerr<<"failure line "<<__LINE__<<'\n';std::exit(1); } } while(false)
static void reject(const Input& input,Error e) {
    Result out{};out.prepared_words.fill(0xabcd);out.ring_after_warmup.words.fill(0x1234);out.ring_after_warmup.byte_pointer=44;out.seed_word_after_warmup=333;out.warmup_draws=999;
    std::array<unsigned char,sizeof(out)> before{};std::memcpy(before.data(),&out,sizeof(out));
    CHECK(initialize_reset(input,out)==e);CHECK(std::memcmp(before.data(),&out,sizeof(out))==0);
}
int main() {
    Input input{};input.profile=Profile::verified_hardware_reset_path;
    for(const auto& g:golden) {
        input.seed_word=g.seed;
        for(unsigned t=0;t<3;++t)for(unsigned i=0;i<64;++i)input.tables[t][i]=((t+1u)*(i+1u)*4097u+g.variant*16381u)&65535u;
        Result out{};CHECK(initialize_reset(input,out)==Error::none);
        CHECK(out.prepared_words==g.prepared);CHECK(out.ring_after_warmup.words==g.ring);
        CHECK(out.ring_after_warmup.byte_pointer==g.pointer);CHECK(out.seed_word_after_warmup==g.final_seed);CHECK(out.warmup_draws==256);
        CHECK(out.ring_after_warmup.byte_pointer==(out.prepared_words.back()&126u));
    }
    for(unsigned value:{0u,2u,0xffffffffu}) {auto bad=input;bad.profile=static_cast<Profile>(value);reject(bad,Error::unknown_profile);}
    for(unsigned value:{65536u,0x80000000u,0xffffffffu}) {auto bad=input;bad.seed_word=value;reject(bad,Error::outside_word_domain);}
    for(unsigned t=0;t<3;++t)for(unsigned i=0;i<64;++i)for(unsigned value:{65536u,0x80000000u,0xffffffffu}) {
        auto bad=input;bad.tables[t][i]=value;reject(bad,Error::outside_word_domain);
    }
    Input zero{};zero.profile=Profile::verified_hardware_reset_path;Result out{};
    CHECK(initialize_reset(zero,out)==Error::none);CHECK(out.prepared_words[0]==1);for(unsigned i=1;i<64;++i)CHECK(out.prepared_words[i]==0);
    // Carry between ADCs must not be replaced by a single truncated wide sum.
    zero.seed_word=65535;zero.tables[0].fill(65535);zero.tables[1].fill(65535);zero.tables[2].fill(65535);
    CHECK(initialize_reset(zero,out)==Error::none);CHECK(out.prepared_words[0]==65535);CHECK(out.prepared_words[1]==65534);
    std::cout<<"PASS "<<checks<<" checks; 20 Python-model synthetic reset vectors; 582 rejected inputs. No ROM/SRAM/runtime access.\n";
}
