#!/usr/bin/env python3
"""Local-only normal-control/display requests for the authorized recovery tests.
New private authored utility; no third-party license grant. No guest inspection,
memory writes, breakpoints, execution hooks, or diagnostic trace commands.
"""
import argparse,json,socket
from pathlib import Path
ALLOWED={'press','screenshot_file','present_shot','present_shot_seq','savestate','savestate_status','quit'}
def query(port,command,args):
    if command not in ALLOWED:raise ValueError('normal-control/display allowlist')
    if command in {'screenshot_file','present_shot'}:
        p=Path(args.get('path','')).absolute();root=Path(__file__).resolve().parents[2]/'private'
        if p!=p.resolve() or root not in p.parents or p.exists():raise ValueError('fresh private image path required')
    with socket.create_connection(('127.0.0.1',port),timeout=3) as s:
        s.settimeout(15);s.sendall((json.dumps({'id':1,'cmd':command,**args})+'\n').encode());data=b''
        while len(data)<65536:
            chunk=s.recv(65536-len(data))
            if not chunk:break
            data+=chunk
            try:return json.loads(data)
            except json.JSONDecodeError:pass
    raise RuntimeError('missing/bounded response')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('port',type=int);ap.add_argument('command',choices=sorted(ALLOWED));ap.add_argument('arguments',nargs='?',default='{}');a=ap.parse_args();args=json.loads(a.arguments)
    if not isinstance(args,dict) or 'cmd' in args or 'id' in args:raise ValueError('invalid arguments')
    print(json.dumps(query(a.port,a.command,args),ensure_ascii=False))
