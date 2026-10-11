-- SPDX-License-Identifier: MIT
local root = assert(os.getenv('PS1_PROBE_ROOT'))
local case = assert(os.getenv('PS1_GTE_CASE'))
local regs = PCSX.getRegisters()
local expected = {}
gte_entry_bp = PCSX.addBreakpoint(0x80012000, 'Exec', 4, 'initialize GTE fixture', function()
    for i=0,31 do regs.CP2D.r[i]=0;regs.CP2C.r[i]=0 end
    regs.CP0.r[12]=0x40000000 -- COP2 enabled, IRQ disabled for deterministic transfer hazard
    regs.GPR.n.t0=0x55
    if case=='rtps' then
        -- Identity 12-bit fixed-point rotation, vector (10,20,100), H=100.
        regs.CP2C.r[0]=0x1000;regs.CP2C.r[2]=0x1000;regs.CP2C.r[4]=0x1000
        regs.CP2C.r[26]=100
        regs.CP2D.r[0]=0x0014000a;regs.CP2D.r[1]=100
        expected={ir0=0,ir1=10,ir2=20,ir3=100,sxy2=0x0014000a,sz3=100,mac0=0,mac1=10,mac2=20,mac3=100,flag=0,v0=0x55,v1=0}
    else
        -- Oriented twice-area for (0,0),(2,0),(0,3), or reverse orientation.
        regs.CP2D.r[12]=0
        regs.CP2D.r[13]=case=='nclip_positive' and 2 or 0x00030000
        regs.CP2D.r[14]=case=='nclip_positive' and 0x00030000 or 2
        local mac=case=='nclip_positive' and 6 or 0xfffffffa
        expected={mac0=mac,flag=0,v0=0x55,v1=mac}
    end
    return false
end)
gte_done_bp = PCSX.addBreakpoint(0x8001201c, 'Exec', 4, 'GTE fixture complete', function()
    local ok,err=pcall(function()
        PCSX.pauseEmulator()
        local actual={ir0=tonumber(regs.CP2D.r[8]),ir1=tonumber(regs.CP2D.r[9]),ir2=tonumber(regs.CP2D.r[10]),ir3=tonumber(regs.CP2D.r[11]),sxy2=tonumber(regs.CP2D.r[14]),sz3=tonumber(regs.CP2D.r[19]),mac0=tonumber(regs.CP2D.r[24]),mac1=tonumber(regs.CP2D.r[25]),mac2=tonumber(regs.CP2D.r[26]),mac3=tonumber(regs.CP2D.r[27]),flag=tonumber(regs.CP2C.r[31]),v0=tonumber(regs.GPR.n.v0),v1=tonumber(regs.GPR.n.v1)}
        local pass=true;for k,v in pairs(expected) do pass=pass and actual[k]==v end
        local function map_json(t)
            local keys={};for k in pairs(t) do keys[#keys+1]=k end;table.sort(keys)
            local parts={};for _,k in ipairs(keys) do parts[#parts+1]=string.format('"%s":%u',k,t[k]) end
            return '{'..table.concat(parts,',')..'}'
        end
        local f=assert(io.open(root..'/evidence/redux-gte-'..case..'.json','w'))
        f:write('{"case":"'..case..'","pass":'..tostring(pass)..',"expected":'..map_json(expected)..',"observed":'..map_json(actual)..'}\n');f:close()
        print('GTE COMPLETE '..case..' pass='..tostring(pass)..' '..map_json(actual))
        PCSX.quit(pass and 0 or 1)
    end)
    if not ok then print('GTE ERROR '..tostring(err));PCSX.quit(2) end
    return false
end)
PCSX.resumeEmulator()
