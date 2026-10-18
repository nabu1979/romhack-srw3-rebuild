// SPDX-License-Identifier: MIT
#include "fixed_exchange.hpp"
#include "sha256.hpp"
#include <algorithm>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
using namespace fixed_exchange;
namespace {
std::size_t checks=0;
void check(bool ok) {++checks;if(!ok)throw std::runtime_error("Check failed at "+std::to_string(checks));}
template<class F> void rejects(F f) {bool caught=false;try {f();}catch(const std::runtime_error&) {caught=true;}check(caught);}
void word(std::vector<std::uint8_t>& b,std::size_t p,unsigned value) {
    b.at(p)=static_cast<std::uint8_t>(value);b.at(p+1)=static_cast<std::uint8_t>(value>>8);
}
void pointer(std::vector<std::uint8_t>& b,std::size_t p,std::size_t target) {
    word(b,p,static_cast<unsigned>((target-0x20000)|0x8000));
}
unsigned increment(unsigned group,unsigned pattern,unsigned n) {return (3*group+pattern+n)%6;}
std::vector<std::uint8_t> synthetic(unsigned pattern=0) {
    std::vector<std::uint8_t> b(rom_size,0); // Fabricated data, not an extracted source fixture.
    for(unsigned group=0;group<5;++group) for(unsigned pat=0;pat<8;++pat) {
        const auto off=std::size_t{0x26000}+50*std::size_t{group*8+pat};
        pointer(b,0x22ab7+2*std::size_t{group*8+pat},off);
        for(unsigned j=0;j<50;++j) b[off+j]=static_cast<std::uint8_t>(
            (increment(group,pat,2*j)<<4)|increment(group,pat,2*j+1));
    }
    for(std::size_t i=0;i<2;++i) {
        const auto& s=selections[i];
        const auto p=std::size_t{0x20400}+0x100*i,u=std::size_t{0x25100}+0x100*i,w=std::size_t{0x25300}+0x100*i;
        pointer(b,0x20000+2*std::size_t{s.pilot_id},p);pointer(b,0x20000+2*std::size_t{s.pilot_alias},p);
        pointer(b,0x20fc2+2*std::size_t{s.unit_id},u);pointer(b,0x22f21+2*std::size_t{s.weapon_id},w);
        word(b,p+0xb,pattern|(pattern<<3)|(pattern<<6)|(pattern<<9)|(pattern<<12));
        b[p+0xf]=10;b[p+0xd]=20;b[p+0xe]=30;b[p+0x10]=40;b[p+0xa]=50;b[p+0x11]=60;
        b[u+0x11]=6;b[u+0x12]=255;word(b,u+0x16,s.weapon_id);
        b[w+5]=30;b[w+6]=110;word(b,p+7,3<<3);word(b,u+8,4<<3);word(b,w+10,5<<3);
        word(b,u+4,0x10);
    }
    b[0x1b98+7]=65;b[0x1cc9+5]=80;word(b,0x1c5e + 2,100);
    for(const auto c:tile_candidates) {b[0x1e1b+2*c]=90;b[0x1e1c+2*c]=80;}
    return b;
}
void hash_tests() {
    for(const auto& pair:std::array<std::pair<std::string,std::string>,4>{{
        {"","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
        {"abc","ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"},
        {"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq","248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"},
        {std::string(1000000,'a'),"cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"}}}) {
        check(sha256(std::vector<std::uint8_t>(pair.first.begin(),pair.first.end()))==pair.second);
    }
}
void parser_tests() {
    auto b=synthetic();const auto initial=b;detail::Reader r(b);
    check(r.span(0,0)==nullptr);check(r.span(b.size(),0)==nullptr);
    rejects([&]{r.span(std::numeric_limits<std::size_t>::max(),0);});
    check(r.u16(0x20000+2*161)==0x8400);check(r.record('p',161)==r.record('p',169));
    rejects([&]{r.u8(b.size());});rejects([&]{r.u16(b.size()-1);});
    rejects([&]{r.span(std::numeric_limits<std::size_t>::max(),1);});
    rejects([&]{r.span(1,std::numeric_limits<std::size_t>::max());});
    rejects([&]{r.record('x',1);});rejects([&]{r.record('p',192);});
    rejects([&]{r.record('u',0);});rejects([&]{r.record('u',208);});
    rejects([&]{r.record('w',368);});rejects([&]{r.record('p',std::numeric_limits<unsigned>::max());});
    word(b,0x20000,0x7fff);rejects([&]{r.record('p',0);});b=initial;
    pointer(b,0x20000+2*169,0x20600);rejects([&]{detail::derive_actor(r,selections[0]);});b=initial;
    word(b,0x25100+0x16,0);rejects([&]{detail::derive_actor(r,selections[0]);});b=initial;
    word(b,0x25100+0x18,51);rejects([&]{detail::derive_actor(r,selections[0]);});b=initial;
    word(b,0x25100+0x16,0x8000|51);rejects([&]{detail::derive_actor(r,selections[0]);});b=initial;
    for(unsigned i=0;i<24;++i)word(b,0x25100+0x16+2*i,51);
    rejects([&]{detail::derive_actor(r,selections[0]);});b=initial;
    for(const auto level:{0U,100U,std::numeric_limits<unsigned>::max()}) {
        auto s=selections[0];s.level=level;rejects([&]{detail::derive_actor(r,s);});
    }
    auto s=selections[0];s.morale=201;rejects([&]{detail::derive_actor(r,s);});
    for(const auto c:tile_candidates) for(const auto field:{0U,1U}) {
        b[0x1e1b+2*c+field]=89;rejects([&]{detail::consensus(r);});b=initial;
        b[0x1e1b+2*c+field]=101;rejects([&]{detail::consensus(r);});b=initial;
    }
    word(b,0x1c5e + 2,99);rejects([&]{detail::derive_unpinned(b);});b=initial;
    b[0x1b98+7]=101;rejects([&]{detail::derive_unpinned(b);});b=initial;
    b[0x1cc9+5]=101;rejects([&]{detail::derive_unpinned(b);});b=initial;
    rejects([&]{verify(b);});b.pop_back();rejects([&]{verify(b);});
    // Reader retains borrowed vector lifetime, not stale data pointers.
    b.resize(4);rejects([&]{r.record('p',161);});
}
void chain_tests() {
    for(unsigned pattern=0;pattern<8;++pattern) {
        auto b=synthetic(pattern);const auto before=b;const detail::Reader r(b);
        for(unsigned level=1;level<=99;++level) {
            auto selected=selections[0];selected.level=level;
            const auto actor=detail::derive_actor(r,selected);
            const std::array<unsigned,5> got{{actor.grown.pilot.piloting,actor.grown.pilot.accuracy,
                actor.grown.pilot.attack,actor.grown.pilot.reaction,actor.grown.sp}};
            const std::array<unsigned,5> bases{{20,30,10,40,60}};
            for(unsigned group=0;group<5;++group) {
                auto expected=bases[group];
                for(unsigned n=0;n<level;++n)expected=std::min(255U,expected+increment(group,pattern,n));
                check(got[group]==expected);
            }
            check(actor.grown.pilot.intuition==50);check(actor.unit.armor_raw==6 && actor.unit.limit==255);
            check(actor.joint_percent==65 && actor.weapon_percent==80 && actor.size_percent==100);
            check(actor.weapon.power_tens==30 && actor.weapon.accuracy_unsigned==110);
        }
        const auto result=detail::derive_unpinned(b);
        check(result.tile.hit==90 && result.tile.damage==80);
        for(std::size_t i=0;i<2;++i) {
            const auto& a=result.actors[i];const auto& d=result.actors[1-i];
            const auto& p=result.exchanges[i].prepared;const auto& core=result.exchanges[i].core;
            const std::array<unsigned,14> actual{{p.pilot_attack_scaled,p.weapon_base_power,p.weapon_terrain_percent,
                p.attack_terrain_percent,p.attack_morale,p.defense_value,p.defense_terrain_percent,p.defense_morale,
                p.tile_damage_percent,p.weapon_accuracy,p.attacker_accuracy,p.defender_evasion,p.size_percent,p.tile_hit_percent}};
            const auto defense=60+d.grown.pilot.piloting+d.grown.pilot.reaction;
            const auto accuracy=a.grown.pilot.accuracy+50;
            const auto evasion=d.grown.pilot.piloting+d.grown.pilot.reaction+50;
            const std::array<unsigned,14> expected{{a.grown.pilot.attack*10,300,80,65,100,defense,65,100,80,110,accuracy,evasion,100,90}};
            for(std::size_t f=0;f<actual.size();++f)check(actual[f]==expected[f]);
            const auto attack=(a.grown.pilot.attack*10+240)*6500;
            const auto def=defense*6500;
            check(core.damage_core==((attack>def?attack-def:0)/10000)*80/100);
            check(core.hit_core==(110+accuracy>evasion?(110+accuracy-evasion)*90/100:0));
        }
        check(b==before);
    }
}
}
int main() {
    try {hash_tests();parser_tests();chain_tests();std::cout<<"PASS "<<checks<<" synthetic fixed-exchange checks; no private input required\n";}
    catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 1;}
}
