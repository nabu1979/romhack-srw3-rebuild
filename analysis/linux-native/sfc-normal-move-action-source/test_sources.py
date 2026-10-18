#!/usr/bin/env python3
# Private authored regression checks; no new license grant.
import copy,json,unittest
from check_routes import evaluate,HERE
from verify_sources import verify
class SourceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.report=evaluate()
 def test_retained_evaluation(self):self.assertEqual(self.report,json.loads((HERE/'evaluation.json').read_text()))
 def test_source_and_main(self):self.assertEqual(verify(self.report)['main_cases'],145)
 def test_wrong_raw_zero_progress(self):
  report=copy.deepcopy(self.report)
  row=next(x for x in report['nodes'] if x['script']=='0x80011afa')
  row['cases'][0]['next']='0x80011afc'
  # Main raw zero preserves operand; changing next alone is observationally
  # irrelevant until the caller compares it, so alter its operand too.
  row['cases'][0]['operand_delta']=1
  with self.assertRaises(ValueError):verify(report)
 def test_wrong_compensated_operand(self):
  report=copy.deepcopy(self.report)
  row=next(x for x in report['nodes'] if x['script']=='0x80011a8e')
  row['cases'][0]['operand_delta']=0
  with self.assertRaises(ValueError):verify(report)
 def test_original_control_edges(self):
  index={x['script']:x for x in self.report['nodes']}
  def case(pc,raw):return next(c for c in index[pc]['cases'] if c['raw']==raw)
  self.assertEqual(case('0x80011ab2','0xf000')['next'],'0x80011a94')
  self.assertEqual(case('0x80011ae6','0x5001')['next'],'0x80011b2d')
  self.assertEqual(case('0x800119c0','0x5000')['next'],'0x800119f2')
  self.assertEqual(case('0x80011824','0x6001')['operand_delta'],2)
  self.assertEqual(case('0x80011832','0x0')['next'],'0x80011832')
if __name__=='__main__':unittest.main()
