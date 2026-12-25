"""Local research UI; all identities and operational context are simulated."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs
from html import escape
from journal import Journal
from arbitration import Event
from engine import F
import argparse

def page(j,notes=()):
    b=j.state; esc=lambda x:escape(str(x)); opts=lambda xs: ''.join(f'<option>{esc(x)}</option>' for x in xs)
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Invisible Crew</title><style>body{{font:16px system-ui;max-width:880px;margin:40px auto;padding:16px;background:#f3f6f8;color:#142d40}}section{{background:white;padding:20px;margin:16px 0;border-radius:12px}}button,select,input{{padding:8px;margin:5px}}pre{{white-space:pre-wrap}}</style><h1>Invisible Crew 2.0</h1><p>Local hospitality simulation, not connected to a vessel. All roles are simulated.</p><section><h2>{esc(b.status.value)} · {esc(b.mode)}</h2><p>Authority: {esc(b.authority)} | revision: {b.revision} | quorum: {b.quorum}</p><p>Options: {esc([(k,v.value) for k,v in b.options])}</p><p>Outcome: {esc(b.selected)} | review status: {esc(b.review)}</p><p>Connection: {b.connected} | urgent event: {b.urgent} | correction: {b.correction}</p><p>Votes recorded: {len(b.votes)} (content not shown)</p><p>{esc(notes)}</p></section><section><h2>Simulated event</h2><form method="post"><label>Actor <select name="actor">{opts((*b.guests,'supervisor'))}</select></label><label>Event <select name="kind">{opts(('vote','request','close','reopen','review','review_answer','correction','correction_answer','authority','quorum','connected','urgent','feasibility','deadline','select','execute'))}</select></label><label>Value <input name="value" placeholder="bay_a, true, port:confirmed…"></label><input type="hidden" name="revision" value="{b.revision}"><button>Send event</button></form><p>For feasibility: port:confirmed, bay_a:excluded, bay_b:unknown. For a vote: bay_a, bay_b, port, abstain. For a review answer: upheld/rejected. Execute records only a simulated outcome.</p></section><section><h2>Log</h2><p>{len(j.history)} recorded windows. The local file contains synthetic data and consents; do not use it with personal data.</p></section></html>'''
def event_from(form):
    get=lambda k:form.get(k,[''])[0]; k=get('kind'); v=get('value') or None
    if k in ('connected','urgent'):
        if v not in ('true','false'): raise ValueError('true/false required')
        v=v=='true'
    elif k=='quorum': v=int(v)
    elif k=='feasibility': a,f=v.split(':'); v=(a,F(f))
    return Event(k,get('actor'),v,int(get('revision')))
def serve(path,port):
    j=Journal(path)
    class Handler(BaseHTTPRequestHandler):
        def render(self,notes=(),status=200):
            data=page(j,notes).encode(); self.send_response(status); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(data)
        def do_GET(self): self.render()
        def do_POST(self):
            try:
                n=int(self.headers['Content-Length']); assert 0<=n<=8192
                self.render(j.append([event_from(parse_qs(self.rfile.read(n).decode()))]))
            except (ValueError,TypeError,AssertionError,KeyError) as e: self.render(('Invalid input',),400)
    HTTPServer(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--journal',default='events.jsonl'); p.add_argument('--port',type=int,default=8765); a=p.parse_args(); serve(a.journal,a.port)
