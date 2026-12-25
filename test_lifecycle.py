import unittest
from lifecycle import Session,advance
from arbitration import Event
from mediation import Status
class LifecycleTests(unittest.TestCase):
 def event(self,s,k,a='supervisor',v=None,r=None,t=None):return advance(s,[Event(k,a,v,r)],clock=t)
 def opened(self):return self.event(Session(),'open_episode')
 def test_modes(self):
  s=Session();self.assertEqual(s.mode('g1'),'Background');s=self.event(s,'open_episode');self.assertEqual(s.mode('g1'),'Negotiable');s=self.event(s,'authority',v='g2');self.assertEqual(s.mode('g1'),'Legible');s=self.event(s,'reopen');self.assertEqual(s.mode('g2'),'Negotiable');self.assertEqual(s.mode('g1'),'Legible')
 def test_archive(self):
  s=self.opened();s=self.event(s,'close');s=self.event(s,'execute');self.assertEqual(s.ballot.status,Status.EXECUTED);self.assertEqual(self.event(s,'archive_episode'),s);s=self.event(s,'acknowledge_outcome');s=self.event(s,'archive_episode');self.assertEqual(s.mode('g1'),'Background');self.assertEqual(s.ballot.selected,'port')
 def test_review(self):
  s=self.opened();s=self.event(s,'review_request','g1','Motivo',t=2);self.assertEqual(s.reviews[0].due,12);s=advance(s,clock=12);self.assertEqual(s.overdue(),(1,));self.assertEqual(self.event(s,'review_response','g2',(1,'Risposta')),s);s=self.event(s,'review_response',v=(1,'Esito motivato'));self.assertEqual(s.overdue(),());self.assertEqual(s.reviews[0].answered,12)
 def test_review_blocks_archive(self):
  s=self.opened();s=self.event(s,'close');s=self.event(s,'execute');s=self.event(s,'acknowledge_outcome');s=self.event(s,'review_request','g1','Motivo');self.assertEqual(self.event(s,'archive_episode'),s)
 def test_no_vote_background(self):
  s=Session();self.assertEqual(self.event(s,'vote','g1','bay_a',0),s)
 def test_clock(self):
  with self.assertRaises(ValueError):advance(Session(clock=2),clock=1)
 def test_review_no_retroactive_change(self):
  s=self.opened();s=self.event(s,'close');s=self.event(s,'execute');b=s.ballot;s=self.event(s,'review_request','g1','Motivo');s=self.event(s,'review_response',v=(1,'Revisione futura'));self.assertEqual(s.ballot,b)
 def test_view(self):
  from session_demo import page
  self.assertIn('Background',page(Session(),'g1'));self.assertNotIn('Scegli Baia A',page(Session(),'g1'));self.assertIn('Scegli Baia A',page(self.opened(),'g1'));self.assertIn('Motivo della richiesta',page(self.opened(),'g1'))
