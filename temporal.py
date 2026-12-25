"""Bounded reachability of the current multi-option engine (synthetic alphabet)."""
from arbitration import Event,batch
from mediation import Ballot,Status,blocked,feasible
from engine import F
from itertools import combinations

def verify(depth=3):
    events=[Event('close','supervisor'),Event('execute','supervisor'),Event('reopen','supervisor'),Event('connected','supervisor',False),Event('connected','supervisor',True),Event('correction','g1'),Event('correction_answer','supervisor'),Event('review','g2'),Event('deadline','supervisor'),Event('feasibility','supervisor',('bay_a',F.NO)),Event('authority','supervisor','g1')]
    seen={Ballot()}; frontier=seen.copy(); count=0
    for _ in range(depth):
        nxt=set()
        for b in frontier:
            es=events+[Event('vote','g1','bay_a',b.revision),Event('vote','g1','port',b.revision),Event('vote','g2','bay_b',b.revision)]
            for k in (1,2):
                for window in combinations(es,k):
                    r,_=batch(b,window); count+=1
                    if b.status==Status.EXECUTED: assert (r.status,r.selected)==(b.status,b.selected)
                    elif r.status in (Status.RESOLVED,Status.EXECUTED): assert r.selected in feasible(r) and not blocked(r)
                    assert r.revision>=b.revision
                    if r.revision>b.revision: assert not r.votes
                    if r.status==Status.OPEN: assert not blocked(r)
                    nxt.add(r)
        frontier=nxt-seen; seen.update(nxt)
    return len(seen),count
if __name__=='__main__': print('Current engine, depth 3, 14 events, windows of 1–2:',verify())
