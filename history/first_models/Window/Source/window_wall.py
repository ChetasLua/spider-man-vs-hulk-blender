"""Deep window pockets, divided lights, glazed fracture fans, twisted linen louvers and high-key distant masses."""
from kit import *
BAYS=[(4.965,2.655),(1.586,-.725),(-1.405,-4.035)]
def sill(y):
 if y>=1.586:return .128+.128*(BACK-y)
 return .467+.024*(1.586-y)
def lintel(y):
 if y>=1.586:return ceil_height(y)-.219
 return 3.56+.0185*(1.586-y)
def point(y,z,x=None):return V((XW if x is None else x,y,z))
def surfaces():
 for i,(lo,hi,power) in enumerate([('838f90','dae5df',.961),('a6aa9e','f5f6ed',1.57),('929b9d','d8e9ea',.668),('727d7f','bbd2d6',.54)]):
  key='Linen %s'%i
  m=material(key,hi,.84,grain=(lo,(15.,106.,630.),.00022),emit=(hi,power))
  nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
  q=[x for x in nt.nodes if x.type=='VALTORGB'][0]
  a=node(nt,'ShaderNodeLayerWeight','Fold orientation',-490,-373)
  b=node(nt,'ShaderNodeMapRange','Transmission response',-270,-426)
  b.inputs[3].default_value=.43*power;b.inputs[4].default_value=power*1.12
  exponent=node(nt,'ShaderNodeMath','Luminous weft',34,-392);exponent.operation='MULTIPLY'
  exponent.inputs[1].default_value=1.15
  wire(nt,a,'Facing',b,0);wire(nt,b,0,exponent,0)
  wire(nt,q,'Color',p,'Emission Color');wire(nt,exponent,0,p,'Emission Strength')
  trans=node(nt,'ShaderNodeBsdfTransparent','Light between threads',241,-653)
  trans.inputs[0].default_value=(.95,.974,.968,1.)
  out=nt.nodes['Material Output'];out.location=(804,195)
  mxt=node(nt,'ShaderNodeMixShader','Sheer linen',535,184);mxt.inputs[0].default_value=.112
  wire(nt,p,0,mxt,1);wire(nt,trans,0,mxt,2);wire(nt,mxt,0,out,0)
 material('Window bars','48575b',.43,.58,emit=('b0cdd0',.36))
 material('Dust linen','a8b6b5',.48,grain=('687476',(18.,54.,58.),.0012),emit=('d8e2de',.72))
def facade(col):
 frame=Batch('B01   /   Limestone piers & reveals',col,.002)
 beams=Batch('B02   /   Blackened steel mullions',col,.003)
 for far,near in [(5.42,5.0),(2.61,1.619),(-.79,-1.36),(-4.08,-6.43)]:
  h=(ceil_height(far)+ceil_height(near))*.5
  frame.box((XW+.116,(far+near)/2,h*.50),(.26,far-near+.11,h+.11),'Weathered plaster')
  frame.box((XW-.021,(far+near)/2,.535),(.096,far-near+.11,.074),'Wenge')
  frame.box((XW-.015,(far+near)/2,.096),(.132,far-near+.12,.175),'Wenge')
 for idx,(far,near) in enumerate(BAYS):
  for fn,offset,height,mat in [(sill,-.545,1.09,'Weathered plaster'),(lintel,.685,1.37,'Weathered plaster')]:
   frame.prism([point(near,fn(near)+offset-height/2,XW+.02),point(far,fn(far)+offset-height/2,XW+.02),
               point(far,fn(far)+offset+height/2,XW+.02),point(near,fn(near)+offset+height/2,XW+.02)],
                (.24,0.,0.),mat)
  for y in (far,near):
   base,top=sill(y),lintel(y)
   beams.box((XW-.039,y,(base+top)/2),(.117,.145,top-base+.205),'Wenge')
   beams.box((XW-.105,y,(base+top)/2),(.018,.095,top-base+.13),'Frame')
   beams.box((XW+.111,y,(base+top)/2),(.162,.092,top-base+.142),'Anodized')
   beams.box((XW+.019,y+(1 if y==near else -1)*.082,(base+top)/2),(.058,.014,top-base+.054),'Old brass')
  for fn,shift,w,h,mat in [(lintel,.054,.12,.155,'Frame'),(lintel,.123,.125,.027,'Wenge'),(lintel,-.039,.032,.036,'Alloy'),(sill,-.035,.21,.116,'Wenge'),(sill,.025,.135,.032,'Nickel')]:
   beams.beam(point(near-.065,fn(near)+shift,XW-.039),point(far+.065,fn(far)+shift,XW-.039),w,h,mat)
  beams.box((XW+.013,(near+far)/2,.077),(.081,far-near,.152),'Wenge')
  for j in range(1,8):
   t=j/8
   beams.beam(point(near,sill(near)*(1-t)+lintel(near)*t,XW+.061),point(far,sill(far)*(1-t)+lintel(far)*t,XW+.061),.026,.034,'Window bars')
  for j in range(1,4):
   y=near+(far-near)*j/4
   beams.box((XW+.051,y,(sill(y)+lintel(y))*.5),(.044,.031,lintel(y)-sill(y)),'Window bars')
 frame.publish();beams.publish()
def shutters(col):
 for index,(far,near) in enumerate(BAYS):
  batch=Batch('B1%d   /   Linen strips • bay %d'%(index,index+1),col)
  fittings=Batch('B2%d   /   Ceiling runner & carriers • bay %d'%(index,index+1),col)
  n=[21,23,23][index];step=(far-near-.12)/n
  modes=[]
  for i in range(n):
   y=near+.06+step*(i+.5)
   top=lintel(y)-.059;bottom=sill(y)+.055
   phase=RNG.uniform(-1.0,1.0);k=RNG.choice([0,0,1,2]);width=step*1.068
   flutter=0.;twist=0.
   angle=-.37+.12*phase+.038*i/n
   if index==1:
    if i in [2,5,8,9,12,16]:
     flutter={2:.022,5:.033,8:.048,9:.116,12:.093,16:.011}[i];twist=RNG.uniform(-.51,.33)
     k=RNG.choice([0,1,2,3])
    if i in [4,7,9,12]:angle=.452;twist=.27
    if i in [3,6,8,10]:angle=.16
    if i>=13:angle=-.23;flutter=.008;k=2 if i%4 else 0
   elif index==0:
    flutter=.017*abs(phase)
    if i in (6,14):angle=.28
   fittings.rod((XW-.074,y,top),(XW-.074,y,top+.057),.005,'Window bars',6)
   fittings.box((XW-.074,y,top),(.025,width*.54,.026),'Ivory polymer')
   rows=[]
   for j in range(35):
    t=j/34
    z=top+(bottom-top)*t
    sag=sin(pi*t)
    wind=.006*phase*sin(2.3*pi*t)+flutter*(.21-.285*cos(2.1*pi*t+phase)+.74*t)*t
    ry=y+flutter*(.53*sin(1.96*pi*t+phase)+.58*t)*t-(.178 if index==1 else .045)*t
    a=angle+twist*(t+.38*sin(3.1*pi*t+phase)*sag)+.022*sin(6.81*t+phase)
    row=[]
    for q in range(5):
     u=q*.25-.5
     fold=.005*(1.-4.*u*u)+.002*cos(2*pi*u+.7)*sin(3.3*t)
     xx=max(2.474+.004*sin(7.*t+phase),XW-.085-wind+u*width*sin(a)+fold)
     yy=ry+u*width*cos(a)+.052*flutter*sin(13.*t+phase)
     zz=z+u*flutter*.23*sin(5.*t)+RNG.uniform(-.0006,.0006)
     row.append((xx,yy,zz))
     modes.append((t,phase,flutter,i))
    rows.append(row)
   batch.grid(rows,'Linen %d'%k,True)
   hem=[[(x-.001,y,z+dz) for x,y,z in rows[-1]] for dz in (0.,.018)]
   batch.grid(hem,'Dust linen',True)
   modes.extend([(1.,phase,flutter,i)]*10)
  cloth=batch.publish();fittings.publish()
  if index==1:
   basis=cloth.shape_key_add(name='Measured fall')
   for k in range(2):
    key=cloth.shape_key_add(name='Draft %s'%('A' if k==0 else 'B'),from_mix=False)
    for j,(t,phase,flutter,blade) in enumerate(modes):
     wind=(flutter+.003)*(.17+.08*phase)*sin(pi*t)*sin(t*7.2+3*phase+1.75*k)
     key.data[j].co.x+=wind;key.data[j].co.y+=wind*.58
    key.slider_min=-1.
    for f in [1,14,31,48,68,85,98,114,131]:
     key.value=0. if f==85 else sin((f-85)*.075+1.3*k)*(.5 if f<60 else .85)
     key.keyframe_insert(data_path='value',frame=f)
   # One mixed gust follows the blow without requiring a physics cache.
   wake=cloth.shape_key_add(name='Impact wake',from_mix=False)
   wake.slider_min=-1.
   drift={2:-.108,3:-.124,4:-.232,5:-.094,6:-.103,7:-.218,8:-.117,
          9:.209,10:.095,11:.014,12:-.118,13:.054,14:.031,15:.063}
   for j,(t,phase,flutter,blade) in enumerate(modes):
    amplitude=drift.get(blade,0.)
    q=t*t*(2.-t)
    wake.data[j].co.y+=amplitude*q*(1.+.32*sin(5.8*t+phase))
    wake.data[j].co.z+=amplitude*amplitude*q*.32
   for f,value in [(1,1.),(12,.782),(26,.147),(37,-.29),(58,.245),(71,-.093),(85,0.),(104,.121),(131,-.066)]:
    wake.value=value;wake.keyframe_insert(data_path='value',frame=f)
def broken(col):
 pane=Batch('B03   /   Star fracture • perimeter glass',col)
 cracks=Batch('B04   /   Hairline fissures',col)
 x=XW+.031
 for idx,(far,near) in enumerate(BAYS):
  if idx!=1:
   pane.poly([(x,near,sill(near)),(x,far,sill(far)),(x,far,lintel(far)),(x,near,lintel(near))],'Clear glass')
   continue
  boundary=[]
  for j in range(12):boundary.append((j/12,0.))
  for j in range(15):boundary.append((1.,j/15))
  for j in range(12):boundary.append((1.-j/12,1.))
  for j in range(15):boundary.append((0.,1.-j/15))
  def xyz(u,t): 
   y=near+(far-near)*u
   return V((x,y,sill(y)+(lintel(y)-sill(y))*t))
  outer=[xyz(a,b) for a,b in boundary];center=xyz(.44,.38)
  border=[]
  for j,e in enumerate(outer):
   factor=RNG.uniform(.26,.72)
   q=center+(e-center)*factor
   q.x+=RNG.uniform(-.05,.014)
   border.append(q)
  for j,a in enumerate(outer):
   b=outer[(j+1)%len(outer)];u=border[j];v=border[(j+1)%len(outer)]
   pane.poly([a,b,v,u],'Clear glass')
   cracks.rod(u,v,RNG.uniform(.0011,.0033),'Crystal fracture',5)
   if j%3:
    line=[u, u.lerp(a,.32)+V((0,.006,.008)), u.lerp(a,.42)-V((0,.002,.017)), u.lerp(a,.60), a]
    cracks.line(line,.0016,'Crystal fracture',4)
    if j%2==0:cracks.rod(line[2],line[2]+V((0,.078,.122)),.0014,'Crystal fracture',5)
 pane.publish();cracks.publish()
def beyond(col):
 # Only architecture is visible through the glass: no projected image, plate or HDR.
 horizon=Batch('B30   /   Daylight vault',col)
 horizon.box((16.7,16.,3.8),(.031,94.,46.),'Cold horizon')
 sky=horizon.publish();sky.visible_shadow=False
 far=Batch('B31   /   Haze-softened neighboring rooftops',col)
 for j in range(34):
  x=RNG.uniform(8.,15.);y=-10.4+j*1.77;w=RNG.uniform(1.,2.47);h=RNG.uniform(.8,3.45)
  mat=RNG.choice(['Pearl facade','Cloud facade'])
  far.box((x,y,h-4.6),(.7,w,9.2),mat)
  for q in range(6):far.box((x-.376,y,h-.067-q*.365),(.056,w,.054),'Cloud facade')
  if j%3==0:far.box((x,y,h+.076),(.36,w*.3,.152),mat)
 distant=far.publish();distant.visible_shadow=False
def build(parent):
 col=collection('32   /   Divided windows • east exposure',parent,4)
 surfaces();facade(col);shutters(col);broken(col);beyond(col)

