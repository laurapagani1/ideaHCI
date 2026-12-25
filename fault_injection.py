"""Fault injection: apply 26 single faults to copies of the engine and run the suite.
Takes a few minutes. Expected: 23 of 26 detected; the other three have no effect on behavior."""
import subprocess,shutil,pathlib,sys,tempfile,concurrent.futures as cf
SRC=pathlib.Path(__file__).resolve().parent; TMP=tempfile.TemporaryDirectory(); ROOT=pathlib.Path(TMP.name)
M=[('mediation.py',a,b) for a,b in [
 ("revision==b.revision and","True and"),(">=q]",">q]"),("len(winners)==1 else b.default","len(winners)>=1 else b.default"),
 ("votes=(),revision=b.revision+1","revision=b.revision+1"),("votes=(),revision=b.revision+1","votes=(),revision=b.revision"),
 ("not b.connected or b.urgent or b.correction","not b.connected or b.urgent"),("not b.connected or b.urgent or b.correction","b.urgent or b.correction"),
 ("and not blocked(b) and b.selected in feasible(b)","and b.selected in feasible(b)"),("q=b.quorum if b.authority=='group' else 1","q=b.quorum"),
 ("b.status==Status.SUSPENDED: return replace(b,status=Status.WITHDRAWN","b.status==Status.SUSPENDED: return replace(b,status=Status.OPEN"),
 ("(value in feasible(b) or value in ('abstain','refuse'))","True"),("b.authority=='supervisor' and not blocked(b) and value in feasible(b)","b.authority=='supervisor' and not blocked(b)"),
 ("resolution_reason='supervisor_selection'","resolution_reason='agreement'")]]
M+=[('arbitration.py',a,b) for a,b in [
 ("conflict=any(len(v)>1 for v in groups.values())","conflict=False"),("if e.kind=='correction_answer' and any(x.kind=='correction' for x in ctx): continue","pass"),
 ("if len(commits)==1 and not ctx and not notes and not votes:","if len(commits)==1 and not notes and not votes:"),("e.kind=='vote' and len(votes.get(e.actor,()))==1","e.kind=='vote'"),
 ("b=suspend(b,correction=True)","b=suspend(b)")]]
M+=[('lifecycle.py',a,b) for a,b in [
 ("'Legible' if blocked(self.ballot) or any(","'Legible' if any("),("r.actor==actor and not r.acknowledged","not r.acknowledged"),
 ("b.authority in ('group',actor) else 'Legible'","True else 'Legible'"),("if r.answer and (r.actor,r.id) in acks","if (r.actor,r.id) in acks"),
 ("e.actor=='supervisor' and b.connected and isinstance","e.actor=='supervisor' and isinstance"),("and not any(not r.answer for r in s.reviews)",""),
 ("self.clock>=r.due","self.clock>r.due"),("t<s.clock","False")]]
def go(i):
    f,a,b=M[i];d=ROOT/str(i);shutil.copytree(SRC,d,ignore=shutil.ignore_patterns('__pycache__','*.pdf','*.png'));p=d/f;t=p.read_text();assert a in t,(f,a);p.write_text(t.replace(a,b,1))
    try: r=subprocess.run([sys.executable,'-m','unittest','discover'],cwd=d,capture_output=True,timeout=200).returncode
    except subprocess.TimeoutExpired: r=9
    return i,r

with cf.ThreadPoolExecutor(2) as ex: R=list(ex.map(go,range(len(M))))
print('detected',sum(r!=0 for _,r in R),'of',len(R))
for i,r in R:
    if r==0: print('not detected:',M[i])
