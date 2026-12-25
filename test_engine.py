import unittest
from engine import *
class Tests(unittest.TestCase):
    def test_authority(self):
        d=Decision(); self.assertEqual(transition(d,'authority','g1','supervisor'),d)
        d=transition(d,'authority','supervisor','supervisor'); self.assertEqual(d.state,S.SUSPENDED)
        d=transition(d,'reopen','supervisor'); self.assertEqual(transition(d,'vote','g1',1,d.revision),d)
        self.assertEqual(transition(d,'select','supervisor','alternative').selected,'alternative')
    def test_correction(self):
        d=transition(Decision(),'vote','g1',1,0); d=transition(d,'correction','g2'); self.assertEqual(d.votes,(0,)*4)
        self.assertEqual(transition(d,'reopen','supervisor'),d)
        d=transition(d,'correction_answer','supervisor','verified'); d=transition(d,'reopen','supervisor'); self.assertEqual(d.state,S.OPEN)
        self.assertEqual(transition(d,'vote','g1',1,0),d)
    def test_review(self):
        d=transition(Decision(),'deadline','supervisor'); d=transition(d,'execute','supervisor'); self.assertEqual(d.state,S.EXECUTED)
        d=transition(d,'review','g1'); self.assertEqual(transition(d,'review_answer','g2','upheld'),d)
        d=transition(d,'review_answer','supervisor','upheld'); self.assertEqual(d.review,'upheld'); self.assertEqual(d.state,S.EXECUTED)
    def test_context(self):
        d=transition(Decision(),'deadline','supervisor'); d=transition(d,'alternative','supervisor',F.NO)
        self.assertEqual(d.state,S.SUSPENDED); self.assertEqual(transition(d,'execute','supervisor'),d)
        self.assertEqual(transition(d,'reopen','supervisor'),d)
    def test_lost_link(self):
        d=transition(Decision(),'connected','supervisor',False); d=transition(d,'connected','supervisor',True)
        self.assertEqual(d.state,S.SUSPENDED); self.assertEqual(transition(d,'reopen','supervisor').state,S.OPEN)
    def test_deadline(self):
        d=transition(Decision(),'urgent','supervisor',True); d=transition(d,'deadline','supervisor'); self.assertEqual(d.state,S.WITHDRAWN)
        self.assertEqual(transition(d,'reopen','supervisor'),d)
    def test_bounded_sequences(self):
        events=[('vote',g,v) for g in Decision().guests for v in (-1,1)]+[(e,'supervisor',v) for e,vs in [('authority',('group','supervisor')),('alternative',tuple(F)),('default',tuple(F)),('connected',(True,False)),('urgent',(True,False)),('select',('default','alternative')),('correction_answer',('verified','rejected')),('review_answer',('upheld','rejected'))] for v in vs]+[(e,'supervisor',None) for e in ('reopen','deadline','execute')]+[(e,'g1',None) for e in ('review','correction')]
        frontier={Decision(),Decision(quorum=3)}; seen=set(frontier); edges=0
        for depth in range(5):
            nxt=set()
            for d in frontier:
                for e,a,v in events:
                    r=transition(d,e,a,v,d.revision); edges+=1
                    self.assertEqual(r,transition(d,e,a,v,d.revision))
                    if r.state in (S.RESOLVED,S.EXECUTED):
                        self.assertIsNotNone(r.selected); self.assertEqual(getattr(r,r.selected),F.YES); self.assertFalse(blocked(r))
                        if r.selected=='alternative' and r.authority=='group': self.assertGreaterEqual(r.votes.count(1),r.quorum)
                    if r.state==S.SUSPENDED: self.assertIsNone(r.selected)
                    if d.state==S.EXECUTED: self.assertEqual(r.state,S.EXECUTED); self.assertEqual(r.selected,d.selected)
                    if r.state==S.OPEN: self.assertFalse(r.expired); self.assertFalse(blocked(r))
                    if r not in seen: nxt.add(r)
            seen.update(nxt); frontier=nxt
        print(f'Bounded depth=5; events={len(events)}; unique states={len(seen)}; transitions checked={edges}')
if __name__=='__main__': unittest.main()
