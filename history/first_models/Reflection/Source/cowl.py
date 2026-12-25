"""Localized deformation of the rigged rooftop cowl, both optical stacks and the occluded eye."""
from fit import *
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import ConvexHull
def contour67(im):
 return ((im[:,:,0]>47)&(im[:,:,1]>30)&(im[:,:,2]*1.4<im[:,:,0])&(im[:,:,0]>im[:,:,1]*1.025)).astype(np.uint8)
def blue(im,shot=67):
 m=contour67(im)
 if shot==69:m[(im[:,:,0]>165)|(im[:,:,0]>im[:,:,1]*1.8)]=0
 mask=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
 return [a[:,0,:].astype(float)+.5 for a in sorted(cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea,reverse=True)]
def read(f):
 im=cv2.imread(str(ROOT/'scratch'/('p%d.png'%f)))
 if im is not None:return im
 cap=cv2.VideoCapture(str(PROXY),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
 cap.set(cv2.CAP_PROP_POS_FRAMES,f-1);ok,im=cap.read();cap.release()
 assert ok
 return im[69:471]
def bench(shot,v,a):
 pts=[];dst=[]
 def put(uv,p):
  pts.append(np.asarray(uv)[:2]);dst.append(np.asarray(p))
 def opt(part,j,xy,r=-1):put(a[part].reshape(-1,100,3)[r,j*4],xy)
 # The two fitted shutters share a smooth warping field with the outer head.
 iris0=closed(STUDY[shot]['near'])
 pix=blue(read(STUDY[shot]['frame']),shot)[0]
 iris=gaussian_filter1d(match_centers(iris0,pix),.62,axis=0,mode='wrap')
 for i in range(0,100,8):put(a[5][-100+i],iris[i])
 for k,t in ([ # close lens and the slightly occluded far eyepiece
  (0,(286,146)),(4,(475,23)),(9,(757,-32)),(12,(812,3)),(14,(794,120)),(16,(730,246)),(18,(654,318)),(20,(503,347)),(22,(372,316)),(24,(296,197))]
  if shot==67 else [(0,(634,158)),(4,(700,144)),(9,(785,166)),(12,(787,194)),(15,(751,231)),(18,(712,248)),(20,(680,245)),(23,(644,211))]):
  opt(5,k,t,0)
 if shot==67:
  for j,pt in [(0,(155,135)),(4,(130,56)),(7,(102,11)),(16,(69,159)),(20,(91,217)),(23,(137,161))]:opt(3,j,pt)
  for j,pt in [(0,(190,133)),(4,(162,0)),(19,(83,266)),(23,(162,191))]:opt(3,j,pt,0)
  # The eye bridge / central web junction.
  top=a[1][:12].mean(0);put(top,[245,71])
  k=np.argmin(np.linalg.norm(SHAPE[1]-[0,-7.6,-130.],axis=1));put(a[1][k],[240,181])
 else:
  for j,pt in [(0,(602,135)),(4,(601,107)),(7,(592,85)),(16,(562,128)),(20,(575,141)),(23,(596,138))]:opt(3,j,pt)
  for j,pt in [(0,(617,140)),(4,(615,95)),(19,(560,155)),(23,(603,151))]:opt(3,j,pt,0)
  # Densely constrain the visible brow and temple, leave the occluded chin smooth.
  ext=[[0,-1,687,31],[.65,-1,766,55],[1,-.48,811,102],[1,.03,825,183],
       [1,.63,802,257],[.71,1,759,306],[0,1,647,335],[-.76,1,545,303],[-1,0,511,219]]
  for x,y,u,w in ext:put(a[0][np.argmax(np.einsum('ij,j->i',a[0][:,:2],[x,y]))],[u,w])
  top=a[1][:12].mean(0);put(top,[644,123])
 # Pin the unobserved side lightly to avoid extrapolating face detail around the occiput.
 lo=a[0].min(0);hi=a[0].max(0);s=(hi[0]-lo[0])*.5;org=(lo[:2]+hi[:2])/2
 for t in np.arange(16)*(np.pi/8):
  p=org+1.6*s*np.array((np.cos(t),np.sin(t)))
  put(p,p)
 pts=np.asarray(pts);delta=np.asarray(dst)-pts
 reg=RBFInterpolator((pts-org)/s,delta,kernel='thin_plate_spline',smoothing=.0023)
 def adjust(data):
  verts=data.copy();dist=reg((verts[:,:2]-org)/s)
  # Local deformation is strongest in front; it falls away around the rear.
  fac=np.clip(.95-(data[:,2]-lo[2])/(hi[2]-lo[2])*.83,0,1)*1.44
  fac=np.clip(fac,0,1)
  verts[:,:2]+=dist*fac[:,None]
  return verts
 result=[adjust(arr) for arr in a]
 if shot==69:
  for arr in result:
   t=np.clip((arr[:,0]-741.)/99.,0.,1.);arr[:,0]-=14.8*(3.-2.*t)*t**2
 # The nested vanes meet the real diffuser perimeter, not a flattened lens.
 q=result[5].reshape(35,100,3)
 delta=iris-q[-1,:,:2]
 implicit=np.linalg.norm(q[:,:,:2]-q[:1,:,:2],axis=2)
 ratio=np.clip(implicit/np.maximum(1.,implicit[-1]),0.,1.)
 q[:,:,:2]+=delta[None]*ratio[:,:,None]
 lens=result[6][:1800].reshape(18,100,3)
 radii=np.r_[1.034,1.015,.988,np.linspace(.947,.055,14),.024]
 lens[:,:,:2]+=radii[:,None,None]*delta[None]
 fix=result[6][1800:]
 fix[:,:2]+=delta.mean(axis=0)*.02
 return result
def outline(p):
 return p[ConvexHull(p[:,:2]).vertices,:2]
def poly(points):return np.rint(points).astype(np.int32)
def inspect(shot,items):
 f=STUDY[shot]['frame'];im=read(f)
 im=np.uint8(np.clip(np.power(im/255.,.68)*255,0,255))
 cv2.polylines(im,[poly(outline(items[0]))],True,(20,255,238),1,cv2.LINE_AA)
 for j in [3,5]:
  for k in [0,9,21,34]:
   q=items[j].reshape(35,100,3)[k]
   cv2.polylines(im,[poly(q[:,:2])],True,(75,255,128) if k==34 else (156,155,53),1,cv2.LINE_AA)
 for j in [1]:
  uv=items[j].reshape(-1,12,3).mean(axis=1)
  for p in uv:
   if p[2]<-.327*np.ptp(items[0][:,0]):cv2.circle(im,tuple(poly(p[:2])),1,(22,40,229),-1)
 cv2.imwrite(str(ROOT/'scratch'/('measured%d.png'%shot)),im)
def camera_eye(pieces):
 pts=pieces[6];ref=np.array([518.,178.]);r=73.
 distance=np.linalg.norm(pts[:,:2]-ref,axis=1)
 depth=np.max(pts[distance<r,2]+np.sqrt(r*r-distance[distance<r]**2))+14.
 return np.r_[ref,depth,r]
def build(shot,result):
 v,a=rawfit(shot)
 items=bench(shot,v,a)
 inspect(shot,items)
 if shot==67:result['ocular']=camera_eye(items)
 result['unit%d'%shot]=np.array(.00073/v[3])
 result['headfit%d'%shot]=v
 result['sil%d'%shot]=outline(items[0])
 for j,arr in enumerate(items):
  faces=BASE['f%d'%j]
  if shot==67 and j==0:
   # Excise an actual ocular socket under the near rim before inserting the globe.
   p=items[5].reshape(35,100,3)[15]
   p=dilate(p[:,:2],p[:,:2].mean(axis=0),.93)
   centers=arr[faces].mean(axis=1)
   test=np.array([cv2.pointPolygonTest(p.astype(np.float32),tuple(x),False) for x in centers[:,:2]])>0
   test&=centers[:,2]<0
   faces=faces[~test]
   print('Removed',np.sum(test),'interior faces of ocular socket')
  result['v%d_%d'%(shot,j)]=arr.astype(np.float32)
  result['f%d_%d'%(shot,j)]=faces
  for key in ['mat','uv']:
   if key+str(j) in BASE:result[key+str(j)]=BASE[key+str(j)]
def main():
 (ROOT/'scratch').mkdir(exist_ok=True)
 out={}
 for n in (67,69):build(n,out)
 print('Eye center and radius',out['ocular'])
 np.savez(SRC/'cowl.npz',**out)
if __name__=='__main__':main()
