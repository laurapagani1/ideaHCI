"""Synthetic, role-separated presentation adapter. Not authentication."""
from html import escape
from mediation import Status, blocked, feasible
from arbitration import Event
from engine import F
from journal import Journal
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import argparse
LABEL={'refuse':'Rifiuto','abstain':'Astensione','port':'Porto','bay_a':'Baia A','bay_b':'Baia B'}
REASONS={'agreement':'Accordo raggiunto','default':'Default: accordo unico non raggiunto','no_confirmed_default':'Default non confermato: proposta ritirata','expired_suspension':'Scadenza durante la sospensione','supervisor_selection':'Scelta del supervisore'}
DETAIL={'port':'Pranzo all’orario previsto; nessuna sosta in baia.','bay_a':'Sosta in baia; pranzo posticipato.','bay_b':'Sosta alternativa; programma da concordare.'}
CSS='''*{box-sizing:border-box}body{margin:0;background:#f1f5f7;color:#173044;font:16px/1.5 system-ui}main{max-width:900px;margin:auto;padding:20px}header{border-bottom:1px solid #c5d3dc;padding-bottom:12px}h1{font-size:28px;margin:8px 0}h2{font-size:21px;margin:0 0 8px}p{margin:8px 0}section,article{background:white;border:1px solid #d5e0e6;border-radius:12px;padding:18px;margin:14px 0}.options{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:12px}.options article{margin:0;display:flex;flex-direction:column}.options form{margin-top:auto}button,select{font:inherit;min-height:44px;padding:10px 14px;border:1px solid #547184;border-radius:7px;background:white;color:#173044}button{cursor:pointer}button.primary{background:#145b70;color:white;border-color:#145b70}button:disabled{opacity:.55;cursor:default}a{color:#145b70}button:focus-visible,a:focus-visible,select:focus-visible{outline:3px solid #bc6900;outline-offset:3px}.small{font-size:14px;color:#425b6b}.actions{display:flex;gap:8px;flex-wrap:wrap}.notice{border-left:5px solid #145b70}.alert{border-left-color:#a36316}.tag{font-weight:650}form{margin:8px 0}'''
def wrap(title,body):
 return f'<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><style>{CSS}</style><main><header><p class="small">INVISIBLE CREW · SIMULAZIONE DI RICERCA</p><h1>{escape(title)}</h1><p class="small">Dati sintetici. Nessun collegamento a una nave. I ruoli sono simulati.</p></header>{body}</main></html>'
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
 authority='Tutti gli ospiti' if b.authority=='group' else 'Supervisore remoto' if b.authority=='supervisor' else 'Tu' if b.authority==actor else 'Un altro ospite autorizzato'
 status={Status.OPEN:'Scelta aperta' if can_vote else 'Decisione non di tua competenza',Status.SUSPENDED:'Scelta sospesa',Status.RESOLVED:'Decisione confermata',Status.WITHDRAWN:'Proposta ritirata',Status.EXECUTED:'Esito simulato registrato'}[b.status]
 reason='Il programma è in revisione. Puoi scegliere solo tra le alternative confermate.' if can_vote else 'La scelta non è attualmente modificabile.'
 if b.urgent: reason='Le decisioni di ospitalità sono sospese per una priorità operativa simulata.'
 elif not b.connected: reason='Collegamento remoto non disponibile. La richiesta di revisione può essere registrata localmente.'
 elif b.correction: reason='È in corso la verifica di un’informazione contestata.'
 elif b.status==Status.SUSPENDED: reason='Le condizioni sono cambiate; serve una riapertura esplicita.'
 cards=''
 for k,f in b.options:
  label=LABEL.get(k,k); detail=DETAIL.get(k,'Conseguenze non specificate.'); avail={F.YES:'Disponibile',F.NO:'Non disponibile',F.UNKNOWN:'Da verificare'}[f]
  vote=action(actor,'vote',rev,k,'Scegli '+label,True) if can_vote and f==F.YES else ''
  cards+=f'<article><h2>{escape(label)}</h2><p class="tag">{avail}{" · Default" if k==b.default else ""}</p><p>{escape(detail)}</p>{vote}</article>'
 default=LABEL.get(b.default,b.default)
 body=f'<p class="small">Vista privata simulata · {escape(actor)}</p><section class="notice {"alert" if b.status==Status.SUSPENDED else ""}"><p class="small">{mode} · Proposta {rev}</p><h2>{status}</h2><p>{reason}</p><p><strong>Chi decide:</strong> {authority}</p><p><strong>Accordo:</strong> {b.quorum} su {len(b.guests)} se decide il gruppo; altrimenti decide il soggetto autorizzato.</p><p><strong>Default:</strong> {escape(default)}; applicabile solo se confermato. Nello scenario il criterio è preservare l’orario di arrivo.</p><p>Chiusura su evento del supervisore; nessun orario reale simulato.</p></section>'
 if feedback: body+=f'<p role="status">{escape(feedback)}</p>'
 if b.resolution_reason: body+=f'<section><h2>Esito: {escape(LABEL.get(b.selected,b.selected) if b.selected else 'Proposta ritirata')}</h2><p>{escape(REASONS[b.resolution_reason])}</p></section>'
 body+=f'<h2>Alternative</h2><div class="options">{cards}</div><section><h2>La tua partecipazione</h2><p>Risposta registrata: {escape(LABEL.get(own,own) if own else "Nessuna")}</p><p>Risposte ricevute dal gruppo: {len(b.votes)} su {len(b.guests)}. Le risposte altrui non sono mostrate.</p><div class="actions">{action(actor,"vote",rev,"abstain","Mi astengo") if can_vote else ""}{action(actor,"vote",rev,"refuse","Non acconsento") if can_vote else ""}{action(actor,"review",rev,label="Richiedi revisione")}{action(actor,"correction",rev,label="Segnala errore") if b.status not in (Status.EXECUTED,Status.WITHDRAWN) else ""}</div><p>Revisione: { {"none":"Non richiesta","pending":"In attesa","upheld":"Accolta","rejected":"Respinta"}.get(b.review,b.review)}</p></section>'
 return wrap('Il tuo programma',body)
def routine_page():
 return wrap('Il tuo programma','<section><p class="small">Background · esempio statico</p><h2>Il programma procede come concordato</h2><p>Non sono richieste azioni.</p><a href="/guest?actor=g1">Consulta la scelta simulata</a></section>')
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
    except ValueError:return self.send_page(wrap('Errore','Ospite non valido'),400)
   return self.send_page(wrap('Selezione della vista','<p>Ruoli sintetici, non autenticati.</p>'+''.join(f'<p><a href="/guest?actor={a}">Vista ospite {a}</a></p>' for a in j.state.guests)+'<p><a href="/routine">Esempio statico Background</a></p><p>Console tecnica: avvia demo.py separatamente con un registro di prova distinto.</p>'))
  def do_POST(self):
   try:
    n=int(self.headers.get('Content-Length','0'))
    if self.path!='/guest' or not 0<n<=8192:raise ValueError()
    d=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True);get=lambda k:d[k][0];a=get('actor');k=get('kind');r=int(get('revision'));v=get('value') or None
    if a not in j.state.guests or k not in ('vote','review','correction'):raise ValueError()
    before=j.state;j.append([Event(k,a,v,r)]);after=j.state
    msg='Richiesta registrata.' if before!=after else 'Nessuna modifica: richiesta non applicabile o già registrata.'
    return self.send_page(guest_page(after,a,msg))
   except (ValueError,KeyError,TypeError):return self.send_page(wrap('Errore','Richiesta non valida.'),400)
 HTTPServer(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--journal',default='guest_events.jsonl');p.add_argument('--port',type=int,default=8766);a=p.parse_args();serve(a.journal,a.port)
