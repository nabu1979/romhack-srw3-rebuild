-- SPDX-License-Identifier: MIT
-- Self-authored fixture only. No retail BIOS or game input.
local ffi = require('ffi')
local root = assert(os.getenv('PS1_PROBE_ROOT'))
local logpath = root .. '/evidence/redux-cpu.json'
local expected = {0x11, 0x22, 0x22, 7, 8, 5, 0x80010078, 0x504f4331}
local writes = {}
local regs = PCSX.getRegisters()
local memory = PCSX.getMemoryAsFile()
probe_write_bp = PCSX.addBreakpoint(0x80010e00, 'Write', 32, 'fixture result writes', function(address, width)
    writes[#writes + 1] = {address = tonumber(address), width = tonumber(width), pc = tonumber(regs.pc)}
end)
probe_done_bp = PCSX.addBreakpoint(0x8001008c, 'Exec', 4, 'fixture complete', function()
    local ok, err = pcall(function()
        PCSX.pauseEmulator()
        local ram = ffi.cast('uint32_t*', ffi.cast('uint8_t*', PCSX.getMemPtr()) + 0x10e00)
        local results = {}
        local pass = true
        for i = 1, #expected do
            results[i] = tonumber(memory:readU32At(0x80010e00 + (i-1)*4))
            pass = pass and results[i] == expected[i]
        end
        local f = assert(io.open(logpath, 'w'))
        f:write('{"scope":"independent PCSX-Redux interpreter, OpenBIOS boot and CLI PS-X EXE load; no hardware test",')
        f:write('"pc":' .. tostring(tonumber(regs.pc)) .. ',"pass":' .. tostring(pass) .. ',"result_words":[')
        for i,v in ipairs(results) do if i>1 then f:write(',') end;f:write(tostring(v)) end
        f:write('],"write_watchpoint_hits":[')
        for i,v in ipairs(writes) do if i>1 then f:write(',') end;f:write(string.format('{"address":%u,"width":%u,"pc":%u}',v.address,v.width,v.pc)) end
        f:write(']}\n');f:close()
        print('FIXTURE COMPLETE pass=' .. tostring(pass) .. ' words=' .. table.concat(results, ','))
        print(string.format('REGS s0=%08x a0=%08x v0=%08x t0=%08x raw=%08x',regs.GPR.n.s0,regs.GPR.n.a0,regs.GPR.n.v0,regs.GPR.n.t0,ram[0]))
        PCSX.quit(pass and 0 or 1)
    end)
    if not ok then print('PROBE ERROR ' .. tostring(err));PCSX.quit(2) end
    return false
end)
print(string.format('FIXTURE WATCHPOINTS ARMED boot_pc=%08x', regs.pc))
PCSX.resumeEmulator()
