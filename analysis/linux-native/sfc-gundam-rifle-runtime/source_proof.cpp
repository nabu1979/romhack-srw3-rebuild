#include "source_proof.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
namespace srw3::rifle_runtime {
bool verify_source_proof(const std::vector<std::uint8_t>& rom,
    const std::vector<std::uint8_t>& boot,const gundam_rifle_source::Request& request,SourceProof& out) {
    gundam_rifle_source::SourceAudit source{};
    if(gundam_rifle_source::decode_sources(rom,boot,request,source)!=gundam_rifle_source::Error::none)return false;
    if(source.player_space.capability||source.enemy.space.capability||
       !source.enemy_initial_role.source_authenticated()||source.enemy_initial_role.policy_low_bits()||
       !source.enemy_initial_role.critical_halving())return false;
    struct Pin {std::size_t offset,size;const char* digest;};
    constexpr Pin pins[]={
        {0x302e8,4,"e9e37a6081f7c21817c1ba7d452b84c410414ae4e411b5d7656d1745bb15e282"},
        {0x30314,4,"e7f5b394a7eab08d6f61927434a3c27f1b71c095f1055dbf407ade84ec24487e"},
        {0xacdf,140,"33ef923ee5b11c6090e76287b74c23225f5673ff0c31e4f4d1e3436a72e3d04d"},
        {0x2511,305,"3726e4f5eca3a4aff7bef3a92dd4bb634b979e736ce9693d91676e59bec904c2"},
        {0x174ca,198,"7d72b3dded3e664c48a0e989b4e6307109d86c1bd95f64307d45a4e284f4d0a8"},
        {0x15a6c,67,"9d3886a2e2bd4f79c28068b78f7ec54bfd23e4de51a6b6e224832b9aa8c969b7"},
    };
    for(const auto& p:pins){
        if(p.offset>rom.size()||p.size>rom.size()-p.offset)return false;
        const std::vector<std::uint8_t> bytes(rom.begin()+static_cast<std::ptrdiff_t>(p.offset),
            rom.begin()+static_cast<std::ptrdiff_t>(p.offset+p.size));
        if(fixed_exchange::sha256(bytes)!=p.digest)return false;
    }
    if(rom[0x302e8]!=3||rom[0x302e9]!=8||rom[0x302ea]!=39||rom[0x30316]!=3)return false;
    for(unsigned terrain:{0u,0x200u,0x400u,0x600u,0x800u})
        for(unsigned index=0;index<64;++index)
            if((terrain|0xc0u|index)&0x100u)return false;
    SourceProof next;next.verified_=true;out=next;return true;
}
}
