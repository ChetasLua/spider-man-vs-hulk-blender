"""Cowl, nested shutter mechanisms, independent globe, gaze and two gloved hands."""
from pieces import *

def socket(st,parent):
 p=Q['ocular'][:3]
 st.socket=empty('67   /   Measured iris window',st.helper,parent,st.pos(p),size=30.)
 st.socket.scale=(st.unit,)*3

def flex(part,values,st,kind,control):
 ob=part
 basis=ob.shape_key_add(name='Neutral aperture',from_mix=False)
 weights=TRACK['weight'];components=TRACK['flex']
 for m in range(len(components)+1):
  v=values.copy()
  if m==len(components):
   q=Q['v67_5'][-100:,:2]
   delta=-.35*(q-q.mean(axis=0))*[.079,1.]
   name='Aperture reduction'
  else:
   delta=components[m];name='Observed mode %02d'%(m+1)
  if kind=='rail':
   x=v.reshape(35,100,3)
   ratio=np.linalg.norm(x[:,:,:2]-x[:1,:,:2],axis=-1)
   ratio=np.clip(ratio/np.maximum(1.,ratio[-1]),0.,1.)
   x[:,:,:2]+=ratio[:,:,None]**1.39*delta[None,:,:]
  else:
   radii=np.r_[1.034,1.015,.988,np.linspace(.947,.055,14),.024]
   v[:1800].reshape(18,100,3)[:,:,:2]+=radii[:,None,None]*delta[None,:,:]
   v[1800:,:2]+=delta.mean(axis=0)*.023
  k=ob.shape_key_add(name=name,from_mix=False)
  k.data.foreach_set('co',st.world(v).ravel());k.slider_min=-1.
  if m<len(components):
   for f,w in zip(frames(67),weights[:,m]):
    k.value=float(w);key(k,'value',f)
  else:knob(k,'value',control,'Shutter')

def cowl(st,mat,carrier):
 sh=st.shot
 hood=st.group('10   /   Scarlet • shell and raised web',1)
 rims=st.group('11   /   Graphite • nested vanes',7)
 lenses=st.group('12   /   Diffusers • separate shells',5)
 headpivot=Q['v%d_0'%sh].mean(axis=0)
 headctrl,head=st.pivot('Cowl',carrier,headpivot,size=.111)
 jawpos=np.array([235.,312.,-128.]) if sh==67 else np.array([636.,252.,-65.])
 jaw=empty(st.tag+'   CTRL   |   Jaw',st.control,head,st.pos(jawpos),'CIRCLE',.042)
 jaw['Hint']='A subtle local X offset moves the lower fabric and its emboss.'
 parents=[head]*3
 titles=['Mask • measured quad shell','Web • bridge and crown','Web • temporal return',
         'Far ring • nested vanes','Far diffuser','Near ring • nested vanes','Near diffuser']
 parts=[hood,hood,hood,rims,lenses,rims,lenses]
 mats=[mat['Scarlet knit'],mat['Black pewter'],mat['Black pewter'],[mat['Rail'],mat['Groove']],mat['Diffuser'],
       [mat['Rail'],mat['Groove']],mat['Revealing mesh'] if sh==67 else mat['Diffuser']]
 for side,i in [('Far',4),('Near',6)]:
  c=Q['v%d_%d'%(sh,i)][-600:].mean(axis=0)
  ctl,pt=st.pivot(side+' eyepiece',head,c,style='SPHERE',size=.013)
  parents.extend([pt,pt])
  if sh==67 and i==6:
   property_(ctl,'Shutter',0.,-.25,1.,'Narrow the nested optical vanes. Set Capture to zero for a physical adjustment.')
   shutter=ctl
 for j in range(7):
  v=Q['v%d_%d'%(sh,j)];faces=Q['f%d_%d'%(sh,j)]
  ids=Q['mat%d'%j] if 'mat%d'%j in Q else None
  uv=Q['uv%d'%j] if 'uv%d'%j in Q else None
  extra=.00031 if j in [3,5] else (.00034 if j in (4,6) and not (j==6 and sh==67) else 0.)
  ob=st.mesh(titles[j],v,faces,mats[j],parts[j],parents[j],ids=ids,uv=uv,wrap=j==0,sub=1,solid=extra)
  if sh==67 and j in [5,6]:flex(ob,v,st,'rail' if j==5 else 'lens',shutter)
  if j<=2:
   x,y,z=v.T
   weight=np.clip((y-(313 if sh==67 else 244))/(208. if sh==67 else 79.),0.,1.)
   weight*=np.clip(((0. if sh==67 else 20.)-z)/(191. if sh==67 else 87.),0.,1.)
   weight=np.rint(160.*weight**2*(3.-2*weight)).astype(int)
   vg=ob.vertex_groups.new(name='Under-jaw falloff')
   for k in np.unique(weight):
    if k:vg.add(np.flatnonzero(weight==k).tolist(),k/160.,'REPLACE')
   md=ob.modifiers.new('Jaw • additive control','HOOK');md.object=jaw;md.vertex_group=vg.name;md.strength=1.;md.falloff_type='NONE'
   md.matrix_inverse=Matrix.Translation(-jaw.location)
 return head

def globe(st,mat,parent):
 collection=st.group('13   /   Human eye • behind the grille',3)
 center=Q['ocular'][:3];R=float(Q['ocular'][3])
 eye,origin=st.pivot('Gaze trim',parent,center,'SPHERE',.014)
 drive=empty('67   /   Tracked micro-saccades',st.helper,eye)
 pivot=empty('67   /   Globe center',st.helper,drive,-st.pos(center))
 glint=TRACK['glint']
 for f,q in zip(frames(67),glint):
  d=q-glint[3217-3188]
  drive.rotation_euler=(float(d[1]/R),0.,float(d[0]/R))
  key(drive,'rotation_euler',f)
 white=Part(st,collection,pivot,'Globe • vascular sclera',mat)
 white.ball(center,R,'Sclera',96,64);white.build(sub=1)
 N=364;rng=np.random.default_rng(6712)
 pupil_r=14.2;radius=36.7
 iris=Part(st,collection,pivot,'Iris • radial stroma and limbus',mat)
 t=np.arange(N)*2*pi/N
 colorids=rng.choice(['Iris • dark','Iris • amber','Iris • olive'],N,p=[.53,.30,.17])
 rings=np.array([13.9,14.15,14.42,15.26,17.6,20.2,22.3,24.2,26.4,30.31,33.1,34.68,35.11,36.7,37.05])
 ridge=rng.normal(0.,.053,N)
 rows=[]
 for i,r in enumerate(rings):
  f=(r-14.)/23.;a=t+.005*sin(8.*f)+.006*np.sin(t*29+f*9)+.0027*np.cos(t*47-f*7)
  radial=r+(rng.uniform(-.453,.453,N)*np.sin(pi*f) if 3<i<12 else 0.)
  depth=center[2]-np.sqrt(R*R-radial**2)-.98-1.79*(1-f**2)+ridge*np.sin(pi*f)
  rows.append(np.stack([center[0]+radial*np.cos(a),center[1]+radial*np.sin(a),depth],axis=-1))
 def iris_color(j,k):
  if j<2 or j>=11:return 'Limbal ring'
  return str(colorids[k]) if rng.random()>(.26 if j<5 or j>8 else .14) else 'Iris • dark'
 iris.grid(rows,iris_color,outward=(0,0,-1));iris.build(sub=1)
 pupil=Part(st,collection,pivot,'Pupil • recessed and wet',mat)
 rows=[]
 for r in [14.13,13.82,12.,8.,3.,.1]:
  d=center[2]-sqrt_(R*R-r*r)-1.42
  rows.append(np.stack([center[0]+r*np.cos(t),center[1]+r*np.sin(t),np.full(N,d)],axis=-1))
 pupil.grid(rows,'Pupil',outward=(0,0,-1));pupil.polygon(rows[-1][::-1],'Pupil');pupil.build()
 lamp=Part(st,collection,pivot,'Corneal glint',mat)
 for x,y,w,h in [(-6.44,9.9,2.34,1.32),(-3.5,10.5,.75,.57)]:
  lamp.ball(center+[x,y,-sqrt_(R*R-x*x-y*y)-3.34],(w,h,.51),'Catchlight',24,14)
 lamp.build()
 cover=Part(st,collection,parent,'Orbit • upper and lower eyelid forms',mat)
 fine=Part(st,collection,parent,'Lash line and wet rims',mat)
 # The eyelids depart tangentially from the sclera and merge into the orbital pad.
 # Keep the tear-line, tilted upper lid, lower fold and the two canthi distinct.
 for sign in [-1,1]:
  x=np.linspace(-1.,1.,117)
  span=np.maximum(.0,1.-x*x)
  y0=sign*(31.2 if sign<0 else 24.8)*span**(.76 if sign<0 else .82)-3.27*x-.37*x*x
  y0+=span*(2.24*x if sign<0 else .6*x)
  lid=[]
  def bell(v,cen,w):return np.exp(-((v-cen)/w)**2)
  for j,q in enumerate([0.,.014,.038,.056,.099,.158,.203,.245,.292,.353,.419,.479,.541,.625,.745,.822,.924,1.]):
   X=center[0]+x*(67.1+q*22.9)
   Y=center[1]+(1.-q)*y0+q*sign*68.*span**.51
   d2=(X-center[0])**2+(Y-center[1])**2
   sphere=np.sqrt(np.maximum(49.,R*R-d2))
   # Soft maximum avoids a flat ledge around the exposed corners.
   pad=36.+9.1*span+1.45*x
   height=(sphere+pad+np.sqrt((sphere-pad)**2+32.))*.5
   fold=bell(q,.43,.083)*2.34-bell(q,.24,.17)*2.55 if sign<0 else bell(q,.26,.127)*1.64-bell(q,.11,.09)*1.75
   Z=center[2]-height-2.55+fold*span-4.*q+2.17*bell(x,.937,.22)
   lid.append(np.stack([X,Y,Z],axis=-1))
  for r in (1.041,1.104,1.182,1.226,1.3,1.42,1.56,1.68,1.76):
   lateral=x*90.*r;h=(r-1.)/.76
   depth=lid[17][:,2]-center[2]+h*8.7+.184*h*np.maximum(0.,lateral-31.)+np.clip((r-1.331)*113.,0.,84.)
   raised=4.7*np.exp(-((r-1.234)/.151)**2)*span**.76
   if sign<0:depth-=raised
   else:depth-=.34*raised
   lid.append(np.stack([lateral,sign*68.*span**.51*r,depth],axis=-1)+center)
  cover.grid(lid,lambda j,k:'Duct' if j<2 else 'Eye shield',wrap=False,outward=(0,0,-1))
  fine.tube(lid[1]+[0.,0.,-.28],.39,'Duct',7)
  fine.tube(lid[3]+[0.,0.,-.22],.34 if sign<0 else .18,'Lash',7)
  crease=lid[10 if sign<0 else 7][12:106].copy()
  crease[:,2]-=.19;rr=np.sin(np.linspace(.001,pi-.001,len(crease)))**.82
  fine.tube(crease,rr*(.277 if sign<0 else .181),'Fold',6)
  for k in range(6,114):
   if rng.random()<(.31 if sign<0 else .57):continue
   p=lid[2][k]
   w=.73+.41*span[k]
   v=np.array([(.48+2.7*x[k]+rng.normal(0,.73))*w,sign*w*rng.uniform(2.24,4.68),-rng.uniform(2.23,4.47)])
   if sign>0:v*=.61
   fine.tube([p,p+v*.42,p+v,p+v*1.59+[1.3*x[k],1.71*sign,1.02]],[.281,.238,.147,.016],'Lash',6)
  if sign<0:
   for _ in range(267):
    k=int(rng.integers(11,106));v=rng.uniform(.03,.989)
    p=lid[18][k]*(1.-v)+lid[20][k]*v
    p[2]-=.312
    q=p+np.array([rng.uniform(5.,15.),rng.uniform(-5.7,-.12)+4.03*x[k],-rng.uniform(.093,1.37)])
    fine.tube([p,.5*(p+q)+[0.,-.81,-.853],q],[.247,.176,.015],'Eyebrow',5)
 # A subtle caruncle and sparse conjunctival capillaries.
 fine.ball(center+[-62.,2.47,-38.45],(5.7,3.14,3.43),'Duct',21,11)
 for sign in [-1,1]:
  for n in range(17):
   x0=rng.uniform(53.,62.);y0=rng.uniform(-13.,13.)-2.*sign
   m=rng.uniform(3.8,15.9);k=rng.uniform(-.73,.72)
   chain=[]
   for t0 in np.arange(12)/11:
    x=sign*(x0-m*t0);y=y0+k*m*t0+np.sin(t0*13.+n)*.227
    d=-sqrt_(R*R-x*x-y*y)-.026
    chain.append(center+[x,y,d])
   fine.tube(chain,np.linspace(.104,.016,12),'Duct',5)
 cover.build(sub=1);fine.build()
 cushion=Part(st,collection,parent,'Eyepiece • compliant gasket',mat)
 # Explicit undercut between the lining and iris blocks any view through to the rear skull.
 q=Q['v67_5'][-100:];c=q.mean(axis=0)
 outer=q.copy();outer[:,:2]=dilate(q[:,:2],c[:2],1.076)
 roll=q.copy();roll[:,:2]=dilate(q[:,:2],c[:2],.954);roll[:,2]+=11.
 delta=q[:,:2]-center[:2];dh=1./np.linalg.norm(delta/[121.,78.],axis=1)
 xy=center[:2]+delta*dh[:,None]
 d=center[2]-56.-3.4*np.cos((xy[:,1]-178.)*.071)+.173*np.maximum(0.,xy[:,0]-570.)
 inner=np.column_stack([xy,d])
 middle=(roll+inner)*.5;middle[:,2]-=5.
 arc=inner.copy();arc[:,:2]=dilate(xy,center[:2],.965);arc[:,2]+=3.8
 lower=arc.copy();lower[:,2]+=31.
 cushion.grid([outer+[0,0,3.3],q+[0,0,2.7],roll,middle,inner,arc,lower],'Gasket',outward=(0,0,-1))
 cushion.build(sub=1)
def sqrt_(x):return float(np.sqrt(max(x,0.)))
def grip(st,mat,parent):
 shot=st.shot
 palm=st.group('20   /   The grip • thumb and palm',2)
 ctrl,origin=st.pivot('Pressure',parent,(128.,150.,-680.) if shot==67 else (394.,87.,-208.),size=.072)
 geometry=Part(st,palm,origin,'Thumb • layered pressure pad',mat)
 details=Part(st,palm,origin,'Dermal folds and raised vessels',mat)
 if shot==67:
  core=loft(GUIDE67,-701.,153.,188.,subdiv=6,n=64,knuckle=True)
 else:
  core=loft(THUMB,-126.,112.,127.,subdiv=6,n=64,knuckle=True)
  pad=loft(PAD,-65.,91.,91.,subdiv=6,n=56,knuckle=True)
  bent=Part(st,palm,origin,'Flexed index • second knuckle',mat)
  bent.grid(pad,'Palm',caps=True,outward='radial');bent.build(sub=1)
  for u in [.609,.636,.651,.712,.719]:
   line=skin_feature(pad,u-.052,u+.092,.783,.051,u*31,N=23,delta=.19)
   details.tube(line,.52,'Crease',5)
 geometry.grid(core,'Palm',caps=True,outward='radial');geometry.build(sub=1)
 for u in range(16):
  t=.518+.0047*u+.0019*sin(u*6.48)
  path=skin_feature(core,t-.033,t+.041,.747,.076,.52*u,N=21,delta=.06)
  details.tube(path,.235 if u%3 else .31,'Crease',5)
 for a,b,c,d,e in [(.04,.51,.69,.015,2.1),(.10,.43,.813,.018,3.7),(.064,.467,.77,.022,0.),(.225,.561,.716,.018,.5),(.666,.826,.78,.014,.84)]:
  path=skin_feature(core,a,b,c,d,e,N=31,delta=-.37)
  details.tube(path,.115+2.43*np.sin(np.linspace(0,pi,len(path)))**.87,'Pressure vein',9)
 details.build()
 if shot==67:
  mat.material('Dorsum','A_Cowl','53614a','283127',rough=.56,grain=252.,relief=.00071)
  back=Part(st,palm,origin,'Receding knuckle behind the mask',mat)
  back.ball(np.array([-108.,237.,-79.]),(252.,454.,246.),'Dorsum',48,34)
  back.build(sub=1)
  # The pale triangular patch past the temporal edge is broken concrete behind his head.
  mat.material('Corner','A_Cowl','70695a','38372e',rough=.91,grain=19.,relief=.003)
  relic=Part(st,palm,st.stage,'Corner • torn surface behind the temple',mat)
  relic.prism([[788.,-140.,846.],[1250.,-193.,725.],[1350.,583.,744.],[781.,551.,865.]],
              [0.,0.,169.],'Corner')
  relic.build(smooth=False,bevel=9.)
  return
 cloth=st.group('21   /   Woven gauntlets and fingers',1)
 wrist,arm=st.pivot('Lower glove',parent,(615,393,-231),size=.049)
 cuff=Part(st,cloth,arm,'Cuff • compressed against chin',mat)
 grid=loft(WRIST,-181.,63.,86.,subdiv=5,n=64)
 cuff.grid(grid,'Glove',caps=True,outward='radial');cuff.build(sub=1)
 trim=Part(st,cloth,arm,'Cuff • black molded courses',mat)
 for j in (5,12,20,28):
  trim.tube(np.vstack([grid[j],grid[j,:1]]),1.55,'Palm seam',7)
 for i in (35,40,46,52,58,62):
  trim.tube(grid[:-3,i],1.59,'Palm seam',7)
 trim.build()
 grip,fingers=st.pivot('Clenched glove',parent,(73,167,-183),size=.052)
 knuckles=Part(st,cloth,fingers,'Clenched glove • curved fingers',mat)
 seams=Part(st,cloth,fingers,'Glove • joint trim',mat)
 knuckles.ball([39.,170.,-99.],(103.,76.,62.),'Glove',44,27)
 knuckles.tube([[-120,261,-81],[-33,204,-96],[17,173,-98]],[46,62,63],'Glove',32,5)
 for i in range(4):
  x=32+20*i;y=193-32.4*i
  joint=[[x-35,y+19,-127],[x-20,y-7,-151],[x-3,y-13,-162],[x+22,y-2,-169],
         [x+42,y+9,-169],[x+72,y+15,-154],[x+87,y+17,-133],[x+95,y+22,-124]]
  knuckles.tube(joint,[19.5,23,22.3,22.,20.9,20.3,17.8,7.76],'Glove',24,5)
  for k in (2,4,5):
   p=np.array(joint[k]);t=unit(np.array(joint[k+1])-joint[k-1])
   n=unit(np.cross(t,[0.,0.,1.]));b=np.cross(t,n);a=np.linspace(0.,2*pi,23)
   arc=p+{2:22.,4:21.,5:20.9}[k]*(np.cos(a)[:,None]*n+np.sin(a)[:,None]*b)
   seams.tube(arc,1.28,'Palm seam',6)
 knuckles.build(sub=1);seams.build()

