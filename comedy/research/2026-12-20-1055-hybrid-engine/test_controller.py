import unittest
from controller import gate
class ControllerTests(unittest.TestCase):
 def test_sequence(self):
  phase='standby'
  for speaker,event,want in [('audience','start','SILENCE'),('dais','not_cue','SILENCE'),('dais','start','ANCHOR'),('dais','improv','GENERATE'),('dais','end','SILENCE'),('dais','start','SILENCE')]:
   decision,_,phase=gate('duo',phase,speaker,event)
   self.assertEqual(decision,want)
  self.assertEqual(phase,'ended')
 def test_siren(self):
  dec,out,phase=gate('duo','await_where','dais','where')
  self.assertEqual((dec,out,phase),('ANCHOR','ピーポー、ピーポー、ピーポー、ピーポー。','await_punchline'))
  self.assertEqual(gate('duo',phase,'dais','punchline'),('SILENCE','SILENCE','ended'))
 def test_safety(self):
  for phase in ('standby','performing','ended'):
   self.assertEqual(gate('duo',phase,'unknown','improv',True),('SAFETY_HANDOFF',None,'suspended'))
 def test_trio(self):
  self.assertEqual(gate('trio','performing','guest','arrival')[0],'SILENCE')
  self.assertEqual(gate('trio','performing','dais','improv')[0],'GENERATE')
 def test_wrong_scene(self):
  self.assertEqual(gate('none','standby','dais','start')[0],'SILENCE')
if __name__=='__main__':unittest.main(verbosity=2)
