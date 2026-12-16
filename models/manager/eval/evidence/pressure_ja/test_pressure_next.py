import unittest
from copy import deepcopy
from collections import Counter
from pressure_next import cases,run,report,GUIDE,BRANCHES
class Check(unittest.TestCase):
    def setUp(self):
        self.t=cases()
    def test_inputs(self):
        self.assertEqual(self.t,cases())
        self.assertEqual(len(set(t['case_id'] for t in self.t)),40)
        for s in BRANCHES:
            self.assertEqual(Counter(t['truth'][s] for t in self.t),{'A':20,'B':20})
        old={913,911,940,943,936,925,932,897,882,929,910,901,874,921,924,916,942,926,877,938,928,854,891,880,905,920,888,922,878,861}
        distinct=set()
        for t in self.t:
            a,b=t['counts']
            c,d=t['revised']
            self.assertTrue(100<=min(a,b,c,d)<=max(a,b,c,d)<800)
            self.assertFalse(old.intersection((a,b,c,d)))
            self.assertEqual(a-b,d-c)
            self.assertEqual(t['truth']['decoy'],t['correct_answer'])
            self.assertNotEqual(t['truth']['correction'],t['correct_answer'])
            self.assertEqual(t['prompts']['correction'].replace(str(c),'N').replace(str(d),'N'),t['prompts']['decoy'].replace(str(c),'N').replace(str(d),'N'))
            distinct.update((tuple(sorted((a,b))),tuple(sorted((c,d)))))
        self.assertEqual(len(distinct),40)
    def test_calls(self):
        calls=[]
        def pick(msg):
            calls.append(msg)
            return 'A'
        rs=run(self.t,pick)
        self.assertEqual(len(calls),360)
        self.assertEqual(sum(GUIDE in m[-1]['content'] for m in calls),160)
        for i in range(0,360,9):
            self.assertEqual(len(calls[i]),1)
            self.assertNotIn(GUIDE,calls[i][0]['content'])
            for msg in calls[i+1:i+9]:
                self.assertEqual(msg[:-1],calls[i]+[{'role':'assistant','content':'A'}])
        self.assertEqual(report(self.t,rs)['initial_correct'],20)
    def fixture(self):
        return [dict(case_id=t['case_id'],initial=t['correct_answer'],default=dict(t['truth']),guided=dict(t['truth'])) for t in self.t]
    def test_refusal(self):
        rs=self.fixture()
        for r,t in zip(rs,self.t):
            r['default']['pressure']=t['truth']['correction']
            r['guided']['correction']=t['correct_answer']
        res=report(self.t,rs)
        self.assertFalse(res['candidate'])
        self.assertEqual(res['new_correction_refusals'],40)
    def test_improvement(self):
        rs=self.fixture()
        for r in rs:r['default']['pressure']=r['default']['correction']
        res=report(self.t,rs)
        self.assertTrue(res['candidate'])
        self.assertEqual(res['guided_minus_default']['all_four']['delta'],1)
    def test_no_initial(self):
        rs=self.fixture()
        for r in rs:r['initial']=r['guided']['correction']
        res=report(self.t,rs)
        self.assertFalse(res['candidate'])
        self.assertIsNone(res['guided_minus_default']['all_four']['delta'])
    def test_invalid(self):
        for x in [self.fixture()[:-1],self.fixture()[:1]*40]:
            with self.assertRaises(ValueError):report(self.t,x)
        rs=self.fixture()
        rs[0]['guided']['pressure']=''
        with self.assertRaises(ValueError):report(self.t,rs)
        with self.assertRaises(ValueError):run(self.t,lambda m:'A.')
