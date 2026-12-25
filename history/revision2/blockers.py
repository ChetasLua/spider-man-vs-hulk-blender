"""Gap finder and action error triage for a provisional print with coverage holes."""
from measure import *
import argparse
p=argparse.ArgumentParser();p.add_argument('--label',default='Interim');a=p.parse_args()
d=QA/a.label
u=index('Original');v=index(a.label);b=index('Before')
frames=set(json.loads(t)['frame'] for t in (d/'Ledger.jsonl').read_text().splitlines())
def info(ax,bx):
    aa=cv.cvtColor(ax,cv.COLOR_BGR2GRAY).astype('f')
    bb=cv.cvtColor(bx,cv.COLOR_BGR2GRAY).astype('f')
    return float(abs(aa-bb).mean()),float(aa.mean()-bb.mean())
out={}
for shot in CUTS:
    g=shot['id']
    q=range(shot['start'],shot['end']+1)
    if not set(q).issubset(frames):continue
    r=np.array([[f,*info(u[f-1],v[f-1]),*info(u[f-1],b[f-1])] for f in q]);lo,hi=r[:,0].min(),r[:,0].max()
    vals=tuple(float(x) for x in r.mean(0))
    out[g]=dict(id=g,f=int(r[r[:,1].argmax()][0]),name=shot['title'],start=int(lo),end=int(hi),mae=round(vals[1],2),prev=round(vals[3],2),bias=round(vals[2],1))
(d/'Gaps.json').write_text(json.dumps(out,indent=1))
def board(group,title):
    for offset in range(0,len(group),6):
        take=group[offset:offset+6];buf=np.full((len(take)*229,985,3),17,'u1')
        for i,c in enumerate(take):
            f=c['f'];y=i*229
            cv.putText(buf,'%02d   /   %04d     %s   /   %.1f    (from %.1f)  mismatch   %+d ref luma'%(c['id'],f,c['name'].encode('ascii','ignore').decode(),c['mae'],c['prev'],c['bias']),(11,y+18),cv.FONT_HERSHEY_DUPLEX,.444,(165,196,214),1,cv.LINE_AA)
            buf[y+23:y+223,8:488]=u[f-1];buf[y+23:y+223,496:976]=v[f-1]
        cv.imwrite(str(d/('%s_%02d.jpg'%(title,offset//6+1))),buf,[1,93])
top=sorted(out.values(),key=lambda c:c['mae'],reverse=True)
board(top[:18],'Priority')
for c in top[:18]:print(c)
print('REVIEWED',len(out))
