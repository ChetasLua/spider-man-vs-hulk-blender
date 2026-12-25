"""cc_blind.py FILM SEED : shuffled pair cards for a fresh reviewer. Key goes to critique/Blind3/key.json, never on a card."""
import sys,json,random,subprocess
from measure import cv,np,CUTS
from pathlib import Path
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();film,seed=sys.argv[1],int(sys.argv[2]);R=random.Random(seed);out=Path('critique/Blind3');out.mkdir(parents=True,exist_ok=True)
def fr(path,n,w):
    b=subprocess.run([FF,'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i',path,'-an','-frames:v','1','-vf','crop=3840:1600,scale=%d:-2:flags=area'%w,'-f','image2pipe','-c:v','png','-'],capture_output=True).stdout
    return cv.imdecode(np.frombuffer(b,'u1'),1)
S=[c for c in CUTS if c['start']<3454];key={}
def lab(im,t):return cv.putText(im,t,(14,34),cv.FONT_HERSHEY_DUPLEX,.9,(255,255,255),2,cv.LINE_AA)
O='work/measure/Original.mp4'
pick=R.sample(S,24);ctl=set(R.sample(range(24),4));rows=[]
for i,c in enumerate(pick):
    n=R.randint(c['start']+(c['end']-c['start'])//4,c['end']-(c['end']-c['start'])//4);r=fr(O,n,960);m=fr(film,n,960)
    if i in ctl:s=R.choice('RN');a=b=(r if s=='R' else m)
    else:s=R.choice('AB');a,b=(r,m) if s=='A' else (m,r)
    key['F%02d'%(i+1)]=dict(answer=s,shot=c['id'],frame=n);rows.append(np.hstack([lab(a.copy(),'F%02d  A'%(i+1)),np.full((a.shape[0],8,3),128,'u1'),lab(b.copy(),'B')]))
for k in range(0,24,4):cv.imwrite(str(out/('frames_%d.jpg'%(k//4+1))),np.vstack(rows[k:k+4]),[1,93])
pick=R.sample([c for c in S if c['end']-c['start']>=14],12);rows=[]
for i,c in enumerate(pick):
    n=R.randint(c['start']+2,c['end']-11);fs=[n+3*j for j in range(4)];r=np.hstack([fr(O,f,480) for f in fs]);m=np.hstack([fr(film,f,480) for f in fs]);s=R.choice('AB');a,b=(r,m) if s=='A' else (m,r)
    key['M%02d'%(i+1)]=dict(answer=s,shot=c['id'],frame=n);rows.append(np.vstack([lab(a.copy(),'M%02d  A'%(i+1)),lab(b.copy(),'B'),np.full((14,a.shape[1],3),128,'u1')]))
for k in range(0,12,4):cv.imwrite(str(out/('motion_%d.jpg'%(k//4+1))),np.vstack(rows[k:k+4]),[1,93])
json.dump(key,open(out/'key.json','w'),indent=1);print('BLIND',len(key))
