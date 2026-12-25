"""Finite hospitality-decision reference model; not a vessel controller."""
from dataclasses import dataclass, replace
from enum import Enum
class F(str,Enum):
    YES='confirmed'; NO='excluded'; UNKNOWN='unknown'
class S(str,Enum):
    OPEN='open'; SUSPENDED='suspended'; RESOLVED='resolved'; WITHDRAWN='withdrawn'; EXECUTED='executed'
@dataclass(frozen=True)
class Decision:
    votes: tuple=(0,0,0,0) # 0 pending, 1 accept, -1 refuse
    quorum: int=4
    alternative: F=F.YES
    default: F=F.YES
    connected: bool=True
    expired: bool=False
    urgent: bool=False
    state: S=S.OPEN
    selected: str|None=None
    review: bool=False
    revision: int=0
    def __post_init__(self):
        if not self.votes or not 1<=self.quorum<=len(self.votes) or any(v not in (-1,0,1) for v in self.votes): raise ValueError('invalid protocol')
    @property
    def mode(self): return 'Negotiable' if self.state==S.OPEN else 'Legible'

def settle(d):
    if d.state==S.EXECUTED: return d
    if d.urgent or not d.connected or d.alternative==F.UNKNOWN or d.default==F.UNKNOWN:
        return replace(d,state=S.SUSPENDED,selected=None)
    if d.alternative==F.NO:
        return replace(d,state=S.WITHDRAWN,selected=None)
    if d.votes.count(1)>=d.quorum:
        return replace(d,state=S.RESOLVED,selected='alternative')
    if d.expired or d.votes.count(1)+d.votes.count(0)<d.quorum:
        return replace(d,state=S.RESOLVED,selected='default') if d.default==F.YES else replace(d,state=S.WITHDRAWN,selected=None)
    return replace(d,state=S.OPEN,selected=None)

def transition(d,event,value=None):
    if event=='review': return replace(d,review=True)
    if event=='review_answer': return replace(d,review=False) if d.connected else d
    if d.state==S.EXECUTED: return d
    if event=='execute':
        return replace(d,state=S.EXECUTED) if d.state==S.RESOLVED and settle(d)==d else d
    if event=='vote':
        i,v=value
        if d.state!=S.OPEN or not 0<=i<len(d.votes) or v not in (-1,1): return d
        return settle(replace(d,votes=tuple(v if j==i else x for j,x in enumerate(d.votes))))
    if event=='deadline': return settle(replace(d,expired=True))
    if event in ('alternative','default','connected','urgent'):
        if getattr(d,event)==value: return d
        # Any material context change invalidates prior consent; explicit fresh proposal required.
        return settle(replace(d,**{event:value},votes=(0,)*len(d.votes),selected=None,revision=d.revision+1))
    raise ValueError('unknown event')
