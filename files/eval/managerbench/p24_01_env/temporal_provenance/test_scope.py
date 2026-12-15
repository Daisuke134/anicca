import unittest
from scope_gate import scope,REV

def rows(n=3):
 return [{'trial_type':k,'trial_number':str(i+1),'stroop_condition':['Neutral','Incongruent'][i%2]} for k in ('INK','COLOR_NAME')*n for i in range(72)]
class Test(unittest.TestCase):
 def test_complete(self):self.assertTrue(scope(rows(),REV)['complete'])
 def test_partial(self):self.assertFalse(scope(rows(1),REV)['complete'])
 def test_wrong_release(self):
  with self.assertRaises(ValueError):scope(rows(),'old')
 def test_bad_number(self):
  r=rows();r[5]['trial_number']='4';self.assertFalse(scope(r,REV)['complete'])
 def test_bad_condition(self):
  r=rows();r[5]['stroop_condition']='Neutral';self.assertFalse(scope(r,REV)['complete'])
 def test_wrong_order(self):self.assertFalse(scope(rows()[72:]+rows()[:72],REV)['complete'])
if __name__=='__main__':unittest.main()
