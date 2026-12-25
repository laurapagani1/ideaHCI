"""Independent checks. The expected values are written from Eqs. (2) and (3) of the
paper and do not call the engine's own blocked()/feasible() predicates."""
import itertools,random,unittest
from engine import F
from mediation import Ballot,Status,step
from arbitration import Event
from lifecycle import Session,advance
S='supervisor'; O=('port','bay_a','bay_b')
def ev(k,a=S,v=None,r=None): return Event(k,a,v,r)
def begin(): return advance(Session(),[ev('open_episode')])
def expected_mode(s,i):
    b=s.ballot
    block=(b.connected is False) or b.urgent or b.correction
    case=any(r.actor==i and not r.acknowledged for r in s.reviews)
    if not s.active and not block and not case: return 'Background'
    if s.active and b.status==Status.OPEN and not block and F.YES in dict(b.options).values() and b.authority in ('group',i): return 'Negotiable'
    return 'Legible'

class V13Tests(unittest.TestCase):
    def test_no_reopen_with_pending_correction(self):
        s=advance(begin(),[ev('correction','g1')]); r=advance(s,[ev('reopen')])
        self.assertEqual(r.ballot.status,Status.SUSPENDED); self.assertEqual(r.mode('g1'),'Legible')
        r=advance(advance(r,[ev('correction_answer')]),[ev('reopen')]); self.assertEqual(r.mode('g1'),'Negotiable')
    def test_no_reopen_without_link(self):
        s=advance(begin(),[ev('connected',v=False)]); r=advance(s,[ev('reopen')])
        self.assertEqual(r.ballot.status,Status.SUSPENDED); self.assertEqual(r.mode('g1'),'Legible')
    def test_supervisor_selection(self):
        s=advance(begin(),[ev('authority',v=S)]); s=advance(s,[ev('feasibility',v=('bay_a',F.UNKNOWN))]); s=advance(s,[ev('reopen')])
        self.assertEqual(advance(s,[ev('select',v='bay_a')]),s)
        r=advance(s,[ev('select',v='bay_b')])
        self.assertEqual((r.ballot.status,r.ballot.selected,r.ballot.resolution_reason),(Status.RESOLVED,'bay_b','supervisor_selection'))
    def test_agreement_policy_with_refusal(self):
        n=0
        for q,fs,vs in itertools.product(range(1,5),itertools.product(F,repeat=3),itertools.product(O+('abstain','refuse',None),repeat=4)):
            b=Ballot(quorum=q,options=tuple(zip(O,fs))); ok=[o for o,f in zip(O,fs) if f==F.YES]
            for g,v in zip(b.guests,vs):
                if v: b=step(b,'vote',g,v,0)
            w=[o for o in ok if vs.count(o)>=q]
            want=w[0] if len(w)==1 else 'port' if 'port' in ok else None
            r=step(b,'close',S); n+=1
            if (r.selected,r.status)!=(want,Status.RESOLVED if want else Status.WITHDRAWN): self.fail((q,fs,vs))
        self.assertEqual(n,139968); print('Agreement policy with explicit refusal, configurations:',n)
    def test_random_traces(self):
        n,k=verify_random(); self.assertEqual(n,20000); print('Random traces, transitions, distinct states:',n,k)

def alphabet(s):
    r=s.ballot.revision; ids=range(1,len(s.reviews)+1)
    a=[ev(k,v=x) for k in ('urgent','connected') for x in (True,False)]+[ev('feasibility',v=(o,f)) for o in O for f in F]
    a+=[ev('quorum',v=q) for q in range(1,5)]+[ev('authority',v=x) for x in ('group',S,'g1','g2')]
    a+=[ev(k) for k in ('close','execute','reopen','deadline','correction_answer')]+[ev('select',v=o) for o in O]
    a+=[ev('vote',g,v,r-d) for g in ('g1','g2','g3','g4') for v in O+('abstain','refuse') for d in (0,1)]
    a+=[ev('correction',g) for g in ('g1','g3')]+[ev('request',g,t) for g in ('g1','g2') for t in ('stay','leave')]
    a+=[ev('review_request',g,'why') for g in ('g1','g4')]+[ev('review_response',v=(i,'ok')) for i in ids]
    return a+[ev('review_ack',g,i) for g in ('g1','g2','g4') for i in ids]
def verify_random(traces=500,length=40,seed=2027):
    rnd=random.Random(seed); n=0; seen=set()
    for _ in range(traces):
        s=Session()
        for _ in range(length):
            w=[ev(rnd.choice(('open_episode','acknowledge_outcome','archive_episode')))] if rnd.random()<.25 else rnd.sample(alphabet(s),rnd.choice((1,1,2,3,4)))
            r=advance(s,w); p=w[:]; rnd.shuffle(p); assert advance(s,p)==r,w
            a,b=s.ballot,r.ballot
            for g in b.guests: assert r.mode(g)==expected_mode(r,g),(g,r)
            if a.status==Status.EXECUTED: assert (b.status,b.selected)==(a.status,a.selected)
            elif b.status in (Status.RESOLVED,Status.EXECUTED): assert dict(b.options)[b.selected]==F.YES and b.connected and not b.urgent and not b.correction
            if b.revision>a.revision: assert not b.votes
            assert len(r.reviews)>=len(s.reviews)
            n+=1; seen.add(r); s=r
    return n,len(seen)
if __name__=='__main__': unittest.main()
