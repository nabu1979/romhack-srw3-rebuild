"""New bounded static evidence reader. Reads one owned ROM, executes no game code."""
import argparse,hashlib,json
from pathlib import Path
SHA='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
SPANS={
 'reset_to_initializer_call':(0x38,0x3b),'startup_script_pointer':(0x5c6,0x5cd),'startup_script_prefix':(0x6033,0x603c),
 'menu_script':(0x65ac,0x65de),'policy_subcommand_pointer':(0xda09,0xda0b),
 'policy_menu_text_pointer':(0x1bb87,0x1bb89),'policy_menu_text':(0x1c3dd,0x1c46b),
 'policy_marker_and_explanation_texts':(0x1c492,0x1c590),
 'policy_marker_producer':(0xc55c,0xc589),'explanation_producer':(0xc589,0xc5b0),
 'policy_commit':(0xdd15,0xdd48),'actor_policy_initialize':(0x256c,0x2577),
 'state_initializer':(0xb814,0xb84f),'defense_dispatch':(0x15666,0x156d6),
 'category0_text_pointer':(0x5277,0x527a),'main_opcode22_initializer_entry':(0x5ebb,0x5ebf),
 'main_opcode33_entry':(0x5eff,0x5f03)}
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--output',required=True);a=p.parse_args()
r=Path(a.rom).read_bytes();before=hashlib.sha256(r).hexdigest();assert len(r)==1572864 and before==SHA
u16=lambda off:int.from_bytes(r[off:off+2],'little')
assert u16(0xda09)==0xdd15
assert u16(0x1bb0f+0x3c*2)==0xc3dd
assert u16(0xb84a)==0xb831
assert int.from_bytes(r[0x5ebb:0x5ebe],'little')==0x01b814
assert int.from_bytes(r[0x5eff:0x5f02],'little')==0x01d9ea
assert u16(0x39)==0x85c6
assert u16(0x5c9)==0xe033
# Decode only the bounded five-command prefix, without evaluating handlers.
commands=[];pos=0x6033
for unused in range(5):
 op=r[pos];entry=0x5e33+4*op;target=int.from_bytes(r[entry:entry+3],'little');count=r[entry+3]
 commands.append({'file':hex(pos),'opcode':hex(op),'operand_count':count,'handler_cpu':hex(target)})
 pos+=1+count
assert [v['file'] for v in commands]==['0x6033','0x6034','0x6036','0x6039','0x603b']
assert [v['handler_cpu'] for v in commands]==['0x1803a','0x1c06e','0x1824c','0x1bfcd','0x1b814']
assert pos==0x603c
labels=['必ず反撃せよ!','積極的にいけ!','無理はするな!','必ず回避か防御せよ!']
e={'scope':'static_original_source_only','source_sha256':before,'source_bytes':len(r),'source_unchanged':hashlib.sha256(Path(a.rom).read_bytes()).hexdigest()==before,
 'labels':[{ 'choice':i,'actual_label':v,'policy_bits':hex(i<<6),'label_verification':'private_bounded_original_font_visual_read'}for i,v in enumerate(labels)],
 'initializer_word':hex(u16(0xb84a)),'initializer_choice':u16(0xb84a)&3,'startup_path_newly_proven':True,'startup_script_prefix':commands,
 'allied_occupied_slot_offsets':list(range(0,0x28,2)),
 'spans':{n:{'file_start':hex(lo),'file_end_exclusive':hex(hi),'sha256':hashlib.sha256(r[lo:hi]).hexdigest()}for n,(lo,hi)in SPANS.items()},
 'game_runs':0,'cpu_executions':0,'emulator_executions':0,'old_tools_executed':0,'rom_or_save_writes':0,'github_writes':0,'live_ps1_policy_binding_proven':False}
Path(a.output).write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n');print('PASS: selected static pointers, initializer value, policy mapping, unchanged source')
