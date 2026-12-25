import unittest
from mediation import Ballot,Status,step
from dataclasses import replace
from guest import guest_page,routine_page
from engine import F
class GuestTests(unittest.TestCase):
 def test_open(self):
  h=guest_page(Ballot());self.assertIn('Choose Bay A',h);self.assertIn('Default',h);self.assertIn('Request a review',h)
 def test_suspended(self):
  h=guest_page(replace(Ballot(),status=Status.SUSPENDED));self.assertNotIn('Choose Bay A',h);self.assertIn('Choice suspended',h)
 def test_authority(self):
  h=guest_page(replace(Ballot(),authority='g2'));self.assertNotIn('Choose Bay A',h);self.assertIn('Another authorized guest',h)
 def test_unknown(self):
  b=step(Ballot(),'feasibility','supervisor',('bay_a',F.UNKNOWN));b=step(b,'reopen','supervisor');self.assertNotIn('Choose Bay A',guest_page(b))
 def test_private(self):
  b=step(Ballot(),'vote','g2','bay_a',0);self.assertIn('Your recorded response: None',guest_page(b,'g1'));self.assertIn('Your recorded response: Bay A',guest_page(b,'g2'))
 def test_background_label(self):self.assertIn('static example',routine_page())
