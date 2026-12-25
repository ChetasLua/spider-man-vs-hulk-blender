"""Dailies: match the latest distinct Blender file to its own slate, never a stale print."""
from contacts import *
from collections import defaultdict
import sys
name=sys.argv[1]
src=index('Original');prior=index('Performance');proj=index(name+'_raw')
graded=json.load(open('critique/'+name+'/Trim.json'))['shots']
keys={r['frame'] for r in map(json.loads,open('critique/'+name+'/Ledger.jsonl'))}
def L(img):return cv.cvtColor(img,cv.COLOR_BGR2GRAY)
def err(a,b):return round(float(cv.absdiff(a,b).mean()),3)
out=Path('review');out.mkdir(exist_ok=True)
results=[]
for page in range(0,69,6):
    current=CUTS[page:page+6]
    board=np.full((len(current)*223+36,984,3),(18,16,16),np.uint8)
    for x,w in [(9,'SOURCE   /   Uploaded comparison'),(495,'CYCLES   /   '+name.upper())]:
        cv.putText(board,w,(x,20),cv.FONT_HERSHEY_DUPLEX,.45,(219,221,218),1,cv.LINE_AA)
    for j,cut in enumerate(current):
        i=cut['id'];z=[n for n in range(cut['start'],cut['end']+1) if n in keys]
        y=j*223+31
        if not z:continue
        f=min(z,key=lambda u:abs(u-cut['hero']))
        t=graded[str(i)]
        r=[];p=[];m=[]
        for n in z:
            a=L(src[n-1]);b=compensate(proj[n-1],t)
            if n==f:
                board[y:y+200,8:488]=src[n-1]
                board[y:y+200,496:976]=b
            x=L(b);r.append(err(x,a));p.append(err(L(prior[n-1]),a))
            if n>z[0]:m.append(err(cv.absdiff(a,a0),cv.absdiff(x,x0)))
            a0=a;x0=x
        new,old,mot=[round(float(np.mean(w)),2) for w in [r,p,m]]
        results.append((i,old,new,round(new-old,2),mot,len(z),f,z[int(np.argmax(r))]))
        cv.putText(board,'%02d   /   F%04d   /   %s'%(i,f,cut['title']),(8,y+216),cv.FONT_HERSHEY_DUPLEX,.412,(117,206,238),1,cv.LINE_AA)
        cv.putText(board,'%d frames     %.2f  to  %.2f     motion  %.2f'%(len(z),old,new,mot),(496,y+216),cv.FONT_HERSHEY_DUPLEX,.412,(185,196,208),1,cv.LINE_AA)
    cv.imwrite(str(out/(name+'_%02d.jpg'%(page//6+1))),board,[1,93])
print('DAILIES',len(results),'worst',sorted(results,key=lambda x:-x[2])[:14],flush=True)
print('DELTA',sorted(results,key=lambda x:-x[3])[:10],flush=True)
print('MOTION',sorted(results,key=lambda x:-x[4])[:8],flush=True)
json.dump(results,open('critique/'+name+'/Dailies.json','w'),indent=1)
