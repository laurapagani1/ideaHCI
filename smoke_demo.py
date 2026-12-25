"""Loopback HTTP integration smoke test of the synthetic graphical demonstrator."""
import subprocess,sys,socket,time,urllib.request,urllib.parse,tempfile
from pathlib import Path
with socket.socket() as sock:
 sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
url=f'http://127.0.0.1:{port}'
with tempfile.TemporaryDirectory() as d:
 p=subprocess.Popen([sys.executable,'session_demo.py','--port',str(port),'--db',str(Path(d)/'smoke.sqlite')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  def get(path):return urllib.request.urlopen(url+path,timeout=3).read().decode()
  def post(path,**fields):
   req=urllib.request.Request(url+path, data=urllib.parse.urlencode(fields).encode(),method='POST')
   return urllib.request.urlopen(req,timeout=3).read().decode()
  for i in range(50):
   try:get('/guest?actor=g1');break
   except OSError:time.sleep(.1)
  assert 'Background' in get('/guest?actor=g1')
  assert 'Priorità urgente ON' in get('/console')
  post('/guest',kind='request',actor='g1',value='Sosta più lunga')
  assert 'Legible' in get('/guest?actor=g1') and 'Background' in get('/guest?actor=g2')
  post('/console',kind='open_episode')
  assert 'Negotiable' in get('/guest?actor=g1')
  post('/guest',kind='vote',actor='g1',revision='0',value='bay_a')
  post('/console',kind='feasibility',option='bay_a',value='unknown')
  assert 'Legible' in get('/guest?actor=g1') and 'Da verificare' in get('/guest?actor=g1')
  post('/console',kind='reopen')
  assert 'Scegli Baia A' not in get('/guest?actor=g1')
  post('/console',kind='urgent',value='true')
  assert 'Legible' in get('/guest?actor=g1')
  post('/console',kind='urgent',value='false');post('/console',kind='reopen')
  post('/console',kind='review_response',id='1',value='Verifica completata')
  assert 'Verifica completata' in get('/guest?actor=g1')
  assert 'Verifica completata' not in get('/guest?actor=g2')
  post('/guest',kind='review_ack',actor='g1',value='1')
  for k in ('close','execute','acknowledge_outcome','archive_episode'):post('/console',kind=k)
  assert 'Background' in get('/guest?actor=g1') and 'Default: accordo unico non raggiunto' in get('/guest?actor=g1')
  print('HTTP smoke PASS: request, opening, vote, uncertainty, reopen, urgent, reply, acknowledgement, close, execute, archive')
  # Optional visual evidence from actual pages, not an additional user study.
  if '--screenshots' in sys.argv:
   from playwright.sync_api import sync_playwright
   from lifecycle import Session,advance
   from arbitration import Event
   from session_demo import page
   states={'background':Session(),'negotiable':advance(Session(),[Event('open_episode','supervisor')])}
   states['legible']=advance(states['negotiable'],[Event('urgent','supervisor',True)])
   with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    pg=browser.new_page(viewport={'width':1000,'height':1000},device_scale_factor=1)
    for name,s in states.items():
     pg.set_content(page(s,'g1'));pg.screenshot(path=f'demo_{name}.png',full_page=True)
    browser.close()
   print('Rendered three actual guest views: Background, Legible, Negotiable')
 finally:
  p.terminate();p.wait(timeout=5)
