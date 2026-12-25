"""Native, metric 3D performance solve for the impact cut. Requires the companion Pin and Standoff authoring scripts."""
from pathlib import Path
import sys,importlib.util,json
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from marks import *
spec=importlib.util.spec_from_file_location('movie_stage',HERE/'stage.py')
film=importlib.util.module_from_spec(spec);spec.loader.exec_module(film)
sys.path.insert(0,str(HERE.parents[1]/'Pin/sources'))
from hand import S,H,SS,HS,SUPINE,V,N,ORIGIN,Y,SV,B,T,X,Z,R,norm,rotate,move,rest_torso,translate,mix,app,sfx,landmarks,slab,ik,frame_u,fingers,armature,ramp,giant_base
import math
SHOTS=film.TAKES
CAMS=film.CAMS
GATE=film.TRACK
F=list(GATE)
A0,B0=2806,2828
A1,B1=2849,2918
IMAX=2.4
def xyz65(v):return np.asarray(v)@B.T
def xyz_head(v):
 v=np.asarray(v)
 return SV+(v[..., [0,2,1]]+[0.,0.,10.])*[.000837,.000824,-.000833]
def project(f,p):return film.uv(f,p)/IMAX
def unproject(f,x,y,z):
 fn=film.surface if f<A1 else film.unproject
 return fn(f,x*IMAX,y*IMAX,z)
def depth(f,p):
 if f<A1:return (p-ORIGIN)@N
 eye,M=CAMS[61]
 return (eye-p)@M[:,2]
def horizon(f,center,delta):
 v=project(f,center)
 return norm(unproject(f,*(v+np.asarray(delta)),depth(f,center))-center)
def torso(f):
 x,y,z,pitch,bank,yaw,a,b,c=at(HEAD59 if f<A1 else HEAD61,f)
 skull=unproject(f,x,y,z)
 head=SUPINE@Rot.from_euler('xyz',[pitch,bank,yaw],degrees=True).as_matrix()
 turn=rotate(T,a)@rotate(-Y,b)@rotate(N,c+(9.5 if f<A1 else 0.))
 basis=[R(-89,-63.4,4),R(-90,-69,1.4),R(-90,-74.2,1.8),R(-92,-73.4,-.7)]
 q=[turn@v for v in basis[:3]]+[mix(turn@basis[3],head,.35),head]
 if f<A1:
  for i,deg in enumerate((-11.4,-10.5,3.35,-2.4)):q[i]=rotate(N,deg)@q[i]
 t=rest_torso(S,SS,q)
 # The hand-drawn occlusion passes slightly below the nominal slab when the stone
 # blows out. Keep the invisible side of the helmet and the major joints supported.
 skull+=N*max(.0,.127-float((skull-ORIGIN)@N))
 translate(t,skull/SS-app(t['Head'],SV))
 adjust_back(t)
 if f<A1:
  sink=ramp(f,2807.,2810.)
  # The diaphragm and shoulder line lag the skull on impact. Absorb the
  # load through the cervical joint, with the chest settling a little lower.
  lag=unproject(f,x-3.2,y+6.65,z)-unproject(f,x,y,z)
  for name in ['Pelvis','Spine','Chest','Clavicle.L','Clavicle.R']:
   t[name][:3,3]+=lag*sink/SS
  for side in [-1,1]:
   a=sfx(side);k=S.origin['UpperArm'+a];m=t['Clavicle'+a]
   p=app(m,k)*SS
   extra=V(0.,-.003,.0) if side<0 else .003*T-.002*Y
   p+=extra*sink
   p+=N*max(.0,.095-((p-ORIGIN)@N))
   t['Clavicle'+a]=move(m[:3,:3],k,p/SS)
 return t
def align(a,b):
 a=norm(a);b=norm(b);ax=np.cross(a,b)
 v=np.linalg.norm(ax)
 if v<1e-9:return np.eye(3)
 return Rot.from_rotvec(ax/v*np.arctan2(v,a@b)).as_matrix()
def adjust_back(t):
 end=app(t['Head'],S.origin['Head'])*SS
 for name,limit in [('Neck',.108),('Chest',.124),('Spine',.112),('Pelvis',.115)]:
  old=t[name];base=S.origin[name];tip=S.tail[name];r=old[:3,:3]
  v=r@(base-tip)*SS;a=(end-ORIGIN)@N
  high=a+v@N;length=np.linalg.norm(v)
  floor=limit+(np.sqrt((high-limit)**2+.000037)+(high-limit))*.5
  rise=np.clip(floor-a,-.826*length,.826*length)
  ray=norm(v-N*(v@N))*np.sqrt(length**2-rise**2)+rise*N
  r=align(v,ray)@r
  t[name]=move(r,tip,end/SS);end+=ray
 for side in (-1,1):
  a=sfx(side);m=t['Chest'].copy();k=S.origin['UpperArm'+a];pt=app(m,k)*SS
  pt+=N*max(0.,.094-(pt-ORIGIN)@N)
  t['Clavicle'+a]=move(m[:3,:3],k,pt/SS)
def probe(f):
 t=torso(f);a=landmarks(S,SS,t)
 v=V(*[depth(f,a[k]) for k in ['shoulder.L','shoulder.R']]);ss=slab(a['skull'])[2]
 print(f,'body',' '.join('%s:%s'%(k,np.rint(project(f,a[k])).astype(int)) for k in ['skull','eye.R','eye.L','shoulder.R','shoulder.L','pelvis']),
       'height',np.round([ss,slab(a['pelvis'])[2],slab(a['neck'])[2]],3),'dep',v.round(3))
if __name__=='__main__' and '--probe' in sys.argv:
 for f in [2806,2807,2808,2809,2810,2814,2819,2828,2849,2858,2862,2874,2883,2885,2896,2902,2906,2910,2914,2918]:
  probe(f)


def target_table(f,s):
 if f<A1:return LEFT59 if s>0 else RIGHT59
 return LEFT61 if s>0 else RIGHT61
def joint_solve(f,s,t,previous=None):
 a=sfx(s);key='UpperArm'+a
 root=app(t['Clavicle'+a],S.origin[key])*SS
 marks=at(target_table(f,s),f);grid=marks[:6].reshape(2,3).copy()
 if f<A1 and s<0:
  settle=ramp(f,2808,2812)*(1.-ramp(f,2816,2821))
  grid[0,2]+=.003*settle;grid[1,1]+=1.9*settle;grid[1,2]+=.188*settle
  grid[0,1]-=.33*settle
 if f<A1 and s>0:
  guard=ramp(f,2821,2828)
  grid[:,0]+=guard*V(-5.3,15.3);grid[1,1]-=guard*11.1
  marks[6:8]+=V(16.8,-11.4)*guard
 if f>=A1 and s>0:
  plant=np.exp(-((f-2862.)/3.29)**2)
  grid[:,0]+=plant*V(8.8,4.2);grid[0,1]+=3.2*plant;grid[1,1]+=5.5*plant
  grid[:,2]+=plant*V(.101,.139)
 if f>=A1 and s<0:
  plant=np.exp(-((f-2862.)/3.29)**2)
  grid[1,0]+=11.3*plant;grid[1,1]+=3.5*plant
  marks[6]+=2.*plant;marks[7]+=11.*plant
 u,v=grid[:,:2],grid[:,2]
 want=np.array([unproject(f,*row) for row in grid])
 arm,lwr=S.upper*SS,S.lower*SS
 eye,M0=CAMS[59 if f<A1 else 61];r=GATE[f]
 focal=film.LENS[r['shot']]*400./36.*r['scale'];c=np.cos(r['angle']);sn=np.sin(r['angle'])
 dc=(V(480.,201.)+[r['x'],r['y']])/IMAX
 M=M0@np.array([[c,sn,0.],[sn,-c,0.],[0.,0.,-1.]])
 def err(q):
  p=q.reshape(2,3)
  loc=(p-eye)@M;dif=loc[:,:2]*focal/loc[:,2:]+dc-u
  dist=(p-ORIGIN)@N;dd=dist if f<A1 else loc[:,2]
  da=p[0]-root;db=p[1]-p[0]
  rl=np.array([da@da-arm*arm,db@db-lwr*lwr])
  output=[dif.ravel()/6.,(dd-v)/(.073 if f>=A1 else .051),rl/.00038,np.minimum(dist-[.058,.036],0)/.006,
          np.array([min(0.,(da@db)/(arm*lwr)+.948)/.016])]
  if previous is not None:
   ref=previous['points']+(root-previous['root'])*.59
   output.append((p-ref).ravel()/(.357 if f<2811 else .149))
  return np.concatenate(output)
 start=want
 if previous is not None:
  start=.618*want+.382*(previous['points']+(root-previous['root'])*.77)
 result=least_squares(err,start.ravel(),max_nfev=34,ftol=2e-6,gtol=2e-6)
 if result.cost>19.:
  candidate=least_squares(err,want.ravel(),max_nfev=31,ftol=2e-6,gtol=2e-6)
  if candidate.cost<result.cost:result=candidate
 el,wr=result.x.reshape(2,3)
 elbow,wrist=ik(root,wr,arm,lwr,el)
 short=norm(wrist-elbow)
 delta=marks[6:8]-grid[1,:2]
 direction=horizon(f,wrist,delta)
 # Match the exposed edge of the palm while limiting wrist folding. Extrapolate
 # its depth from the bend of the forearm, retaining an artist-controlled axial twist.
 normal=N if f<A1 else M0[:,2]
 distal=norm(direction+short*.36+normal*.245*(short@normal))
 if distal@short<.246:
  distal=short*.246+.969*norm(distal-short*(distal@short))
 if f<A1 and s<0:
  pad=ramp(f,2808.,2811.)*(1-ramp(f,2817.,2823.))
  down=norm(unproject(f,marks[6],marks[7],.067)-wrist)
  distal=norm((1.-pad)*distal+pad*down)
 if f<A1:dorsal=-N if s<0 else N
 else:
  dorsal=norm(-.64*Y+.26*X+.12*N) if s>0 else norm(Y*.69+N*.34)
 if previous is not None:
  old=previous['orient']
  corr=align(old[:,2],distal)@old[:,0]
  dorsal=norm(.743*corr+.257*dorsal)
 rot=rotate(distal,float(marks[9])*(.23 if previous is not None else 1.))@frame_u(distal,dorsal,s)
 curl=float(marks[8])
 if f<A1 and s<0:curl+=.047*ramp(f,2809.,2812.)*(1-ramp(f,2818.,2822.))
 if f>=A1 and s<0:curl+=.093*np.exp(-((f-2862.)/3.2)**2)
 if f>=A1 and s>0:curl-=.224*np.exp(-((f-2862.)/2.66)**2)
 fing=fingers(curl,2.6+(1.-curl)*3.8)
 if f<A1 and s<0 and f<2822:
  fing[3:16:4]+=[4.8,.7,-1.2,-4.3]
 ans=armature(t,S,SS,s,root,wrist,elbow,rot,fing)
 return dict(points=np.array([elbow,wrist]),root=root,orient=rot,cost=result.cost,aim=grid,observed=project(f,np.array([elbow,wrist])),tip=ans['tip'])
def legs(t,sk,sc,s,knee,ankle,foot):
 a=sfx(s);th='Thigh'+a;sh='Shin'+a;to='Foot'+a
 hip=app(t['Pelvis'],sk.origin[th])*sc
 k,w=ik(hip,ankle,sk.thigh*sc,sk.calf*sc,knee)
 # Transport the hip orientation along the chain instead of arbitrarily replacing its roll.
 current=t['Pelvis'][:3,:3]
 for name,p,q in [(th,hip,k),(sh,k,w)]:
  vec=sk.tail[name]-sk.origin[name]
  current=align(current@vec,q-p)@current
  t[name]=move(current,sk.origin[name],p/sc)
 t[to]=move(foot,sk.origin[to],w/sc)
 return k,w
def lower_body(t,f,s):
 hip=app(t['Pelvis'],S.origin['Thigh'+sfx(s)])*SS
 # Ankles settle below the frame. While airborne they follow the backfall.
 h=(hip-ORIGIN)@N;air=np.clip((h-.12)/.49,0.,1.)
 spread=.15 if s<0 else .255
 jog=(.24 if s>0 else .12)*(1.-air)+.085*air
 knee=hip-T*.361-Y*s*(.126+.16*air)+N*jog
 ankle=hip-T*(.769-.134*air)-Y*s*(spread+.061*air)+N*(.042+.192*air)
 if f>=2914 and s>0:
  rise=ramp(f,2913,2918)
  ankle+=T*.156*rise+N*.224*rise
  knee+=N*.23*rise
 ankle[2]=max(.088,ankle[2]);knee[2]=max(.133,knee[2])
 return legs(t,S,SS,s,knee,ankle,SUPINE@R(6.*s,2.*s,-8.))


def giant(f):
 t=giant_base()
 a=math.exp(-((f-2885.2)/3.4)**2);b=math.exp(-((f-2907.)/4.8)**2)
 reach=.036*a+.143*b
 offset=V(reach,.041*a-.065*b,-.016*a-.025*b) if f>=A1 else V(-1.98,0,.02)
 translate(t,offset/HS)
 for s in [-1,1]:
  k=sfx(s);q=H.origin['UpperArm'+k];root=app(t['Clavicle'+k],q)*HS
  if f<A1:
   wrist=root+V(.46,.142*s,-.647);pole=root+V(.36,s*.23,-.2)
   aim=norm(V(.5,-s*.13,-.865));curl=.38
  else:
   u,v,d,eu,ev,ed,x,y,curl=at(BLOW_L if s>0 else BLOW_R,f)
   wrist=unproject(f,u,v,d);pole=unproject(f,eu,ev,ed)
   if s<0:
    # Set the resting right hand outside the near edge rather than merely off
    # the wrist mark; the clenched fingertips protrude another 20–30 cm.
    idle=1.-ramp(f,2878,2882)
    wrist+=V(-.24,-.014,.13)*idle
    withdraw=ramp(f,2891.,2896.)
    idle_wrist=root+V(.174,.105,-.824)
    parked=root+V(-.31,-.379,-.476)
    wrist=(1.-withdraw)*wrist+withdraw*idle_wrist
    pole=(1.-withdraw)*pole+withdraw*parked
   aim=norm(horizon(f,wrist,(x,y))+.083*s*Y)
   # The palm is open on approach; the four digital arcs contract before contact.
   suggested,pt=ik(root,wrist,H.upper*HS,H.lower*HS,pole)
   if (s>0 and 2903<=f<=2918) or (s<0 and 2882<=f<=2891):
    axis=norm(pt-root);base=root+axis*((suggested-root)@axis);rad=np.linalg.norm(suggested-base)
    u=norm(suggested-base);v=np.cross(axis,u)
    angles=np.linspace(-1.38,1.38,99)
    options=base+rad*(np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*v)
    error=np.sum((project(f,options)-[eu,ev])**2,axis=1)
    error+=((depth(f,options)-ed)*64.)**2+(angles*15.4)**2
    pole=options[error.argmin()]
    suggested=pole
   aim=norm(.719*aim+.281*norm(pt-suggested))
  orient=frame_u(aim, V(-.09,-1.,.31) if s<0 else V(.02,.63,.68),s)
  pose=fingers(curl,1.6)
  pose[:16].reshape(4,4)[:,:3]*=[1.022,1.076,1.02]
  armature(t,H,HS,s,root,wrist,pole,orient,pose)
  # Kneeling centre of mass is beyond the left camera gate.
  hip=app(t['Pelvis'],H.origin['Thigh'+k])*HS
  knee=V(hip[0]+.377,s*.343,.278)
  ankle=V(hip[0]-.185,s*.351,.169)
  legs(t,H,HS,s,knee,ankle,R(90.+s*5.,3.,-2.))
 return t
def rig(frames=None,announce=False):
 seq=F if frames is None else frames
 prev={1:None,-1:None};last=-10
 results={}
 for f in seq:
  if f-last>1:prev={1:None,-1:None}
  t=torso(f);h=giant(f)
  for side in [-1,1]:
   a=joint_solve(f,side,t,prev[side])
   prev[side]=a;lower_body(t,f,side)
  assert set(t)==set(S.bones) and set(h)==set(H.bones)
  results[f]=(t,h,dict(prev));last=f
  if announce and f%9==0:print('Solved',f,flush=True)
 return results
def save(results):
 data={};manifest={'frames':list(results),'scale':[SS,HS],'bones':[],'cast':[]}
 for i,sk in enumerate((S,H)):
  keys=list(sk.bones)
  frames=[(f,q[i]) for f,q in results.items()]
  mat=np.stack([[pose[k] for k in keys] for f,pose in frames])
  data['actor%d'%i]=mat
  rot=mat[:,:,:3,:3]
  det=np.linalg.det(rot)
  assert np.max(np.abs(det-1))<.003, ('Improper basis',sk.hero,np.where(det<.8))
  manifest['bones'].append(keys)
  anchors=[]
  for f,p in frames:
   pts=landmarks(sk,HS if sk.h else SS,p)
   anchors.append({'frame':f,'world':{k:v.round(6).tolist() for k,v in pts.items()},
      'active':{k:(project(f,v)*2.4).round(3).tolist() for k,v in pts.items()}})
  manifest['cast'].append({'name':sk.hero,'frames':anchors})
 data['frames']=np.array(list(results));data['scales']=np.array([SS,HS])
 np.savez_compressed(HERE/'performance.npz',**data)
 (HERE/'performance.json').write_text(json.dumps(manifest))
def inspect(results):
 records=[]
 for f,(a,b,p) in results.items():
  d=(a['Head'][:3,3]*SS-ORIGIN)@N
  row=[f,d]
  for t in p.values():row.extend([t['cost'],np.linalg.norm(t['aim'][:,:2]-t['observed'],axis=1).mean()])
  records.append(row)
 records=np.array(records)
 print('screen errors / nominal 400 gate at elbows and wrists')
 for j in [2,4]:
  n=records[:,j+1];top=np.argsort(n)[::-1][:6]
  print('R' if j==2 else 'L','mean / median / max',np.mean(n),np.median(n),n.max(),'largest',records[top][:,[0,j+1]].round(2))
def run():
 from continuity import clean
 results=rig(announce=True);inspect(results)
 clean(results,[S,H],SHOTS)
 for f,(t,h,_) in results.items():
  if f<A1:continue
  for b,d in [('UpperArm.L',34.),('Forearm.L',17.4)]:
   p=t[b];x=app(p,S.origin[b]);axis=p[:3,:3]@S.axes[b][:,2]
   phase=.831-.57*ramp(f,2904,2913)
   t[b]=move(rotate(axis,d*phase)@p[:3,:3],S.origin[b],x)
 save(results)
if __name__=='__main__' and '--probe' not in sys.argv:run()

