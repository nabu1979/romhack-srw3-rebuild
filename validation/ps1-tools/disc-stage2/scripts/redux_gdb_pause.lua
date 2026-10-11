-- SPDX-License-Identifier: MIT
-- Boot the original fixture through OpenBIOS; pause for read-only GDB inspection.
local root = assert(os.getenv('PS1_GDB_PROBE_ROOT'))
local regs = PCSX.getRegisters()
local memory = PCSX.getMemoryAsFile()
probe_done_bp = PCSX.addBreakpoint(0x8001008c, 'Exec', 4, 'GDB fixture complete', function()
    local ok, err = pcall(function()
        PCSX.pauseEmulator()
        local f = assert(io.open(root .. '/results/gdb-redux-paused.json', 'w'))
        f:write('{"pc":' .. tostring(tonumber(regs.pc)) .. ',"result_words":[')
        for i = 0, 7 do
            if i > 0 then f:write(',') end
            f:write(tostring(tonumber(memory:readU32At(0x80010e00 + i*4))))
        end
        f:write(']}\n'); f:close()
        print('GDB FIXTURE PAUSED at ' .. string.format('%08x',regs.pc))
    end)
    if not ok then print('GDB PAUSE ERROR ' .. tostring(err)); PCSX.quit(2) end
    return false
end)
print(string.format('GDB FIXTURE BREAKPOINT ARMED boot_pc=%08x',regs.pc))
PCSX.resumeEmulator()
