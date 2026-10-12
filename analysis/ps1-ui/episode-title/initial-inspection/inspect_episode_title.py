# SPDX-License-Identifier: MIT
"""Read-only evidence for one SLPS-02530 episode-title boundary.

Consumes supplied EXE and pre-existing private captures/snapshots. Outputs hashes,
addresses, selected decoded control facts and event timing, never binary payloads.
"""
import argparse, hashlib, json, os, struct
from pathlib import Path

EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
RANGES={'pointer_unit':(0x8013bd28,4),'pointer_state':(0x8013bd3c,4),'pointer_scenario':(0x8013bd40,4),'main_pool':(0x8019141c,0x2ebe4),'save_input':(0x801c0000,0x1e80),'save_output':(0x801c6000,0x1e80),'result_side0_d4':(0x8013c114,2),'result_side1_d4':(0x8013c10c,2),'result_special':(0x80157428,4)}
GATES={0x800a5be0:0x3c050d01,0x800a5bf4:0x90630012,0x800a5bf8:0x24422874,0x800a5c00:0x90640000,0x800a5c04:0x34a57000,0x800a5c08:0x0c015504,0x800a5c0c:0x00852025,0x800dd0ec:0x0c017154,0x800dd0f4:0x10400008,0x800dd10c:0x0c01713a,0x800dcf74:0x904265f9,0x800dcf7c:0x1440000c,0x800dcf8c:0x8c420004,0x800dcf94:0x14400006,0x800dcfa4:0x14620002,0x800dcfac:0x24026001,0x800c03dc:0xac830090,0x800c0410:0xac830098}
VISUAL=[(3,600,'Briefing conversation on space background'),(4,300,'Briefing conversation continues'),(4,600,'Black transitional frame'),(4,900,'Map background already visible, before standalone title'),(4,1200,'Standalone episode-title presentation; transitional overdraw visible'),(5,300,'Standalone title background remains, text no longer visible'),(5,600,'Map background visible again'),(5,900,'Enemy units visible'),(5,1200,'Map opening dialogue'),(7,600,'Map opening dialogue continues'),(7,900,'Map without dialogue'),(7,1200,'Map move-range highlight'),(8,300,'Map system menu, turn 1')]

def require(ok,why):
    if not ok: raise ValueError(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def word(b,p):return struct.unpack_from('<I',b,p)[0]
def varint(b,p):
    v=0
    for shift in range(0,70,7):
        require(p<len(b),'Truncated varint');x=b[p];p+=1;v|=(x&127)<<shift
        if x<128:return v,p
    raise ValueError('Excessive varint')
def fields(b):
    p=0;out=[]
    while p<len(b):
        tag,p=varint(b,p);kind=tag&7;num=tag>>3;require(num>0,'Invalid field number')
        if kind==2:
            n,p=varint(b,p);require(p+n<=len(b),'Truncated field');out.append((num,kind,b[p:p+n]));p+=n
        elif kind==0:v,p=varint(b,p);out.append((num,kind,v))
        elif kind in (1,5):n=8 if kind==1 else 4;require(p+n<=len(b),'Truncated fixed field');p+=n
        else:raise ValueError('Unsupported wire kind')
    return out

def snapshot_ram(data):
    # Observed v4 protobuf nesting, independently checked against nine RAM captures.
    outer=[v for n,k,v in fields(data) if n==3 and k==2];require(len(outer)==1,'Missing memory container')
    inner=[v for n,k,v in fields(outer[0]) if n==1 and k==2];require(len(inner)==1 and len(inner[0])==8388608,'Unexpected memory field')
    return inner[0]

def inspect_snapshot(directory,exe):
    data=(directory/'final.snapshot').read_bytes();ram=snapshot_ram(data)
    require(ram[0x54274:0x54274+64]==exe[0x54274-0x10000+0x800:0x54274-0x10000+0x800+64],'RAM entry code mismatch')
    verified=[]
    for label,(a,n) in RANGES.items():
        p=directory/f'final-{label}.range';b=p.read_bytes();require(len(b)==n and b==ram[a&0x1fffff:(a&0x1fffff)+n],'RAM capture mismatch: '+label);verified.append(label)
    w=lambda a:word(ram,a&0x1fffff);depth=w(0x8013bf98);require(depth<=16,'Unexpected VM stack depth')
    row={'snapshot_sha256':sha(data),'memory_layout':'protobuf field 3 / child 1, 8388608-byte memory backing; observed mapping independently checked','verified_ram_captures':verified,'vm_argument_pc':hex(w(0x8013bf78)),'current_opcode':hex(w(0x8013bf7c)),'return_stack':[hex(w(0x80150d08+i*4)) for i in range(depth)],'selector':ram[0x19b9d2],'map_field':ram[0x19b9d0]}
    return row,ram

def relative_target(exe,a,size):
    p=a-0x8000f800;return (a+1+struct.unpack_from('<h' if size==2 else '<i',exe,p+1)[0])&0xffffffff

def validate_resume_boundaries(events,run,observer_bytes):
    """Gate the four central runtime claims; missing evidence must fail closed."""
    require(bool(events),'Missing runtime events')
    require(run.get('observer_sha256')==sha(observer_bytes),'Published observer does not match executed observer')
    def one(kind):
        rows=[e for e in events if e.get('kind')==kind]
        require(len(rows)==1,'Expected single '+kind)
        return rows[0]
    enqueue=one('title_sound_enqueue')
    require(enqueue.get('frame')==140 and enqueue.get('command')==0x0d017001,'Audio enqueue mismatch')
    idle=one('title_audio_wait_pass')
    require(idle.get('frame')==223,'Audio completion timing mismatch')
    require(all(idle.get(k)==v for k,v in {'audio_flag':0,'audio_pending':0,'audio_state':2}.items()),'Shared sound/CD idle predicate mismatch')
    returns=[e for e in events if e.get('kind')=='selected_vm_fetch' and e.get('fetch_pc')==0x80010c8c]
    require(len(returns)==1,'Missing or duplicate original-VM return')
    returned=returns[0]
    require(returned.get('frame')==301 and returned.get('fetch_opcode')==0x80,'Original-VM return boundary mismatch')
    complete=one('complete')
    require(complete.get('frame')==900 and complete is events[-1],'Final completion boundary mismatch')
    require(events.index(enqueue)<events.index(idle)<events.index(returned)<events.index(complete),'Runtime boundary order mismatch')
    return {'executed_observer_matches_public_source':True,
            'shared_idle_frame':223,'shared_idle_predicate':{'sound_queue_count':0,'cd_pending':0,'cd_state':2},
            'original_vm_return':{'frame':301,'fetch_pc':'0x80010c8c','fetch_opcode':'0x80'},
            'terminal_complete_frame':900,'event_order_verified':True}

def build(exe_path,replay,resume,froot):
    exe=exe_path.read_bytes();require(sha(exe)==EXE_SHA,'Unexpected EXE revision');w=lambda a:word(exe,a-0x8000f800)
    for a,v in GATES.items():require(w(a)==v,'Instruction gate mismatch')
    require(w(0x8011d068)==0x80056b94 and w(0x8011d1ac)==0x80010158,'Sound dispatch/resource gate mismatch')
    require(exe[0x80010158-0x8000f800:0x80010158-0x8000f800+12]==b'\\VOICE2.STR\x00','Voice resource identity mismatch')
    for slot,target in [(0x8011dc08+0x81*4,0x800a44a4),(0x801228ec+0x1f*4,0x800a5bdc),(0x8011dc08+0x62*4,0x800dcee4),(0x80123564+4,0x800dcf70),(0x8011dc08+0x69*4,0x800dd0d8)]:require(w(slot)==target,'Dispatch gate mismatch')
    snaps={};title_ram=None
    for n in [3,4,5,7,8]:
        row,ram=inspect_snapshot(replay/f'run{n:02}',exe);snaps[f'run{n:02}']=row
        if n==4:title_ram=ram
    require(snaps['run04']['vm_argument_pc']=='0x801c1825' and snaps['run04']['current_opcode']=='0x69','Wrong title checkpoint')
    require(snaps['run04']['return_stack']==['0x80010c8c','0x801c02ce','0x801c0756'],'Title return-stack mismatch')
    links=[]
    for a,size,op,target in [(0x80010c87,4,6,0x80010b6c),(0x80010b6e,2,3,0x80010b76),(0x80010b79,4,4,0x801c0000)]:
        require(exe[a-0x8000f800]==op and relative_target(exe,a,size)==target,'Relative transfer mismatch');links.append({'opcode_pc':hex(a),'opcode':hex(op),'target':hex(target)})
    sequence=[(0x801c1824,0x69,0x14),(0x801c1826,0x81,0x1f),(0x801c1828,0x62,1),(0x801c182a,0x6a,0x15),(0x801c182c,0x69,0),(0x801c182e,0x70,0x47),(0x801c1831,8,None)]
    for a,op,arg in sequence:
        require(title_ram[a&0x1fffff]==op,'Overlay opcode mismatch')
        if arg is not None:require(title_ram[(a&0x1fffff)+1]==arg,'Overlay argument mismatch')
    voicesel=exe[0x80122875-0x8000f800];require(voicesel==1,'Title voice selector changed')
    captures=[]
    for n,frame,description in VISUAL:
        p=replay/f'run{n:02}'/f'frame-{frame:04}';meta=json.loads(p.with_suffix('.json').read_text());captures.append({'run':f'run{n:02}','frame':frame,'pixels_sha256':sha(p.with_suffix('.pixels').read_bytes()),'description':description,'size':[meta['width'],meta['height']]})
    events=[json.loads(x) for x in (resume/'events.jsonl').read_text().splitlines()];run=json.loads((resume/'run.json').read_text())
    require(run['returncode']==0 and not run['timed_out'] and run['inputs_unchanged'] and run['frames_bound']==900 and run['actions']==[],'Resume failed safety/completion checks')
    require(run['input_sha256']['snapshot']==snaps['run04']['snapshot_sha256'],'Resume used a different snapshot')
    require(sha((resume/'initial.pixels').read_bytes())==sha((replay/'run04/final.pixels').read_bytes()),'Restored image differs')
    select=[e for e in events if e['kind'] in ('title_voice_handler','title_sound_enqueue','title_audio_wait_pass') or (e['kind']=='selected_vm_fetch' and e['fetch_pc'] in (0x80010c8c,0x80010cc8,0x801c182a,0x801c182e,0x801c1831))]
    boundary_checks=validate_resume_boundaries(events,run,Path(__file__).with_name('observe_phase.lua').read_bytes())
    public_events=[{k:v for k,v in e.items() if k in ('seq','frame','cycles','kind','cpu_pc','vm_argument_pc','vm_opcode','audio_flag','audio_state','audio_pending','fetch_pc','fetch_opcode','command')} for e in select]
    summary=[{k:e[k] for k in ('label','argument_pc','first_frame','last_frame','count')} for e in events if e['kind']=='exec_summary']
    points=[]
    for frame,desc in [(120,'Standalone title fully visible'),(180,'Standalone title remains during audio wait'),(240,'Standalone title remains after audio-wait completion'),(300,'Title background, no text'),(450,'Map background visible'),(600,'Map background visible'),(900,'Enemy units visible')]:
        p=resume/f'frame-{frame:04}';points.append({'frame':frame,'description':desc,'pixels_sha256':sha(p.with_suffix('.pixels').read_bytes())})
    matching=[]
    for frame in [300,600,900]:
        a=sha((resume/f'frame-{frame:04}.pixels').read_bytes());b=sha((replay/f'run05/frame-{frame:04}.pixels').read_bytes());require(a==b,'Resume differs from prior natural replay');matching.append({'frame':frame,'pixels_sha256':a})
    fr={}
    if froot:
        for label,name in [('exe','boot.exe'),('scenario','SCEDATA.BIN')]:
            b=(froot/'extracted'/name).read_bytes();fr[label]={'file':name,'bytes':len(b),'sha256':sha(b)}
        inv=json.loads((froot/'disc-inventory.json').read_text());fr['serial_from_iso']=inv['pvd']['volume_id'];fr['previous_identity_source']='https://github.com/nabu1979/romhack-srw3-rebuild/blob/d831a4143bc46a79e1f0616ccc7d49b4e5cae904/validation/ps1-tools/real-inputs/disc-inventory.json';fr['status']='Inputs available and identified; no F execution or briefing/title control-flow established in this inspection'
    return {'schema':1,'scope':'SLPS-02530 selector1, episode title boundary only','exe_sha256':EXE_SHA,'snapshot_evidence':snaps,'visual_timeline':captures,'static_control':{'title_call_chain':links,'overlay_span':{'start':'0x801c1824','end_exclusive':'0x801c1832','sha256':sha(title_ram[0x1c1824:0x1c1832])},'sequence':[{'opcode_pc':hex(a),'opcode':hex(op),'argument_or_subopcode':arg}for a,op,arg in sequence],'selector_voice':{'selector_state_offset':'0x12','table':'0x80122874','selector':1,'table_value':voicesel,'enqueue_function':'0x80055410','command':'0x0d017001','group':'0x170','clip':1,'resource':'VOICE2.STR','dispatch':'shared queue 0D -> 80056B94 -> 80058BC8 -> CD job type2 -> file29 VOICE2.STR'},'audio_wait':'62/01 waits for shared sound queue count 801565F9==0, CD pending u32(80150D54)==0, CD state u32(80150D50)==2; not a voice-only completion flag','signal_wait':'69 tests then clears one indexed bit in 80153554; 6A sets an indexed bit','instruction_gates':{hex(a):hex(v)for a,v in GATES.items()}},'resume':{'run':run,'boundary_checks':boundary_checks,'events_sha256':sha((resume/'events.jsonl').read_bytes()),'observer_field_names':{'audio_flag':'shared sound queue count at 801565F9, not a boolean voice-end flag','audio_state':'CD state at 80150D50','audio_pending':'CD pending at 80150D54'},'selected_events':public_events,'exec_summaries':summary,'visuals':points,'prior_replay_matching_pixels':matching,'no_map_loader_hits':not any(e['kind']=='map_loader'for e in events),'no_input_actions':True},'f_inputs':fr,'limits':['Independent title is observed in OpenBIOS/software-renderer captures; timing is emulator-frame timing, not hardware performance','Sound enqueue and completion predicate are observed, not waveform or spoken-content verification','900-frame replay does not reach input release and uses no controller input','Existing run07/run08 place the end of opening events before visible move-range/system menu; exact input-enable write is unidentified','F executable/scenario presence and hashes do not establish F internal UI order','No all-stage coverage, game modification, or UI transplant is attempted']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--replay',type=Path,required=True);p.add_argument('--resume',type=Path,required=True);p.add_argument('--f-input',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    require(not os.path.lexists(a.output),'Output must be a new path; no overwrite/symlink/hardlink output')
    inputs=[a.exe,a.replay,a.resume]+([a.f_input]if a.f_input else[])
    for original in inputs:
        require(a.output.resolve()!=original.resolve() and original.resolve() not in a.output.resolve().parents,'Output aliases or is inside protected input')
    before=sha(a.exe.read_bytes());report=build(a.exe,a.replay,a.resume,a.f_input);require(sha(a.exe.read_bytes())==before,'EXE changed');a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS: title boundary, original EXE unchanged; no source binary payload output')
if __name__=='__main__':main()
