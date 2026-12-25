"""Read only local source footage. Derive face motion and head translation keys."""
import os, json
from pathlib import Path
import cv2
import numpy as np

B=Path(__file__).resolve().parent
P=B/'../../../Spider-Man-vs-Hulk_4K_QuickTime.mp4'
cv2.setNumThreads(3)
A,R,Z=3269,3295,3347
# The three-dimensional artist guide is source frame 3295.
def extract():
    v=cv2.VideoCapture(str(P))
    v.set(1,R-1)
    ok,c=v.read()
    assert ok and c.shape==(2160,3840,3)
    (B/'reference').mkdir(exist_ok=True)
    cv2.imwrite(str(B/'reference'/'3295.png'),c)
    v.release()

def get():
    proxy=B/'../../work/analysis_960.mp4'
    v=cv2.VideoCapture(str(proxy if proxy.exists() else P))
    v.set(1, A-1)
    flow={}
    pic={}
    table=np.clip(255*(np.arange(256)/255)**.62,0,255).astype(np.uint8)
    for f in range(A,Z+1):
        ok,c=v.read()
        assert ok
        if c.shape[:2]!=(540,960): c=cv2.resize(c,(960,540),interpolation=cv2.INTER_AREA)
        pic[f]=cv2.LUT(c,table)
        grey=cv2.cvtColor(pic[f],cv2.COLOR_BGR2GRAY)
        grey[:69]=grey[69];grey[470:]=grey[469]
        flow[f]=cv2.createCLAHE(clipLimit=2.2,tileGridSize=(16,9)).apply(grey)
    v.release()
    return pic,flow
def align(pic,flow):
    mask=np.zeros_like(flow[R])
    poly=np.array([[246,82],[663,82],[666,224],[590,318],[400,305],[293,276]],np.int32)
    cv2.fillPoly(mask,[poly],255)
    for x,y in [(390,147),(582,160)]:cv2.ellipse(mask,(x,y),(65,18),0,0,360,0,-1)
    pts=cv2.goodFeaturesToTrack(flow[R],250,.002,11,mask=mask,blockSize=7)
    out={R:pts.copy()}
    for sg in [-1,1]:
        src=flow[R]; p=pts.copy()
        for f in range(R+sg,Z+1 if sg>0 else A-1,sg):
            dst=flow[f]
            q,ok,err=cv2.calcOpticalFlowPyrLK(src,dst,p,None,winSize=(37,37),maxLevel=2,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,35,.015))
            out[f]=q.copy()
            p=q;src=dst
    r={}
    q0=np.array([466,155])
    crops=[]
    for f in range(A,Z+1):
        rot,good=cv2.estimateAffinePartial2D(pts,out[f],method=cv2.RANSAC,ransacReprojThreshold=3)
        s=np.linalg.norm(rot[0,:2])
        theta=np.rad2deg(np.arctan2(rot[1,0],rot[0,0]))
        q=(rot[:,:2]@q0)+rot[:,2]-q0
        aligned=cv2.warpAffine(pic[f],rot,(960,540),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
        if f%3==0 or f in [A,R,Z]:
            crop=aligned[105:425,317:640].copy()
            crop=np.vstack((crop[:92],crop[233:]))
            cv2.putText(crop,str(f),(2,17),cv2.FONT_HERSHEY_PLAIN,1.1,(170,230,255),1,cv2.LINE_AA)
            crops.append(crop)
        r[f]={"dx":float(q[0]),"dy":float(q[1]),"scale":float(s),"roll":float(theta),"inlier":int(good.sum())}
    while len(crops)%5:crops.append(crops[0]*0)
    (B/'build').mkdir(exist_ok=True)
    cv2.imwrite(str(B/'build'/'aligned.jpg'),np.vstack([np.hstack(crops[i:i+5]) for i in range(0,len(crops),5)]),[cv2.IMWRITE_JPEG_QUALITY,95])
    return r
if __name__=='__main__':
    if not Path("reference/3295.png").exists():extract()
    pic,flow=get()
    data=align(pic,flow)
    (B/'motion.json').write_text(json.dumps(data,indent=2))
    print(len(data), 'frames', 'range', A, Z)
    print(*[(f, {k:round(x,4) for k,x in data[f].items()}) for f in range(A,Z+1,6)],sep='\n')

