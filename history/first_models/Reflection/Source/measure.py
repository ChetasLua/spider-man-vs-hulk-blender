"""Measurements on the user's two shots. The resulting tracks, not the movie, are used by Blender."""
from cowl import *
from scipy.ndimage import gaussian_filter1d
def optimize(M,area,f):
 q=np.linalg.inv(M)
 c=np.asarray(area)
 out=apply(q,c)
 return out
def iris_probe(im,f):
 b=cv2.blur(im[:,:,0],(3,3))
 a=apply(motion(f),[511.,188.])
 x,y=np.round(a).astype(int)
 crop=b[y-43:y+43,x-42:x+42]
 signal=crop.astype(np.float32)-cv2.GaussianBlur(crop,(0,0),8)
 signal=cv2.GaussianBlur(signal,(0,0),1.7)
 peak=np.unravel_index(np.argmax(signal[14:-14,14:-14]),(58,56))
 peak=np.array([peak[1]+x-28,peak[0]+y-29],float)
 return unwrap(f,peak+.5)
def contour_info(im,f):
 p=blue(im,69);ans=[]
 for i,q in enumerate(p):
  if cv2.contourArea(q.astype('float32'))<400:continue
  a=unwrap(f,q)
  center=a.mean(axis=0)
  if np.min(a[:,1])>398 and (np.min(a[:,0])<389):
   ans.append((i,center, np.ptp(q,axis=0),q))
 return ans
def get_mask(im,f):
 b,g,r=im.astype(np.float32).transpose(2,0,1)
 m=((r>17)&(r>g*1.49+4.)&(r>b*1.05+3.)&(g<56.)).astype('uint8')
 m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
 a=sorted(cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea,reverse=True)
 target=[]
 for path in a:
  if cv2.contourArea(path)<180.:continue
  pts=path[:,0,:].astype(float)
  arc=pts[(pts[:,1]<=pts[:,1].min()+6.)]
  cen=arc.mean(axis=0)
  anchor=unwrap(f,cen)
  if 50.<anchor[0]<350 and 331<anchor[1]<531:target.append((cen,anchor,cv2.contourArea(path),pts))
 return target
def sheet(pages,name):
 while len(pages)%3:pages.append(np.zeros_like(pages[0]))
 data=np.concatenate([np.concatenate(pages[i:i+3],1) for i in range(0,len(pages),3)],0)
 cv2.imwrite(str(ROOT/'scratch'/name),data,[cv2.IMWRITE_JPEG_QUALITY,95])
def sequence():
 cap=cv2.VideoCapture(str(PROXY),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
 cap.set(cv2.CAP_PROP_POS_FRAMES,3187)
 for f in range(3188,3454):
  assert cap.grab()
  if f not in rows and f!=3295:continue
  ok,q=cap.retrieve();assert ok
  yield f,q[69:471]
 cap.release()
def main():
 (ROOT/'scratch').mkdir(exist_ok=True)
 retina=[];grip=[];pages=[];reflected=[];aperture=[]
 for f,im in sequence():
  if f in [3295,3220,3348,3403,3415,3426,3435,3445]:cv2.imwrite(str(ROOT/'scratch'/('p%d.png'%f)),im)
  if 3188<=f<=3268:
   light=iris_probe(im,f);retina.append(light)
   near=blue(im,67)[0]
   contour=match_centers(closed(STUDY[67]['near']),unwrap(f,near))
   aperture.append(contour)
  elif 3348<=f<=3429:
   q=contour_info(im,f)
   near=[e for e in q if e[1][0]>177. and e[2][0]>58. and e[2][0]<117 and e[1][1]>470.]
   far=[e for e in q if e[1][0]<177. and e[2][0]>25. and e[2][0]<76.]
   crown=get_mask(im,f)
   grip.append(np.r_[f,near[0][1] if near else [np.nan]*2,far[0][1] if far else [np.nan]*2,crown[0][1] if crown else [np.nan]*2])
   if 3394<=f<=3424 and f%2==0:
    a=im.copy()
    if near:cv2.polylines(a,[poly(near[0][3])],True,(0,243,35),2)
    if crown:cv2.circle(a,tuple(poly(crown[0][0])),7,(11,130,255),-1)
    a=cv2.resize(a,(390,164));cv2.putText(a,str(f),(4,19),0,.58,(39,245,245),1,cv2.LINE_AA);pages.append(a)
  if 3403<=f<=3453 and f%3==0:
   M=np.linalg.inv(motion(f));M[:2,2]-=[336,-40]
   a=cv2.warpAffine(im,M[:2],(622,402))
   a=np.uint8(np.clip((a/255.)**.624*255.,0.,255.))
   a=cv2.resize(a,(360,232))
   cv2.putText(a,str(f),(4,19),0,.58,(39,245,245),1,cv2.LINE_AA);reflected.append(a)
 sheet(pages,'landing.jpg');sheet(reflected,'unrolled.jpg')
 np.savez(SRC/'measures.npz',eye=np.array(retina),grip=np.array(grip),iris=np.array(aperture))
 print('glint',np.array(retina)[::8].round(1))
 print('mask',np.array(grip)[::4].round(1))
if __name__=='__main__':main()
