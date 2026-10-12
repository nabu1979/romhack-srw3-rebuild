# SPDX-License-Identifier: MIT
import itertools
import random
import tempfile
import unittest
from pathlib import Path
from codec import decode,encode,matches,Writer
from inspect_capacity import fresh_json,inspect,load_decoder

def independent_minimum(data):
    # Deliberately separate exhaustive token graph. Keep total control bits as
    # an unbounded dimension, then charge ceil(bits/8) only at end.
    states=[{} for _ in range(len(data)+1)]; states[0][0]=0
    for i in range(len(data)):
        tokens={(1,1,1)}
        for distance in range(1,i+1):
            length=0
            while length<min(256,len(data)-i) and data[i+length]==data[i+length-distance]:
                length+=1
            for count in range(2,length+1):
                if distance<=256 and count<=5:tokens.add((count,4,1))
                if distance<=8192:
                    tokens.add((count,2,2 if 3<=count<=9 else 3))
        for bits,payload in states[i].items():
            for count,k,size in tokens:
                prior=states[i+count].get(bits+k,10**9)
                states[i+count][bits+k]=min(prior,payload+size)
    return min(payload+3+(bits+2+7)//8 for bits,payload in states[-1].items())

class CapacityTests(unittest.TestCase):
    def test_exhaustive_binary_optimality(self):
        for length in range(9):
            for values in itertools.product(range(2),repeat=length):
                data=bytes(values); encoded,_=encode(data)
                self.assertEqual(len(encoded),independent_minimum(data))
                self.assertEqual(decode(encoded),(data,len(encoded)))
    def test_exact_longest_matches(self):
        rng=random.Random(17)
        for _ in range(40):
            data=bytes(rng.randrange(4) for _ in range(40))
            for i,(s,sd,l,ld) in enumerate(matches(data)):
                short=longest=1
                for j in range(i):
                    length=0
                    while length<min(256,len(data)-i) and data[j+length]==data[i+length]:length+=1
                    if i-j<=256:short=max(short,min(5,length))
                    if i-j<=8192:longest=max(longest,length)
                self.assertEqual((s,l),(short,longest))
    def test_control_boundaries_and_overlap(self):
        for data in (b'',b'X'*600,bytes(range(256))*3,b'abcd'*70,b'abcdefgh'+b'q'*257+b'abcdefgh'):
            encoded,_=encode(data);self.assertEqual(decode(encoded),(data,len(encoded)))
    def test_long_distance_and_length_256(self):
        w=Writer()
        raw=bytes(i%251 for i in range(8192))
        for value in raw:w.bits(1,1);w.payload([value])
        w.bits(1,2);w.payload([0,0,255])
        w.bits(1,2);w.payload([0,0,0])
        self.assertEqual(decode(bytes(w.data)),(raw+raw[:256],len(w.data)))
    def test_short_distance_256(self):
        w=Writer();raw=bytes(range(256))
        for value in raw:w.bits(1,1);w.payload([value])
        w.bits(3,4);w.payload([0]);w.bits(1,2);w.payload([0,0,0])
        self.assertEqual(decode(bytes(w.data))[0],raw+raw[:5])
    def test_input_and_output_bounds(self):
        for data in (b'',b'\x80',b'\x00\x00',b'\x40\x00\x01'):
            with self.assertRaises(ValueError):decode(data)
        encoded,_=encode(b'abc')
        with self.assertRaises(ValueError):decode(encoded,2)
        with self.assertRaises(ValueError):encode(bytes(65537))
    def test_exe_identity_fail_closed(self):
        with self.assertRaises(ValueError):inspect(b'x',b'y',decode,{})
    def test_fresh_output_and_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'source';path.write_text('immutable')
            with self.assertRaises(ValueError):fresh_json(path,{},[path])
            out=Path(directory)/'out';fresh_json(out,{},[path])
            with self.assertRaises(FileExistsError):fresh_json(out,{},[path])
            self.assertEqual(path.read_text(),'immutable')
    def test_independent_reviewer_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'fake.py';path.write_text('raise RuntimeError("must not execute")')
            with self.assertRaises(ValueError):load_decoder(path)

if __name__=='__main__':unittest.main()
