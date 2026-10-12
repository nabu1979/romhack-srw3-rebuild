# SPDX-License-Identifier: MIT
import unittest
from inspect_boundary import decode_call
class CallTests(unittest.TestCase):
    def decode(self,code):
        base=0x1000
        def read(a,n):
            data=code[a-base:a-base+n]
            if len(data)!=n:raise ValueError('Truncated operand')
            return data
        return decode_call(read,base)
    def test_forward_calls(self):
        for opcode,width in [(5,2),(6,4)]:
            c=self.decode(bytes([opcode])+int(23).to_bytes(width,'little',signed=True))
            self.assertEqual(c['target'],0x1018);self.assertEqual(c['return'],0x1001+width)
    def test_backward_calls(self):
        for opcode,width in [(5,2),(6,4)]:
            c=self.decode(bytes([opcode])+int(-23).to_bytes(width,'little',signed=True))
            self.assertEqual(c['target'],0xfea);self.assertEqual(c['return'],0x1001+width)
    def test_base_is_operand(self):
        self.assertEqual(self.decode(bytes([5,0,0]))['target'],0x1001)
    def test_wrong_opcode_rejected(self):
        for opcode in (0,4,7,255):
            with self.assertRaises(ValueError):self.decode(bytes([opcode,0,0,0,0]))
    def test_truncated_operand_rejected(self):
        for opcode,width in [(5,2),(6,4)]:
            for n in range(width):
                with self.assertRaises(ValueError):self.decode(bytes([opcode])+bytes(n))
    def test_full_signed_extremes(self):
        for opcode,width in [(5,2),(6,4)]:
            for value in (-2**(8*width-1),2**(8*width-1)-1):
                self.assertEqual(self.decode(bytes([opcode])+value.to_bytes(width,'little',signed=True))['target'],0x1001+value)
if __name__=='__main__':unittest.main()
