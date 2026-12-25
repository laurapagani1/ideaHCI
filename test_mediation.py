import unittest,itertools
from mediation import *
class Multi(unittest.TestCase):
    def test_ballots(self):
        count=0
        for q,fs,vs in itertools.product(range(1,5),itertools.product(F,repeat=3),itertools.product(('port','bay_a','bay_b','abstain',None),repeat=4)):
            b=Ballot(quorum=q,options=tuple(zip(('port','bay_a','bay_b'),fs)))
            for g,v in zip(b.guests,vs):
                if v is not None: b=step(b,'vote',g,v,0)
            r=step(b,'close','supervisor'); count+=1
            winners=[k for k in feasible(b) if sum(v==k for _,v in b.votes)>=q]
            expected=winners[0] if len(winners)==1 else b.default if b.default in feasible(b) else None
            self.assertEqual(r.selected,expected)
            self.assertEqual(r.status,Status.RESOLVED if expected else Status.WITHDRAWN)
            if expected: self.assertEqual(step(r,'execute','supervisor').status,Status.EXECUTED)
        print('Multi-option ballot configurations:',count)
    def test_request_order(self):
        b=Ballot(); a=step(step(b,'request','g1','bay_a'),'request','g2','bay_b'); c=step(step(b,'request','g2','bay_b'),'request','g1','bay_a'); self.assertEqual(a,c); self.assertFalse(a.votes)
    def test_individual(self):
        b=step(Ballot(),'authority','supervisor','g1'); b=step(b,'reopen','supervisor'); self.assertEqual(step(b,'vote','g2','bay_a',b.revision),b); b=step(b,'vote','g1','bay_b',b.revision); self.assertEqual(step(b,'close','supervisor').selected,'bay_b')
    def test_invalidation(self):
        b=step(Ballot(),'vote','g1','bay_a',0); b=step(b,'feasibility','supervisor',('bay_a',F.UNKNOWN)); self.assertFalse(b.votes); self.assertEqual(b.status,Status.SUSPENDED); b=step(b,'reopen','supervisor'); self.assertEqual(step(b,'vote','g1','bay_b',0),b); self.assertEqual(step(b,'vote','g1','bay_a',b.revision),b)
    def test_post_execution_link(self):
        b=step(step(Ballot(),'close','supervisor'),'execute','supervisor'); b=step(b,'review','g1'); b=step(b,'connected','supervisor',False); self.assertEqual(step(b,'review_answer','supervisor','upheld'),b); self.assertEqual(b.status,Status.EXECUTED)
    def test_suspended_deadline(self):
        b=step(Ballot(),'urgent','supervisor',True); self.assertEqual(step(b,'deadline','supervisor').status,Status.WITHDRAWN)
    def test_authorization(self):
        b=Ballot(); self.assertEqual(step(b,'close','g1'),b); self.assertEqual(step(b,'authority','g1','g1'),b); self.assertEqual(step(b,'feasibility','g1',('port',F.NO)),b)
if __name__=='__main__': unittest.main()
