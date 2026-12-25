"""Reproducible synthetic hospitality trace used in Table VI."""
from lifecycle import Session,advance
from arbitration import Event
from engine import F
s=Session()
for label,events in [('open',[Event('open_episode','supervisor')]),('vote',[Event('vote','g1','bay_a',0)]),('exclude and review',[Event('feasibility','supervisor',('bay_a',F.NO)),Event('review_request','g1','Why?')]),('reopen',[Event('reopen','supervisor')]),('close',[Event('close','supervisor')]),('record outcome',[Event('execute','supervisor')]),('response',[Event('review_response','supervisor',(1,'Alternative unavailable'))]),('acknowledge',[Event('review_ack','g1',1)]),('announce',[Event('acknowledge_outcome','supervisor')]),('archive',[Event('archive_episode','supervisor')])]:
 s=advance(s,events)
 print(label,s.ballot.status.value,s.ballot.revision,s.ballot.selected,s.ballot.votes,s.mode('g1'),[(r.id,bool(r.answer),r.acknowledged) for r in s.reviews])
