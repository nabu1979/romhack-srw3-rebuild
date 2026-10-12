# SPDX-License-Identifier: MIT
"""Prepare private host inputs/derived title checks. Never launches guest code."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import struct
from prepare_plan import ROOT, HERE, OUT, need, lua, sha, generate


def normalize_address_maps(cfg):
    """Only two declared address-key maps cross JSON; all other keys are opaque."""
    boot=(ROOT/'episode-title/native-title-cache-integration/private/build-01/boot.exe').read_bytes()
    need(sha(boot)==cfg['core']['expected_base_boot_sha256'],'Pinned BOOT for address-map schema')
    expected_records={}
    for i in range(71):
        a=0x80036ea8+4*i
        record=(a+struct.unpack_from('<i',boot,2048+a-0x80010000)[0])&0xffffffff
        expected_records.setdefault(record,f'expected-map-{i}.bin')
    expected_words={a:struct.unpack_from('<I',boot,2048+a-0x80010000)[0]for a in(0x80069d30,0x80069d34)}
    for field,expected,alignment in [('preserved_words',expected_words,4),('records',expected_records,1)]:
        source=cfg[field];need(isinstance(source,dict),'Declared address map object: '+field);rebuilt={}
        for key,value in source.items():
            need(type(key)is int or(type(key)is str and key.isdecimal()and str(int(key))==key),'Canonical integer address key: '+field)
            address=int(key)
            need(address not in rebuilt,'String/numeric address alias collision: '+field)
            need(0x80000000<=address<0x80200000 and address%alignment==0,'Address bounds/alignment: '+field)
            need(address in expected,'Unknown declared address key: '+field)
            need(value==expected[address],'Pinned declared address value: '+field)
            rebuilt[address]=value
        need(rebuilt==expected and len(rebuilt)==(2 if field=='preserved_words'else 69),'Exact declared address-map schema: '+field)
        cfg[field]=rebuilt
    return cfg



def fixed_bios_policy():
    # Reuse only the established hash-gated byte extractor. Its system-Lua
    # syntax helper is never called; this path uses Python stdlib alone.
    source=ROOT/'episode-title/index-cache-native/public/prepare_native_experiment.py'
    need(sha(source.read_bytes())=='6aa0b3b344bebfee1f0bbc073d3b31aa424114b638c01cac91224325c9d9b4c2','Existing BIOS policy extractor identity')
    spec=importlib.util.spec_from_file_location('established_bios_policy',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.bios_epc_policy(ROOT/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin')

def validate_owner(core):
    owner=core['owner'];B,E,N=owner['begin'],owner['end_exclusive'],owner['bytes']
    need(all(type(x)is int for x in(B,E,N)) and N==4096 and B%4==0 and E-B==N,'Exact 4KiB aligned manifest owner')
    need(0x801f6004<=B<E<=0x801f8000,'Owner inside unchanged reserved tail, not existing heap/cache/title')
    need(core['code']['begin']==B and core['code']['end_exclusive']==B+3908,'Frozen code size')
    need(core['state']['begin']==E-64 and core['state']['end_exclusive']==E,'Frozen state size')
    need(core['state']['begin']-core['code']['end_exclusive']==124,'Frozen zero-padding size')
    return B,E,N


def derive_title(source):
    start=source.index('local titleJobEnded=false')
    end=source.index('local fixed=',start)
    body=source[start:end]
    body=body.replace("bp(0x80095758,'battle guard',function()finish('unexpected battle calculation',4)end)",
        "bp(0x80095758,'battle guard',function()if not loopFrame then finish('battle before first map',4)end end)")
    anchor="capture('loop-setup',true)end\nend)"
    need(body.count(anchor)==1,'Unique inherited first-map endpoint')
    body=body.replace(anchor,"capture('loop-setup',true);cache.cleanup();C.on_first_map(state())end\nend)")
    header='''-- SPDX-License-Identifier: MIT
-- Derived unchanged title/UI/placement predicates, now with injected host adapters.
-- No old direct-BOOT media schedule, audio recording or controller loop is imported.
return function(C)
 local bit=require('bit');local regs=C.regs;local cfg=C.cfg;local cache=C.cache
 local g,u8,u16,u32,valid,bytes=C.g,C.u8,C.u16,C.u32,C.valid,C.bytes
 local save,emit,safe,state,gprs=C.save,C.emit,C.safe,C.state,C.gprs
 local expectedExe,expectedJob,expectedAtlas,expectedMaps=C.expected_boot,C.expected_job,C.expected_atlas,C.expected_maps
 local ready=false;local nativeExe=false;local fullJob=false;local frame=0;local titleStart=nil;local titleReturn=nil;local loopFrame=nil
 local beforePalette=nil;local currentTemplate=nil;local pendingMap=nil;local atlasCount=0;local counts={};local lastJob={};local pendingPlacement=nil
 local holdRoot=nil;local holdActive=false;local holdSteps=0;local holdLoadedFrame=nil;local pendingHold=nil
 local fadeActive=nil;local fadeRestore=nil;local fadeCalls={};local fadeCompleted={};local fadeWordWrites=0;local writes=0
 local prototype_bps={};local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
 local function bp(a,n,fn)C.bp(a,n,function()if ready and not loopFrame then fn()end end)end
 local function hit(n,x)counts[n]=(counts[n]or 0)+1;x=x or{};x.ordinal=counts[n];emit(n,x)end
 local function capture(n,full)C.capture('integrated-'..n,{full=full})end
 local function finish(reason,code)C.stop(reason,code)end
'''
    tail='''
 return {handles=prototype_bps,tick=function(f)
  frame=f;cache.tick()
  if titleStart and not titleReturn then
   if englishPatched and not titleJobEnded then assert(bytes(englishDefinitions.base,65*14)==englishDefinitions.expected,'English definitions unchanged')end
   assert(bit.band(u32(0x801503d8),1)==1 and bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Original map remains visible behind title')
   assert(beforePalette==bytes(0x8019c000,512),'Original map palette unchanged')
  end
 end,at_map=function()return loopFrame~=nil end}
end
'''
    return header+body+tail


def prepare(destination,media_manifest,core_manifest=None,core_payload=None):
    generate();destination=Path(destination).resolve()
    need(destination.is_relative_to(OUT.resolve()) and not destination.exists(),'Fresh private runtime-prep output only')
    destination.mkdir(parents=True)
    base=ROOT/'episode-title/native-title-cache-integration/private'
    pinned=base/'candidate-02'
    integrated=json.loads((base/'build-01/build.json').read_text())
    media=json.loads(Path(media_manifest).read_text())
    core_manifest=Path(core_manifest or HERE.parent.parent/'core/candidate-manifest.json').resolve()
    core_payload=Path(core_payload or HERE.parent.parent/'core/candidate-core.bin').resolve()
    core=json.loads(core_manifest.read_text());validate_owner(core)
    boot=(base/'build-01/boot.exe').read_bytes();payload=core_payload.read_bytes()
    need(sha(boot)==core['expected_base_boot_sha256']==media['base_boot_sha256'],'Exact preserved integrated BOOT')
    need(len(payload)==core['owner']['bytes'] and sha(payload)==core['payload_sha256']==media['core_sha256'],'Exact permanent payload')
    need(media['loader_contract']['init_entry']==core['entries']['init_entry']==core['owner']['begin'],'Loader initializes same manifest owner')
    loader=dict(labels=media['loader_labels'],contract=media['loader_contract'],stages=media.get('loader_stages',{}))
    changed=bytearray(boot[2048:])
    for address,old,new in loader['contract']['patches']:
        offset=address-0x80010000
        need(struct.unpack_from('<I',changed,offset)[0]==old,'All eleven patch preimages')
        struct.pack_into('<I',changed,offset,new)
    preserved={a:struct.unpack_from('<I',boot,2048+a-0x80010000)[0]for a in (0x80069d30,0x80069d34)}
    manifest=json.loads((OUT/'replay-plan.json').read_text())
    records={int(address):f'expected-map-{number}.bin' for address,number in re.findall(r'\[(\d+)\]=\{file="expected-map-(\d+)\.bin"\}',(pinned/'config.lua').read_text())}
    need(sha((pinned/'config.lua').read_bytes())=='6c58ec801b0901d4debc81ec32f60236adfa208fff609479478dd4f1e2276ebc','Pinned old integrated comparison config')
    # Original runner enumerates 71 pointers and deduplicates by record address.
    # Index 17 aliases 16; index 69 aliases 63. This counts expected files,
    # not actual loads or unit placement events.
    rebuilt={};aliases=[]
    for i in range(71):
        address=0x80036ea8+4*i
        record=(address+struct.unpack_from('<i',boot,2048+address-0x80010000)[0])&0xffffffff
        if record in rebuilt:aliases.append({'index':i,'earlier_file':rebuilt[record],'record':record})
        else:rebuilt[record]=f'expected-map-{i}.bin'
    need(records==rebuilt and len(records)==69,'Exact 71-entry deduplicated pointer-table correspondence')
    old_events=pinned/'events.jsonl'
    need(sha(old_events.read_bytes())=='f68e479ed0beadec07c1a98cac77872c931542cb24a0eaa779a86d009591817e','Pinned existing integrated placement/event evidence')
    events=[json.loads(line)for line in old_events.read_text().splitlines()]
    anchors=[e for e in events if e['kind']=='cache_native_bootstrap_entry']
    need(len(anchors)==1 and anchors[0]['cpu_pc']==0x8013c000 and anchors[0]['frame']==1031,'Pinned original bootstrap timing anchor')
    placements=[{'kind':e['kind'],'slot':e['slot'],'value':e['value']}for e in events if e['kind']in('generated_placement','existing_placement')]
    need(len(placements)==25 and sum(e['kind']=='generated_placement'for e in placements)==16,'Original sixteen generated/nine existing placements')
    sources={}
    for filename in ['expected-job.bin','expected-atlas.bin',*records.values()]:
        src=pinned/filename;shutil.copyfile(src,destination/filename);sources[str(src.relative_to(ROOT))]=sha(src.read_bytes())
    for name,data in [('expected-boot.payload',bytes(changed)),('expected-core.bin',payload),
                      ('expected-cache-copy.bin',(base/'build-01/carrier.bin').read_bytes()[128:2048]),
                      ('expected-title-copy.bin',(base/'build-01/title-carrier.bin').read_bytes())]:
        (destination/name).write_bytes(data)
    need((destination/'expected-title-copy.bin').stat().st_size==400,'Existing title copy owner')
    need((destination/'expected-cache-copy.bin').read_bytes()==boot[2048+0x12c080:2048+0x12c800],'Cache copy matches pinned BOOT carrier')
    need((destination/'expected-title-copy.bin').read_bytes()==boot[2048+0x12be70:2048+0x12c000],'Title copy matches pinned BOOT carrier')
    title_source=base/'observer-draft-04/observe_native.lua'
    derived=derive_title(title_source.read_text());(destination/'observe_integrated.lua').write_text(derived)
    sources[str(title_source.relative_to(ROOT))]=sha(title_source.read_bytes())
    initialized=bytearray(payload);state=core['state']['begin']-core['owner']['begin']
    for offset,value in [(0,0x53514b31),(12,1),(60,0x51cafe51)]:struct.pack_into('<I',initialized,state+offset,value)
    need(sha(initialized)==core['immediately_after_init_owner_sha256'],'Immediate state/owner hash')
    (destination/'expected-initialized.bin').write_bytes(initialized)
    cfg=dict(schema='native-square-host-preflight-v2',preflight=True,mode='native',execution_mode='reach',case='reach-prompt',
        frames=42000,job_base=0x801c0000,event_limit=2000000,
        input_time_anchor=dict(pc=0x8013c000,original_frame=1031,original_cycles=anchors[0]['cycles'],source_events_sha256=sha(old_events.read_bytes())),
        bios_epc_policy=fixed_bios_policy(),core=core,core_manifest_path=str(core_manifest),core_payload_path=str(core_payload),loader=loader,integrated=integrated['observer'],
        integrated_helper=integrated['helper'],integrated_title=integrated['title'],
        preserved_words=preserved,records=records,replay=manifest,expected_placements=placements,
        actual_media_manifest_sha256=sha(Path(media_manifest).read_bytes()),
        actual_candidate_disc_sha256=media['candidate_disc_sha256'],
        source_directory=str(HERE),directory=str(destination),
        media_manifest_path=str(Path(media_manifest).resolve()),
        no_game_launch_authorized=True,
        expected_inputs={p.name:sha(p.read_bytes())for p in destination.glob('expected-*')})
    normalize_address_maps(cfg)
    (destination/'config.lua').write_text('return '+lua(cfg)+'\n')
    (destination/'config.json').write_text(json.dumps(cfg,indent=2)+'\n')
    output=dict(prepared=True,preflight_only=True,game_launched=False,media_hash=media['candidate_disc_sha256'],
        media_manifest_sha256=cfg['actual_media_manifest_sha256'],preserved_sources=sources,
        expected_inputs=cfg['expected_inputs'],derived_observer_sha256=sha(derived.encode()),
        heap=dict(base=0x8015e304,size=0x97d00,argument_end=0x801f6004,aligned_head=0x8015e308,free_size=0x97cf8,effective_end=0x801f6000),
        original_evidence_schema=dict(pointer_table_entries=71,unique_expected_map_files=69,aliases=aliases,
            old_observed_map_loads=sum(e['kind']=='native_ui_map_verified'for e in events),
            old_observed_unique_map_records=len({e['record']for e in events if e['kind']=='native_ui_map_verified'}),
            old_generated_placements=16,old_existing_placements=9,old_committed_placements=25,
            source_runner='episode-title/native-map-overlay/public/run_native.py',source_runner_sha256='fab77d1bcaca402343b6eea55da525e04d1fee2b436e1d2fe0fc5b358ba0e079'))
    (destination/'prepared.json').write_text(json.dumps(output,indent=2)+'\n')
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--destination',required=True,type=Path);p.add_argument('--media-manifest',required=True,type=Path);p.add_argument('--core-manifest',type=Path);p.add_argument('--core-payload',type=Path);a=p.parse_args()
    print(json.dumps(prepare(a.destination,a.media_manifest,a.core_manifest,a.core_payload),indent=2))
