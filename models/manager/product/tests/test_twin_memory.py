import tempfile
import unittest

try:
    import mem0  # noqa: F401
    import fastembed  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False

from models.manager.product.twin_memory import big_five, build_profile

ANS = {'b5_e1': '5', 'b5_e2': '1', 'b5_a1': '3', 'b5_a2': '3', 'b5_c1': '2', 'b5_c2': '4',
       'b5_n1': '1', 'b5_n2': '5', 'b5_o1': '4', 'b5_o2': '2', 'risk': 'sure5000', 'goal_text': 'wake up'}


class Scoring(unittest.TestCase):
    def test_reverse_items(self):
        s = big_five(ANS)
        self.assertEqual(s['extraversion'], 5.0)   # (5 + (6-1)) / 2
        self.assertEqual(s['agreeableness'], 3.0)
        self.assertEqual(s['conscientiousness'], 2.0)  # (2 + (6-4)) / 2
        self.assertEqual(s['neuroticism'], 1.0)    # (1 + (6-5)) / 2
        self.assertEqual(s['openness'], 4.0)       # (4 + (6-2)) / 2

    def test_missing_item_omits_factor(self):
        a = dict(ANS); del a['b5_o2']
        self.assertNotIn('openness', big_five(a))
        self.assertEqual(build_profile(a)['goal_text'], 'wake up')


@unittest.skipUnless(HAVE, 'mem0ai + fastembed not installed')
class OneUserOneTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from models.manager.product.twin_memory import TwinMemory
        cls.t = TwinMemory.from_env(tempfile.mkdtemp())

    def test_one_profile_per_subject_and_idempotent(self):
        self.t.create('subj-A', ANS)
        self.t.create('subj-A', dict(ANS, b5_e1='4'))
        self.assertEqual(self.t.stats('subj-A')['profiles'], 1)
        self.assertEqual(self.t.profile('subj-A')['big_five']['extraversion'], 4.5)

    def test_isolation_and_delete(self):
        self.t.create('iso-A', ANS)
        self.t.create('iso-B', ANS)
        self.t.remember('iso-A', '飼っている猫の名前はミケです')
        self.t.remember('iso-B', '飼っている犬の名前はポチです')
        a = ' '.join(self.t.recall('iso-A', '猫の名前は?'))
        b = ' '.join(self.t.recall('iso-B', '猫の名前は?'))
        self.assertIn('ミケ', a)
        self.assertNotIn('ミケ', b)
        self.assertNotIn('ポチ', a)
        self.t.delete('iso-A')
        self.assertEqual(self.t.stats('iso-A'), {'memories': 0, 'profiles': 0})
        self.assertEqual(self.t.stats('iso-B')['profiles'], 1)


if __name__ == '__main__':
    unittest.main()


def test_semantic_map_and_missing_optional_keys():
    p = build_profile({'morning': 'h', 'sleep': '57', 'overwhelm': 'ow3', 'support': 'sp4', 'routine': 'rt3'})
    assert p['morning'] == 'getting out of bed is a hard struggle'
    assert p['sleep'] == '5-7 hours'
    assert 'risk' not in p and 'loss' not in p
    assert build_profile({})['big_five'] == {}
