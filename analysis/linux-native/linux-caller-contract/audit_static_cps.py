"""Read private generated C and emit metadata only; no game source copying."""
from pathlib import Path
import re,json,hashlib
b=Path(__file__).resolve().parents[2];g=b/'private/project/generated'
a=g/'SLPS_025.30_full_136.c';p=g/'SLPS_025.30_full_137.c';s=p.read_text()
start=s.index('void func_8009510C');end=s.index('void func_',start+8);body=s[start:end];entry=body[:body.index('debug_server_log_call_entry')]
calls=re.findall(r'CPS jal -> (0x[0-9A-F]+)',body)
r={'scope':'Static private generated-C metadata only; not dynamic association proof','input_boot_sha256':'2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','psxrecomp_revision':'53a057f548cd1f93f1b4d8300caaeded72f4160d','private_source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest(),a.name:hashlib.sha256(a.read_bytes()).hexdigest()},'callee':'8009510C','continuation_case_count':len(re.findall(r'case 0x',entry)),'cps_helper_callsite_count':len(calls),'distinct_helper_targets':sorted(set(calls)),'native_sync_call_assumed':False,'runtime_modified':False}
assert r['continuation_case_count']==74 and len(calls)==9
(Path(__file__).parent/'static_cps.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
