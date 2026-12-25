"""Damaged glass, fallen partition, overturned hardware and loose floor dressing."""
from kit import *
def partition(col):
 y0=1.638;y1=4.944
 def x(z):return -2.132+.068*(z-1.36)
 def pt(y,z,u=0.):return V((x(z)+u,y,z))
 def cap(y):return 2.71-.134*(y-y0)
 skeleton=Batch('D01   /   Partition • extruded bronze posts',col,.0032)
 trim=Batch('D02   /   Stainless inlays, rails & bent stiles',col,.0011)
 for j,y in enumerate((y0,3.294,y1)):
  h=ceil_height(y)
  skeleton.beam(pt(y,.018),pt(y,h),.085 if j!=0 else .112,.074,'Frame')
  trim.beam(pt(y-.041,.016,.021),pt(y-.041,h,.021),.009,.01,'Old brass')
  trim.beam(pt(y-.042,.012,-.032),pt(y-.042,h,-.032),.014,.008,'Anodized')
  for z in (.062,cap(y),h-.051):skeleton.box(pt(y,z),(.104,.083,.075),'Deep steel')
 for fn,width,mat in [(ceil_height,.105,'Frame'),(cap,.056,'Anodized'),(lambda y:.072,.106,'Frame')]:
  z0=fn(y0)-.02;z1=fn(y1)-.02
  skeleton.beam(pt(y0,z0),pt(y1,z1),.071,width,mat)
  trim.beam(pt(y0,z0+.03,.043),pt(y1,z1+.03,.043),.009,.008,'Alloy')
 skeleton.beam(pt(y0+.02,.19,-.36),pt(y0+.15,1.82,-.046),.047,.043,'Wenge')
 skeleton.publish();trim.publish()
 glass=Batch('D03   /   Fractured smoke-glass partition • upper lites',col)
 for a,b in [(y0,3.294),(3.294,y1)]:
  glass.poly([pt(a,cap(a)),pt(b,cap(b)),pt(b,ceil_height(b)),pt(a,ceil_height(a))],'Partition glass')
 glass.poly([pt(3.304,.098),pt(y1,.098),pt(y1,cap(y1)),pt(3.304,cap(3.304))],'Partition glass')
 edge=Batch('D04   /   Crack branches and chipped edges',col)
 holes=[(y0,.072),(3.294,.072),(3.294,cap(3.294)),(y0,cap(y0))]
 center=pt(2.196,1.24,-.043)
 outline=[]
 for i,q in enumerate(holes):
  tail=pt(*q);head=pt(*holes[(i+1)%4])
  for j in range(8):outline.append(tail.lerp(head,j/8))
 rim=[]
 for j,p in enumerate(outline):
  a=center.lerp(p,RNG.uniform(.106,.472));a.x+=RNG.uniform(-.041,.023);rim.append(a)
 for j,p in enumerate(outline):
  q=outline[(j+1)%len(outline)];p1=rim[j];q1=rim[(j+1)%len(outline)]
  if j%8!=4:glass.poly([p,q,q1,p1],'Partition glass')
  edge.rod(p1,q1,.0016,'Crystal fracture',5)
  if j%3==0:
   knots=[p1.lerp(p,k/6)+V((RNG.uniform(-.005,.006),RNG.uniform(-.038,.039),RNG.uniform(-.04,.04))) for k in range(7)]
   edge.line(knots,.0017,'Crystal fracture',4)
   for _ in range(3):
    p2=RNG.choice(knots[1:-1])
    edge.rod(p2,p2+V((.002,RNG.uniform(-.13,.14),RNG.uniform(-.08,.085))),.0011,'Crystal fracture',4)
 glass.publish();edge.publish()
 slats=Batch('D05   /   126 displaced Venetian blades',col)
 guide=Batch('D06   /   Pull chains & ladder cords',col)
 for part,(a,b,n) in enumerate([(y0+.042,3.28,66),(3.32,y1-.047,60)]):
  for j in range(n):
   t=(j+1)/(n+1)
   a0=a;b0=b
   z=cap(a)*(1-t)+.11*t
   damage=math.exp(-((t-.625)/.18)**2)*(1. if part==0 else .042)
   if part==0 and j in [35,36,39,44,48]:continue
   if part==0 and j in (32,33,38,41,42,43,46,47):a0+=.23+RNG.random()*.66
   wobble=.021*RNG.uniform(-.6,.5)+damage*RNG.uniform(-.097,.14)
   pts=[]
   for step in range(13):
    var=step/12;y=a0+(b0-a0)*var
    zz=cap(y)*(1.-t)+.11*t+wobble*sin(pi*var)
    xx=.029+damage*.13*sin(2.1*pi*var)
    pts.append(pt(y,zz,xx))
   rows=[[p+V((-.018,0,.007)),p+V((.0,0,.002)),p+V((.018,0,-.009))] for p in pts]
   slats.grid(rows,'Anodized' if j%13 else 'Frame',True)
   if j%3!=2:slats.line([v[-1] for v in rows],.00094,'Alloy' if j%5==0 else 'Frame',4)
  for y in (a+.164,b-.21):
   guide.rod(pt(y,cap(y),.069),pt(y,.18,.069),.0029,'Cable',6)
   guide.rod(pt(y,cap(y),.073),pt(y,1.34,.073),.0034,'Grey polymer',6)
   guide.rod(pt(y,1.34,.073),pt(y,1.29,.073),.008,'Nickel',8)
 slats.publish();guide.publish()
def fallen(col):
 b=Batch('D07   /   Buckled mullions • collapsed glazing',col,.0032)
 p=ray(214,430,6.736);q=ray(674,314,8.47)
 r=ray(325,439,6.61);t=ray(643,374,7.48)
 for a,z in [(p,q),(r,t)]:
  b.beam(a,z,.09,.089,'Frame')
  b.beam(a+V((.0,-.04,.043)),z+V((0.,-.04,.043)),.017,.022,'Old brass')
  b.beam(a+V((.0,-.045,-.022)),z+V((.0,-.045,-.022)),.011,.015,'Nickel')
 b.beam(q,t,.069,.086,'Anodized')
 b.beam(q,ray(615,429,6.95),.06,.065,'Frame')
 b.beam(r.lerp(t,.62),ray(606,439,6.59),.06,.054,'Frame')
 b.beam(ray(552,416,6.825),ray(328,435,6.726),.061,.053,'Frame')
 b.beam(ray(548,348,8.141),ray(648,423,7.015),.039,.051,'Alloy')
 b.beam(ray(555,335,7.944),ray(664,376,7.735),.042,.057,'Frame')
 b.beam(ray(626,398,7.34),ray(714,375,7.981),.058,.052,'Anodized')
 b.beam(p+V((.039,.002,-.055)),q+V((-.002,.005,-.061)),.071,.036,'Anodized')
 b.beam(ray(431,392,7.363),ray(619,330,8.31),.048,.051,'Deep steel')
 b.publish()
 blades=Batch('D08   /   Loose blind blades • splayed fan',col,.001)
 for i in range(24):
  top=ray(602+i*3.13,337-i*.895,8.09+.014*i)
  bottom=ray(506+i*4.04+RNG.uniform(-5.,6.),361+i*2.12+RNG.uniform(-3.,4.),7.27-.013*i)
  m=['Anodized','Bent zinc','Frame','Deep steel','Bent zinc','Anodized'][i%6]
  blades.beam(bottom,top,.031,.013,m,RNG.uniform(-.55,.68))
  if i%4==1:blades.rod(bottom+V((0.,0.,.008)),top+V((.0,.0,.008)),.0023,'Alloy',5)
 for i in range(11):
  p=ray(611+i*4,379+i*1.6,7.12+RNG.random()*.2)
  q=p+V((RNG.uniform(-.18,.33),RNG.uniform(-.08,.26),RNG.uniform(.1,.32)))
  blades.beam(p,q,.032,.014,RNG.choice(['Anodized','Alloy','Frame']))
 blades.publish()
def loose_glass(col):
 shards=Batch('D09   /   Safety-glass splinters • console',col)
 def chip(p,size,batch,lean=0.,material='Smoked shard'):
  position=V(p);ang=RNG.random()*2*pi;n=RNG.choice([3,3,4,5,6])
  v=[]
  for i in range(n):
   a=ang+2*pi*i/n
   d=size*RNG.uniform(.49,1.17);x=d*cos(a);y=d*sin(a)
   v.append(position+V((x,y,RNG.uniform(.0,.003)+max(0,x)*lean)))
  batch.prism(v,V((.0,.0,.0017+size*.036)),material,'Crystal fracture')
 for i in range(193):
  x=RNG.uniform(1.927,2.615);y=RNG.uniform(1.327,2.07)
  r=RNG.uniform(.004,.043)
  chip((x,y,.518+RNG.uniform(.001,.018)),r,shards,RNG.uniform(0,1.3))
 for i in range(111):
  x=RNG.uniform(2.502,2.601);y=RNG.uniform(-.61,1.307)
  chip((x,y,.518+max(0.,1.31-y)*.136+RNG.uniform(.001,.015)),RNG.uniform(.004,.047),shards,RNG.uniform(0,.84))
 for i in range(17):
  x=RNG.uniform(2.30,2.58);y=RNG.uniform(1.4,1.86)
  chip((x,y,.521+RNG.uniform(.0,.032)),.058,shards,RNG.uniform(.5,1.34))
 shards.publish()
 floor=Batch('D10   /   Broken plaster, paper and safety glass',col)
 for i in range(242):
  x=RNG.uniform(-2.18,2.392);y=RNG.uniform(1.33,3.258)
  size=RNG.uniform(.006,.058)
  chip((x,y,.0015),size,floor,RNG.uniform(.0,.46))
 for i in range(131):
  x=RNG.uniform(-5.37,-2.68);y=RNG.uniform(.91,4.651);s=RNG.uniform(.011,.088)
  floor.box((x,y,s*.46),(s*1.3,s,s*.5),RNG.choice(['Rubble','Brick','Grout','Weathered plaster']),[RNG.uniform(-.08,.16),RNG.uniform(-.041,.097),RNG.uniform(0.,pi)])
 for i in range(13):
  x=RNG.uniform(-2.164,1.816);y=RNG.uniform(1.539,3.106)
  floor.box((x,y,.012),(.211,.292,.002),RNG.choice(['Paper','Manila']),(.027,-.018,RNG.uniform(-1.4,1.4)))
 for i in range(44):
  x=RNG.uniform(-2.52,2.12);y=RNG.uniform(-2.95,-1.68)
  chip((x,y,.0025),RNG.uniform(.01,.05),floor,RNG.uniform(.1,.64))
 floor.publish()
def cabinet_glass(col):
 b=Batch('D11   /   Vitrine impact • star and splinters',col)
 x=-4.36;y=3.102;center=V((x,y,1.226))
 pts=[V((x+.379*cos(2*pi*j/20),y,.963+.778*sin(2*pi*j/20))) for j in range(20)]
 for j,border in enumerate(pts):
  q=pts[(j+1)%len(pts)]
  a=RNG.uniform(.032,.093)
  b.poly([center.lerp(border,a),border,q,center.lerp(q,a)],'Partition glass')
  # Broken concentric rings with a few exposed silvered cuts.
  if j%3:
   chain=[center.lerp(border,k/5)+V((RNG.uniform(-.015,.014),-.003,RNG.uniform(-.012,.018))) for k in range(6)]
   b.line(chain,.0019,'Crystal fracture',4)
  t=RNG.uniform(.17,.42)
  b.rod(center.lerp(border,t),center.lerp(q,t+.035),.0013,'Crystal fracture',4)
 b.publish()
def build(parent):
 col=collection('35   /   Failure and debris field',parent,7)
 partition(col);fallen(col);loose_glass(col);cabinet_glass(col)

