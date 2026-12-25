"""Transactional local research-session persistence. Not an authenticated audit log."""
import sqlite3,json
from lifecycle import Session,advance
from journal import encode,decode

def decode_session(d):
    d=dict(d)
    if d['kind']=='review_response' and isinstance(d['value'],list): d['value']=tuple(d['value'])
    return decode(d)

class SessionStore:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, clock INTEGER NOT NULL, payload TEXT NOT NULL)')
        self.db.commit()
    def replay(self):
        s=Session()
        for clock,payload in self.db.execute('SELECT clock,payload FROM events ORDER BY seq'):
            s=advance(s,tuple(decode_session(e) for e in json.loads(payload)),clock=clock)
        return s
    def append(self,events=(),*,clock=None):
        payload=json.dumps([encode(e) for e in events],sort_keys=True)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            s=self.replay(); t=s.clock if clock is None else clock
            r=advance(s,tuple(decode_session(e) for e in json.loads(payload)),clock=t)
            self.db.execute('INSERT INTO events(clock,payload) VALUES (?,?)',(t,payload))
            self.db.commit(); return r
        except BaseException:
            self.db.rollback(); raise
    def close(self): self.db.close()
