"""Presentation lifecycle and independent review workflow; synthetic research only."""
from dataclasses import dataclass, replace
from mediation import Ballot, Status, blocked, feasible
from arbitration import Event, batch
@dataclass(frozen=True)
class Review:
    id: int
    actor: str
    reason: str
    opened: int
    due: int
    answer: str = ''
    answered: int|None = None
    acknowledged: bool = False
    kind: str = 'review'
@dataclass(frozen=True)
class Session:
    ballot: Ballot = Ballot()
    active: bool = False
    announced: bool = False
    clock: int = 0
    reviews: tuple = ()
    def mode(self, actor):
        if actor not in self.ballot.guests: raise ValueError('unknown actor')
        if not self.active: return 'Legible' if blocked(self.ballot) or any(r.actor==actor and not r.acknowledged for r in self.reviews) else 'Background'
        b=self.ballot
        return 'Negotiable' if b.status==Status.OPEN and not blocked(b) and feasible(b) and b.authority in ('group',actor) else 'Legible'
    def overdue(self): return tuple(r.id for r in self.reviews if not r.answer and self.clock>=r.due)
def advance(s, events=(), *, clock=None):
    t=s.clock if clock is None else clock
    if type(t) is not int or t<s.clock: raise ValueError('nonmonotonic clock')
    s=replace(s,clock=t); events=tuple(events)
    if not events: return s
    # Episode controls are explicit singleton transactions. Reject unsupported
    # mixtures atomically; the caller must resubmit, never silently lose them.
    controls={'open_episode','acknowledge_outcome','archive_episode'}
    review_kinds={'request','review_request','review_response','review_ack'}
    if any(e.kind in controls for e in events):
        if len(events)!=1: raise ValueError('episode control requires separate window')
        e=events[0]; b=s.ballot
        if e.kind=='open_episode' and e.actor=='supervisor' and not s.active and b.status in (Status.OPEN,Status.SUSPENDED) and not blocked(b) and feasible(b): return replace(s,active=True,ballot=replace(b,status=Status.OPEN))
        if e.kind=='acknowledge_outcome' and e.actor=='supervisor' and s.active and b.status in (Status.EXECUTED,Status.WITHDRAWN): return replace(s,announced=True)
        if e.kind=='archive_episode' and e.actor=='supervisor' and s.announced and not blocked(b) and not any(not r.answer for r in s.reviews): return replace(s,active=False)
        return s
    if any(e.kind in ('review','review_answer') for e in events): raise ValueError('legacy review event unsupported')
    ordinary=tuple(e for e in events if e.kind not in review_kinds)
    if not s.active:
        from arbitration import CONTEXT
        ordinary=tuple(e for e in ordinary if e.kind in CONTEXT)
    b,_=batch(s.ballot,ordinary)
    s=replace(s,ballot=b,announced=s.announced and b.status==s.ballot.status)
    # Review workflow remains independent of commitment; requests are local.
    # Requests, responses and acknowledgement use the pre-window review IDs.
    old_ids={r.id for r in s.reviews}
    requests=sorted({(e.actor,'change' if e.kind=='request' else 'review',e.value.strip()) for e in events if e.kind in ('request','review_request') and e.actor in b.guests and isinstance(e.value,str) and e.value.strip() and len(e.value)<=500})
    responses={}
    for e in events:
        if e.kind=='review_response' and e.actor=='supervisor' and b.connected and isinstance(e.value,tuple) and len(e.value)==2:
            rid,answer=e.value
            if type(rid) is int and rid in old_ids and isinstance(answer,str) and answer.strip() and len(answer)<=500:
                responses.setdefault(rid,set()).add(answer.strip())
    if any(len(v)>1 for v in responses.values()): raise ValueError('conflicting review responses; resubmit separately')
    acks={(e.actor,e.value) for e in events if e.kind=='review_ack' and e.actor in b.guests and type(e.value) is int}
    records=[]
    for r in s.reviews:
        # Acknowledgement can apply only to an answer visible before this window.
        if r.answer and (r.actor,r.id) in acks: r=replace(r,acknowledged=True)
        if not r.answer and r.id in responses: r=replace(r,answer=next(iter(responses[r.id])),answered=t)
        records.append(r)
    for actor,kind,reason in requests: records.append(Review(len(records)+1,actor,reason,t,t+10,kind=kind))
    return replace(s,reviews=tuple(records))
