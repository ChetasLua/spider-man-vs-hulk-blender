"""Track the two trapezius contacts and an independent set anchor for the S68 camera."""
from guide import *
from scipy.ndimage import gaussian_filter1d
T=range(3269,3348)
def read():
    cap=cv2.VideoCapture(str(proxy),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2]);assert cap.isOpened()
    cap.set(cv2.CAP_PROP_POS_FRAMES,T[0]-1)
    lut=np.uint8(np.clip((np.arange(256)/255.)**.56*255.,0.,255.))
    all_={}
    for f in T:
        ok,p=cap.read();assert ok
        y=cv2.cvtColor(p,cv2.COLOR_BGR2GRAY)
        y[:69]=y[69];y[470:]=y[469]
        all_[f]=cv2.LUT(y,lut)
    cap.release()
    return all_
def path(images,poly):
    source=images[3295]
    mask=np.zeros_like(source);cv2.fillPoly(mask,[np.int32(poly)],255)
    points=cv2.goodFeaturesToTrack(source,177,.0021,6,mask=mask,blockSize=9)
    out={3295:np.zeros(2)}
    for step,last in [(1,T[-1]),(-1,T[0])]:
        x0=points.copy()
        x=points.copy()
        for f in range(3295+step,last+step,step):
            a,b=images[f-step],images[f]
            v,seen,err=cv2.calcOpticalFlowPyrLK(a,b,x,None,winSize=(29,29),maxLevel=3)
            u,seen2,_=cv2.calcOpticalFlowPyrLK(b,a,v,None,winSize=(29,29),maxLevel=3)
            prev=out[f-step]
            gate=(seen[:,0]==1)&(seen2[:,0]==1)&(err[:,0]<15.2)&(np.linalg.norm(u-x,axis=2)[:,0]<2.46)&(np.linalg.norm(v-x0-prev,axis=2)[:,0]<33.)
            if np.sum(gate)<4:
                out[f]=prev.copy();x=x0+prev.astype('f');continue
            pos=np.median((v-x0)[gate,0],axis=0)
            v[~gate]=x0[~gate]+pos
            out[f]=pos
            x=v
    data=gaussian_filter1d(np.asarray([out[f] for f in T]),.642,axis=0)
    return data-data[3295-T[0]]
if __name__=='__main__':
    images=read()
    left=path(images,[(25,173),(187,117),(194,232),(118,273),(71,271)])
    right=path(images,[(712,176),(770,167),(926,225),(919,365),(681,335)])
    lintel=path(images,[(727,83),(929,83),(931,168),(851,146),(732,136)])
    angle=np.degrees(np.arctan2(right[:,1]-left[:,1],683.+right[:,0]-left[:,0]))
    center=(right+left)*.5
    out=np.c_[list(T),center,angle,lintel]
    np.savetxt(CAPTURE/'structure.csv',out,fmt='%.7g',delimiter=',',header='frame,shoulder_x,shoulder_y,shoulder_roll,background_x,background_y',comments='')
    print(out[::5].round(1),flush=True)

