// SPDX-License-Identifier: MIT
// Synthetic gate tests only. No ROM, game executable, or recorded live operands.
#include "trial_gate.hpp"
#include <array>
#include <cstdint>
#include <cstring>
#include <functional>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using srw_trial::Outcome;
using Prepared = srw3::sfc_reference::PreparedCoreInput;
constexpr unsigned ram_bytes = 0x200000U;
constexpr unsigned sentinel = 0xa5c39e17U;
constexpr std::array<unsigned, 2> slots{{62, 7}}, rows{{22, 9}}, ws{{1, 2}}, hp{{800, 900}};
constexpr std::array<unsigned, 4> descriptors{{0x8015a428U, 0x801557c0U, 0x8015d948U, 0x80156278U}};
unsigned cases = 0;

void require(bool ok, const std::string& message) {
    if (!ok) throw std::runtime_error(message);
}
struct Addresses {
    unsigned sp = 0x801f0000U;
    unsigned units = 0x80010000U;
    unsigned robots = 0x80020000U;
    unsigned pilots = 0x80030000U;
    unsigned tiles = 0x80040000U;
    unsigned state = 0x80050000U;
};
struct Fixture {
    std::vector<unsigned char> ram = std::vector<unsigned char>(ram_bytes, 0);
    std::array<unsigned, 32> regs{};
    fixed_exchange::Result source{};
    unsigned direction;
    Addresses addresses;
    unsigned byte_count = ram_bytes;
    bool null_ram = false;
    bool null_regs = false;

    void put(unsigned address, unsigned value, unsigned count = 1) {
        const unsigned p = address & 0x1fffffffU;
        require(count <= 4 && p <= ram_bytes - count, "bad test fixture write");
        for (unsigned k = 0; k < count; ++k)
            ram[p + k] = static_cast<unsigned char>((value >> (8 * k)) & 0xffU);
    }
    unsigned unit(unsigned a) const { return addresses.units + 16 * slots[a]; }
    unsigned robot(unsigned a) const { return addresses.robots + 30 * rows[a]; }
    unsigned pilot(unsigned a) const { return addresses.pilots + 12 * rows[a]; }
    unsigned weapon() const { return addresses.sp + 0x10 + 20 * ws[direction]; }
    unsigned target_record() const { return direction == 0 ? 0x8013c110U : 0x8013c108U; }

    explicit Fixture(unsigned dir, Addresses locations = {}) : direction(dir), addresses(locations) {
        const unsigned sp = addresses.sp;
        regs[29] = sp;
        regs[30] = slots[dir];
        regs[21] = slots[1 - dir];
        regs[20] = ws[dir];
        regs[18] = 0x51eb851fU;
        regs[19] = weapon();
        regs[16] = 100;
        regs[23] = 100;
        put(sp + 0x404, 0x80095284U, 4);
        put(0x8013bd28U, addresses.units, 4);
        put(0x8013bd34U, addresses.robots, 4);
        put(0x8013bd38U, addresses.pilots, 4);
        put(0x80150cf0U, addresses.tiles, 4);
        const unsigned words[2] = {0x2b161303U, 0x0f091403U};
        const unsigned ids[2] = {224, 211}, pids[2] = {322, 170}, levels[2] = {4, 2}, en[2] = {91, 80};
        for (unsigned a = 0; a < 2; ++a) {
            put(0x8013bffcU + a, slots[a]);
            put(0x8013c0acU + a, ws[a]);
            put(unit(a), words[a], 4);
            put(unit(a) + 8, 65535, 4);
            put(robot(a), ids[a], 2);
            put(robot(a) + 16, rows[a]);
            put(robot(a) + 22, hp[a], 2);
            put(robot(a) + 24, en[a], 2);
            put(robot(a) + 7 + ws[a] / 2, a == 0 ? 3U : 0U);
            put(pilot(a), pids[a], 2);
            put(pilot(a) + 2, levels[a]);
            put(pilot(a) + 9, 100);
            put(addresses.tiles + 64 * (a == 0 ? 19U : 20U) + 3, 24);
        }
        put(0x80150391U, 9);
        put(0x8013bd3cU, addresses.state, 4);
        put(addresses.state + 0x10a + 0x12 * 7 + 1, 8);
        for (unsigned k = 0; k < descriptors.size(); ++k)
            put(0x80052818U + 4 * k, descriptors[k], 4);
        put(sp + 0x3ec, target_record(), 4);
        put(target_record(), dir == 0 ? 3U : 2U, 2);
        put(sp + 0x3d8, 0);
        put(sp + 0x5d0, 255);
        put(weapon() + 0x2c, dir == 0 ? 825U : 784U, 2);
        put(sp + 0x3d0, 120);
        put(sp + 0x3d1, 120);
        put(sp + 0x379, 100);
        put(sp + 0x3a9, 100);
        put(weapon() + 0x30, dir == 0 ? 500U : 420U, 2);
        put(weapon() + 0x32, dir << 8, 2);
        put(sp + 0x37e + dir, dir == 0 ? 76U : 84U);
        put(sp + 0x1de, dir == 0 ? 100U : 80U, 2);
        put(sp + 0x26, hp[dir], 2);
        put(sp + 0x2a, hp[dir], 2);
        put(sp + 0x1d6, hp[1 - dir], 2);
        put(sp + 0x1da, hp[1 - dir], 2);
        // Unrelated, hand-picked arithmetic. Morale is deliberately replaced by
        // the checked frame's 100/100; no live core result is embedded here.
        source.exchanges[0].prepared = {140, 250, 80, 90, 177, 110, 90, 155, 80, 20, 200, 60, 100, 80};
        source.exchanges[1].prepared = {190, 310, 70, 80, 0, 170, 80, 0, 90, 40, 220, 90, 120, 90};
        source.exchanges[0].core = {9999, 254};
        source.exchanges[1].core = {8888, 253};
    }
};

unsigned evaluated_damage(const Fixture& f) {
    Prepared in = f.source.exchanges[f.direction].prepared;
    in.attack_morale = 100;
    in.defense_morale = 100;
    srw3::sfc_reference::CoreResult result{sentinel, sentinel};
    require(srw3::sfc_reference::evaluate_prepared_core(in, result) == srw3::sfc_reference::Error::none,
            "synthetic arithmetic must be valid");
    return result.damage_core;
}

void run(const std::string& name, const Fixture& f, Outcome expected, unsigned expected_damage = 0) {
    const auto ram_before = f.ram;
    const auto regs_before = f.regs;
    std::array<unsigned char, sizeof(f.source)> source_before{};
    std::memcpy(source_before.data(), &f.source, sizeof(f.source));
    unsigned output = sentinel;
    const Outcome actual = srw_trial::compute(f.null_ram ? nullptr : f.ram.data(), f.byte_count,
        f.null_regs ? nullptr : f.regs.data(), f.source, output);
    require(actual == expected, name + ": wrong outcome");
    require(output == (expected == Outcome::applied ? expected_damage : sentinel), name + ": wrong output or failure changed output");
    require(f.ram == ram_before, name + ": RAM changed");
    require(f.regs == regs_before, name + ": registers changed");
    require(std::memcmp(&f.source, source_before.data(), sizeof(f.source)) == 0, name + ": source changed");
    ++cases;
}

void per_direction(unsigned dir) {
    const Fixture baseline(dir);
    const std::string prefix = dir == 0 ? "enemy/" : "GM/";
    const unsigned expected = evaluated_damage(baseline);
    require(expected == (dir == 0 ? 165U : 170U), "independent synthetic arithmetic expectation");
    run(prefix + "valid", baseline, Outcome::applied, expected);
    run(prefix + "repeat", baseline, Outcome::applied, expected);
    auto reject = [&](const std::string& name, const std::function<void(Fixture&)>& mutate) {
        Fixture f = baseline;
        mutate(f);
        run(prefix + name, f, Outcome::rejected);
    };
    auto accept = [&](const std::string& name, const std::function<void(Fixture&)>& mutate) {
        Fixture f = baseline;
        mutate(f);
        run(prefix + name, f, Outcome::applied, evaluated_damage(f));
    };
    auto reject_byte = [&](const std::string& name, unsigned address, unsigned value) {
        reject(name, [=](Fixture& f) { f.put(address, value); });
    };
    auto reject_half = [&](const std::string& name, unsigned address, unsigned value) {
        reject(name, [=](Fixture& f) { f.put(address, value, 2); });
    };
    auto reject_word = [&](const std::string& name, unsigned address, unsigned value) {
        reject(name, [=](Fixture& f) { f.put(address, value, 4); });
    };
    const unsigned sp = baseline.addresses.sp;
    reject("null RAM", [](Fixture& f) { f.null_ram = true; });
    reject("null registers", [](Fixture& f) { f.null_regs = true; });
    for (const unsigned count : {0U, ram_bytes - 1, ram_bytes + 1, std::numeric_limits<unsigned>::max()})
        reject("RAM size " + std::to_string(count), [=](Fixture& f) { f.byte_count = count; });
    for (const unsigned stack : {0U, 0x7ffffffcU, 0x801ffa30U, 0xffffffffU, sp + 1, sp + 2, sp + 3})
        reject("stack range/alignment " + std::to_string(stack), [=](Fixture& f) { f.regs[29] = stack; });
    for (const unsigned reg : {30U, 21U, 20U})
        reject("direction register " + std::to_string(reg), [=](Fixture& f) { ++f.regs[reg]; });
    reject("opposite incomplete direction", [=](Fixture& f) { f.regs[30] = slots[1 - dir]; f.regs[21] = slots[dir]; });

    // The prediction return precedes every battle-state/source guard.
    for (const unsigned return_address : {0U, 0x80095280U, 0x80095288U, 0xffffffffU}) {
        Fixture f = baseline;
        f.put(sp + 0x404, return_address, 4);
        f.regs[30] = 999;
        f.put(0x8013bd28U, 0xffffffffU, 4);
        f.source.exchanges[dir].prepared.weapon_base_power = 0xffffffffU;
        run(prefix + "prediction " + std::to_string(return_address), f, Outcome::prediction);
    }
    const unsigned pointers[] = {0x8013bd28U, 0x8013bd34U, 0x8013bd38U, 0x80150cf0U, 0x8013bd3cU};
    for (unsigned k = 0; k < 5; ++k) {
        const unsigned upper = k < 3 ? 0x801ff000U : 0x801fe000U;
        for (const unsigned pointer : {0U, 0x7fffffffU, upper + 1, 0xffffffffU})
            reject_word("base pointer " + std::to_string(k) + "/" + std::to_string(pointer), pointers[k], pointer);
    }
    for (unsigned a = 0; a < 2; ++a) {
        const std::string actor = "actor " + std::to_string(a) + "/";
        reject_byte(actor + "slot", 0x8013bffcU + a, slots[a] + 1);
        reject_byte(actor + "weapon slot", 0x8013c0acU + a, ws[a] + 1);
        for (unsigned b = 0; b < 4; ++b)
            reject_byte(actor + "unit word byte " + std::to_string(b), baseline.unit(a) + b, 0xff);
        reject_word(actor + "unit marker", baseline.unit(a) + 8, 65534);
        reject_byte(actor + "unit active flag", baseline.unit(a) + 4, 1);
        reject_half(actor + "robot ID", baseline.robot(a), 0);
        reject_byte(actor + "robot row", baseline.robot(a) + 16, 0);
        reject_half(actor + "pilot ID", baseline.pilot(a), 0);
        reject_byte(actor + "pilot level", baseline.pilot(a) + 2, 0);
        reject_byte(actor + "pilot morale", baseline.pilot(a) + 9, 99);
        for (unsigned bit = 9; bit < 16; ++bit)
            reject_half(actor + "robot flags word 2 bit " + std::to_string(bit), baseline.robot(a) + 2, 1U << bit);
        for (unsigned bit = 0; bit < 16; ++bit)
            reject_half(actor + "robot flags word 4 bit " + std::to_string(bit), baseline.robot(a) + 4, 1U << bit);
        reject_byte(actor + "robot word 6 low bit", baseline.robot(a) + 6, 1);
        for (unsigned k = 0; k < 4; ++k)
            reject_byte(actor + "status byte " + std::to_string(k), baseline.robot(a) + 18 + k, 1);
        reject_half(actor + "HP", baseline.robot(a) + 22, hp[a] - 1);
        reject_half(actor + "EN", baseline.robot(a) + 24, 0);
        reject_byte(actor + "weapon stage", baseline.robot(a) + 7 + ws[a] / 2, a == 0 ? 2U : 0x10U);
        reject_byte(actor + "tile", baseline.addresses.tiles + 64 * (a == 0 ? 19U : 20U) + 3, 23);
        accept(actor + "unselected stage nibble ignored", [=](Fixture& f) {
            f.put(f.robot(a) + 7 + ws[a] / 2, a == 0 ? 0xf3U : 0x0fU);
        });
    }
    reject_byte("map low nibble", 0x80150391U, 8);
    accept("map upper nibble ignored", [](Fixture& f) { f.put(0x80150391U, 0xf9); });
    reject_byte("fixed state", baseline.addresses.state + 0x10a + 0x12 * 7 + 1, 7);
    for (unsigned k = 0; k < descriptors.size(); ++k) {
        reject_word("descriptor pointer " + std::to_string(k), 0x80052818U + 4 * k, descriptors[k] + 4);
        for (unsigned off = 0x16; off <= 0x1a; ++off)
            reject_byte("descriptor status " + std::to_string(k) + "/" + std::to_string(off), descriptors[k] + off, 1);
    }
    reject_word("result pointer", sp + 0x3ec, dir == 0 ? 0x8013c108U : 0x8013c110U);
    reject_word("unsafe result pointer short circuits", sp + 0x3ec, 0xffffffffU);
    reject_half("result flags", baseline.target_record(), dir == 0 ? 2U : 3U);
    reject("s2 magic", [](Fixture& f) { ++f.regs[18]; });
    reject_byte("tail frame flag", sp + 0x3d8, 1);
    reject_byte("tail frame sentinel", sp + 0x5d0, 254);
    reject("weapon pointer", [](Fixture& f) { f.regs[19] += 4; });
    reject("unsafe weapon pointer short circuits", [](Fixture& f) { f.regs[19] = 0xffffffffU; });
    reject_half("weapon ID", baseline.weapon() + 0x2c, 0);
    reject("s0 checked value", [](Fixture& f) { f.regs[16] = 99; });
    reject("s7 checked value", [](Fixture& f) { f.regs[23] = 99; });
    reject_byte("frame attacker level/stat", sp + 0x3d0, 119);
    reject_byte("frame defender level/stat", sp + 0x3d1, 119);
    reject_byte("frame attack morale", sp + 0x379, 99);
    reject_byte("frame defense morale", sp + 0x3a9, 99);
    reject_half("PS1 base weapon power", baseline.weapon() + 0x30, 0);
    reject_half("weapon selector", baseline.weapon() + 0x32, (1 - dir) << 8);
    reject_byte("selected frame accuracy/stat", sp + 0x37e + dir, 0);
    reject_half("frame terrain/stat", sp + 0x1de, 0);
    for (const unsigned off : {0x26U, 0x2aU, 0x1d6U, 0x1daU})
        reject_half("frame HP " + std::to_string(off), sp + off, 1);
    reject("blocked weapon/defender flags", [=](Fixture& f) {
        f.put(f.weapon() + 0x32, (dir << 8) | 0x200U, 2);
        f.put(sp + 0x364, 0x20, 4);
    });
    for (const unsigned wt : {2U, 255U})
        reject("blocked weapon type " + std::to_string(wt), [=](Fixture& f) {
            f.put(f.weapon() + 0x3e, wt);
            f.put(sp + 0x364, 0x80, 4);
        });
    accept("weapon flag alone permitted", [=](Fixture& f) { f.put(f.weapon() + 0x32, (dir << 8) | 0x200U, 2); });
    accept("defender flag alone permitted", [=](Fixture& f) { f.put(sp + 0x364, 0x20, 4); });
    accept("weapon type alone permitted", [](Fixture& f) { f.put(f.weapon() + 0x3e, 2); });
    for (const unsigned wt : {0U, 1U})
        accept("weapon type below threshold " + std::to_string(wt), [=](Fixture& f) {
            f.put(f.weapon() + 0x3e, wt);
            f.put(sp + 0x364, 0x80, 4);
        });

    struct InvalidField {const char* name; std::uint32_t Prepared::*field; unsigned value;};
    const InvalidField invalid[] = {
        {"pilot attack", &Prepared::pilot_attack_scaled, 2551},
        {"base power", &Prepared::weapon_base_power, 2551},
        {"weapon terrain", &Prepared::weapon_terrain_percent, 101},
        {"attack terrain", &Prepared::attack_terrain_percent, 101},
        {"defense", &Prepared::defense_value, 3061},
        {"defense terrain", &Prepared::defense_terrain_percent, 101},
        {"tile damage", &Prepared::tile_damage_percent, 101},
        {"weapon accuracy", &Prepared::weapon_accuracy, 256},
        {"attacker accuracy", &Prepared::attacker_accuracy, 511},
        {"defender evasion", &Prepared::defender_evasion, 766},
        {"size", &Prepared::size_percent, 141},
        {"tile hit", &Prepared::tile_hit_percent, 101},
    };
    for (const auto& field : invalid)
        reject(std::string("invalid core input/") + field.name, [=](Fixture& f) {
            f.source.exchanges[dir].prepared.*(field.field) = field.value;
        });
    accept("source morale replaced by frame", [=](Fixture& f) {
        f.source.exchanges[dir].prepared.attack_morale = 0xffffffffU;
        f.source.exchanges[dir].prepared.defense_morale = 0xffffffffU;
    });
    accept("unselected source ignored", [=](Fixture& f) {
        f.source.exchanges[1 - dir].prepared.weapon_base_power = 0xffffffffU;
        f.source.exchanges[dir].core.damage_core = 0xffffffffU;
    });
    accept("s1 incoming tail input not part of gate", [](Fixture& f) { f.regs[17] = 0xffffffffU; });
    for (const unsigned damage : {0U, 9U, 10U, hp[1 - dir] - 1, hp[1 - dir], hp[1 - dir] + 1}) {
        Fixture f = baseline;
        auto& in = f.source.exchanges[dir].prepared;
        in.pilot_attack_scaled = 0;
        in.weapon_base_power = damage;
        in.weapon_terrain_percent = 100;
        in.attack_terrain_percent = 100;
        in.defense_value = 0;
        in.tile_damage_percent = 100;
        require(evaluated_damage(f) == damage, "damage boundary fixture");
        const bool applies = damage >= 10 && damage < hp[1 - dir];
        run(prefix + "damage boundary " + std::to_string(damage), f,
            applies ? Outcome::applied : Outcome::rejected, applies ? damage : 0);
    }
    // Inclusive allowed base-address endpoints. Fixture locations remain disjoint.
    for (unsigned index = 0; index < 6; ++index) {
        Addresses a;
        switch (index) {
            case 0: a.sp = 0x801ffa2cU; break;
            case 1: a.units = 0x801ff000U; break;
            case 2: a.robots = 0x801ff000U; break;
            case 3: a.pilots = 0x801ff000U; break;
            case 4: a.tiles = 0x801fe000U; break;
            default: a.state = 0x801fe000U; break;
        }
        const Fixture f(dir, a);
        run(prefix + "upper address endpoint " + std::to_string(index), f, Outcome::applied, evaluated_damage(f));
    }
    for (unsigned index = 0; index < 6; ++index) {
        Addresses a;
        switch (index) {
            case 0: a.sp = 0x80000000U; break;
            case 1: a.units = 0x80000000U; break;
            case 2: a.robots = 0x80000000U; break;
            case 3: a.pilots = 0x80000000U; break;
            case 4: a.tiles = 0x80000000U; break;
            default: a.state = 0x80000000U; break;
        }
        const Fixture f(dir, a);
        run(prefix + "lower address endpoint " + std::to_string(index), f, Outcome::applied, evaluated_damage(f));
    }
    for (const unsigned actual_stack : {0x801ff1c0U, 0x801ffa28U}) {
        Addresses a;
        a.sp = actual_stack;
        const Fixture f(dir, a);
        run(prefix + "runtime/near-limit stack " + std::to_string(actual_stack), f,
            Outcome::applied, evaluated_damage(f));
    }
}
} // namespace

int main() {
    try {
        static_assert(sizeof(unsigned) == 4, "gate expects 32-bit unsigned");
        per_direction(0);
        per_direction(1);
        std::cout << "PASS: " << cases << " synthetic trial-gate cases; RAM/register/source immutability checked on every call\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "FAIL after " << cases << " cases: " << e.what() << '\n';
        return 1;
    }
}
