import unittest,itertools
from arbitration import *
class Arbitration(unittest.TestCase):
    def test_permutation_and_invariants(self):
        events=[Event('vote','g1','bay_a',0),Event('vote','g1','bay_b',0),Event('vote','g2','bay_a',0),Event('close','supervisor'),Event('execute','supervisor'),Event('urgent','supervisor',True),Event('connected','supervisor',False),Event('feasibility','supervisor',('port',F.NO)),Event('feasibility','supervisor',('port',F.UNKNOWN)),Event('correction','g1'),Event('reopen','supervisor'),Event('deadline','supervisor'),Event('review','g2')]
        seeds=[Ballot(),step(Ballot(),'close','supervisor'),step(step(Ballot(),'close','supervisor'),'execute','supervisor')]
        count=0
        for b in seeds:
            for k in (1,2,3):
                for es in itertools.combinations(events,k):
                    expected=batch(b,es)
                    for p in itertools.permutations(es):
                        r,n=batch(b,p); self.assertEqual((r,n),expected); count+=1
                        if r.status in (Status.RESOLVED,Status.EXECUTED) and b.status!=Status.EXECUTED: self.assertEqual(dict(r.options)[r.selected],F.YES)
                        if b.status==Status.EXECUTED: self.assertEqual((r.status,r.selected),(b.status,b.selected))
                        if r.status==Status.EXECUTED and b.status!=Status.EXECUTED: self.assertFalse(r.urgent or not r.connected or r.correction)
        print('Batch permutations checked:',count)
    def test_conflict(self):
        b,n=batch(Ballot(),[Event('urgent','supervisor',True),Event('urgent','supervisor',False),Event('close','supervisor')]); self.assertEqual(b.status,Status.SUSPENDED); self.assertTrue(b.correction)
    def test_context_blocks_execution(self):
        b=step(Ballot(),'close','supervisor'); r,_=batch(b,[Event('execute','supervisor'),Event('connected','supervisor',False)]); self.assertEqual(r.status,Status.SUSPENDED)
    def test_vote_then_close(self):
        b=Ballot(quorum=1); b,_=batch(b,[Event('vote','g1','bay_a',0),Event('close','supervisor')]); self.assertEqual(b.status,Status.OPEN); b,_=batch(b,[Event('close','supervisor')]); self.assertEqual(b.selected,'bay_a')
    def test_conflicting_votes(self):
        b,n=batch(Ballot(),[Event('vote','g1','bay_a',0),Event('vote','g1','bay_b',0)]); self.assertFalse(b.votes); self.assertTrue(n)
