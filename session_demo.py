"""Local synthetic single-session demonstrator, no authentication or physical control."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs,urlparse
from html import escape
from lifecycle import Session,advance
from arbitration import Event
from guest import wrap,guest_page,LABEL,REASONS
from engine import F

def page(s,a):
 b=s.ballot; mode=s.mode(a)
 own=[r for r in s.reviews if r.actor==a]
 review=''.join(f'<p>#{r.id} ({"Modifica" if r.kind=="change" else "Revisione"}): {escape(r.reason)} — {escape(r.answer) if r.answer else ("Risposta in ritardo" if r.id in s.overdue() else "In attesa")} (scadenza simulata {r.due})</p>' for r in own)
 form=f'<form method="post"><input type="hidden" name="actor" value="{a}"><input type="hidden" name="kind" value="review_request"><label>Motivo della richiesta <textarea name="value" required maxlength="500"></textarea></label><button>Invia richiesta di revisione</button></form>'
 change=f'<form method="post" action="/guest"><input type="hidden" name="actor" value="{a}"><input type="hidden" name="kind" value="request"><label>Modifica desiderata <textarea name="value" required maxlength="500"></textarea></label><button>Richiedi modifica</button></form>'
 acks=''.join(f'<form method="post" action="/guest"><input type="hidden" name="actor" value="{a}"><input type="hidden" name="kind" value="review_ack"><input type="hidden" name="value" value="{r.id}"><button>Ho letto la risposta #{r.id}</button></form>' for r in own if r.answer and not r.acknowledged)
 review+=acks
 if not s.active:
  notice='Priorità operativa simulata: nessuna scelta disponibile.' if b.urgent else 'Collegamento remoto non disponibile.' if not b.connected else 'Verifica di una correzione in corso.' if b.correction else 'Nessuna scelta di ospitalità aperta.'
  outcome=f'<p>Ultimo esito: {escape(LABEL.get(b.selected,b.selected) if b.selected else 'Proposta ritirata')} — {escape(REASONS[b.resolution_reason])}</p>' if b.resolution_reason else ''
  return wrap('Il tuo programma',f'<section><h2>{mode}</h2><p>{notice}</p>{outcome}</section><section><h2>Assistenza e revisione</h2>{review}{change}{form}</section>')
 h=guest_page(b,a).replace('action="/guest"','action="/guest"')
 # Remove legacy review form, keep the case-based workflow only.
 import re
 h=re.sub(r'<form[^>]*>(?:(?!</form>).)*name="kind" value="review"(?:(?!</form>).)*</form>','',h)
 h=re.sub(r'<p>Revisione: [^<]*</p>','',h)
 return h.replace('</main>',f'<section><h2>Assistenza e revisione</h2>{review}{change}{form}</section></main>')
def serve(port=8767, path="session_v11.sqlite"):
 from session_store import SessionStore
 store=SessionStore(path)
 s=store.replay()
 class H(BaseHTTPRequestHandler):
  def reply(self,h):self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(h.encode())
  def do_GET(self):
   u=urlparse(self.path);a=parse_qs(u.query).get('actor',['g1'])[0]
   if u.path=='/console':
    controls=''.join(f'<form method="post" action="/console"><input type="hidden" name="kind" value="{k}"><button>{k}</button></form>' for k in ('open_episode','reopen','close','deadline','execute','acknowledge_outcome','archive_episode','correction_answer','tick'))
    controls+=''.join(f'<form method="post" action="/console"><input type="hidden" name="kind" value="{kind}"><input type="hidden" name="value" value="{value}"><button>{label}</button></form>' for kind,value,label in [('urgent','true','Priorità urgente ON'),('urgent','false','Priorità urgente OFF'),('connected','false','Disconnetti'),('connected','true','Riconnetti')])
    controls+=('<form method="post" action="/console"><input type="hidden" name="kind" value="feasibility"><label>Alternativa <select name="option">'+''.join(f'<option value="{escape(k)}">{escape(LABEL.get(k,k))}</option>' for k,_ in s.ballot.options)+'</select></label><label>Fattibilità <select name="value">'+''.join(f'<option value="{f.value}">{f.name}</option>' for f in F)+'</select></label><button>Aggiorna</button></form>')
    controls+=('<form method="post" action="/console"><input type="hidden" name="kind" value="authority"><label>Autorità <select name="value">'+''.join(f'<option>{escape(a)}</option>' for a in ('group','supervisor',*s.ballot.guests))+'</select></label><button>Imposta</button></form>')
    controls+=('<form method="post" action="/console"><input type="hidden" name="kind" value="quorum"><label>Quorum <select name="value">'+''.join(f'<option>{q}</option>' for q in range(1,len(s.ballot.guests)+1))+'</select></label><button>Imposta</button></form>')
    controls+=('<form method="post" action="/console"><input type="hidden" name="kind" value="select"><label>Scelta supervisore <select name="value">'+''.join(f'<option value="{escape(k)}">{escape(LABEL.get(k,k))}</option>' for k,_ in s.ballot.options)+'</select></label><button>Seleziona</button></form>')
    controls+=''.join(f'<form method="post" action="/console"><input type="hidden" name="kind" value="review_response"><input type="hidden" name="id" value="{r.id}"><p>#{r.id} {escape(r.reason)}</p><input name="value" required maxlength="500"><button>Rispondi</button></form>' for r in s.reviews if not r.answer)
    links=' · '.join(f'<a href="/guest?actor={a}">Vista {a}</a>' for a in s.ballot.guests)
    return self.reply(wrap('Console sperimentale',f'<p>Tempo logico: {s.clock} · Stato: {s.ballot.status.value} · Revisione: {s.ballot.revision}</p>{controls}<p>{links}</p>'))
   if a not in s.ballot.guests:a='g1'
   self.reply(page(s,a))
  def do_POST(self):
   nonlocal s
   try:
    n=int(self.headers.get('Content-Length','0'));assert 0<n<=8192
    d=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True);get=lambda k,default='':d.get(k,[default])[0];k=get('kind');a=get('actor','g1');v=get('value')
    if self.path=='/console':
     if k=='tick':s=store.append(clock=s.clock+1)
     elif k=='review_response':s=store.append([Event(k,'supervisor',(int(get('id')),v))])
     elif k in ('open_episode','reopen','close','deadline','execute','acknowledge_outcome','archive_episode','correction_answer'):s=store.append([Event(k,'supervisor')])
     elif k in ('urgent','connected') and v in ('true','false'):s=store.append([Event(k,'supervisor',v=='true')])
     elif k=='feasibility':s=store.append([Event(k,'supervisor',(get('option'),F(v)))])
     elif k in ('authority','select'):s=store.append([Event(k,'supervisor',v)])
     elif k=='quorum':s=store.append([Event(k,'supervisor',int(v))])
     else:raise ValueError()
     self.send_response(303);self.send_header('Location','/console');self.end_headers();return
    if a not in s.ballot.guests or k not in ('vote','correction','request','review_request','review_ack'):raise ValueError()
    s=store.append([Event(k,a,int(v) if k=='review_ack' else v or None,int(get('revision','0')))]);self.reply(page(s,a))
   except (ValueError,AssertionError):self.reply(wrap('Errore','Richiesta non valida'))
 HTTPServer(('127.0.0.1',port),H).serve_forever()
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8767);p.add_argument('--db',default='session_v11.sqlite');args=p.parse_args();serve(args.port,args.db)
