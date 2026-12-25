"""Pose-correlated volumetric sternocleidomastoid and trapezius loft. Camera solve anchors the lateral edges."""
from solve import *
from surface import *
from webbing import tube
from matter import get
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
def survey(tr):
 obs=[];out=[]
 for frame,pose in zip(FRAMES,tr):
  p=get(frame);meas=[]
  for side in [-1,1]:
   ok=((p[:,0]-pose[0])*side>pose[2]*44)&((p[:,0]-pose[0])*side<pose[2]*111)
   ok&=(p[:,1]>pose[1]+33)&(p[:,1]<395)
   t=p[ok]
   pos=t[np.argmax(t[:,1]-t[:,0]*side*.875)]
   if side==1 and frame>=1983:pos=np.array([375,320]) if frame==1983 else np.array([381,312])
   meas.append(pos)
  out.append(meas)
  obs.append(p)
 return gaussian_filter1d(np.asarray(out),.55,axis=0,mode='nearest'),obs
def edge(p,pose,pt,side):
 s=pose[2]
 q=(p-pt)/s
 q[:,0]*=side
 ok=(q[:,0]>-.5)&(p[:,1]<398)&(q[:,1]>-7.)
 valid=q[ok]
 ix=np.argsort(valid[:,0])
 valid=valid[ix]
 # outward distance in silhouette at a robe shoulder crest.
 dx=np.array([0,3,8,16,28,44,60,78,96,114,132,147,162,176,188,199,207,214,220,224,227,228,228.7])
 extent=np.max(valid[:,0])
 dx=dx+(max(0.,extent-221)+6.)*ease((dx-130)/98)
 dy=[0.]
 for n,x in enumerate(dx[1:],1):
  near=np.abs(valid[:,0]-x)<max(1.6,x*.034)
  diff=x-dx[n-1]
  if np.any(near):
   value=float(np.median(valid[near,1]))
  else:
   bend=.28+.04*ease((x-40)/18)+1.77*ease((x-141)/108)
   value=dy[-1]+diff*bend
  dy.append(max(value,dy[-1]+diff*.032))
 dy=np.asarray(dy)
 dy[1:-1]=.7*dy[1:-1]+.3*gaussian_filter1d(dy,1.06)[1:-1]
 return pt+np.stack([side*dx,dy],axis=-1)*s
def body(tr,f,cols=104):
 corners,traces=survey(tr)
 bodies=[]
 for j,(pose,edgepos,outline) in enumerate(zip(tr,corners,traces)):
  s=pose[2];x,y=pose[:2]
  lf=edge(outline,pose,edgepos[0],-1)
  rt=edge(outline,pose,edgepos[1],1)
  w0=(edgepos[1,0]-edgepos[0,0])*.5/s
  cx=np.mean(edgepos[:,0])
  cy=np.mean(edgepos[:,1])
  neck_h=(cy-y)/s
  hunch=ease((126-neck_h)/69)
  slope=(edgepos[1,1]-edgepos[0,1])/s
  # fan-shaped muscular neck extending underneath cranial shell
  t=np.array([.0,.12,.24,.35,.46,.54,.62,.70,.78,.845,.896,.937,.963,.983])
  necky=(-47-26*hunch)*(1-t)+t*neck_h
  neckw=46+(w0-46)*ease(t/.76)-3.4*ease((t-.82)/.16)
  neckx=cx+(x-cx)*(1-ease(t/.77))
  necksl=.5*slope*ease(t/.95)
  # near the mastoid the profile tucks toward the skull. Finish at collarbone plane.
  lp=np.stack([neckx-s*neckw,y+s*(necky-necksl)],axis=-1)
  rp=np.stack([neckx+s*neckw,y+s*(necky+necksl)],axis=-1)
  lp[-1]=lf[0]+[1.8*s,-2.8*s]
  rp[-1]=rt[0]+[-1.8*s,-2.8*s]
  left=np.vstack([lp,lf]);right=np.vstack([rp,rt])
  # Complete below the active gate to a clean flat ring, preserving the local taper.
  endy=max(left[-1,1],right[-1,1],460)
  for a in (.21,.45,.69,.9,.99,1.):
   lx=lf[-1,0]+s*(9*a**3-2.4*a)
   rx=rt[-1,0]-s*(9*a**3-2.4*a)
   left=np.vstack([left,[lx,(1-a)*lf[-1,1]+a*(endy+55*s)]])
   right=np.vstack([right,[rx,(1-a)*rt[-1,1]+a*(endy+55*s)]])
  shoulder_t=np.clip((np.arange(len(left))-len(t)+1)/22,0,1)
  throat_t=np.interp(np.arange(len(left)),np.arange(len(t)+1),np.r_[t,1])
  u=np.linspace(-np.pi,np.pi,cols,endpoint=False)[None,:]
  l=left[:,None];r=right[:,None]
  xc=(l[...,0]+r[...,0])*.5;yc=(l[...,1]+r[...,1])*.5
  sx=(r[...,0]-l[...,0])*.5;sy=(r[...,1]-l[...,1])*.5
  tc=throat_t[:,None];st=shoulder_t[:,None]
  sin=np.sin(u);cos=np.cos(u)
  xu=xc+sin*sx
  yu=yc+sin*sy
  # throat ellipses, broad clavicles and the convex deltoid volume. Screen-space anchors at lateral tangency.
  dz=34+43*ease(tc/.8)+72*ease(st/.89)
  mz=38+(6+52*hunch)*ease(tc/.92)+(.5+14*hunch)*ease(st)
  z=mz-dz*cos
  # throat cords and clavicle relief, all continuous; no particle texture needed
  z-=ease((cos-.15)/.55)*(
    3.9*ga((np.abs(sin)-(.72-.42*tc))/.132)*ease(tc/.5)*(1-ease(st/.36))
    +4.4*ga(sin/.19)*ga((tc-.78)/.142)
    +3.2*ga((st-.37+.16*np.abs(sin))/.055)
    +7.9*ga((np.abs(sin)-.35)/.27)*ease(st/.84))
  # Compensate perspective near the side. The shoulders flatten into a broad raised arch,
  # rather than a stack of thin, overlapping depth discs.
  yu+=s*cos*cos*(14*ease(tc)+31*ease(st))*(1.-ease((np.arange(len(left))[:,None]-len(left)+7)/6))
  q=(1.+z*s/f)
  xx=((xu-210.)*q-(x-210))/s
  yy=((yu-200.)*q-(y-200))/s
  # bottom ring levels to a plane (outside active camera gate)
  yy[-1]=np.max(yy[-1])
  yy[-2]=yy[-1]-2.
  yy[-3]=yy[-1]-10.
  bodies.append(np.stack([xx,yy,z],axis=-1))
 return np.asarray(bodies)
def suit_trim(verts):
 # True raised seams swept along the same dynamic loft.
 result=[]
 V=verts
 tu=np.roll(V,-1,axis=2)-np.roll(V,1,axis=2)
 tv=np.gradient(V,axis=1)
 N=unit(np.cross(tv,tu))
 # height rings at the throat, shoulder girdle and just below the crop
 for row in [6,9,14,19,24,30,35]:
  v=V[:,row]
  n=N[:,row]
  v=np.concatenate([v,v[:,:1]],axis=1)
  n=np.concatenate([n,n[:,:1]],axis=1)
  result.append(tube(v+n*.12,n,2.52,.77))
 # lobes fan over the upper chest
 m=verts.shape[2]
 angles=[.31,.79,1.25,1.72,2.19,2.68]
 for a in angles:
  for sign in [-1,1]:
   i=int(round((sign*a+np.pi)*m/(2*np.pi)))%m
   v=V[:,:,i]
   n=N[:,:,i]
   result.append(tube(v+n*.17,n,2.98,.86))
 return result
if __name__=='__main__':
 loft,tr,lm,f=read()
 V=body(tr,f)
 print('body shape',V.shape)
 check=[]
 for frame in [1959,1964,1969,1973,1979,1984]:
  i=frame-1959
  im=cv2.resize(cv2.imread('study/ref_%s.png'%frame),(720,300),interpolation=cv2.INTER_AREA)
  seq=(project(V[i].reshape(-1,3),tr[i]*[1,1,1,0,0,0],f)+[270,0])*.75
  screen=seq.reshape(*V.shape[1:-1],2)
  cv2.polylines(im,[np.rint(row).astype('int32') for row in screen[::3]],True,(81,145,62),1,cv2.LINE_AA)
  cv2.polylines(im,[np.rint(screen[:,k]).astype('int32') for k in [26,78]],False,(70,228,238),1,cv2.LINE_AA)
  check.append(im[128:,:620])
 cv2.imwrite('study/shoulder.jpg',np.vstack([np.hstack(check[j:j+2]) for j in range(0,len(check),2)]))

