"""Rigid timber panels, steel leaves, loose shards and a spun-out smoke front.
No film, image planes, particles cache, or simulation dependency.
"""
import numpy as np,bpy,math,random
from finish import *
from city import light,wind
from mathutils import Matrix,Vector,Quaternion,Euler
from math import sin,cos,sqrt,pi,exp
import dress as d
import lobby
def point(v):return Vector(v)
def viz(o,a,b):d.live(o,[(a,b)])
def drift(o,start,stop,v,spin,axis,floor=.021,air=10.84):
 # A translational and angular ballistic rig; restitution, skid and roll are editable curves.
 p=o.location.copy();rate=Vector(v);base=o.rotation_euler.copy()
 t0=(rate.z+sqrt(max(0.,rate.z*rate.z+2*air*max(0.,p.z-floor))))/air
 up=max(.1,air*t0-rate.z)*.237
 u0=2*up/air
 keys=[];twirl=[]
 for j,f in enumerate(range(start,stop+1)):
  t=j/24.;a=min(t,t0);s=max(0.,t-t0)
  ray=a+.51*(1.-exp(-s*3.9))/3.9
  xyz=p+rate*ray
  if t<t0:xyz.z=p.z+rate.z*a-.5*air*a*a
  else:xyz.z=floor+max(.0,up*s-.5*air*s*s)
  k=min(1.,s/(u0+.042));k=k*k*(3.-2.*k)
  angle=Vector(base)+Vector(axis)*spin*(a+.361*min(s,u0))
  if t>t0:
   for ax in (0,1):
    snap=round((angle[ax]-(pi*.5 if ax==0 else .0))/pi)*pi+(pi*.5 if ax==0 else .0)
    angle[ax]+=(snap-angle[ax])*k
  if f<=start+8 or f==stop or j%2==0:
   keys.append((f,*xyz));twirl.append((f,*angle))
 d.keys(o,'location',keys);d.keys(o,'rotation_euler',twirl)
def clipped(poly,u,v,offset):
 # Clip by the Voronoi half-space v·(x−u) <= offset.
 keep=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  a=float((p-u)@v-offset);b=float((q-u)@v-offset)
  if a<.0:keep.append(p)
  if a*b<0.:keep.append(p+(q-p)*(a/(a-b)))
 return keep
def panel_cells(bounds,n,seed):
 x0,x1,z0,z1=bounds
 rng=np.random.default_rng(seed)
 pts=rng.uniform([x0,z0],[x1,z1],(n,2))
 base=[np.array([a,b]) for a,b in [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]]
 for p in pts:
  poly=base.copy()
  for q in pts:
   delta=q-p
   if delta@delta<.000000001:continue
   poly=clipped(poly,p,delta,.5*delta@delta)
   if len(poly)<3:break
  if len(poly)>=3:yield p,poly
def breakwall(c,k):
 # Swap the rigid pristine elevator for individual pieces on the first pressure spike.
 saved=set(c.objects);lobby.elevators(c,k,-1.07)
 for o in set(c.objects)-saved:viz(o,925,927)
 b=Batch('West elevator   /   broken plaster reveal',c)
 for sign in [-1,1]:
  x=-1.07+sign*.771
  b.box((x,.133,.564),(.182,.266,1.129),k.teal)
  b.box((x,.133,1.59),(.182,.266,.938),k.plaster)
  b.box((x,-.01,1.115),(.176,.041,.023),k.bronze)
  b.box((x,-.012,.057),(.183,.051,.114),k.black)
  for _ in range(78):
   z=U(.0,2.073);w=U(.036,.141)
   b.chip((x-sign*.092,U(-.014,.182),z),(w,w*1.081,w*U(.74,2.65)),C([k.teal if z<1.104 else k.tan,k.portland,k.aggregate[4]]),(U(-.263,.263),U(-.341,.231),U(-.2,.2)),6)
 for j in range(31):
  b.chip((-1.07+U(-.708,.718),.092,2.054),(.112,.151,.12),C([k.plaster,k.tan,k.portland]),(R(),R(),R()),5)
 b.finish()
 for side in [-1,1]:
  l,r=(-1.583,-1.071) if side<0 else (-1.069,-.553)
  for j,(p,poly) in enumerate(panel_cells((l,r,.043,1.898),29,40+side)):
   x,z=p
   n=len(poly);h=U(.014,.048)
   b=Batch('01   /   Veneer • %s %02d'%('west' if side<0 else 'east',j+1),c,.001)
   for level in [0,1]:
    nrm=1. if level else -1.
    verts=[(a,.031+h*level,b0) for a,b0 in poly]
    b.mesh(verts,[list(range(n)) if not level else list(range(n))[::-1]],k.rose if not level else k.walnut)
   for i,(a,b0) in enumerate(zip(poly,poly[1:]+poly[:1])):
    b.mesh([(a[0],.031,a[1]),(a[0],.031+h,a[1]),(b0[0],.031+h,b0[1]),(b0[0],.031,b0[1])],[(0,1,2,3)],k.grain)
   if j%3==0:
    b.rail((x-.027,.024,z-.039),(x+.029,.024,z+.043),.012,.008,k.bronze)
   o=b.finish((x,.043,z));viz(o,928,975)
   r0=sqrt((x+1.07)**2+(z-1.251)**2)
   start=928+int(r0*2.)
   sign=np.sign(x+1.07)
   v=(sign*U(.79,3.73)+(x+1.07),U(-7.31,-2.17),U(1.09,4.38)+(z-1.251)*2.73)
   drift(o,start,963,v,U(3.9,14.7),(U(-1.445,1.524),U(-1.22,1.54),U(-1.583,1.361)),h*.5+.013)
 for side in [-1,1]:
  x=-1.07+side*.599
  for j in range(6):
   b=Batch('02   /   Brass battens',c,.002)
   z=.168+.326*j
   b.box((x,-.031,z),(.127,.126,.324),k.bronze)
   b.box((x,-.107,z),(.031,.031,.319),k.brass)
   o=b.finish((x,-.031,z));viz(o,928,975)
   drift(o,928+(j%2),965,(U(.382,2.197)*side,U(-4.31,-1.14),U(.769,2.731)),U(3.1,7.3),(.731,.73*side,-.37*side),.062)
 for i in range(117):
  x=U(-1.692,-.45);z=U(.233,2.035);s=U(.021,.119)
  b=Batch('03   /   Thrown chips',c)
  m=C([k.brass,k.rose,k.walnut,k.grain,k.bronze,k.black,k.portland,k.steel,k.tan])
  for l in range(I(1,4)):
   b.chip((x+U(-.034,.034),-.022,z+U(-.063,.063)),(.54*s,.29*s,s*U(.75,2.38)),m,(U(-.25,.25),U(-.9,1.),R()),I(4,6))
  o=b.finish((x,-.021,z))
  tick=928+I(0,5);viz(o,tick,975)
  drift(o,tick,965,(U(-4.,4.),U(-6.93,-2.318),U(-.831,4.63)),U(5.4,19.127),(U(-1.,1.),U(-1.,1.),U(-1.,1.)),.012)
 # The opening survives the perforation with jagged hinge strips and horizontal service leads.
 b=Batch('04   /   Rear cable jamb',c)
 for sign in [-1,1]:
  x=-1.07+.687*sign
  for i in range(35):
   z=U(.013,2.021)
   b.rail((x,.146,z),(x-sign*U(.031,.266),U(.018,.211),z+U(-.163,.102)),U(.004,.029),U(.008,.042),C([k.teal,k.high,k.steel,k.iron]),R())
 b.finish()
 for j in range(6):
  x0=-1.721;z=U(.262,1.865)
  p=[(x0+i*.128,.331+.063*sin(i+j*.43),z-.11*sin(i*.331+j*.942)+U(-.036,.045)) for i in range(12)]
  cable('Current   /   hanging cable',p,U(.003,.011),C([k.iron,k.steel,k.clear]),c)
def haze(c,k):
 for i,(begin,xyz,motion,scale,density,glow) in enumerate([
    (928,(-1.071,-.121,1.176),(.27,-2.425,.131),(3.643,3.124,3.034),3.492,.004),
    (929,(-.851,-.131,1.571),(.311,-2.474,-.385),(4.431,4.617,3.254),1.821,.0051),
    (932,(-1.14,-.711,.539),(.513,-1.211,.594),(4.457,3.918,2.511),.724,.0065),
    (942,(-.35,-3.43,.161),(.614,-1.46,.146),(2.123,1.946,.813),.917,.005),
    (954,(.06,-5.261,.15),(-.041,-1.001,.194),(1.62,1.464,.683),.686,.007)]):
  o=wind(c,'Haze   /   lift dust %d'%i,xyz,scale,(.449,.448,.393) if i<2 else (.441,.521,.558),density,-.044,glow,2.53,.28)
  viz(o,begin,975)
  curves=[];scales=[]
  for f,a,b in [(begin,.0,.041),(begin+4,.237,.515),(begin+10,.531,.872),(begin+17,.711,.955),(begin+29,.92,1.021),(begin+47,1.,1.19)]:
   curves.append((f,*(Vector(xyz)+a*Vector(motion))));scales.append((f,b,b,b))
  d.keys(o,'location',curves);d.keys(o,'scale',scales)
  node0=next(a for a in o.data.materials[0].node_tree.nodes if a.type=='PRINCIPLED_VOLUME')
  factor=node0.inputs['Density'].links[0].from_node.inputs[1]
  for f,v in [(begin,.621),(begin+6,1.),(begin+14,.767),(begin+24,.321),(begin+42,.069)]:
   factor.default_value=v*density;factor.keyframe_insert('default_value',frame=f)

