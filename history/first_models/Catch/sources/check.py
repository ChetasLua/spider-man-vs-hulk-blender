"""Project the fitted 3D rest surfaces for preparation and collision inspection."""
from common import *
import cv2 as cv
from registration import Proxy
cv.setNumThreads(1)
def speeds(m):
    for j,sk in enumerate([S,H]):
        A=m[j,:,:,:3,:3]
        ra=A[1:]@A[:-1].transpose(0,1,3,2)
        angle=np.arccos(np.clip((np.trace(ra,axis1=2,axis2=3)-1)/2,-1,1))*180/np.pi
        for b,name in enumerate(sk.bones):
            if name.startswith(('Index','Middle','Ring','Little','Thumb')):continue
            q=angle[:,b]
            print(sk.hero,name,round(q.max(),1),START+1+q.argmax(),[(int(x)+START+1,round(float(q[x]),1)) for x in np.flatnonzero(q>65)])
def mask(actor,m,f,sc):
    xy=pixel(f,actor.skin(m)*sc);x,y=np.rint(xy).astype(int).T
    ok=(x>=0)&(x<960)&(y>=0)&(y<401);k=np.zeros((401,960),np.uint8);k[y[ok],x[ok]]=1
    return cv.morphologyEx(k,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))).astype(bool)
def overlap(motion,trace=True,folder=ART):
    actors=[Proxy(s) for s in ['Spider-Man','Hulk']]
    images=[];ious=[]
    for i,f in enumerate(range(START,END+1)):
        select=f in [2667,2673,2675,2676,2677,2679,2681,2683,2685,2687,2690,2693,2696,2699,2701]
        source=cv.imread(str(PROJ/'work/mattes'/f'{f:04}.png'),0)
        if source is None:source=np.zeros((401,960),np.uint8)
        if select:out=np.full((401,960,3),[31,26,21],np.uint8)
        stats=[]
        for j in (1,0):
            a=mask(actors[j],motion[j,i],f,[SS,HS][j]);b=source==j+1
            stats.append((a&b).sum()/max(1,(a|b).sum()))
            if not select:continue
            out[a&~b]=[218,177,46];out[b&~a]=[65,99,246]
            out[b&a]=[[201,162,166],[153,166,141]][j]
            if trace:
                t=json.loads((folder/'timing.json').read_text())['actors'][j]['frames'][i]['xy']
                for point in ['thigh.L','thigh.R','head','shoulder.L','shoulder.R','elbow.L','elbow.R','wrist.L','wrist.R','knee.L','knee.R','ankle.L','ankle.R']:
                    p=np.rint(t[point]).astype(int);cv.circle(out,p,3,(20,20,20),-1,cv.LINE_AA)
                for n in ['.L','.R']:
                    keys=[('head','shoulder'),('thigh','shoulder'),('shoulder','elbow'),('elbow','wrist'),('thigh','knee'),('knee','ankle')]
                    for ka,kb in keys:
                        cv.line(out,np.rint(t[ka if ka=='head' else ka+n]).astype(int),np.rint(t[kb+n]).astype(int),[(109,79,185),(94,166,70)][j],1,cv.LINE_AA)
        ious.append(stats)
        if select:
            img=cv.resize(out,(590,247),interpolation=cv.INTER_AREA)
            cv.putText(img,'%d  H %.3f S %.3f'%(f,*stats),(5,18),0,.43,(240,236,231),1,cv.LINE_AA)
            images.append(img)
    q=np.vstack([np.hstack(images[k:k+3]) for k in range(0,len(images),3)])
    cv.imwrite(str(CACHE/'outline.png'),q)
    print('Overlap H S',np.round(np.percentile(ious,[0,10,50,90,100],axis=0),3))
if __name__=='__main__':
    m=np.load(ART/'motions.npy').astype('f')
    speeds(m)
    if '--angles' not in sys.argv:overlap(m)
