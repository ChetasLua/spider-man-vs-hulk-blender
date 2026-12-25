"""Extract isolated weave frequency and relative dye from four tightly bounded material swatches.
Never make a full-frame texture. Each calibrated tile is high-pass filtered, soft-mirrored and
packed into the .blend only as stationary surface data on top of a native procedural base."""
import numpy as np,cv2
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
FILE=ROOT.parents[2]/'Spider-Man-vs-Hulk_4K_QuickTime.mp4'
cv2.setNumThreads(1)
def exposure(frame):
 c=cv2.VideoCapture(str(FILE),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
 c.set(cv2.CAP_PROP_POS_FRAMES,frame-1);ok,rgb=c.read();c.release()
 assert ok and rgb.shape==(2160,3840,3)
 return np.ascontiguousarray(rgb[276:1884,:,::-1])
def choose(im,bounds,n,fibre):
 x0,y0,x1,y1=[int(a*4) for a in bounds]
 crop=im[y0:y1,x0:x1]
 r,g,b=crop.astype('float32').transpose(2,0,1)
 if fibre=='red':mask=(r>1.9*g+6.)&(r>1.37*b)&(r>39)
 elif fibre=='blue':mask=(b>24.)&(b>1.65*r+5.)&(b>1.07*g)
 else:mask=(g>24.)&(g>1.014*r)&(g>b*.85)
 l=cv2.cvtColor(crop,cv2.COLOR_RGB2GRAY).astype('float32')
 g0=l-cv2.GaussianBlur(l,(0,0),4.8)
 e=cv2.blur(g0*g0,(n,n))
 m=cv2.blur(mask.astype(np.float32),(n,n))
 dark=cv2.blur(np.abs(g0),(n,n))
 sharp=e/(dark*dark+2.)
 scr=31.*m+dark*.39-np.maximum(0.,sharp-2.)-.6*np.maximum(0.,dark-7.)
 d=n//2+2;scr[:d]=scr[-d:]=scr[:,:d]=scr[:,-d:]=-1
 y,x=np.unravel_index(scr.argmax(),scr.shape);u=x0+x-n//2;v=y0+y-n//2
 print(fibre,'patch',u,v,n,'usable %.3f'%(m[y,x]))
 return im[v:v+n,u:u+n]
def flatten(a):
 inp=a.astype(np.float32)/255.
 low=cv2.GaussianBlur(inp,(0,0),7.08)
 cv=inp.mean(axis=2);scatter=cv-low.mean(axis=2)
 signal=np.clip(scatter/(np.std(scatter)*2.71+.00027),-1.,1.)
 signal=.5+.43*signal
 n=signal.shape[0];x,y=np.mgrid[0:n,0:n]
 dist=np.minimum.reduce([x,y,n-1-x,n-1-y])/float(n)
 weight=np.clip(dist/.097,0.,1.);weight=weight*weight*(3.-2*weight)
 signal=.5+weight*(signal-.5)
 return np.uint8(np.clip(signal*255+.5,0.,255.)),np.median(inp.reshape(-1,3),axis=0)
def main():
 a=exposure(2814)
 blue=choose(a,(222,176,377,268),138,'blue')
 red=choose(a,(359,179,539,354),98,'red')
 green=choose(exposure(3348),(26,170,453,376),224,'green')
 dust=choose(exposure(2862),(99,285,309,397),126,'blue')
 result={}
 for key,q in [('red',red),('blue',blue),('green',green),('wear',dust)]:
  detail,color=flatten(q)
  result[key]=detail;result[key+'_dye']=color
  print(key,'mean dye',np.round(color,4))
  cv2.imwrite(str(ROOT/'scratch'/('tile-'+key+'.png')),q[:,:,::-1])
 np.savez_compressed(HERE/'fibres.npz',**result)
if __name__=='__main__':main()

