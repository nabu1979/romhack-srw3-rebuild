# SPDX-License-Identifier: MIT
"""Read-only control proof for one SLPS-02530 episode-title experiment.
No emulator run, patch application, binary export, or original input write.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SNAPSHOTS = {
 3: '05e307abc3f75be17e2278b9c9c7280aaf2365f458ad91eaf782e50ad165dc22',
 4: 'cdbd88321e89468fc80eb8a7a16b487a1bb750e725840cc0ab3b9e8ac040db17',
 5: '1a6c5545b11f2871de7f29e0c5e283117094db8577468a6c2614ac2dcd8335fe',
}
EVENTS_SHA = '6ef6966c1343c244113413a421fea9d35a55ca14f4d7bc55020ee34cd3ac27dd'
# Numeric gates only; not an executable/disassembly payload.
GATES = {
 0x8011dc14:0x80069d60, 0x80123584:0x800dd214,
 0x80122514:0x80087898, 0x80122968:0x800a5bdc,
 0x800104a8:0x80069c48, 0x800104cc:0x80069d28,
 0x80069d80:0x00021403, 0x80069d84:0x00822021,
 0x80069d94:0x3402f000, 0x80069c4c:0x30630fff,
 0x80069c54:0x00431021, 0x80069c5c:0x0801a74c,
 0x800878b8:0x2404fffe, 0x800878c4:0xac4303d8,
 0x800878e0:0x34420001, 0x800878e8:0xac6203d8,
 0x80074f3c:0x30620001, 0x80074f40:0x10400025,
 0x80074f48:0x0c01d486,
 0x800a5c08:0x0c015504, 0x800a5c0c:0x00852025,
 0x800a5c14:0x24026001, 0x800a5c18:0x03e00008,
 0x800dd264:0x00073c03, 0x800dd284:0x00872021,
 0x800dd288:0x24840008, 0x800dd2ac:0x0c017cad,
 0x800dd2b8:0x2402600b,
 0x8005f304:0xac6e020c,
 0x8011d330:0x800618a4, 0x8011d334:0x800618f8,
 0x8011d358:0x80061c0c, 0x8005ffec:0x2451cf5c,
 0x80060028:0x0040f809,
 0x800618c8:0x0c01712d, 0x800618d8:0x0c01713a,
 0x80061924:0x0c017154, 0x8006192c:0x1440000b,
 0x80061954:0xa2220019, 0x80061958:0x02001021,
 0x8005c4bc:0x3084001f, 0x8005c4e4:0xaca20204,
 0x8005c518:0xaca30204, 0x8005c568:0x8c633554,
 0x800dd0ec:0x0c017154, 0x800dd10c:0x0c01713a,
 0x800dd13c:0x0c01712d,
 0x800615b4:0x00021403, 0x800615b8:0x02221021,
 0x800615c0:0x24420009, 0x8006160c:0x2622000c,
 0x80061c18:0x0c017bd1, 0x80061c20:0x0c017ba4,
 0x8005eeb0:0xac800010, 0x8005eeb4:0xac800014,
 0x801225ac:0x8008881c, 0x80088838:0xa043001f,
 0x8008886c:0x24026001,
 0x801224f4:0x80086d70,0x80086d8c:0x2402003f,
 0x80086da0:0x24080024,0x80086dfc:0xac820128,
 0x80085cf8:0xae620128,0x80085cfc:0x2a420024,
 0x80123440:0x800dbea8,0x800dbeb0:0x0c015504,
 0x800dbeb4:0x3c040400,0x800c73a8:0x0c029708,
 0x800c73ac:0xac620000,0x800c61e8:0x0c029708,
 0x800c61ec:0xac620000,
 0x8011d444:0x800624f0,0x800625ac:0x24a20004,
 0x8011dae8:0x800670f4,0x80067280:0x24a20001,
 0x80061aa8:0x24a50002,0x80065340:0x24a50002,
}
VM_NODES = [(0x801c180e,0x6b,0x14),(0x801c1810,0x6b,0x15),
 (0x801c1818,0x76,0),(0x801c1824,0x69,0x14),
 (0x801c1826,0x81,0x1f),(0x801c1828,0x62,1),
 (0x801c182a,0x6a,0x15),(0x801c182c,0x69,0),
 (0x801c182e,0x70,0x47),(0x801c1831,8,None)]
JOB_NODES = [(0x801c1ac6,0xf5,0x94),(0x801c1ac8,0xf6,0x95),
 (0x801c1aca,0xf5,4),(0x801c1acc,0xf0,0x80),
 (0x801c1ad8,0xf6,0x84),(0x801c1ada,0xf5,0x80),
 (0x801c1adc,0xff,None),(0x801c1b07,0xf5,0x84),(0x801c1b09,0xff,None)]

def require(ok, why):
    if not ok: raise ValueError(why)

def sha(b): return hashlib.sha256(b).hexdigest()
def word(b,p):
    require(0<=p<=len(b)-4,'Word out of bounds')
    return struct.unpack_from('<I',b,p)[0]

def varint(b,p):
    n=0
    for shift in range(0,70,7):
        require(p<len(b),'Truncated varint')
        v=b[p];p+=1;n|=(v&127)<<shift
        if v<128:return n,p
    raise ValueError('Oversized varint')

def fields(b):
    p=0
    while p<len(b):
        t,p=varint(b,p);n,k=t>>3,t&7;require(n>0,'Invalid field')
        if k==2:
            size,p=varint(b,p);require(p+size<=len(b),'Truncated field')
            yield n,k,b[p:p+size];p+=size
        elif k==0:v,p=varint(b,p);yield n,k,v
        elif k in (1,5):
            p+=8 if k==1 else 4;require(p<=len(b),'Truncated fixed field')
        else:raise ValueError('Unsupported protobuf wire kind')

def snapshot_ram(b):
    a=[v for n,k,v in fields(b) if (n,k)==(3,2)]
    require(len(a)==1,'Missing/duplicate memory container')
    a=[v for n,k,v in fields(a[0]) if (n,k)==(1,2)]
    require(len(a)==1 and len(a[0])==8388608,'Wrong memory backing')
    return a[0]

def check_nodes(r,nodes):
    for a,op,arg in nodes:
        require(r[a&0x1fffff]==op,'Opcode mismatch at '+hex(a))
        if arg is not None:require(r[(a&0x1fffff)+1]==arg,'Argument mismatch at '+hex(a))

def walk_live_job_suffix(r):
    """Use proven consumer lengths from the saved live root PC to its end.
    This is a control-boundary walk, not a glyph/resource decoder.
    """
    p,end=0x1c19f8,0x1c1add;positions=[]
    while p<end:
        op=r[p]
        if op<0xbf or op==0xff:size=1
        elif op in (0xf5,0xf6):size=2
        elif op==0xf0:size=12
        elif op==0xfa and r[p+1]==0x29:size=6
        elif op==0xfb and r[p+1]==0x12:size=3
        else:raise ValueError('Unsupported live job suffix opcode at '+hex(p))
        require(p+size<=end,'Job suffix overrun')
        positions.append(p|0x80000000);p+=size
    require(len(positions)==36 and positions[-1]==0x801c1adc,'Wrong live job suffix layout')
    require(all(a in positions for a,_,_ in JOB_NODES if a<0x801c1add),'Signal node is not a decoded boundary')
    return {'start':'0x801c19f8','end_exclusive':'0x801c1add','instruction_count':len(positions),'signal_nodes_are_instruction_boundaries':True}

def relative_target(b,p,offset,size):
    require(size in (2,4),'Invalid relative width')
    require(0<=offset<=len(b)-size,'Relative operand out of bounds')
    return (p+struct.unpack_from('<h' if size==2 else '<i',b,offset)[0])&0xffffffff

def references(b,target):
    direct=[];pointers=[];base=0x8000f800
    for p in range(0x800,len(b)-3,4):
        w=word(b,p);a=p+base
        if w==target:pointers.append(hex(a))
        if w>>26 in (2,3) and (((a+4)&0xf0000000)|((w&0x3ffffff)<<2))==target:
            direct.append(hex(a))
    return {'aligned_direct_jump_sites':direct,'aligned_literal_pointer_sites':pointers,
            'limit':'Linear EXE scan; constructed pointers/unaligned data/dynamic indirect aliases are not ruled out'}

def check_events(events):
    require(events and events[-1].get('kind')=='complete','Missing complete')
    require([x['seq'] for x in events]==list(range(1,len(events)+1)),'Sequence mismatch')
    require(all(a['frame']<=b['frame'] for a,b in zip(events,events[1:])),'Frame order mismatch')
    milestones=[('selected_vm_fetch',0x801c1826,140),('selected_vm_fetch',0x801c1828,140),
      ('selected_vm_fetch',0x801c182a,223),('selected_vm_fetch',0x801c182c,223),
      ('selected_vm_fetch',0x801c182e,274),('selected_vm_fetch',0x801c1831,290),
      ('selected_vm_fetch',0x80010c8c,301)]
    last=-1;out=[]
    for kind,pc,frame in milestones:
        found=[(i,e) for i,e in enumerate(events) if e.get('kind')==kind and e.get('fetch_pc')==pc]
        require(len(found)==1 and found[0][1]['frame']==frame,'Milestone mismatch '+hex(pc))
        i,e=found[0];require(i>last,'Milestone order mismatch');last=i
        out.append({'script_pc':hex(pc),'frame':frame})
    for label,count,first,last_frame in [('placement_builder',16,605,607),('existing_placement',9,887,888)]:
        rows=[e for e in events if e.get('kind')=='exec_summary' and e.get('label')==label]
        require(sum(e['count'] for e in rows)==count,'Placement count mismatch')
        require(min(e['first_frame'] for e in rows)==first and max(e['last_frame'] for e in rows)==last_frame,'Placement timing mismatch')
    return out

def build(exe,replay,resume):
    eb=exe.read_bytes();require(sha(eb)==EXE_SHA,'Unexpected EXE')
    require(eb[:8]==b'PS-X EXE' and word(eb,0x18)==0x80010000,'EXE layout')
    ew=lambda a:word(eb,a-0x8000f800)
    for a,v in GATES.items():require(ew(a)==v,'Static gate mismatch '+hex(a))
    for a,op,arg in [(0x80010c77,0x81,0x12),(0x80010c7a,0x80,0xa),(0x80010c8c,0x80,0xa),(0x80010d02,0x84,0),(0x80010d10,0x84,0)]:
        require(eb[a-0x8000f800]==op and eb[a-0x8000f800+1]==arg,'Main VM node')
    require(eb[0x80010c79-0x8000f800]==0x96 and eb[0x80010c7c-0x8000f800]==0 and eb[0x80010c8e-0x8000f800]==1,'Background/map operands')
    require(relative_target(eb,0x80010cc9,0x80010cc9-0x8000f800,4)==0x8001710f,'Opening event call')
    require(relative_target(bytes((2,0)),0x80010c78,0,2)==0x80010c7a,'Proposed no-op branch target')
    snaps={};title=None
    for n,expected in SNAPSHOTS.items():
        data=(replay/f'run{n:02}/final.snapshot').read_bytes();require(sha(data)==expected,'Snapshot identity')
        r=snapshot_ram(data);w=lambda a:word(r,a&0x1fffff)
        for a in GATES:require(w(a)==ew(a),'Snapshot instruction/table gate mismatch')
        depth=w(0x8013bf98);require(depth<=16,'VM depth')
        state=w(0x8013bd3c);require(state==0x8019b9c0,'Unexpected state base')
        snaps[f'run{n:02}']={'sha256':expected,'argument_pc':hex(w(0x8013bf78)),
          'opcode':hex(w(0x8013bf7c)),'selector':r[(state&0x1fffff)+0x12],
          'map_flags':hex(w(0x801503d8)),'signal_word':hex(w(0x80153554)),
          'event_continuation':hex(w(0x80156488)),
          'enabled_overlay_slots':[i for i in range(36) if r[0x157b23+i*0x12c]&1],
          'return_stack':[hex(w(0x80150d08+4*i)) for i in range(depth)]}
        if n==4:title=r
    require(snaps['run03']['argument_pc']=='0x80016507' and snaps['run03']['map_flags']=='0x804','Before-title checkpoint')
    require(snaps['run04']['argument_pc']=='0x801c1825' and snaps['run04']['map_flags']=='0x81a','Title checkpoint')
    require(snaps['run05']['return_stack'][:2]==['0x80010ccd','0x80017115'],'Opening event stack')
    require(snaps['run03']['enabled_overlay_slots']==[] and snaps['run04']['enabled_overlay_slots']==[0,1] and snaps['run05']['enabled_overlay_slots']==[],'Overlay enable checkpoints')
    check_nodes(title,VM_NODES+JOB_NODES)
    require(relative_target(title,0x801c1821,0x1c1821,2)==0x801c1832,'76 job data')
    require(relative_target(title,0x801c1ad5,0x1c1ad5,2)==0x801c1add,'Cleanup child data')
    object_base=word(title,0x153360);require(object_base==0x8018661c,'Object pool base')
    require(word(title,(object_base&0x1fffff)+0x10)==0x801c19f8,'Live title job checkpoint')
    suffix=walk_live_job_suffix(title)
    refs=references(eb,0x800a5bdc)
    require(refs['aligned_direct_jump_sites']==[] and refs['aligned_literal_pointer_sites']==['0x80122968'],'Voice alias scan changed')
    raw=(resume/'events.jsonl').read_bytes();require(sha(raw)==EVENTS_SHA,'Saved trace identity')
    milestones=check_events([json.loads(x) for x in raw.splitlines()])
    return {'schema':1,'scope':'SLPS-02530 selector1 read-only control analysis; no new runtime',
      'exe_sha256':EXE_SHA,'instruction_and_table_gates':len(GATES),'snapshots':snaps,
      'map_gate':{'script_off':'0x80010c7a','argument':'0x80010c7c','script_on':'0x80010c8c','word':'0x801503d8','mask':1,'consumer':'0x80087898','renderer_gate':'0x80074f3c','renderer_call':'0x80075218'},
      'title_job':{'vm_opcode':'0x801c1818','handler':'0x800dd214','enqueue':'0x8005f2b4','data':'0x801c1832','snapshot_root_object':hex(object_base),'snapshot_job_pc':'0x801c19f8','signal14_set':'0x801c1ac6','signal15_wait':'0x801c1ac8','cleanup_child':'0x801c1add','cleanup_signal4_set':'0x801c1b07','cleanup_wait':'0x801c1ad8','signal0_set':'0x801c1ada','root_end':'0x801c1adc','live_root_suffix_walk':suffix},
      'voice':{'handler':'0x800a5bdc','enqueue_call':'0x800a5c08','delay_slot':'0x800a5c0c','completion_return':'0x6001','aliases':refs,'side_effect_contract':'The sole non-stack write effect is the call to the shared enqueue function; skip only that call and retain the delay slot/epilogue/VM return.'},
      'saved_trace':{'sha256':EVENTS_SHA,'milestones':milestones,'generated_placement':{'count':16,'frames':[605,607]},'existing_placement':{'count':9,'frames':[887,888]},'limits':'No job-interpreter or map renderer breakpoint was present in this old trace; job producer sites are static plus snapshot evidence, not exact measured producer frames.'},
      'next_pair':{'start_snapshot':'run03/final.snapshot','background_skip':{'pc':'0x80010c77','opcode':3,'relative':2,'next':'0x80010c7a'},'map_keep':{'pc':'0x80010c7c','value':1},'voice_skip':{'pc':'0x800a5c08','instruction':0},'changed_byte_count':8,'before_background_skip_precondition':{'enable_bytes':['0x80157b23','0x80157c4f'],'mask':1,'expected':0,'failure':'Stop candidate before continuing; do not clear unknown old overlays speculatively'},'preserved_overlay_clear':'80/02/3f at 0x80010c92','event_call':'0x80010cc8','event_return':'0x80010ccd','map_loop_setup_opcode':'0x80010d02','map_loop_setup_argument':'0x80010d03','status':'Candidate only; background/VRAM companion analysis and bounded runtime verification still required'},
      'observation_contract':{'job_dispatch':'80060028 is JALR; record object=s0, job_pc=a1. a0 is set in the following delay slot, so it is not yet authoritative at 80060028.', 'placement_writers':'800c73ac and 800c61ec are delay-slot SW v0,0(v1) of JAL 800a5c20; record v1/v0 and s0&255 before store, then verify pending write at callee entry 800a5c20. Target is u32(8013bd28)+16*(s0&255).'},
      'limits':['No all-episode/cancel/skip/load compatibility claim','84/00 is setup, not unique hardware input enable','The aligned alias scan is not an exhaustive proof against constructed indirect pointers','The voice-call NOP applies to all uses of 81/1F; first runtime coverage must remain one episode']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','replay','resume','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();require(not os.path.lexists(a.output),'Output must be new')
    for src in (a.exe,a.replay,a.resume):
        require(a.output.resolve()!=src.resolve() and src.resolve() not in a.output.resolve().parents,'Output aliases or is within input')
    before=sha(a.exe.read_bytes());report=build(a.exe,a.replay,a.resume)
    require(sha(a.exe.read_bytes())==before,'EXE changed')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('PASS: static control and saved evidence; no new game run or binary output')
if __name__=='__main__':main()
