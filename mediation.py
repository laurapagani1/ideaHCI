"""Pure multi-option hospitality ballot; no vessel control or sensor integration."""
from dataclasses import dataclass, replace
from enum import Enum
from engine import F
class Status(str, Enum):
    OPEN='open'; SUSPENDED='suspended'; RESOLVED='resolved'; WITHDRAWN='withdrawn'; EXECUTED='executed'
@dataclass(frozen=True)
class Ballot:
    guests: tuple=('g1','g2','g3','g4')
    options: tuple=(('port',F.YES),('bay_a',F.YES),('bay_b',F.YES))
    default: str='port'
    quorum: int=4
    authority: str='group'
    votes: tuple=()
    requests: tuple=()
    revision: int=0
    status: Status=Status.OPEN
    selected: str|None=None
    resolution_reason: str=''
    connected: bool=True
    urgent: bool=False
    correction: bool=False
    review: str='none'
    def __post_init__(self):
        names=[k for k,v in self.options]
        if len(set(names))!=len(names) or self.default not in names or not self.guests or len(set(self.guests))!=len(self.guests) or 'supervisor' in self.guests or not 1<=self.quorum<=len(self.guests): raise ValueError('invalid ballot')
        if self.authority not in ('group','supervisor',*self.guests): raise ValueError('invalid authority')
    @property
    def mode(self):
        return 'Negotiable' if self.status==Status.OPEN and self.authority!='supervisor' else 'Legible'

def feasible(b): return {k for k,v in b.options if v==F.YES}
def blocked(b): return not b.connected or b.urgent or b.correction

def suspend(b, **kw):
    return replace(b, **kw, status=Status.SUSPENDED, selected=None, resolution_reason='', votes=(),revision=b.revision+1)

def step(b,event,actor,value=None,revision=None):
    supervisor=actor=='supervisor'; guest=actor in b.guests
    if event=='review' and guest and b.review!='pending': return replace(b,review='pending')
    if event=='review_answer' and supervisor and b.connected and b.review=='pending' and value in ('upheld','rejected'): return replace(b,review=value)
    if event in ('connected','urgent') and supervisor and type(value) is bool and value!=getattr(b,event) and b.status in (Status.EXECUTED,Status.WITHDRAWN): return replace(b,**{event:value})
    if event=='correction_answer' and supervisor and b.connected and b.correction and b.status in (Status.EXECUTED,Status.WITHDRAWN): return replace(b,correction=False)
    if b.status in (Status.EXECUTED,Status.WITHDRAWN): return b
    if event=='request' and guest and isinstance(value,str) and value in dict(b.options):
        # Request is not a ballot. Accumulate rather than privilege first arrival.
        return replace(b,requests=tuple(sorted(set(b.requests)|{(actor,value)})))
    if event=='correction' and guest and not b.correction: return suspend(b,correction=True)
    if event=='correction_answer' and supervisor and b.connected and b.correction: return replace(b,correction=False)
    if event in ('authority','connected','urgent','quorum') and supervisor:
        valid=(value in ('group','supervisor',*b.guests) if event=='authority' else type(value) is int and 1<=value<=len(b.guests) if event=='quorum' else type(value) is bool)
        if valid and getattr(b,event)!=value: return suspend(b,**{event:value})
    if event=='feasibility' and supervisor and isinstance(value,tuple) and len(value)==2:
        k,f=value
        if k in dict(b.options) and isinstance(f,F) and dict(b.options)[k]!=f: return suspend(b,options=tuple((n,f if n==k else x) for n,x in b.options))
    if event=='reopen' and supervisor and b.status==Status.SUSPENDED and not blocked(b) and feasible(b): return replace(b,status=Status.OPEN)
    if event=='vote' and b.status==Status.OPEN and guest and not blocked(b) and revision==b.revision and (b.authority=='group' or b.authority==actor) and (value in feasible(b) or value in ('abstain','refuse')):
        return replace(b,votes=tuple(sorted({**dict(b.votes),actor:value}.items())))
    if event=='close' and supervisor and b.status==Status.OPEN and not blocked(b) and b.authority!='supervisor':
        # One ballot per guest, no inferred consent. Fixed deadline closure, no early winner.
        q=b.quorum if b.authority=='group' else 1
        winners=[k for k in sorted(feasible(b)) if sum(v==k for a,v in b.votes if b.authority=='group' or a==b.authority)>=q]
        chosen=winners[0] if len(winners)==1 else b.default if b.default in feasible(b) else None
        return replace(b,status=Status.RESOLVED if chosen else Status.WITHDRAWN,selected=chosen,resolution_reason='agreement' if len(winners)==1 else 'default' if chosen else 'no_confirmed_default')
    if event=='deadline' and supervisor and b.status==Status.SUSPENDED: return replace(b,status=Status.WITHDRAWN,resolution_reason='expired_suspension')
    if event=='select' and supervisor and b.status==Status.OPEN and b.authority=='supervisor' and not blocked(b) and value in feasible(b): return replace(b,status=Status.RESOLVED,selected=value,resolution_reason='supervisor_selection')
    if event=='execute' and supervisor and b.status==Status.RESOLVED and not blocked(b) and b.selected in feasible(b): return replace(b,status=Status.EXECUTED)
    return b
