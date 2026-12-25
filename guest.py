"""Synthetic, role-separated presentation adapter. Not authentication."""
from html import escape
from mediation import Status, blocked, feasible
from arbitration import Event
from engine import F
from journal import Journal
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import argparse
LABEL={'refuse':'Refusal','abstain':'Abstention','port':'Port','bay_a':'Bay A','bay_b':'Bay B'}
REASONS={'agreement':'Agreement reached','default':'Default: no single agreement reached','no_confirmed_default':'Default not confirmed: proposal withdrawn','expired_suspension':'Expired while suspended','supervisor_selection':'Supervisor’s choice'}
DETAIL={'port':'Lunch at the planned time; no stop in the bay.','bay_a':'Stop in the bay; lunch is later.','bay_b':'Alternative stop; schedule to be agreed.'}
CSS='''*{box-sizing:border-box}body{margin:0;background:#f1f5f7;color:#173044;font:16px/1.5 system-ui}main{max-width:900px;margin:auto;padding:20px}header{border-bottom:1px solid #c5d3dc;padding-bottom:12px}h1{font-size:28px;margin:8px 0}h2{font-size:21px;margin:0 0 8px}p{margin:8px 0}section,article{background:white;border:1px solid #d5e0e6;border-radius:12px;padding:18px;margin:14px 0}.options{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:12px}.options article{margin:0;display:flex;flex-direction:column}.options form{margin-top:auto}button,select{font:inherit;min-height:44px;padding:10px 14px;border:1px solid #547184;border-radius:7px;background:white;color:#173044}button{cursor:pointer}button.primary{background:#145b70;color:white;border-color:#145b70}button:disabled{opacity:.55;cursor:default}a{color:#145b70}button:focus-visible,a:focus-visible,select:focus-visible{outline:3px solid #bc6900;outline-offset:3px}.small{font-size:14px;color:#425b6b}.actions{display:flex;gap:8px;flex-wrap:wrap}.notice{border-left:5px solid #145b70}.alert{border-left-color:#a36316}.tag{font-weight:650}form{margin:8px 0}'''
def wrap(title,body):
 return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><style>{CSS}</style><main><header><p class="small">INVISIBLE CREW · RESEARCH SIMULATION</p><h1>{escape(title)}</h1><p class="small">Synthetic data. Not connected to a vessel. Roles are simulated.</p></header>{body}</main></html>'
def action(actor,kind,rev,value='',label='',primary=False):
 fields={'actor':actor,'kind':kind,'revision':rev,'value':value}
 hidden=''.join(f'<input type="hidden" name="{k}" value="{escape(str(v),quote=True)}">' for k,v in fields.items())
 return f'<form method="post" action="/guest">{hidden}<button class="{"primary" if primary else ""}">{escape(label or kind)}</button></form>'
def guest_page(b,actor='g1',feedback=''):
 if actor not in b.guests: raise ValueError('unknown guest')
 rev=b.revision; can_vote=b.status==Status.OPEN and not blocked(b) and bool(feasible(b)) and b.authority in ('group',actor)
 own=dict(b.votes).get(actor); opt=dict(b.options)
 mode='Negotiable' if can_vote else 'Legible'
 # Background is a separate synthetic routine view, not a ballot state.
 authority='All guests' if b.authority=='group' else 'Remote supervisor' if b.authority=='supervisor' else 'You' if b.authority==actor else 'Another authorized guest'
 status={Status.OPEN:'Choice open' if can_vote else 'This decision is not yours',Status.SUSPENDED:'Choice suspended',Status.RESOLVED:'Decision confirmed',Status.WITHDRAWN:'Proposal withdrawn',Status.EXECUTED:'Simulated outcome recorded'}[b.status]
 reason='The schedule is under revision. You can choose only among confirmed alternatives.' if can_vote else 'The choice cannot be changed at the moment.'
 if b.urgent: reason='Hospitality decisions are suspended because of a simulated operational priority.'
 elif not b.connected: reason='Remote link unavailable. A review request can be recorded locally.'
 elif b.correction: reason='A disputed piece of information is being checked.'
 elif b.status==Status.SUSPENDED: reason='Conditions have changed; the choice must be explicitly reopened.'
 cards=''
 for k,f in b.options:
  label=LABEL.get(k,k); detail=DETAIL.get(k,'Consequences not specified.'); avail={F.YES:'Available',F.NO:'Not available',F.UNKNOWN:'To be checked'}[f]
  vote=action(actor,'vote',rev,k,'Choose '+label,True) if can_vote and f==F.YES else ''
  cards+=f'<article><h2>{escape(label)}</h2><p class="tag">{avail}{" · Default" if k==b.default else ""}</p><p>{escape(detail)}</p>{vote}</article>'
 default=LABEL.get(b.default,b.default)
 body=f'<p class="small">Simulated private view · {escape(actor)}</p><section class="notice {"alert" if b.status==Status.SUSPENDED else ""}"><p class="small">{mode} · Proposal {rev}</p><h2>{status}</h2><p>{reason}</p><p><strong>Who decides:</strong> {authority}</p><p><strong>Agreement:</strong> {b.quorum} of {len(b.guests)} if the group decides; otherwise the authorized person decides.</p><p><strong>Default:</strong> {escape(default)}; applies only if confirmed. In this scenario the criterion is to keep the arrival time.</p><p>Closed by a supervisor event; no real deadline is simulated.</p></section>'
 if feedback: body+=f'<p role="status">{escape(feedback)}</p>'
 if b.resolution_reason: body+=f'<section><h2>Outcome: {escape(LABEL.get(b.selected,b.selected) if b.selected else 'Proposal withdrawn')}</h2><p>{escape(REASONS[b.resolution_reason])}</p></section>'
 body+=f'<h2>Alternatives</h2><div class="options">{cards}</div><section><h2>Your participation</h2><p>Your recorded response: {escape(LABEL.get(own,own) if own else "None")}</p><p>Responses received from the group: {len(b.votes)} of {len(b.guests)}. Other guests’ responses are not shown.</p><div class="actions">{action(actor,"vote",rev,"abstain","I abstain") if can_vote else ""}{action(actor,"vote",rev,"refuse","I do not agree") if can_vote else ""}{action(actor,"review",rev,label="Request a review")}{action(actor,"correction",rev,label="Report an error") if b.status not in (Status.EXECUTED,Status.WITHDRAWN) else ""}</div><p>Review: { {"none":"Not requested","pending":"Pending","upheld":"Upheld","rejected":"Rejected"}.get(b.review,b.review)}</p></section>'
 return wrap('Your schedule',body)
def routine_page():
 return wrap('Your schedule','<section><p class="small">Background · static example</p><h2>The schedule is proceeding as agreed</h2><p>No action is required.</p><a href="/guest?actor=g1">View the simulated choice</a></section>')
def serve(path,port):
 j=Journal(path)
 class Handler(BaseHTTPRequestHandler):
  def send_page(self,html,status=200):
   self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(html.encode())
  def do_GET(self):
   u=urlparse(self.path);a=parse_qs(u.query).get('actor',['g1'])[0]
   if u.path=='/routine':return self.send_page(routine_page())
   if u.path=='/guest':
    try:return self.send_page(guest_page(j.state,a))
    except ValueError:return self.send_page(wrap('Error','Invalid guest'),400)
   return self.send_page(wrap('Choose a view','<p>Synthetic roles, not authenticated.</p>'+''.join(f'<p><a href="/guest?actor={a}">Guest view {a}</a></p>' for a in j.state.guests)+'<p><a href="/routine">Static Background example</a></p><p>Technical console: start demo.py separately with a different test log.</p>'))
  def do_POST(self):
   try:
    n=int(self.headers.get('Content-Length','0'))
    if self.path!='/guest' or not 0<n<=8192:raise ValueError()
    d=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True);get=lambda k:d[k][0];a=get('actor');k=get('kind');r=int(get('revision'));v=get('value') or None
    if a not in j.state.guests or k not in ('vote','review','correction'):raise ValueError()
    before=j.state;j.append([Event(k,a,v,r)]);after=j.state
    msg='Request recorded.' if before!=after else 'No change: the request does not apply or was already recorded.'
    return self.send_page(guest_page(after,a,msg))
   except (ValueError,KeyError,TypeError):return self.send_page(wrap('Error','Invalid request.'),400)
 HTTPServer(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--journal',default='guest_events.jsonl');p.add_argument('--port',type=int,default=8766);a=p.parse_args();serve(a.journal,a.port)
