"""Directed regression tests for the conceptual walkthrough's counterexamples."""
import unittest
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from arbitration import Event
from lifecycle import Session,advance
from mediation import Status,blocked,feasible
from session_demo import page
from session_store import SessionStore
from engine import F

def ev(k,a='supervisor',v=None,r=None): return Event(k,a,v,r)
def begin(): return advance(Session(),[ev('open_episode')])

class V11Tests(unittest.TestCase):
 def test_change_idle(self):
  s=advance(Session(),[ev('request','g1','stay longer')])
  self.assertEqual([(r.kind,r.reason) for r in s.reviews],[('change','stay longer')])
  self.assertEqual(s.mode('g1'),'Legible')
  self.assertEqual(s.mode('g2'),'Background')
  self.assertIn('stay longer',page(s,'g1'));self.assertNotIn('stay longer',page(s,'g2'))
  self.assertFalse(s.active)
 def test_incompatible_requests(self):
  w=[ev('request','g1','stay longer'),ev('request','g2','leave early')]
  s=advance(Session(),w)
  self.assertEqual(s,advance(Session(),w[::-1]));self.assertEqual(len(s.reviews),2)
  self.assertFalse(s.ballot.votes);self.assertFalse(s.active)
  opened=advance(s,[ev('open_episode')]);self.assertEqual(opened.mode('g1'),'Negotiable')
  self.assertEqual(opened.reviews,s.reviews)
 def test_request_during_context_conflict(self):
  w=[ev('request','g1','stay longer'),ev('urgent',v=True),ev('urgent',v=False)]
  s=advance(begin(),w);self.assertEqual(len(s.reviews),1);self.assertTrue(s.ballot.urgent)
  self.assertEqual(s.mode('g1'),'Legible');self.assertEqual(s,advance(begin(),w[::-1]))
 def test_urgent_idle(self):
  s=advance(Session(),[ev('urgent',v=True)])
  for a in s.ballot.guests:self.assertEqual(s.mode(a),'Legible')
  self.assertIn('Simulated operational priority',page(s,'g1'))
  self.assertFalse(advance(s,[ev('open_episode')]).active)
 def test_urgent_terminal(self):
  s=begin()
  for k in ('close','execute','acknowledge_outcome','archive_episode'):s=advance(s,[ev(k)])
  r=advance(s,[ev('urgent',v=True)])
  self.assertEqual(r.ballot.selected,s.ballot.selected);self.assertEqual(r.ballot.status,Status.EXECUTED)
  self.assertEqual(r.mode('g3'),'Legible')
 def test_unknown_invalidates_consent(self):
  s=advance(begin(),[ev('vote','g1','bay_a',0)])
  r=advance(s,[ev('feasibility',v=('bay_a',F.UNKNOWN)),ev('close')])
  self.assertEqual(r.ballot.status,Status.SUSPENDED);self.assertFalse(r.ballot.votes)
  self.assertNotIn('bay_a',feasible(r.ballot));self.assertEqual(r.mode('g1'),'Legible')
  r=advance(r,[ev('reopen')]);r2=advance(r,[ev('vote','g1','bay_a',0)])
  self.assertEqual(r,r2)
 def test_refusal_abstention_silence(self):
  w=[ev('vote','g1','bay_a',0),ev('vote','g2','refuse',0),ev('vote','g3','abstain',0)]
  s=advance(begin(),w);self.assertEqual(dict(s.ballot.votes),{'g1':'bay_a','g2':'refuse','g3':'abstain'})
  self.assertIn('Refusal',page(s,'g2'));self.assertIn('Abstention',page(s,'g3'))
  self.assertEqual(advance(s,[ev('close')]).ballot.selected,'port')
 def test_request_response_replay(self):
  with TemporaryDirectory() as d:
   j=SessionStore(Path(d)/'s.db')
   j.append([ev('request','g1','new activity')]);j.append([ev('review_response',v=(1,'Discuss with supervisor'))])
   s=j.append([ev('review_ack','g1',1)])
   self.assertEqual(s.mode('g1'),'Background');self.assertEqual(s.reviews[0].kind,'change')
   self.assertEqual(j.replay(),s);j.close()
 def test_guest_request_does_not_modify_options(self):
  s=advance(begin(),[ev('request','g1','unverified alternative')])
  self.assertEqual(s.ballot,begin().ballot);self.assertEqual(len(s.reviews),1)
 def test_recover_idle_context(self):
  s=advance(Session(),[ev('urgent',v=True)]);s=advance(s,[ev('urgent',v=False)])
  s=advance(s,[ev('open_episode')]);self.assertTrue(s.active);self.assertEqual(s.mode('g1'),'Negotiable')
 def test_closure_provenance(self):
  d=advance(begin(),[ev('close')]);self.assertEqual(d.ballot.resolution_reason,'default')
  s=advance(begin(),[ev('vote',a,'bay_a',0) for a in begin().ballot.guests])
  s=advance(s,[ev('close')]);self.assertEqual(s.ballot.resolution_reason,'agreement')
  for k in ('execute','acknowledge_outcome','archive_episode'):s=advance(s,[ev(k)])
  self.assertIn('Agreement reached',page(s,'g1'));self.assertEqual(s.mode('g1'),'Background')
  w=advance(begin(),[ev('urgent',v=True)]);w=advance(w,[ev('deadline')]);self.assertEqual(w.ballot.resolution_reason,'expired_suspension')
 def test_correction_resolved_after_withdrawal(self):
  s=advance(begin(),[ev('correction','g1')]);s=advance(s,[ev('deadline')])
  self.assertEqual(s.ballot.status,Status.WITHDRAWN);self.assertTrue(s.ballot.correction)
  s=advance(s,[ev('correction_answer')]);self.assertFalse(s.ballot.correction)
  self.assertEqual(s.ballot.status,Status.WITHDRAWN);self.assertEqual(s.ballot.resolution_reason,'expired_suspension')
  for k in ('acknowledge_outcome','archive_episode'):s=advance(s,[ev(k)])
  self.assertEqual(s.mode('g1'),'Background')
 def test_bounded_request_exploration(self):
  n,e=verify_requests();self.assertGreater(n,0);print('Request/priority states, edges:',n,e)

def verify_requests(depth=3):
 seen={Session(),begin()};frontier=set(seen);edges=0
 for _ in range(depth):
  nxt=set()
  for s in frontier:
   events=[ev('request','g1','stay'),ev('request','g2','leave'),ev('urgent',v=True),ev('urgent',v=False),ev('connected',v=False),ev('connected',v=True),ev('review_response',v=(1,'Acknowledged')),ev('review_ack','g1',1),ev('close'),ev('execute')]
   for w in [(e,) for e in events]+list(combinations(events,2)):
    r=advance(s,w);edges+=1;assert r==advance(s,w[::-1])
    for e in w:
     if e.kind=='request':assert any(x.actor==e.actor and x.reason==e.value and x.kind=='change' for x in r.reviews[len(s.reviews):])
    if not r.active and blocked(r.ballot):
     assert all(r.mode(a)=='Legible' for a in r.ballot.guests)
    if s.ballot.status==Status.EXECUTED:assert (r.ballot.status,r.ballot.selected)==(s.ballot.status,s.ballot.selected)
    nxt.add(r)
  frontier=nxt-seen;seen.update(nxt)
 return len(seen),edges
if __name__=='__main__':print('Request/priority states, edges:',verify_requests())
