import unittest
from mediation import Ballot,Status,step
from dataclasses import replace
from guest import guest_page,routine_page
from engine import F
class GuestTests(unittest.TestCase):
 def test_open(self):
  h=guest_page(Ballot());self.assertIn('Scegli Baia A',h);self.assertIn('Default',h);self.assertIn('Richiedi revisione',h)
 def test_suspended(self):
  h=guest_page(replace(Ballot(),status=Status.SUSPENDED));self.assertNotIn('Scegli Baia A',h);self.assertIn('Scelta sospesa',h)
 def test_authority(self):
  h=guest_page(replace(Ballot(),authority='g2'));self.assertNotIn('Scegli Baia A',h);self.assertIn('Un altro ospite',h)
 def test_unknown(self):
  b=step(Ballot(),'feasibility','supervisor',('bay_a',F.UNKNOWN));b=step(b,'reopen','supervisor');self.assertNotIn('Scegli Baia A',guest_page(b))
 def test_private(self):
  b=step(Ballot(),'vote','g2','bay_a',0);self.assertIn('Risposta registrata: Nessuna',guest_page(b,'g1'));self.assertIn('Risposta registrata: Baia A',guest_page(b,'g2'))
 def test_background_label(self):self.assertIn('esempio statico',routine_page())
