"""Bake material-specific, lossless source RGB pages. No movie, image plane or VSE is loaded by Blender.
A_Iris is a demodulated low-pass ocular exposure: the diffuser shader subtracts this term before adding
the corresponding transparent lobe. A real eye, behind a hole in the cowl, supplies the transmitted light.
B_Giant is applied only to a real bust seen through glossy rays. The mirror itself receives no paint."""
from domains import *
import cv2,time,sys
INCLUDE=set(sys.argv[sys.argv.index("--only")+1:]) if "--only" in sys.argv else set()
cv2.setNumThreads(1)
COWL=np.load(SRC/'cowl.npz');MOV=np.load(SRC/'movement.npz')
def mask(poly):
 m=np.zeros((402,960),np.uint8)
 for p in poly:cv2.fillPoly(m,[np.round(p).astype(np.int32)],255)
 return m
def margin(m,n):
 if n==0:return m
 k=cv2.getStructuringElement(cv2.MORPH_RECT,(abs(n)*2+1,)*2)
 return (cv2.dilate if n>0 else cv2.erode)(m,k)
def save(f,im,key,matte=None,eye=False):
 if INCLUDE and key not in INCLUDE:return
 left,top,right,bottom,start,end=GATES[key]
 if not start<=f<=end:return
 path=texpath(key,f);path.parent.mkdir(exist_ok=True,parents=True)
 if path.exists() and '--overwrite' not in sys.argv:return
 pix=im[4*top+276:4*bottom+276,4*left:4*right]
 if eye:
  # Retain the live pupil, iris and the eye catchlight; suppress the perforation carrier.
  eye_low=cv2.GaussianBlur(pix,(25,25),4.95)
  eye_hi=cv2.GaussianBlur(pix,(9,9),1.83)
  maximum=cv2.convertScaleAbs(pix,alpha=1.10)
  pix=cv2.min(cv2.addWeighted(eye_low,.825,eye_hi,.175,0),maximum)
 if matte is not None:
  alpha=cv2.resize(matte[top:bottom,left:right],(pix.shape[1],pix.shape[0]),interpolation=cv2.INTER_NEAREST)
  out=cv2.cvtColor(pix,cv2.COLOR_BGR2BGRA);out[:,:,3]=alpha
  out=cv2.bitwise_and(out,out,mask=alpha)
 else:out=pix
 ok=cv2.imwrite(str(path),out,[cv2.IMWRITE_PNG_COMPRESSION,1]);assert ok,path
def optic(f,im):
 M=motion(f)
 matte=mask([apply(M,COWL['v67_3'][-100:,:2]),apply(M,COWL['v67_5'][-100:,:2])])
 hand=mask([apply(M,strip(GUIDE67))])
 gaze=mask([apply(M,[[412,77],[620,77],[620,282],[412,282]])])
 save(f,im,'A_Diffuser',margin(matte,19))
 save(f,im,'A_Pressure',margin(hand,29))
 save(f,im,'A_Iris',gaze,eye=True)
 save(f,im,'A_Cowl',255-np.maximum(margin(hand,-17),margin(matte,-17)))
def glass(f,im):
 j=f-3348
 M=motion(f);T=M@MOV['grip'][j]
 palm=mask([apply(T,strip(THUMB)),apply(T,strip(PAD))])
 suit=mask([apply(T,COWL['sil69']),apply(T,strip(WRIST)),apply(T,GRASP)])
 # Foreground and mirror margins cover the finite blur circle.
 ridge=np.vstack([LEDGE,[[1330,1410],[-980,1410]]])
 slab=mask([apply(M,ridge)])
 glass=mask([apply(M,RETURN)])
 g=margin(glass,42)&(255-margin(slab,-46))
 face=mask([apply(M,actor_outline(MOV['return_pose'][j]))])
 p=M@sim(MOV['return_pose'][j,2],MOV['return_pose'][j,3],MOV['return_pose'][j,:2])
 a=np.arange(96)*(2*np.pi/96)
 inside=mask([apply(p,np.stack([74*np.cos(a),84*np.sin(a)-10],axis=1))])
 # The bevel of the long fracture physically crosses the actor's brow on camera rays.
 crack=[(192.,43.),(221.,47.),(303.,41.),(318.,61.),(400.,66.),(505.,61.),(617.,77.),(724.,87.),(851.,106.),(984.,128.)]
 cv2.polylines(inside,[np.rint(apply(M,crack)).astype(np.int32)],False,0,4)
 save(f,im,'B_Giant',g&margin(face,40))
 save(f,im,'B_Return',g&(255-inside))
 foreground=np.maximum(margin(suit,-43),margin(palm,-46))
 interior=margin(glass,-29)&(255-margin(slab,31))
 save(f,im,'B_Stone',255-np.maximum(foreground,interior))
 save(f,im,'B_Palm',margin(palm,58))
 save(f,im,'B_Cowl',margin(suit,41)&(255-margin(palm,-36)))
def bake(shot):
 a,b,hero=segments[shot];t=time.time()
 if INCLUDE:a=max(a,min(GATES[k][4] for k in INCLUDE));b=min(b,max(GATES[k][5] for k in INCLUDE))
 cap=cv2.VideoCapture(str(FILE),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
 assert cap.isOpened(),FILE
 cap.set(cv2.CAP_PROP_POS_FRAMES,a-1)
 for frame in range(a,b+1):
  ok,im=cap.read();assert ok and im.shape==(2160,3840,3)
  (optic if shot==67 else glass)(frame,im)
  if frame==a or frame==hero or frame==b or frame%8==0:print('page',frame,'elapsed %.1f s'%(time.time()-t),flush=True)
 cap.release()
if __name__=='__main__':
 for shot in (67,69):
  if '--shot' not in sys.argv or int(sys.argv[sys.argv.index('--shot')+1])==shot:bake(shot)
 print('complete')
