import unittest,itertools
from legacy_engine import *
class Tests(unittest.TestCase):
    def test_exhaustive_snapshots(self):
        n=0
        for votes,q,a,b,c,e,u in itertools.product(itertools.product((-1,0,1),repeat=4),(3,4),F,F,(False,True),(False,True),(False,True)):
            d=Decision(votes,q,a,b,c,e,u); r=settle(d); n+=1
            self.assertEqual(r,settle(r))
            if r.state==S.RESOLVED:
                self.assertTrue(c and not u)
                self.assertEqual(a if r.selected=='alternative' else b,F.YES)
                if r.selected=='alternative': self.assertGreaterEqual(votes.count(1),q)
            if not c or u or F.UNKNOWN in (a,b): self.assertEqual(r.state,S.SUSPENDED)
            self.assertEqual(transition(r,'review').review,True)
        print('Snapshots:',n)
    def test_refusal(self):
        d=transition(Decision(),'vote',(0,-1)); self.assertEqual(d.selected,'default')
        self.assertEqual(transition(d,'vote',(0,1)),d)
    def test_invalidation(self):
        d=Decision()
        for i in range(4): d=transition(d,'vote',(i,1))
        self.assertEqual(d.selected,'alternative')
        d=transition(d,'alternative',F.NO); self.assertEqual(d.state,S.WITHDRAWN)
        self.assertEqual(transition(d,'execute'),d)
    def test_recovery(self):
        d=transition(Decision(),'vote',(0,1)); d=transition(d,'connected',False)
        self.assertEqual(d.state,S.SUSPENDED); d=transition(d,'connected',True)
        self.assertEqual(d.votes,(0,0,0,0)); self.assertEqual(d.state,S.OPEN)
    def test_execution(self):
        d=transition(Decision(),'deadline'); d=transition(d,'execute'); self.assertEqual(d.state,S.EXECUTED)
        self.assertTrue(transition(d,'review').review)
if __name__=='__main__': unittest.main()
