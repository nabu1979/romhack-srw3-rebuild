# SPDX-License-Identifier: MIT
"""Read-only terminal sound-slot/callback comparison, with narrow source anchors."""
import argparse,hashlib,json,struct
from pathlib import Path
from summarize_original import check,digest

def inspect(base):
    base=Path(base);p=base/'battle-skip/boundary-prototype/private';exe=(base/'private/inputs/ps1-extracted/boot.exe').read_bytes()
    check(digest(exe)=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','Original source')
    spans=[('dialogue_writer',0x800d3dec,0x800d4100),('alternate_dialogue_writer',0x800d4100,0x800d42f8),
           ('battle_render_consumer',0x800cfaf8,0x800d012c),('next_battle_reset',0x800cc2ac,0x800cc328),
           ('normal_cleanup',0x800d7038,0x800d70c8),('callback_unlink',0x800cc6f8,0x800cc748),
           ('sound_stop',0x80057070,0x80057108),('sound_bank_release',0x80057108,0x80057178)]
    states={}
    for name,rel in [('original_return','original-observe-01/animation-return-1.ram'),('candidate_entry','candidate-consumers-02/cleanup-entry-1.ram'),
                     ('candidate_return','candidate-consumers-02/cleanup-return-1.ram'),('original_final','original-observe-01/final.ram'),('candidate_final','candidate-consumers-02/final.ram')]:
        ram=(p/rel).read_bytes();check(len(ram)==0x200000,'Complete RAM')
        def u32(a):return struct.unpack_from('<I',ram,a&0x1fffff)[0]
        region=ram[0x156a10:0x156a34]
        states[name]={'ram_sha256':digest(ram),'sound_slots_sha256':digest(region),'flags':u32(0x80156cb8),'battle_callback':u32(0x8015bd44),'graphics_callback':u32(0x8015bd3c),'sound_command_queue':ram[0x1565f9]}
        if name=='candidate_entry':before=region
        if name=='candidate_return':after=region
    for name in ('original_return','candidate_return','original_final','candidate_final'):
        check(states[name]['sound_slots_sha256']==states['original_return']['sound_slots_sha256'],'Different terminal sound slots')
        check(states[name]['battle_callback']==states[name]['graphics_callback']==states[name]['sound_command_queue']==0,'Terminal callback or queue not zero')
    check(states['original_final']['flags']^states['candidate_final']['flags']==0x800,'Unexpected flag difference')
    changed=sum(a!=b for a,b in zip(before,after));check(changed==5,'Expected five cleanup slot-byte changes')
    return {'source_exe_sha256':digest(exe),'source_spans':[{'name':n,'start':a,'end_exclusive':b,'sha256':digest(exe[a-0x8000f800:b-0x8000f800])}for n,a,b in spans],
            'sound_owned_region':{'start':0x80156a10,'bytes':36,'candidate_cleanup_changed_bytes':changed,'post_cleanup_and_final_match':True},'boundaries':states,
            'presentation_flag':{'mask':0x800,'writers':[0x800d40d8,0x800d42e4],'render_consumer':0x800d0020,'next_battle_reset_store':0x800cc324,
                                 'classification':'Dialogue presentation residue; cleanup removes render callbacks but leaves bit. Next battle init clears it. All indirect consumers not proven.'},
            'sound_contract':{'stop_owner':0x80057070,'bank_release_owner':0x80057108,'candidate_active_sequence_slots':1,'candidate_released_bank_slots':1,'callbacks_detached':True,
                              'coverage':'Original callee source plus captured state transitions. No original exact cleanup-entry RAM, full SPU register/waveform or all sound-engine proof.'}}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();s=json.dumps(inspect(a.base),indent=2)+'\n'
    if a.output:
        with a.output.open('x')as f:f.write(s)
    else:print(s,end='')
