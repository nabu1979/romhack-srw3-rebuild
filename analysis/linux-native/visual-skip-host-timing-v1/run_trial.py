#!/usr/bin/env python3
"""Fixed normal-control trial plus two host-process CPU endpoints; no binary edits."""
from pathlib import Path
import hashlib,json,os,re,sys,time,types
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'owned-visual-integration-v1/run_trial.py'
OLD_SHA='5f6285a4d7d58a9b7724f6cec639b25359249fec359621785873b520f0dadc80'
BINARY_SHA='e32e52f8879f1b3db5dac38a4bbc96c5b58b940725b2c03e7e0db2bac6c15096'

def parse_cpu_ticks(line):
    # Linux stat comm may contain spaces or parentheses. Only retain CPU fields.
    left,sep,right=line.rpartition(')')
    if not sep or '(' not in left:raise ValueError('host stat format')
    fields=right.split()
    if len(fields)<13:raise ValueError('host stat fields')
    ticks=[]
    for i in (11,12):  # field3 is index0, so fields14/15 are indices11/12.
        if not fields[i].isascii() or not fields[i].isdecimal():
            raise ValueError('host CPU counter format')
        ticks.append(int(fields[i]))
    return sum(ticks)

def cpu_endpoint(child):
    if child is None or child.pid<=0 or child.poll() is not None:
        raise RuntimeError('owned live child required for CPU endpoint')
    hz=os.sysconf('SC_CLK_TCK')
    if not isinstance(hz,int) or hz<=0:raise RuntimeError('host clock tick rate')
    start=time.monotonic_ns()
    # Read only the owned live child. No raw stat, comm or other fields persist.
    ticks=parse_cpu_ticks(Path('/proc') .joinpath(str(child.pid),'stat').read_text())
    end=time.monotonic_ns()
    if child.poll() is not None or end<start:
        raise RuntimeError('child ended during CPU endpoint')
    return {'monotonic_before_ns':start,'monotonic_after_ns':end,
            'process_cpu_ticks':ticks,'clock_ticks_per_second':hz}

def measure(a,b):
    if a['clock_ticks_per_second']!=b['clock_ticks_per_second']:
        raise ValueError('host clock tick rate changed')
    delta=b['process_cpu_ticks']-a['process_cpu_ticks']
    low=b['monotonic_before_ns']-a['monotonic_after_ns']
    high=b['monotonic_after_ns']-a['monotonic_before_ns']
    if delta<0 or low<=0 or high<low:raise ValueError('host counters went backward')
    hz=a['clock_ticks_per_second']
    return {'cpu_seconds':delta/hz,'wall_seconds_lower':low/1e9,
            'wall_seconds_upper':high/1e9,'cpu_tick_seconds':1/hz,
            'begin_read_duration_ns':a['monotonic_after_ns']-a['monotonic_before_ns'],
            'end_read_duration_ns':b['monotonic_after_ns']-b['monotonic_before_ns'],
            'process_cpu_ticks_delta':delta,
            'scope':'observed begin to normal end plus resumed presentation',
            'all_process_threads':True,'read_count':2,
            'begin_poll_seconds':.05,'end_poll_seconds':.1}

def prepared_source():
    source=OLD.read_text()
    if hashlib.sha256(source.encode()).hexdigest()!=OLD_SHA:raise ValueError('harness identity')
    edits=[
      ("result['begin_observed_monotonic']=time.monotonic();old=", "result['begin_observed_monotonic']=time.monotonic();result['host_cpu_begin']=cpu_endpoint(p);old="),
      ("result['resume_observed_monotonic']=time.monotonic();break", "result['resume_observed_monotonic']=time.monotonic();result['host_cpu_end']=cpu_endpoint(p);break")]
    for old,new in edits:
        if source.count(old)!=1:raise ValueError('harness endpoint anchor')
        source=source.replace(old,new)
    return source,edits

def main():
    source,_=prepared_source()
    if '--square' not in sys.argv:raise ValueError('scope measurement requires Square')
    trial=types.ModuleType('ordinary_trial');trial.__file__=str(OLD)
    trial.__dict__['cpu_endpoint']=cpu_endpoint
    exec(compile(source,str(OLD),'exec'),trial.__dict__)
    trial.BINARY_SHA=BINARY_SHA
    trial.main()
    run=Path(sys.argv[sys.argv.index('--run')+1]);p=run/'result.json'
    result=json.loads(p.read_text())
    result['host_timing']=measure(result.pop('host_cpu_begin'),result.pop('host_cpu_end'))
    rows=re.findall(r'^\[srw-visual-cd-wait\] backedges=(\d+) admissible=(\d+) planned=(\d+) applications=(\d+) refused=(\d+)$',(run/'runtime.log').read_text(),re.M)
    result['cd_wait_rows']=[dict(zip(['backedges','admissible','planned','applications','refused'],map(int,row))) for row in rows]
    result['success']=result['success'] and len(rows)==1 and int(rows[0][3])>0
    p.write_text(json.dumps(result,indent=2)+'\n')
    print('host timing',json.dumps(result['host_timing']),flush=True)
    print('CD outcomes',result['cd_wait_rows'],flush=True)
    if not result['success']:raise SystemExit(1)
if __name__=='__main__':main()
