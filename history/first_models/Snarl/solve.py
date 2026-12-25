"""Transfer motion from the single frontal construction into the user's S66 close-up.
Fitted affine motion provides the glabella transform. Two independent averages measure upper
torso and chest webbing. High-frequency expression and gaze are deliberately retimed in Blender.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
from guide import *
from scipy.ndimage import gaussian_filter1d
frames=range(3132,3188)
def read(f):
    a=cv2.imread(str(WORK/('f%d.png'%f)),0)
    lut=np.uint8(np.clip((np.arange(256)/255.)**.59*255.,0,255))
    return cv2.LUT(a,lut)
def registration(base,src,mask,dx=0.,dy=0.):
    p=cv2.goodFeaturesToTrack(base,240,.0027,8,mask=mask,blockSize=9)
    delta=np.array([dx,dy],dtype='f')
    a,b,k=cv2.calcOpticalFlowPyrLK(base,src,p,np.asarray(p+delta,dtype='f'),winSize=(37,37),maxLevel=3,flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
    p2,b2,k2=cv2.calcOpticalFlowPyrLK(src,base,a,p.copy(),winSize=(37,37),maxLevel=3,flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
    gate=(np.linalg.norm(p-p2,axis=2)[:,0]<3.5)&(b[:,0]==1)&(k[:,0]<22)&(b2[:,0]==1)&(np.linalg.norm(a-p-delta,axis=2)[:,0]<91.)
    p,a=p[gate,0],a[gate,0]
    if len(p)<6:return (None,None,None)
    M,inliers=cv2.estimateAffinePartial2D(p,a,method=cv2.RANSAC,ransacReprojThreshold=5.,refineIters=9)
    return M,p[inliers.ravel()>0],a[inliers.ravel()>0]
def anchor(f):
    x=[3132,3137,3143,3147,3150,3155,3158,3164,3169,3174,3180,3187]
    return np.array([np.interp(f,x,q) for q in ([-8,-20,-19,-16,-12,-7,3,-10,-14,2,31,45],[15,8,33,59,56,-1,-13,32,52,14,10,18])])
def sample(mask,base,region,f,guess):
    allowed=np.zeros_like(base)
    cv2.fillPoly(allowed,[np.int32(region)],255)
    return registration(base,mask,allowed,*guess)
if __name__=='__main__':
    if not (WORK/'f3295.png').exists():extract(proxy,[3295],WORK,'f')
    base=read(3295);ref=read(3143)
    bone=[(242,87),(660,87),(660,216),(622,302),(550,329),(369,322),(262,261)]
    chest=[(663,200),(775,162),(921,222),(912,359),(732,349),(642,414)]
    back=[(705,79),(941,79),(936,224),(835,165),(770,158),(704,142)]
    face=[];body=[];background=[]
    priorB=np.array([-37.,37.]);priorR=np.zeros(2)
    pivot=np.array([466.,155.,1.]);tether=np.array([780.,230.,1.])
    for f in frames:
        image=read(f)
        M,a,b=sample(image,base,bone,f,anchor(f))
        N,p,q=sample(image,base,chest,f,priorB)
        P,u,v=sample(image,ref,back,f,priorR)
        if M is None:raise ValueError('Lost head %d'%f)
        origin=M@pivot
        if P is not None and len(u)>=8:priorR=np.median(v-u,axis=0)
        if N is not None and len(p)>=6:priorB=np.median(q-p,axis=0)
        scale=np.hypot(*M[0,:2]);roll=np.degrees(np.arctan2(M[1,0],M[0,0]))
        face.append([*origin,scale,roll]);body.append(priorB.copy());background.append(priorR.copy())
        print(f,'pose',*np.round(face[-1],3),'n',len(a),'chest',np.round(body[-1],1),'bg',np.round(priorR,1))
    face=np.asarray(face)
    if np.max(np.abs(face[:,3]))>8:print('Recheck head rotation.')
    for idx,sv in enumerate([.658,.658,1.27,1.1]):
        face[:,idx]=gaussian_filter1d(face[:,idx],sv)
    out=np.c_[np.arange(3132,3188),face,gaussian_filter1d(body,1.04,axis=0),gaussian_filter1d(background,.81,axis=0)]
    np.savetxt(CAPTURE/'trajectory.csv',out,delimiter=',',fmt='%.7g',header='frame,brow_x,brow_y,scale,roll,shoulder_x,shoulder_y,background_x,background_y',comments='')

