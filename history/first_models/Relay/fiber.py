"""Derive a small tiling skin grain and two contour-masked surface exposures from the provided footage."""
from pathlib import Path
import sys
import cv2,numpy as np
cv2.setNumThreads(1)
HERE=Path(__file__).resolve().parent
OUT=HERE/'reference'; OUT.mkdir(exist_ok=True)
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent.parent/'state'/'Fight.mp4'
def grab(f):
    cap=cv2.VideoCapture(str(SRC),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    assert cap.isOpened()
    cap.set(cv2.CAP_PROP_POS_FRAMES,f-1)
    ok,a=cap.read();cap.release()
    assert ok and a.shape==(2160,3840,3)
    return a
def patch(a):
    # Upper trapezius, clear of text, fabric and the module itself.
    p=a[4*149:4*317,4*611:4*779]
    g=cv2.cvtColor(p,cv2.COLOR_BGR2GRAY).astype(float)
    lo=cv2.GaussianBlur(g,(0,0),17.)
    g=(g-lo)/np.maximum(lo,12.)
    hi=cv2.GaussianBlur(g,(0,0),.64)
    tile=np.uint8(np.clip(129+hi*362.,0,255))
    tile=np.vstack((tile,np.flipud(tile)));tile=np.hstack((tile,np.fliplr(tile)))
    cv2.imwrite(str(OUT/'Follicles.png'),tile)
def sample(a,f,poly,det):
    m=np.zeros((540,960),'uint8')
    for face in poly:cv2.fillPoly(m,[np.int32(face)],1)
    cv2.circle(m,det,39,0,-1)
    crop=(135,85,830,465)
    x,y,u,v=crop;m=m[y:v,x:u]
    a=a[4*y:4*v,4*x:4*u]
    amt=np.clip(cv2.distanceTransform(m,cv2.DIST_L2,5)/27.,0.,1.)
    alpha=cv2.resize(amt*amt*(3-2*amt),(a.shape[1],a.shape[0]))
    rgba=np.dstack([a,np.uint8(alpha*255.)])
    rgba[alpha==0]=0
    cv2.imwrite(str(OUT/('Back%d.png'%f)),rgba)
if __name__=='__main__':
    a=grab(1939)
    sample(a,1939,[[(173,379),(148,251),(239,178),(327,151),(401,147),(453,132),(548,183),
        (539,208),(468,253),(467,388),(381,399),(223,394)]],(352,233))
    a=grab(2018);patch(a)
    sample(a,2018,[[(268,218),(293,158),(368,132),(481,153),(548,156),(718,113),(788,122),(805,304),
        (733,329),(617,337),(588,249),(486,224),(420,226),(333,242)],
        [(611,322),(631,428),(723,443),(754,319),(739,227),(633,239)]],(562,289))

