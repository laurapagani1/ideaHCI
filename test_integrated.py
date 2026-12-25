import unittest,tempfile
from pathlib import Path
from session_store import SessionStore
from arbitration import Event
from lifecycle import Session,advance
from mediation import Status,blocked,feasible
from engine import F
from itertools import combinations

def verify(depth=3):
    initial=advance(Session(),[Event('open_episode','supervisor')]); seen={initial}; frontier={initial}; count=0
    for _ in range(depth):
        nxt=set()
        for s in frontier:
            b=s.ballot
            events=[Event('close','supervisor'),Event('execute','supervisor'),Event('reopen','supervisor'),Event('connected','supervisor',False),Event('connected','supervisor',True),Event('feasibility','supervisor',('bay_a',F.NO)),Event('authority','supervisor','g1'),Event('vote','g1','bay_a',b.revision),Event('vote','g1','port',b.revision),Event('deadline','supervisor'),Event('correction','g1'),Event('correction_answer','supervisor')]
            special=[Event('review_request','g1','Reason'),Event('review_response','supervisor',(1,'Answer')),Event('acknowledge_outcome','supervisor'),Event('archive_episode','supervisor')]
            for w in [(e,) for e in events+special]+list(combinations(events,2)):
                r=advance(s,w); count+=1
                assert r==advance(s,tuple(reversed(w)))
                rb=r.ballot
                if b.status==Status.EXECUTED: assert (rb.status,rb.selected)==(b.status,b.selected)
                elif rb.status in (Status.RESOLVED,Status.EXECUTED): assert rb.selected in feasible(rb) and not blocked(rb)
                if rb.revision>b.revision: assert not rb.votes
                for g in rb.guests:
                    if r.mode(g)=='Negotiable': assert r.active and rb.status==Status.OPEN and not blocked(rb) and rb.authority in ('group',g)
                nxt.add(r)
        frontier=nxt-seen; seen.update(nxt)
    return len(seen),count
class IntegratedTests(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'session.db'; j=SessionStore(p)
            j.append([Event('open_episode','supervisor')]); j.append([Event('review_request','g1','Reason')],clock=2); j.append(clock=12); j.append([Event('review_response','supervisor',(1,'Answer'))]); j.append([Event('close','supervisor')]); j.append([Event('execute','supervisor')]); j.append([Event('acknowledge_outcome','supervisor')]); s=j.append([Event('archive_episode','supervisor')]); s=j.append([Event('review_ack','g1',1)]); j.close()
            j=SessionStore(p); self.assertEqual(j.replay(),s); self.assertEqual(s.mode('g1'),'Background'); self.assertEqual(s.reviews[0].answer,'Answer'); j.close()
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            j=SessionStore(Path(d)/'session.db'); s=j.append(clock=5)
            with self.assertRaises(ValueError):j.append(clock=4)
            self.assertEqual(j.replay(),s); self.assertEqual(j.db.execute('SELECT count(*) FROM events').fetchone()[0],1);j.close()
    def test_integrated(self): self.assertGreater(verify()[1],0)
if __name__=='__main__':print('Integrated states, transitions:',verify())
