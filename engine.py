"""Reference model for hospitality decisions, not operational vessel control."""
from dataclasses import dataclass, replace
from enum import Enum
class F(str,Enum):
    YES='confirmed'; NO='excluded'; UNKNOWN='unknown'
class S(str,Enum):
    OPEN='open'; SUSPENDED='suspended'; RESOLVED='resolved'; WITHDRAWN='withdrawn'; EXECUTED='executed'
@dataclass(frozen=True)
class Decision:
    guests: tuple=('g1','g2','g3','g4')
    votes: tuple=(0,0,0,0)
    quorum: int=4
    alternative: F=F.YES
    default: F=F.YES
    authority: str='group'
    connected: bool=True
    urgent: bool=False
    expired: bool=False
    state: S=S.OPEN
    selected: str|None=None
    revision: int=0
    correction: str='none'
    review: str='none'
    def __post_init__(self):
        if not self.guests or len(set(self.guests))!=len(self.guests) or 'supervisor' in self.guests or len(self.votes)!=len(self.guests) or not 1<=self.quorum<=len(self.guests): raise ValueError('invalid group')
        if any(v not in (-1,0,1) for v in self.votes): raise ValueError('invalid vote')
    @property
    def mode(self):
        return 'Negotiable' if self.state==S.OPEN and self.authority=='group' else 'Legible'

def blocked(d):
    return d.urgent or not d.connected or d.correction=='pending' or d.alternative==F.UNKNOWN or d.default==F.UNKNOWN

def settle(d):
    if d.state in (S.EXECUTED,S.WITHDRAWN): return d
    if blocked(d): return replace(d,state=S.SUSPENDED,selected=None)
    if d.state==S.SUSPENDED: return d # explicit reopening required
    if d.alternative==F.NO: return replace(d,state=S.WITHDRAWN,selected=None)
    if d.authority!='group': return replace(d,state=S.OPEN,selected=None)
    if d.votes.count(1)>=d.quorum: return replace(d,state=S.RESOLVED,selected='alternative')
    if d.expired or d.votes.count(1)+d.votes.count(0)<d.quorum:
        return replace(d,state=S.RESOLVED,selected='default') if d.default==F.YES else replace(d,state=S.WITHDRAWN,selected=None)
    return replace(d,state=S.OPEN,selected=None)

def invalidate(d,**changes):
    return replace(d,**changes,state=S.SUSPENDED,selected=None,votes=(0,)*len(d.guests),revision=d.revision+1)

def transition(d,event,actor,value=None,revision=None):
    guest=actor in d.guests; supervisor=actor=='supervisor'
    if event=='review' and guest and d.review!='pending': return replace(d,review='pending')
    if event=='review_answer' and supervisor and d.connected and d.review=='pending' and value in ('upheld','rejected'):
        return replace(d,review=value)
    if d.state==S.EXECUTED: return d
    if event=='correction' and guest and d.correction!='pending':
        if d.state==S.WITHDRAWN: return replace(d,correction='pending')
        return invalidate(d,correction='pending')
    if event=='correction_answer' and supervisor and d.connected and d.correction=='pending' and value in ('verified','rejected'):
        return replace(d,correction=value)
    if event in ('alternative','default','connected','urgent','authority'):
        if not supervisor: return d
        valid=(isinstance(value,F) if event in ('alternative','default') else type(value) is bool if event in ('connected','urgent') else value in ('group','supervisor'))
        if not valid: raise ValueError('invalid context')
        if getattr(d,event)==value: return d
        if d.state==S.WITHDRAWN: return replace(d,**{event:value})
        return invalidate(d,**{event:value})
    if event=='reopen' and supervisor and d.state==S.SUSPENDED and not blocked(d) and not d.expired:
        return settle(replace(d,state=S.OPEN))
    if event=='vote' and guest and d.state==S.OPEN and d.authority=='group' and not blocked(d) and revision==d.revision and value in (-1,1):
        i=d.guests.index(actor); return settle(replace(d,votes=tuple(value if j==i else x for j,x in enumerate(d.votes))))
    if event=='deadline' and supervisor and d.state in (S.OPEN,S.SUSPENDED):
        if d.state==S.SUSPENDED: return replace(d,expired=True,state=S.WITHDRAWN)
        if d.authority=='supervisor': return replace(d,expired=True,state=S.WITHDRAWN)
        return settle(replace(d,expired=True))
    if event=='select' and supervisor and d.state==S.OPEN and d.authority=='supervisor' and not blocked(d) and not d.expired:
        if value in ('alternative','default') and getattr(d,value)==F.YES: return replace(d,state=S.RESOLVED,selected=value)
    if event=='execute' and supervisor and d.state==S.RESOLVED and not blocked(d) and d.selected and getattr(d,d.selected)==F.YES:
        return replace(d,state=S.EXECUTED)
    return d
