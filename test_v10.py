import unittest,tempfile
from pathlib import Path
from itertools import combinations, permutations
from lifecycle import Session,advance
from arbitration import Event
from mediation import Status,blocked,feasible
from session_store import SessionStore
from session_demo import page

def start(): return advance(Session(),[Event('open_episode','supervisor')])
class ReviewRegression(unittest.TestCase):
 def test_mixed_disconnect_request(self):
  s=start(); es=[Event('review_request','g1','Why?'),Event('connected','supervisor',False)]
  r=advance(s,es);self.assertEqual(r,advance(s,es[::-1]));self.assertFalse(r.ballot.connected);self.assertEqual(r.ballot.status,Status.SUSPENDED);self.assertEqual(len(r.reviews),1)
 def test_inactive_review_visibility(self):
  s=advance(Session(),[Event('review_request','g1','Why?')]);self.assertEqual(s.mode('g1'),'Legible');self.assertEqual(s.mode('g2'),'Background');self.assertNotIn('Scegli Baia A',page(s,'g1'));self.assertIn('Legible',page(s,'g1'))
  s=advance(s,[Event('review_response','supervisor',(1,'Answer'))]);self.assertEqual(s.mode('g1'),'Legible');self.assertIn('Answer',page(s,'g1'));self.assertEqual(advance(s,[Event('review_ack','g2',1)]),s);s=advance(s,[Event('review_ack','g1',1)]);self.assertEqual(s.mode('g1'),'Background')
 def test_response_blocked_by_disconnect(self):
  s=advance(start(),[Event('review_request','g1','Why?')]);r=advance(s,[Event('review_response','supervisor',(1,'Answer')),Event('connected','supervisor',False)]);self.assertFalse(r.reviews[0].answer);self.assertFalse(r.ballot.connected)
 def test_atomic_reject_and_replay(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'new.db';j=SessionStore(p);s=j.append([Event('open_episode','supervisor')]);
   with self.assertRaises(ValueError):j.append([Event('archive_episode','supervisor'),Event('connected','supervisor',False)])
   self.assertEqual(j.replay(),s);self.assertEqual(j.db.execute('select count(*) from events').fetchone()[0],1)
   r=j.append([Event('review_request','g1','Why?'),Event('connected','supervisor',False)]);j.close();j=SessionStore(p);self.assertEqual(j.replay(),r);j.close()
 def test_conflicting_responses(self):
  s=advance(start(),[Event('review_request','g1','Why?')]);es=[Event('review_response','supervisor',(1,'A')),Event('review_response','supervisor',(1,'B'))]
  with self.assertRaises(ValueError):advance(s,es)
 def test_ack_not_before_answer(self):
  s=advance(Session(),[Event('review_request','g1','Why?')]);r=advance(s,[Event('review_response','supervisor',(1,'Answer')),Event('review_ack','g1',1)]);self.assertFalse(r.reviews[0].acknowledged)
 def test_no_feasible_ui(self):
  from dataclasses import replace
  from engine import F
  s=start();s=replace(s,ballot=replace(s.ballot,options=tuple((k,F.NO) for k,_ in s.ballot.options)));self.assertEqual(s.mode('g1'),'Legible');self.assertNotIn('Mi astengo',page(s,'g1'))
 def test_conflict_preserves_link_loss(self):
  s=advance(start(),[Event('review_request','g1','Why?')]);es=[Event('review_response','supervisor',(1,'Answer')),Event('connected','supervisor',False),Event('connected','supervisor',True)];r=advance(s,es);self.assertEqual(r,advance(s,es[::-1]));self.assertFalse(r.ballot.connected);self.assertFalse(r.reviews[0].answer)
 def test_correction_precedes_answer(self):
  r=advance(start(),[Event('correction','g1'),Event('correction_answer','supervisor')]);self.assertTrue(r.ballot.correction);self.assertEqual(r.ballot.status,Status.SUSPENDED)
 def test_mixed_exploration(self):
  states,edges=verify_mixed();self.assertGreater(edges,0);print('Mixed lifecycle states, edges:',states,edges)

def verify_mixed(depth=3):
 seen={start(),Session()};frontier=set(seen);edges=0
 for _ in range(depth):
  nxt=set()
  for s in frontier:
   b=s.ballot
   es=[Event('connected','supervisor',False),Event('connected','supervisor',True),Event('review_request','g1','Why?'),Event('review_request','g2','Why?'),Event('review_response','supervisor',(1,'Answer')),Event('review_ack','g1',1),Event('close','supervisor'),Event('execute','supervisor'),Event('vote','g1','bay_a',b.revision),Event('reopen','supervisor')]
   for w in [(e,) for e in es]+list(combinations(es,2)):
    r=advance(s,w);edges+=1;assert r==advance(s,w[::-1]);rb=r.ballot
    if b.status==Status.EXECUTED:assert (rb.status,rb.selected)==(b.status,b.selected)
    elif rb.status in (Status.EXECUTED,Status.RESOLVED):assert rb.selected in feasible(rb) and not blocked(rb)
    if rb.revision>b.revision:assert not rb.votes
    for e in w:
     if e.kind=='review_request':assert any(x.actor==e.actor and x.reason==e.value for x in r.reviews[len(s.reviews):])
    if not r.active:
     for g in rb.guests:assert r.mode(g)==('Legible' if blocked(rb) or any(x.actor==g and not x.acknowledged for x in r.reviews) else 'Background')
    nxt.add(r)
  frontier=nxt-seen;seen.update(nxt)
 return len(seen),edges
if __name__=='__main__':print('Mixed lifecycle states, edges:',verify_mixed())
