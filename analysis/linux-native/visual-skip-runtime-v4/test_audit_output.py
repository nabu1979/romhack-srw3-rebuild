"""Only three cumulative host counters may be emitted by the explicit test opt-in."""
from pathlib import Path
import re
root=Path(__file__).resolve().parent/'.build'
lines=(root/'audit.log').read_text().splitlines()
if not lines:raise RuntimeError('opt-in emitted no audit')
previous=(0,0,0)
for line in lines:
    match=re.fullmatch(r'\[srw-visual-scope\] begin=(\d+) normal_end=(\d+) cancel=(\d+)',line)
    if match is None:raise RuntimeError('unexpected audit field or content')
    current=tuple(map(int,match.groups()))
    delta=tuple(x-y for x,y in zip(current,previous))
    if delta not in [(1,0,0),(0,1,0),(0,0,1)]:raise RuntimeError('not exactly one accepted host transition')
    if current[0]<current[1]+current[2]:raise RuntimeError('more closures than accepted begins')
    previous=current
if previous!=(10,3,7):raise RuntimeError('unexpected final host test counters: '+str(previous))
for name in ['audit-off.log','audit-other.log']:
    if (root/name).read_bytes():raise RuntimeError('non-opt-in process emitted audit')
print('PASS host audit opt-in: 20 transition lines, only begin/normal_end/cancel; explicit off and non-1 silent')
