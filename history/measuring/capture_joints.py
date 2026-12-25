"""Associate joint measurements with tracked performers and lift reliable anchors into camera space.
Output is control data. No rendered or video RGB is emitted.
"""
from pathlib import Path
import numpy as np,cv2,json,argparse,csv,time
from bake_surfaces import SHOTS,BASE,CAM,SHOT
cv2.setNumThreads(1)
ACTORS=['Spider','Giant']
J_NAMES=['nose','eye.L','eye.R','ear.L','ear.R','shoulder.L','shoulder.R','elbow.L','elbow.R',
         'hand.L','hand.R','hip.L','hip.R','knee.L','knee.R','foot.L','foot.R']
def detections(f,labels):
    p=np.load(BASE/'work/people'/f'{f:04d}.npz')
    boxes=p['pose_boxes'];joints=p['keypoints']
    if not len(boxes):return []
    candidates=[]
    for lid in [1,2]:
        a=(labels==lid).astype(np.uint8);size=a.sum()
        if size<25:continue
        x0,y0,w,h=cv2.boundingRect(a);x1=x0+w;y1=y0+h
        dil=cv2.dilate(a,np.ones((17,17),np.uint8))
        for k,(box,line) in enumerate(zip(boxes,joints)):
            x,y,p0,q,conf,_=box
            if conf<.18:continue
            x,p0=np.clip((int(x),int(p0)),0,960)
            y,q=np.clip((int(y-.5),int(q-.5)),0,401)
            rect=max(1,int(p0-x)*int(q-y))
            bvol=max(0,min(p0,x1)-max(x,x0))*max(0,min(q,y1)-max(y,y0))
            iou=bvol/(rect+w*h-bvol+.1)
            incl=float(a[y:q,x:p0].sum())
            coverage=incl/max(.01,size);frac=incl/rect
            if coverage<.065 or frac<.045:continue
            point=line.copy();point[:,1]-=.5
            xx=point[:,0].clip(0,959).astype(int);yy=point[:,1].clip(0,400).astype(int)
            weights=point[:,2]**1.7
            retain=(weights*dil[yy,xx]).sum()/max(.01,weights.sum())
            if retain<.33:continue
            score=.27*iou+.17*frac+.15*coverage+.31*retain+.1*conf
            if score<.36:continue
            point[:,2]*=(.5+.5*score)*(.44+.56*dil[yy,xx])
            candidates.append((score,lid-1,k,point,(x,y,p0,q),float(conf)))
    chosen=[];seen=set();used=set()
    for step in sorted(candidates,key=lambda p:-p[0]):
        score,i,k,*_=step
        if i in used or k in seen:continue
        chosen.append(step)
        seen.add(k);used.add(i)
    return chosen
def smooth(p,start,end,interpolated):
    # Only short internal gaps, never outside a shot or into an adjacent take.
    for role in range(2):
        for j in range(17):
            raw=p[start:end,role,j]
            ok=np.flatnonzero(raw[:,2]>.22)
            if len(ok)<2:continue
            for left,right in zip(ok,ok[1:]):
                if 1<right-left<=6 and np.linalg.norm(raw[left,:2]-raw[right,:2])/(right-left)<72:
                    count=right-left-1
                    raw[left+1:right,:2]=np.linspace(raw[left,:2],raw[right,:2],count+2)[1:-1]
                    raw[left+1:right,2]=.72*min(raw[left,2],raw[right,2])
                    interpolated[start+left+1:start+right,role,j]=True
            prev,mid,post=raw[:-2],raw[1:-1],raw[2:]
            if not len(mid):continue
            m=(prev[:,2]>.15)&(mid[:,2]>.15)&(post[:,2]>.15)
            v=np.linalg.norm(prev[:,:2]-post[:,:2],axis=-1)
            d=np.linalg.norm((prev[:,:2]+post[:,:2])/2-mid[:,:2],axis=-1)
            blend=np.minimum(.57,.24+.28*(1.-mid[:,2]))*np.exp(-v/112.)
            blend[(d>46)|(v>138)|(~m)]=0
            mid[:,:2]+=((prev[:,:2]+post[:,:2])*.5-mid[:,:2])*blend[:,None]
def lift(f,role,line,geo):
    # Convert from 960×401 sample coordinates to local 3D. Snap range (not x/y) to
    # the closest visible patch so joints by a sleeve cuff still sit in the volume.
    F=CAM[f-1]['lens_mm']*16/36
    points=np.zeros((17,4),np.float32)
    for j,(x,y,score) in enumerate(line):
        if score<.15 or x<0 or y<0 or x>=960 or y>=401:continue
        ix,iy=int(x),int(y)
        sx=max(ix-22,0);sy=max(iy-22,0)
        regs=geo[sy:min(401,iy+23),sx:min(960,ix+23)]
        ys,xs=np.nonzero(regs[:,:,2]>32768)
        if len(xs)<3:continue
        dist2=(xs+sx-ix)**2+(ys+sy-iy)**2
        behind=dist2.min()
        if behind>22**2:continue
        val=regs[ys[dist2<=behind+52],xs[dist2<=behind+52]].astype('f')
        z=F+float(np.median(val[:,1]*16/65535-6+val[:,0]*4/65535))
        q=z/F
        xyz=[(x/960-.5)*16*q,z,(.5-y/401)*(1604/240)*q]
        points[j]=[*xyz,score*np.exp(-np.sqrt(behind)/34.)]
    return points
def capture(first,last,output):
    N=last-first+1
    raw=np.zeros((N,2,17,3),'f')
    from_gap=np.zeros((N,2,17),bool)
    box=np.zeros((N,2,4),'f')
    live_scores=np.zeros((N,2),'f')
    xyz=np.zeros((N,2,17,4),'f')
    rad=np.zeros((N,2),'f')
    t=time.monotonic()
    for k,f in enumerate(range(first,last+1)):
        labels=cv2.imread(str(BASE/'work/final/mask'/f'{f:04d}.png'),0)
        for score,r,idx,line,coords,conf in detections(f,labels):
            raw[k,r]=line;box[k,r]=coords;live_scores[k,r]=score
        for r in range(2):
            px=np.count_nonzero(labels==(r+1))
            rad[k,r]=np.clip(.0037*np.sqrt(max(px,1)),.24,2.85)
    for sh in SHOTS[:69]:
        a=max(0,sh['start']-first);b=min(N,sh['end']-first+1)
        if b-a>2:smooth(raw,a,b,from_gap)
    counts=[]
    for k,f in enumerate(range(first,last+1)):
        for r,actor in enumerate(ACTORS):
            if raw[k,r,:,2].max()<.15:continue
            geo=cv2.imread(str(BASE/'production/Surfaces'/actor/'Form'/f'{f:04d}.png'),cv2.IMREAD_UNCHANGED)
            assert geo is not None and geo.dtype==np.uint16,f
            xyz[k,r]=lift(f,r,raw[k,r],geo)
        if k%200==0:print('LIFT',f,round(time.monotonic()-t,1),flush=True)
    output=BASE/output
    output.parent.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(output,start=first,stop=last,points=xyz,imputed=from_gap,radius=rad,joints=J_NAMES,stage=ACTORS,
                        image=raw,detection=live_scores,boxes=box)
    with output.with_suffix('.csv').open('w') as fh:
        doc=csv.writer(fh);doc.writerow(['frame','shot','actor','pose_score','useful_points','anchors'])
        for k,f in enumerate(range(first,last+1)):
            for r in range(2):
                useful=np.flatnonzero(xyz[k,r,:,3]>=.20)
                doc.writerow([f,SHOT[f],ACTORS[r],round(float(live_scores[k,r]),3),len(useful),' '.join(J_NAMES[j] for j in useful)])
    print('TRACED',N,'frames','controls over threshold',np.sum(xyz[:,:,:,3]>=.20,axis=(0,2)).tolist(),'secs',round(time.monotonic()-t,2),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--start',type=int,default=1)
    a.add_argument('--end',type=int,default=3453)
    a.add_argument('--output',default='analysis/joints.npz')
    o=a.parse_args()
    capture(o.start,o.end,o.output)
