"""Abstract hospitality event arbitration; no physical control.
A batch is a set of events from a trusted logical time window, not a network protocol.
"""
from dataclasses import dataclass, replace
from mediation import Ballot, Status, step, suspend
from engine import F
@dataclass(frozen=True)
class Event:
    kind: str
    actor: str
    value: object=None
    revision: int|None=None

CONTEXT={'authority','connected','urgent','quorum','feasibility','correction','correction_answer'}
COMMIT={'close','select','execute','reopen'}

def batch(b, events):
    events=tuple(set(events))
    # Only authorized inputs can participate in context arbitration.
    def authorized(e):
        if e.kind=='correction': return e.actor in b.guests
        return e.actor=='supervisor'
    ctx=[e for e in events if e.kind in CONTEXT and authorized(e)]
    def key(e): return (e.kind,e.value[0] if e.kind=='feasibility' and isinstance(e.value,tuple) else '')
    # Conflicting same-window context values require explicit reconciliation.
    groups={}
    for e in ctx: groups.setdefault(key(e),set()).add(e.value)
    conflict=any(len(v)>1 for v in groups.values())
    # Conflicting votes by one person are discarded, not arbitrarily ordered.
    votes={}
    for e in events:
        if e.kind=='vote' and e.actor in b.guests and e.revision==b.revision:
            votes.setdefault(e.actor,set()).add(e.value)
    def apply(s,e): return step(s,e.kind,e.actor,e.value,e.revision)
    order=lambda e:(e.kind,e.actor,repr(e.value),repr(e.revision))
    if conflict:
        # Preserve unambiguous context updates and conservative blocking facts;
        # a conflicting field remains unresolved rather than selecting arbitrarily.
        for e in sorted(ctx,key=order):
            if e.kind=='correction_answer': continue
            if len(groups[key(e)])==1 or (e.kind=='connected' and e.value is False) or (e.kind=='urgent' and e.value is True):
                b=apply(b,e)
        if b.status not in (Status.EXECUTED,Status.WITHDRAWN):
            b=suspend(b,correction=True)
        return b,('context_conflict_requires_review',)
    # Negative connectivity and urgent flags precede other context updates.
    for e in sorted(ctx,key=lambda e:(0 if (e.kind=='connected' and e.value is False) or (e.kind=='urgent' and e.value is True) else 1,order(e))):
        if e.kind=='correction_answer' and any(x.kind=='correction' for x in ctx): continue
        b=apply(b,e)
    notes=[]
    for e in sorted(events,key=order):
        if e.kind in ('request','review','review_answer'):
            b=apply(b,e)
    if ctx:
        notes.append('commit_and_votes_deferred_after_context_event')
    else:
        for e in sorted(events,key=order):
            if e.kind=='vote' and len(votes.get(e.actor,()))==1:
                b=apply(b,e)
        if any(len(v)>1 for v in votes.values()):
            b=replace(b,votes=tuple((a,v) for a,v in b.votes if len(votes.get(a,()))<2))
            notes.append('conflicting_votes_require_resubmission')
    deadlines=[e for e in events if e.kind=='deadline' and e.actor=='supervisor']
    if deadlines:
        if b.status==Status.OPEN and not ctx and not notes:
            b=step(b,'close','supervisor') if b.authority!='supervisor' else suspend(b)
        if b.status==Status.OPEN: b=suspend(b)
        if b.status==Status.SUSPENDED: b=step(b,'deadline','supervisor')
        return b,tuple(notes)
    commits=[e for e in events if e.kind in COMMIT and e.actor=='supervisor']
    if len(commits)==1 and not ctx and not notes and not votes:
        b=apply(b,commits[0])
    elif commits: notes.append('commit_requires_separate_window')
    return b,tuple(notes)
