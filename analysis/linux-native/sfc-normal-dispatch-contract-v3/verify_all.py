#!/usr/bin/env python3
# Private authored static verification; no new license grant.
import hashlib,json
from check_route import check,HERE,ROOT
from check_main import verify

def run():
 pins=json.loads((HERE/'source-pins.json').read_text())
 for path,digest in pins['files'].items():
  if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:raise ValueError('source identity '+path)
 result=check()
 if result!=json.loads((HERE/'evaluation.json').read_text()):raise ValueError('source evaluation changed')
 main=verify(result)
 if main!=json.loads((HERE/'main-evaluation.json').read_text()):raise ValueError('main evaluation changed')
 return {k:v for k,v in main.items() if k!='cases'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
