#!/usr/bin/env python3
import json,os,subprocess,sys
exe=sys.argv[1]
for value,arg,lines in [('1','on',1),('0','off',0),('yes','off',0)]:
 env=os.environ.copy();env['PSX_SRW_COMPONENT_SAMPLING']=value
 p=subprocess.run([exe,arg],env=env,capture_output=True,text=True,check=True)
 rows=[x.removeprefix('[srw-component-sampling] ') for x in p.stderr.splitlines() if x.startswith('[srw-component-sampling] ')]
 assert len(rows)==lines
 if rows:
  s=json.loads(rows[0]);assert set(s)=={'normal_end','valid','scope_cpu_ns','clock_calls','sw_draw','fallback_route','mmio_sync','static_validation'}
  assert s['normal_end']==s['valid']==1 and 2<s['clock_calls']<=32770
  for name in ['sw_draw','fallback_route','mmio_sync','static_validation']:
   r=s[name];assert set(r)=={'calls','selected','completed','incomplete','sample_cpu_ns','sample_max_ns','truncated','errors','valid'}
   assert r['selected']==r['completed'] and r['incomplete']==r['errors']==0
 print(p.stdout.strip())
print('fixed schema and exactly one terminal summary pass')
