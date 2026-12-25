import unittest,tempfile
from pathlib import Path
from journal import Journal
from arbitration import Event,batch
from mediation import Ballot,Status,step
from engine import F
from demo import page,event_from
class V05(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'; j=Journal(p)
            for es in [[Event('vote','g1','bay_a',0)],[Event('feasibility','supervisor',('bay_a',F.NO)),Event('close','supervisor')],[Event('reopen','supervisor')],[Event('close','supervisor')],[Event('review','g1')]]: j.append(es)
            self.assertEqual(Journal(p).state,j.state); self.assertEqual(Journal(p).history,j.history)
    def test_conflict_clears_previous(self):
        b=step(Ballot(),'vote','g1','port',0); b,_=batch(b,[Event('vote','g1','bay_a',0),Event('vote','g1','bay_b',0)]); self.assertNotIn('g1',dict(b.votes))
    def test_deadline_context(self):
        b,_=batch(Ballot(),[Event('deadline','supervisor'),Event('connected','supervisor',True)]); self.assertEqual(b.status,Status.WITHDRAWN)
    def test_ui(self):
        with tempfile.TemporaryDirectory() as d:
            j=Journal(Path(d)/'e'); self.assertIn('Negotiable',page(j)); j.append([event_from({'kind':['vote'],'actor':['g1'],'value':['bay_a'],'revision':['0']})]); self.assertIn('Voti acquisiti: 1',page(j))
