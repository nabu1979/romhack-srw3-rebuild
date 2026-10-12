#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Evaluate producer acceptance holes with RAM-only read overlays.

Original files are never modified. This is deliberately separate from the
independent audit, which does not import or execute producer analysis code.
"""
import argparse
import importlib.util
import json
from pathlib import Path
from audit_runtime import require, file_digest, decode_record, border_reference


class ReadOverlay:
    def __init__(self,path,overrides):
        self.path,self.overrides=path,overrides
    def __truediv__(self,name):
        return ReadOverlay(self.path/name,self.overrides)
    def read_bytes(self):
        return self.overrides.get(self.path.name,self.path.read_bytes())
    def read_text(self):
        return self.path.read_text()
    def exists(self):
        return self.path.exists()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    root=args.root.resolve()
    require(root/'frames/runtime-review' in args.output.resolve().parents and not args.output.exists(),'Fresh review output required')
    producer=root/'frames/runtime-prototype/public/analyze_runtime.py'
    b=root/'frames/runtime-prototype/private/baseline-02'
    c=root/'frames/runtime-prototype/private/candidate-02'
    image=c/'capture-008880.pixels'
    before=(file_digest(producer),file_digest(image))
    spec=importlib.util.spec_from_file_location('runtime_producer_for_guard_probe',producer)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    face=bytearray(image.read_bytes())
    face[(20*320+8)*2]^=1
    result_face=module.analyze(b,ReadOverlay(c,{image.name:bytes(face)}))
    require(result_face['comparisons']['face_rectangle_pixel_differences']==1,'Portrait probe did not create one difference')
    f=(root/'private/f-ui-reference/extracted/boot.exe').read_bytes()
    fa,_=decode_record(f,0x80036bb0)
    fm,_=decode_record(f,0x8004d8b8)
    opaque,_=border_reference(fa,fm)
    x,y,_=opaque[0]
    border=bytearray(image.read_bytes())
    border[((y+8)*320+x)*2]^=1
    result_border=module.analyze(b,ReadOverlay(c,{image.name:bytes(border)}))
    require(result_border['comparisons']['fully_matching_both_frame_captures']==88,'Border probe did not exclude exactly one capture')
    many_bad={}
    for meta in c.glob('capture-*.json'):
        state=json.loads(meta.read_text())['state']
        if meta.stem != image.stem and all(state['layers'][str(layer)]['active'] for layer in (0,1)):
            raw=bytearray(meta.with_suffix('.pixels').read_bytes())
            raw[((y+8)*320+x)*2]^=1
            many_bad[meta.with_suffix('.pixels').name]=bytes(raw)
    require(len(many_bad)==88,'Expected 88 corrupted both-active captures')
    result_many=module.analyze(b,ReadOverlay(c,many_bad))
    require(result_many['comparisons']['fully_matching_both_frame_captures']==1,'One-good-capture probe failed')
    require(before==(file_digest(producer),file_digest(image)),'Probe changed source')
    out={'source_unchanged':True,'producer_sha256':before[0],
         'probe_count':3,'producer_analyzer_returned_without_exception_for':[
             {'fault':'one portrait pixel changed','reported_face_pixel_differences':1},
             {'fault':'one opaque border pixel changed in one both-active capture','good_captures_remaining':88},
             {'fault':'88 corrupted both-active border captures with just one good capture','good_captures_remaining':1}],
         'interpretation':'The saved genuine dataset passes the stricter independent audit. The producer analyzer PASS alone is insufficient for these two properties.',
         'raw_mutations_written_to_disk':False}
    with args.output.open('x') as stream:
        json.dump(out,stream,indent=2,sort_keys=True)
        stream.write('\n')
    print('PASS: three probes of two producer guard gaps; original files unchanged')


if __name__=='__main__':
    main()
