-- SPDX-License-Identifier: MIT
-- Positive and negative read-only observer tests. Synthetic tables, no game.
local root=assert(os.getenv('PHASE68_SOURCE'));local M=dofile(root..'/native_observer.lua')
local cases,checks=0,0
local function eq(a,b,msg)checks=checks+1;assert(a==b,(msg or'check')..':'..tostring(a)..'/'..tostring(b))end
local function scenario(mode)
 cases=cases+1
 local bytes,r,hooks,listeners,events,stops={},{},{},{},{},{};local pc=0
 local function put(a,v,n)for i=0,n-1 do bytes[a+i]=math.floor(v/2^(8*i))%256 end end
 local function read(a,n)local v=0;for i=0,n-1 do v=v+(bytes[a+i]or 0)*2^(8*i)end;return v end
 local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
 for _,n in ipairs(names)do r[n]=0 end
 local cfg={natural=true,code_words={},selected_table_spans={},labels={guard=0x8007B8AC,sfc=0x8007B954,fallback=0x8007B998,tail=0x8007BAD0},mapping={[0x8007B598]=0x8007B598,[0x8007BACC]=0x8007BAD0,[0x8007BAE8]=0x8007BAEC,[0x8007BAF4]=0x8007BAF8},initial_resources={['7']={raw_index=9,robot_id=211,hp=575,en=80},['62']={raw_index=22,robot_id=224,hp=443,en=91},['63']={raw_index=21,robot_id=224,hp=800,en=89}}}
 for a=0x8007B598,0x8007BC08,4 do cfg.code_words[a]=0 end
 for _,a in ipairs(M.required_external_pcs)do cfg.code_words[a]=0 end
 for _,a in ipairs({0x80095A64,0x80095C0C,0x80095C4C,0x8007A068,0x8007A0A8})do cfg.code_words[a]=0 end
 cfg.code_words[0x80095758]=41*2^26+19*2^21+18*2^16+4;cfg.code_words[0x8009575C]=41*2^26+19*2^21+18*2^16+2
 for a,w in pairs(cfg.code_words)do put(a,w,4)end
 for _,v in ipairs(M.required_table_ranges)do local row={address=v.address,expected={}};for i=1,v.length do row.expected[i]=0 end;cfg.selected_table_spans[#cfg.selected_table_spans+1]=row end
 for _,v in ipairs({{0x8013BD28,0x8019A218},{0x8013BD34,0x8019AC28},{0x8013BD3C,0x8019B9C0}})do put(v[1],v[2],4)end
 for n,x in pairs(cfg.initial_resources)do put(0x8019A218+16*tonumber(n)+2,x.raw_index,1);local a=0x8019AC28+30*x.raw_index;put(a,x.robot_id,2);put(a+22,x.hp,2);put(a+24,x.en,2)end
 put(0x8019BB49,7,1);for i,a in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278})do put(0x80052818+4*(i-1),a,4)end
 _G.PCSX={getRegisters=function()return setmetatable({GPR={n=setmetatable({},{__index=r,__newindex=function()error('guest register write')end})}},{__index=function(_,k)if k=='pc'then return pc end end,__newindex=function()error('guest pc write')end})end,getMemoryAsFile=function()return{readU8At=function(_,a)return read(a,1)end,readU16At=function(_,a)return read(a,2)end,readU32At=function(_,a)return read(a,4)end}end,addBreakpoint=function(a,kind,width,name,fn)eq(kind,'Exec');eq(width,4);assert(not hooks[a]);hooks[a]=fn;return{}end,Events={createEventListener=function(k,fn)listeners[k]=fn;return{}end}}
 local h=M.install(cfg,function(k,d)events[#events+1]={kind=k,data=d}end,function(s)stops[#stops+1]=s end)
 local function hit(a)pc=a;assert(hooks[a])();return #stops==0 end
 r.a0=mode=='fixed'and 62 or 63;r.a1=7;r.a2=1;r.s3=0x8013C110;r.sp=0x801FE408;r.ra=0x80095284;put(r.s3,3,2);put(r.sp+0x1C8,255,1)
 local entry={};for k,v in pairs(r)do entry[k]=v end
 hit(0x8007B598)
 if mode=='fixed'then assert(stops[1]:find('fixed_diagnostic_reentry'));return end
 if mode=='sfc'then hit(cfg.labels.sfc);assert(stops[1]:find('sfc_diagnostic_reentry'));return end
 local sp=0x801FE000
 for i,n in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','s8','ra'})do put(sp+0x3E0+4*(i-1),entry[n],4)end
 r.sp=sp;r.s8=63;r.s5=7;r.s4=1;r.s3=sp+0x10+20;r.s0=100;r.s7=100
 for _,v in ipairs({{0x3EC,0x8013C110,4},{0x5D0,255,1},{0x37E,80,1},{0x379,100,1},{0x3D0,120,1},{0x1DE,100,2},{0x3A9,100,1},{0x3D1,120,1},{0x1D6,575,2},{0x1DA,900,2}})do put(sp+v[1],v[2],v[3])end
 put(r.s3+0x30,500,2);hit(cfg.labels.guard);eq(#stops,0,'prepared accepted')
 if mode=='neutral_bad'then put(0x8019A218+63*16+8,0x400000,4)end
 hit(cfg.labels.fallback);r.s1=mode=='core_bad'and 359 or 360;r.s2=0x51EB851F;hit(cfg.labels.tail)
 if mode=='core_bad'then assert(stops[1]:find('original_core_oracle_mismatch'));return end
 r.v0=mode=='helper_bad'and 1 or 0;hit(0x8007BAEC)
 if mode=='helper_bad'then assert(stops[1]:find('native_tail_helper_not_zero'));return end
 hit(0x8007BAF8)
 for k,v in pairs(entry)do r[k]=v end;r.v0=360;hit(0x80095284);eq(#stops,0,'return accepted');r.s2=360
 for _,a in ipairs({0x800952D8,0x80095304,0x80095318})do hit(a)end
 for _,pair in ipairs({{0x800953BC,0x800953C4},{0x800954B4,0x800954BC},{0x80095538,0x80095540}})do hit(pair[1]);r.v0=0;hit(pair[2])end
 for _,a in ipairs({0x800955D0,0x800955E0,0x80095664,0x80095758})do hit(a)end
 put(0x8013C114,360,2);hit(0x8009575C);put(0x8013C112,360,2);hit(0x80095760);put(0x8013C114,0,2);hit(0x800957A8)
 eq(#stops,0,'single fallback commit accepted');eq(h.summary().sfc_count,0);eq(h.summary().actual_count,1);eq(h.summary().completed_count,1)
 if mode=='second_commit'then hit(0x800957A8);assert(stops[1]:find('second_original_commit'));return end
 r.v1=0x8019AD36;r.v0=mode=='hp_bad'and 216 or 215;hit(0x80095A64)
 if mode=='hp_bad'then assert(stops[1]:find('unexpected_resource_value'));return end
 eq(#stops,0,'resource oracle accepted')
 if mode=='duplicate_hp'then hit(0x80095A64);assert(stops[1]:find('duplicate_resource_writer'));return end
end
for _,mode in ipairs({'positive','fixed','sfc','core_bad','helper_bad','second_commit','hp_bad','duplicate_hp'})do scenario(mode)end
local base={weapon_power=500,weapon_percent=100,pilot_attack=80,attack_morale=100,attack_percent=120,armor=100,defense_morale=100,defense_percent=120,tile_percent=100};eq(M.original_core(base),360)
base.armor=1000;eq(M.original_core(base),0);base.weapon_power=0x7fffffff;local ok=pcall(M.original_core,base);eq(ok,false)
print('One-exchange observer: '..cases..' cases, '..checks..' checks; synthetic only.')
