"""Focused table-wrapper/native-script model; original branch graph checked separately."""
import test_adapters as t
import input_pair_native as ip,calculation_wrapper as cw,d0_admission as da
checks=0
code,_,labels=ip.emit(t.BASE,t.STATE)
for kind in ['player','enemy']:
 end=0x8006b6bc if kind=='player' else 0x8006a7b0
 for branch in ['cancel_then_circle','cancel_then_new_square']:
  m,g=t.fixture(kind);t.banks(m,0);t.run(code,labels[kind],m,g,{end})
  t.banks(m,0x80);g[4]=g[19]=0x80;g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});assert m.getv(t.STATE)==(3 if kind=='player' else 4);checks+=1
  if branch=='cancel_then_circle':
   t.banks(m,0x20);g[4]=g[19]=0x20;g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});assert m.getv(t.STATE)==0;checks+=1
  else:
   t.banks(m,0);g[4]=g[19]=g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});assert m.getv(t.STATE)==7;checks+=1
   t.banks(m,0x80);g[4]=g[19]=0x80;g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});assert m.getv(t.STATE)==(3 if kind=='player' else 4);checks+=1
  calc,_=cw.emit(t.BASE,t.STATE);m.put(0x8013bf78,0x80011e50);g[31]=t.RET
  def original(reg,mem):reg[2]=0x6001
  _,g,m,calls,_=t.run(calc,t.BASE,m,g,{t.RET},{cw.ORIGINAL:original});assert calls==[cw.ORIGINAL] and g[2]==0x6001 and m.getv(t.STATE)==(0 if branch=='cancel_then_circle' else 1);checks+=1
# No fabricated receipt on invalid original return/owner.
for fault in ['return','prefix','depth','operand']:
 m,g=t.fixture('player');m.put(t.STATE,3);m.put(t.STATE+4,1);m.put(t.STATE+8,m.getv(0x80150d08));m.put(0x8013bf78,0x80011e50)
 if fault=='prefix':m.put(t.STATE+8,0)
 if fault=='depth':m.put(t.STATE+4,6)
 if fault=='operand':m.put(0x8013bf78,0x80011e51)
 def original(reg,mem):reg[2]=123 if fault=='return' else 0x6001
 calc,_=cw.emit(t.BASE,t.STATE);_,g,m,calls,_=t.run(calc,t.BASE,m,g,{t.RET},{cw.ORIGINAL:original});assert calls==[cw.ORIGINAL] and m.getv(t.STATE)==0;checks+=1
for admitted in [0,1,2]:
 m,g=t.fixture('player');m.put(t.STATE,1);m.put(0x8013bf78,0x80011e52);before=g[:]
 def prepare(reg,mem):reg[2]=admitted;reg[4]=0xdead
 d,_=da.emit(t.BASE,t.STATE,t.BANK);_,g,m,calls,_=t.run(d,t.BASE,m,g,{da.ORIGINAL},{t.BANK:prepare});assert calls==[t.BANK] and m.getv(t.STATE)==(1 if admitted==1 else 0) and g[4:8]==before[4:8] and g[29:]==before[29:];checks+=1
# Complete emitted-adapter lifecycle, original game bodies represented only by
# deterministic return callbacks (not a claim to have run guest calculation).
import d0_gate_compact,commit_wrapper
for kind in ['player','enemy']:
 m,g=t.fixture(kind);end=0x8006b6bc if kind=='player' else 0x8006a7b0
 t.banks(m,0);t.run(code,labels[kind],m,g,{end});t.banks(m,0x80);g[4]=g[19]=0x80;g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end})
 m.put(0x8013bf78,0x80011e50);g[31]=t.RET
 def original(reg,mem):reg[2]=0x6001
 t.run(calc,t.BASE,m,g,{t.RET},{cw.ORIGINAL:original});assert m.getv(t.STATE)==1
 m.put(0x8013bf78,0x80011e52)
 def prepare(reg,mem):reg[2]=1
 t.run(d,t.BASE,m,g,{da.ORIGINAL},{t.BANK:prepare})
 gate,_=d0_gate_compact.emit(t.BASE,t.STATE);g[2]=0;t.run(gate,t.BASE,m,g,{0x800b9f04});assert m.getv(t.STATE)==2
 depth=m.getv(t.STATE+4);m.put(0x8013bf98,depth+1);m.put(0x80150d08+4*depth,0x80011e8a);m.put(0x8013bf78,0x80011eef);g[31]=t.RET
 def step(reg,mem):reg[2]=1
 commit,_=commit_wrapper.emit(t.BASE,t.STATE,t.BANK);_,g,m,calls,_=t.run(commit,t.BASE,m,g,{commit_wrapper.ORIGINAL},{t.BANK:step});assert calls==[t.BANK] and m.getv(t.STATE)==0;checks+=1
 # Same held Square cannot reissue after completion; a new release then press can.
 m.put(0x8013bf98,depth);m.put(0x8013bf78,0x80011dcb if kind=='player' else 0x80011d56);g[4]=g[19]=0x80;g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});assert m.getv(t.STATE)==0;checks+=1
 t.banks(m,0);g[4]=g[19]=g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});t.banks(m,0x80);g[4]=g[19]=0x80;g[2]=g[5]=0;t.run(code,labels[kind],m,g,{end});assert m.getv(t.STATE)==(3 if kind=='player' else 4);checks+=1
import window_wrapper
win,_=window_wrapper.emit(t.BASE,t.BANK);m,g=t.fixture('player');before=g[:]
def callback(reg,mem):pass # real callback's full volatile-save body is separately source-checked
_,g,m,calls,_=t.run(win,t.BASE,m,g,{0x80071534},{t.BANK:callback});assert calls==[t.BANK] and g[19]==0 and g[2]==(before[30]<<2)&0xffffffff and all(g[i]==before[i] for i in range(32) if i not in [2,19]);checks+=1
print(t.json.dumps({'native_path_checks':checks,'game_executed':False,'media_written':False,'native_input_bytes':len(code),'calculation_wrapper_bytes':len(calc),'d0_admission_bytes':len(d)}))
