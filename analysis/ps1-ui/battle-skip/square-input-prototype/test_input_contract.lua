-- SPDX-License-Identifier: MIT
-- Exact host contract tests. Synthetic contexts only, never guest input.
return function(M)
 local cases=0
 local function test(name,f)local ok,e=pcall(f);assert(ok,name..': '..tostring(e));cases=cases+1 end
 local function context()
  return {parameter=0x80011d56,opcode=0x51,sub=1,mode=0,menu=11,row=0,choice=0,identity=true,depth=6,stack={1,2,3,4,5,0x800173b1},raw={0,0,0},mapped={0,0,0},synthetic=0}
 end
 local function square(c,release)c.raw={0x80,0x80,release or 0};c.mapped={0x80,0x80,release or 0}end
 local function admitted()
  local s=M.new();s:restore();local c=context();s:prompt(c);square(c);s:prompt(c);assert(s:admit(c,7));return s,c
 end
 local function routed()
  local s,c=admitted();s:vm_return(0x80011d56,0x51,0x5002,c,7);c.parameter=0x80011d5f;s:dispatch(c);s:vm_return(c.parameter,0x51,0x5001,c,7);c.parameter=0x80011dfc;s:dispatch(c);assert(s.phase=='await_animation');return s,c
 end
 local function atadapter()
  local s,c=routed();c.parameter=0x80011e5d;c.opcode=6;s:dispatch(c);assert(s.phase=='animation_armed');c.parameter=0x8001845f;c.opcode=0x70;c.depth=7;c.stack[7]=0x80011e61;return s,c
 end
 test('one acceptance and one consume',function()local s,c=atadapter();assert(s:consume(c,true));assert(not s:consume(c,true));s:complete();assert(s:empty()and s.accepted==1 and s.consumed==1 and s.completed==1)end)
 test('preheld not admitted',function()local s=M.new();s:restore();local c=context();square(c);s:prompt(c);assert(not s.armed and not s:admit(c,1))end)
 test('repeat not fresh',function()local s=M.new();s:restore();local c=context();s:prompt(c);square(c,0x80);assert(not s:admit(c,1))end)
 test('synthetic before clear rejects',function()local s=M.new();s:restore();local c=context();s:prompt(c);square(c);c.synthetic=0x20;assert(not s:admit(c,1))end)
 test('normal circle untouched',function()local s=M.new();s:restore();local c=context();s:prompt(c);c.raw={0x20,0x20,0};c.mapped={0x20,0x20,0};assert(not s:admit(c,1));c.parameter=0x80011d5f;s:dispatch(c);assert(s:empty()and s.accepted==0)end)
 test('all other single-button chords reject',function()for n=0,15 do local b=2^n;if b~=0x80 then local s=M.new();s:restore();local c=context();s:prompt(c);c.raw={0x80+b,0x80+b,0};c.mapped={0x80+b,0x80+b,0};assert(not s:admit(c,1))end end end)
 test('identity changed during wait',function()local s,c=routed();c.identity=false;s:dispatch(c);assert(s:empty())end)
 test('identity changed at consume',function()local s,c=atadapter();c.identity=false;assert(not s:consume(c,true)and s:empty())end)
 test('input call token mismatch',function()local s,c=admitted();s:vm_return(c.parameter,c.opcode,0x5002,c,8);assert(s:empty())end)
 test('semantic choice mismatch',function()local s,c=admitted();s:vm_return(c.parameter,c.opcode,0x5002,c,7);c.parameter=0x80011d5f;c.choice=1;s:vm_return(c.parameter,c.opcode,0x5001,c,7);assert(s:empty())end)
 test('cancel clears',function()local s,c=admitted();s:vm_return(c.parameter,c.opcode,0x5004,c,7);assert(s:empty())end)
 test('normal menu close preserves',function()local s,c=routed();c.menu=0;c.row=2;c.choice=5;c.parameter=0x80011e50;c.opcode=0x89;s:dispatch(c);assert(s.phase=='await_animation'and s.request)end)
 test('outer owner mismatch clears',function()local s,c=routed();c.stack[3]=88;s:dispatch(c);assert(s:empty())end)
 test('epoch mismatch clears',function()local s,c=routed();s.epoch=s.epoch+1;s:dispatch(c);assert(s:empty())end)
 test('restore clears pending and active',function()local s,c=atadapter();local e=s.epoch;s:restore();assert(s:empty()and s.epoch==e+1);s,c=atadapter();assert(s:consume(c,true));s:restore();assert(s:empty())end)
 test('unsupported pair falls back',function()local s,c=atadapter();assert(not s:consume(c,false)and s:empty()and s.consumed==0)end)
 test('prompt reentry drops pending',function()local s,c=routed();c=context();square(c);s:prompt(c);assert(s.request==nil and not s.armed and not s:admit(c,9))end)
 test('release then repress arms',function()local s=M.new();s:restore();local c=context();square(c);s:prompt(c);assert(not s:admit(c,1));c=context();s:prompt(c);square(c);s:prompt(c);assert(s:admit(c,2))end)
 return cases
end
