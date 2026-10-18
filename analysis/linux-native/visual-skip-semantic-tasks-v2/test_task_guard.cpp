#include "task_guard.hpp"

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <new>

using namespace srw_tasks_v1;

void* operator new(std::size_t) { std::abort(); }
void* operator new[](std::size_t) { std::abort(); }
void operator delete(void*) noexcept {}
void operator delete[](void*) noexcept {}
void operator delete(void*, std::size_t) noexcept {}
void operator delete[](void*, std::size_t) noexcept {}

namespace {
unsigned cases = 0;
unsigned checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { \
    std::fprintf(stderr, "FAIL %s:%d: %s\n", __func__, __LINE__, #x); std::exit(1); \
} } while (false)

constexpr std::uint32_t common = 0x8015E6AC;
void put16(std::uint8_t* p, std::uint16_t n) {
    p[0] = static_cast<std::uint8_t>(n);
    p[1] = static_cast<std::uint8_t>(n >> 8);
}
void put32(std::uint8_t* p, std::uint32_t n) {
    for (unsigned i = 0; i != 4; ++i) p[i] = static_cast<std::uint8_t>(n >> (i * 8));
}

struct Fixture {
    std::array<std::uint8_t, 4> mode{};
    std::array<std::uint8_t, 1033> manager{};
    std::array<std::uint8_t, 2560> records{};
    mutable unsigned reads{};
    unsigned fail_read{};

    Fixture() {
        put32(mode.data(), 4);
        put16(manager.data() + 2, 64);
        put16(manager.data() + 4, 96);
        put16(manager.data() + 6, 1024);
        put16(manager.data() + 8, 4096);
        put32(manager.data() + 16, 0x8018201C);
        put32(manager.data() + 20, 0x8017373C);
        put32(manager.data() + 24, 0x8017283C);
        put32(manager.data() + 28, 0x8017E81C);
        put32(manager.data() + 32, 0x801666AC);
        put16(manager.data() + 58, 96);
        for (std::size_t i = 0; i != 32; ++i) {
            put16(manager.data() + 90 + 2 * i, 0xFFFF);
            put16(manager.data() + 218 + 2 * i, 0xFFFF);
            manager[520 + 16 * i + 1] = 0xFF;
            manager[520 + 16 * i + 2] = 0xC5; // Empty-slot stale payload is ignored.
        }
        record(5)[26]=1;record(6)[26]=1;record(7)[26]=4;
        put32(record(1), 1);
        put32(record(4), 1);
    }

    std::uint8_t* record(std::size_t id) { return records.data() + 40 * id; }
    std::uint8_t* pending(std::size_t slot, std::uint8_t id) {
        auto* p = manager.data() + 520 + 16 * slot;
        p[0] = 0;
        p[1] = id;
        p[2] = 0;
        p[3] = static_cast<std::uint8_t>(id == 7 ? 4 : 1);
        put32(p + 4, common + (id == 5 ? 0x509u : 0x272u));
        put16(p + 12, static_cast<std::uint16_t>(id == 5 ? 0xA053 : 0xAE51));
        ++manager[1032];
        return p;
    }
    void interval(bool halfwords, std::size_t id, std::uint16_t begin, std::uint16_t count) {
        put16(manager.data() + (halfwords ? 218 : 90) + 2 * id, begin);
        put16(manager.data() + (halfwords ? 282 : 154) + 2 * id, count);
    }
    void total(bool halfwords, std::uint16_t value) { put16(manager.data() + (halfwords ? 58 : 56), value); }

    static bool read(const void* context, std::uint32_t address, std::uint8_t* destination,
                     std::size_t size) {
        const auto& f = *static_cast<const Fixture*>(context);
        if (++f.reads == f.fail_read) return false;
        if (address == 0x80155800 && size == f.mode.size()) {
            std::copy(f.mode.begin(), f.mode.end(), destination);
            return true;
        }
        if (address == 0x80153350 && size == f.manager.size()) {
            std::copy(f.manager.begin(), f.manager.end(), destination);
            return true;
        }
        if (address == 0x8018201C && size == f.records.size()) {
            std::copy(f.records.begin(), f.records.end(), destination);
            return true;
        }
        return false;
    }

    Result run() const {
        ++cases;
        const auto old_mode = mode;
        const auto old_manager = manager;
        const auto old_records = records;
        const auto result = qualify_entry({this, read});
        CHECK(mode == old_mode && manager == old_manager && records == old_records);
        return result;
    }
};

void baseline_and_read_errors() {
    Fixture good;
    CHECK(good.run());
    CHECK(good.reads == 3);
    CHECK(qualify_entry({}).reason == Reject::unreadable);
    for (unsigned call = 1; call != 4; ++call) {
        Fixture f;
        f.fail_read = call;
        CHECK(f.run().reason == Reject::unreadable);
    }
}

void manager_identity() {
    for (std::uint32_t mode : {0u, 0x20u, 0x24u, 0xFFFFFFFFu}) {
        Fixture f;
        put32(f.mode.data(), mode);
        CHECK(f.run().reason == Reject::allocation_mode);
    }
    {
        Fixture f;
        put32(f.mode.data(), 0x104);
        CHECK(f.run());
    }
    for (unsigned which = 0; which != 3; ++which) {
        Fixture f;
        if (which == 0) put16(f.manager.data() + 2, 63);
        if (which == 1) put16(f.manager.data() + 2, 65);
        if (which == 2) put32(f.manager.data() + 16, 0x80182044);
        CHECK(f.run().reason == Reject::task_array);
        CHECK(f.reads == 2);
    }
    Fixture f;
    put32(f.manager.data() + 516, 0x80000000);
    CHECK(f.run().reason == Reject::private_signal);
    for (unsigned which = 0; which != 3; ++which) {
        Fixture changed;
        if (which == 0) put16(changed.manager.data() + 4, 95);
        if (which == 1) put32(changed.manager.data() + 20, 0x8018201C);
        if (which == 2) put32(changed.manager.data() + 24, 0x8017E81C);
        CHECK(changed.run().reason == Reject::setup_buffers);
        CHECK(changed.reads == 2);
    }
}

void every_task_is_scanned() {
    for (std::size_t id = 0; id != 64; ++id) {
        {
            Fixture f;
            put32(f.record(id) + 20, common + 0x272);
            CHECK(f.run().reason == Reject::secondary_stream);
        }
        {
            Fixture f;
            put32(f.record(id), 8);
            CHECK(f.run().reason == Reject::relation);
        }
        {
            Fixture f;
            put32(f.record(id) + 16, common + 0x123);
            CHECK(f.run().reason == Reject::unknown_task);
        }
        if (id != 1 && id != 4 && id != 5 && id != 6 && id != 7) {
            Fixture f;
            put32(f.record(id), 1);
            CHECK(f.run().reason == Reject::unknown_task);
        }
    }
}

void finite_continuations_and_relations() {
    for (const auto offset : {0u, 0x509u, 0x50Du, 0x50Eu, 0x511u, 0x512u}) {
        Fixture f;
        put32(f.record(5), 1);
        put32(f.record(5) + 16, offset ? common + offset : 0);
        CHECK(f.run());
    }
    for (std::size_t id : {6u, 7u}) {
        for (const auto offset : {0u, 0x272u, 0x274u, 0x276u, 0x277u}) {
            Fixture f;
            put32(f.record(id), 1);
            put32(f.record(id) + 16, offset ? common + offset : 0);
            f.record(id)[26] = static_cast<std::uint8_t>(id == 7 ? 4 : 1);
            CHECK(f.run());
        }
    }
    for (std::size_t id : {1u, 4u, 5u, 6u, 7u}) {
        Fixture f;
        put32(f.record(id), 1);
        f.record(id)[26] = 64;
        CHECK(f.run().reason == Reject::relation);
    }
    {
        Fixture f;
        put32(f.record(6) + 16, common + 0x272); // Even inactive nonzero primary has a used relation.
        f.record(6)[26] = 255;
        CHECK(f.run().reason == Reject::relation);
    }
    {
        Fixture f;
        f.record(63)[26] = 255; // Inactive, zero-pointer stale relation is not used.
        CHECK(f.run());
    }
}

void corrected_relation_contract() {
    for(std::size_t id : {5u,6u,7u}) {
        for(bool linked : {false,true}) {
            Fixture f;put32(f.record(id),linked?9u:1u);
            put32(f.record(id)+16,common+(id==5?0x509u:0x272u));
            CHECK(f.run());
            for(auto bad : {0u,2u,63u,64u,255u}) {
                f.record(id)[26]=static_cast<std::uint8_t>(bad);
                CHECK(f.run().reason==Reject::relation);
            }
        }
        for(std::size_t parent : {1u,4u}) {
            Fixture f;put32(f.record(id),9);put32(f.record(parent),9);
            CHECK(f.run().reason==Reject::relation);
        }
        Fixture retired;put32(retired.record(id),0);retired.record(id)[26]=0;
        CHECK(retired.run());
        Fixture terminal;put32(terminal.record(id),9);put32(terminal.record(id)+16,0);
        CHECK(terminal.run());
        for(bool mirrored : {false,true}) {
            Fixture queued;auto* p=queued.pending(0,static_cast<std::uint8_t>(id));
            put16(p+12,static_cast<std::uint16_t>((id==5?0xA053u:0xAE51u)^(mirrored?0x100u:0)));
            CHECK(queued.run());
            p[13]^=2;CHECK(queued.run().reason==Reject::pending_task);
        }
    }
}

void pending_work() {
    for (const auto id : std::array<std::uint8_t, 3>{5, 6, 7}) {
        for (std::size_t slot : {0u, 31u}) {
            Fixture f;
            f.pending(slot, id);
            CHECK(f.run());
        }
    }
    {
        Fixture f;
        f.pending(0, 5); f.pending(9, 6); f.pending(31, 7);
        CHECK(f.run());
    }
    for (const auto id : std::array<std::uint8_t, 7>{0, 1, 4, 8, 32, 64, 254}) {
        Fixture f;
        f.pending(31, id);
        CHECK(f.run().reason == Reject::pending_task);
    }
    for (unsigned field = 0; field != 6; ++field) {
        Fixture f;
        auto* item = f.pending(0, 5);
        if (field == 0) item[0] = 1;
        if (field == 1) item[2] = 1;
        if (field == 2) item[3] = 0;
        if (field == 3) put32(item + 4, common + 0x50D);
        if (field == 4) put16(item + 12, 0xAE11);
        if (field == 5) put16(item + 12, 0xA013); // Raw script flags omit the required handler transform.
        CHECK(f.run().reason == Reject::pending_task);
    }
    {
        Fixture f;
        auto* item = f.pending(0, 7);
        item[3] = 0;
        CHECK(f.run().reason == Reject::pending_task);
    }
    for (const auto count : std::array<std::uint8_t, 4>{0, 2, 32, 255}) {
        Fixture f;
        f.pending(0, 5);
        f.manager[1032] = count;
        CHECK(f.run().reason == Reject::pending_count);
    }
    {
        Fixture f;
        f.pending(0, 5); f.pending(31, 5);
        CHECK(f.run().reason == Reject::pending_duplicate);
    }
    for (bool active : {false, true}) {
        Fixture f;
        f.pending(0, 5);
        if (active) put32(f.record(5), 1);
        else put32(f.record(5) + 16, common + 0x509);
        CHECK(f.run().reason == Reject::pending_replacement);
    }
}

void pool_identities_and_totals() {
    for (unsigned field = 0; field != 4; ++field) {
        Fixture f;
        if (field == 0) put32(f.manager.data() + 28, 0x8018201C);
        if (field == 1) put32(f.manager.data() + 32, 0xA01666AC); // Mirrors are not silently accepted.
        if (field == 2) put16(f.manager.data() + 6, 1023);
        if (field == 3) put16(f.manager.data() + 8, 8192); // Capacity is halfwords, not bytes.
        CHECK(f.run().reason == Reject::pool_identity);
    }
    for (bool pool2 : {false, true}) {
        Fixture f;
        f.total(pool2, static_cast<std::uint16_t>(pool2 ? 4097 : 1025));
        CHECK(f.run().reason == Reject::pool_total);
    }
    Fixture f;
    f.total(true, 95);
    CHECK(f.run().reason == Reject::pool_total);
}

void partition_and_bounds() {
    for (bool pool2 : {false, true}) {
        const auto prefix = static_cast<std::uint16_t>(pool2 ? 96 : 0);
        for (unsigned fault = 0; fault != 7; ++fault) {
            Fixture f;
            f.total(pool2, static_cast<std::uint16_t>(prefix + 20));
            f.interval(pool2, 0, prefix, 10);
            f.interval(pool2, 31, static_cast<std::uint16_t>(prefix + 10), 10);
            if (fault == 0) { CHECK(f.run()); continue; }
            if (fault == 1) f.interval(pool2, 0, 0xFFFF, 10);
            if (fault == 2) f.interval(pool2, 0, prefix, 0);
            if (fault == 3) f.interval(pool2, 0, static_cast<std::uint16_t>(prefix + 21), 1);
            if (fault == 4) f.interval(pool2, 0, prefix, 0xFFFF);
            if (fault == 5) f.interval(pool2, 31, static_cast<std::uint16_t>(prefix + 9), 10);
            if (fault == 6) f.interval(pool2, 31, static_cast<std::uint16_t>(prefix + 11), 9);
            const auto expected = fault == 1 ? Reject::pool_absent_count :
                                  fault <= 4 ? Reject::pool_interval : Reject::pool_overlap_or_gap;
            CHECK(f.run().reason == expected);
        }
        {
            Fixture f;
            const auto capacity = static_cast<std::uint16_t>(pool2 ? 4096 : 1024);
            f.total(pool2, capacity);
            f.interval(pool2, 31, prefix, static_cast<std::uint16_t>(capacity - prefix));
            CHECK(f.run());
        }
        {
            Fixture f;
            f.total(pool2, static_cast<std::uint16_t>(prefix + 30));
            f.interval(pool2, 31, prefix, 10);
            f.interval(pool2, 0, static_cast<std::uint16_t>(prefix + 10), 10);
            f.interval(pool2, 15, static_cast<std::uint16_t>(prefix + 20), 10);
            CHECK(f.run()); // Slot order need not equal memory order.
        }
        {
            Fixture f;
            f.total(pool2, static_cast<std::uint16_t>(prefix + 1));
            CHECK(f.run().reason == Reject::pool_overlap_or_gap);
        }
        {
            Fixture f;
            // All 32 metadata slots, reverse order exercises the full bounded sort.
            const auto size = static_cast<std::uint16_t>(pool2 ? 16 : 1);
            for (std::size_t id = 0; id != 32; ++id)
                f.interval(pool2, id, static_cast<std::uint16_t>(prefix + (31 - id) * size), size);
            f.total(pool2, static_cast<std::uint16_t>(prefix + 32 * size));
            CHECK(f.run());
            CHECK(f.run()); // A repeated query has no persistent state.
        }
    }
    {
        Fixture f;
        f.interval(true, 0, 0, 96);
        CHECK(f.run().reason == Reject::pool_interval); // Reserved default palettes have no slot.
    }
}

void palette_source_extents() {
    for (std::size_t id = 8; id != 12; ++id) {
        for (const auto count : std::array<std::uint16_t, 3>{15, 16, 32}) {
            Fixture f;
            f.interval(true, id, 96, count);
            f.total(true, static_cast<std::uint16_t>(96 + count));
            const auto result = f.run();
            if (count < 16) CHECK(result.reason == Reject::palette_extent);
            else CHECK(result);
        }
    }
}

} // namespace

int main() {
    baseline_and_read_errors();
    manager_identity();
    every_task_is_scanned();
    finite_continuations_and_relations();
    corrected_relation_contract();
    pending_work();
    pool_identities_and_totals();
    partition_and_bounds();
    palette_source_extents();
    std::printf("PASS %u synthetic cases, %u checks; read-only task/pool shape\n", cases, checks);
}
