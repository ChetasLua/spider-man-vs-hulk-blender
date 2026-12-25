"""Architectural shell, fluted back wall, structural opening, clock pair and coffered plaster ceiling."""
from kit import *
def breach(col):
 d=DEPTH
 wall=Batch('A02   /   West plaster • torn reveal',col)
 def v(x,y,depth=0.):return (xy(x,d),BACK+depth,hz(y,d))
 def panel(x0,y0,x1,y1):wall.prism([v(x0,y0),v(x0,y1),v(x1,y1),v(x1,y0)],(0,.145,0),'Weathered plaster','Rubble')
 panel(-45,78,98,360);panel(203,78,332,360);panel(98,78,203,142);panel(98,305,203,360)
 # Piecewise broken-plaster returns. Torn render, exposed masonry and a warped partition beyond.
 edges=[
 [(98,142),(203,142),(203,173),(189,185),(176,180),(164,174),(156,179),(143,171),(122,170),(112,179),(98,174)],
 [(203,173),(203,305),(157,305),(167,271),(166,240),(175,226),(172,204),(189,185)],
 [(98,174),(112,179),(108,204),(120,213),(115,230),(124,244),(124,258),(112,272),(133,283),(157,305),(98,305)]
 ]
 for seg in edges:wall.prism([v(a,b) for a,b in seg],(0,.078,0),'Weathered plaster','Rubble')
 wall.box((xy(148,d),BACK+.26,1.604),(1.62,.1,2.64),'Shadow')
 wall.publish()
 rim=Batch('A03   /   Exposed masonry and fragments',col,.002)
 for r in range(11):
  for c in range(5):
   x=104+22*c+11*(r%2)
   rim.box(v(x,172+11*r,.19),(.248,.084,.111),'Brick',(.0,RNG.uniform(-.02,.02),.0))
 for p,q in [((111,179),(120,213)),((112,179),(156,179)),((156,179),(180,182)),((188,185),(167,248)),((144,193),(147,265))]:
  rim.beam(v(*p,.068),v(*q,.048),.109,.078,'Grout')
 for p,q in [((147,177),(163,143)),((117,172),(125,136)),((185,178),(201,153)),((99,195),(87,183))]:
  rim.prism([v(*p,-.033),v(p[0]+8,p[1]+4,-.026),v(*q,-.012)],(0,.016,0),'Grout')
 rim.publish()
 fleck=Batch('A04   /   Spalled plaster and buckling',col)
 for j in range(218):
  x=RNG.uniform(-5,232);y=RNG.uniform(99,301)
  if (107<x<188 and y>170) or (15<x<78 and 151<y<195):continue
  r=RNG.choice([.44,.83,1.25,1.6,1.9,2.5,3.])
  points=[v(x+r*RNG.uniform(.47,1.13)*cos(2*pi*i/6),y+r*RNG.uniform(.5,1.42)*sin(2*pi*i/6),-.004) for i in range(6)]
  fleck.prism(points,(.002,-.002,.004),'Grout' if j%4 else 'Wenge','Rubble')
  if j%7==0:
   fleck.poly([v(x-.4,y+r,-.004),v(x+.6,y+r,-.004),v(x-.66,y+r*RNG.uniform(1.4,4.),-.006)],'Grout')
 # Torn paint curling outward at the upper corner.
 patch=[]
 for q in range(9):
  u=q/8
  patch.append([v(190-27*s/10-5*u,183+10*s/10+29*u*(1.-s/10),-(.008+.184*sin(pi*u))*((10-s)/10)) for s in range(11)])
 fleck.grid(patch,'Rubble')
 fleck.publish()
 clocks=Batch('A05   /   World-time pair • hand-set dials',col)
 for i,x in enumerate((32.3,64.3)):
  p=V(v(x,172,-.04));r=.127
  b=V((0,-1,0))
  clocks.rod(p,p+b*.035,r,'Frame',40)
  clocks.rod(p+b*.037,p+b*.043,r*.89,'Paper',40)
  clocks.circle(p+b*.045,b,r*.93,.004,'Old brass',40)
  for j in range(60):
   a=2*pi*j/60
   vec=V((sin(a),0,cos(a)))
   c=p+b*.0445
   clocks.rod(c+vec*r*(.66 if j%5==0 else .77),c+vec*r*.82,.004 if j%5==0 else .0012,'Graphite',5)
  for a,L,th in [(2.82+1.05*i,.08,.005),(5.71+.56*i,.106,.0035),(1.84+3.7*i,.104,.0015)]:
   clocks.rod(p+b*.047,p+b*.047+V((sin(a),0,cos(a)))*L,th,'Graphite',6)
  clocks.rod(p+b*.046,p+b*.049,.01,'Lamp gold')
  clocks.box(p+V((0,0,-.149)),(.164,.028,.029),'Old brass')
 clocks.publish()
def panel_wall(col):
 Y=BACK;d=DEPTH
 x0=xy(327,d);x1=xy(663,d)
 shell=Batch('A06   /   East recess • shadowed substrate',col)
 shell.box(((x0+x1)/2,Y+.083,1.72),(x1-x0,.16,3.48),'Shadow')
 shell.box(((x1+2.80)/2,Y+.076,1.70),(2.80-x1,.155,3.46),'Weathered plaster')
 shell.box((-6.31,-.54,2.12),(.24,11.7,4.3),'Weathered plaster')
 shell.box((-.1,-6.40,2.35),(13.2,.19,4.7),'Weathered plaster')
 shell.publish()
 rib=Batch('A07   /   Vertical walnut fins • 59 battens',col,.003)
 count=59;pitch=(x1-x0)/count
 for k in range(count):
  x=x0+(k+.5)*pitch
  rib.box((x,Y-.017,1.7),(pitch-.005,.048+RNG.uniform(-.002,.002),3.4),'Walnut ribs')
 rib.publish()
 rail=Batch('A08   /   Wainscot & crown • chamfered',col,.004)
 for z,w,h in [(.094,.08,.17),(.516,.116,.055),(.558,.088,.013),(3.242,.102,.109),(3.30,.16,.038)]:
  rail.box((-1.826,Y-w*.47,z),(9.02,w,h),'Wenge')
 for i,x in enumerate((xy(316,d),xy(654,d))):
  rail.box((x,Y-.094,1.667),(.355,.165,3.334),'Marble')
  rail.box((x,Y-.184,3.253),(.384,.065,.152),'Marble')
  rail.box((x,Y-.184,.124),(.374,.065,.248),'Marble')
  for v in range(6):
   rail.box((x+(v-2.5)*.055,Y-.198,1.739),(.032,.042,2.986),'Marble')
 rail.box((-1.76,Y-.148,3.333),(8.94,.20,.051),'Ceiling')
 rail.publish()
def ceiling(col):
 r=Batch('A09   /   Sloped coffers • plaster ceiling',col)
 x0=-6.31;x1=2.75
 def top(x,y,h=0.):return (x,y,ceil_height(y)+h)
 r.poly([top(x0,5.35),top(x1,5.35),top(x1,-6.36),top(x0,-6.36)],'Ceiling')
 r.publish()
 lines=Batch('A10   /   Recessed ceiling trim',col,.005)
 def border(xa,xb,ya,yb,w,h,m,depth):
  for x in (xa,xb):
   start=top(x,ya,-depth);end=top(x,yb,-depth)
   lines.beam(start,end,w,h,m)
  for y in (ya,yb):
   lines.box(top((xa+xb)/2,y,-depth),(xb-xa,w,h),m)
 for xa,xb in [(-6.1,-2.14),(-1.99,2.36)]:
  for ya,yb in [(1.87,5.02),(-1.54,1.8),(-5.65,-1.64)]:
   border(xa,xb,ya,yb,.126,.11,'Ceiling',.052)
   border(xa+.13,xb-.13,ya+.17,yb-.17,.049,.041,'Marble',.019)
   border(xa+.32,xb-.32,ya+.36,yb-.36,.096,.077,'Ceiling',.038)
   border(xa+.51,xb-.51,ya+.54,yb-.54,.034,.027,'Marble',.013)
 for x in (-2.10,2.47,-5.92):
  lines.beam(top(x,-5.,-.04),top(x,5.12,-.04),.074,.094,'Wenge')
 lines.publish()
 fittings=Batch('A11   /   Recessed ceiling pucks',col)
 for x in (-4.7,-3.55,-2.54,-.56,.80,1.65):
  for y in (-2.5,.1,3.9):
   p=V(top(x,y,0.));vv=V((0,-.116,-.994))
   fittings.rod(p,p+vv*.012,.052,'Anodized',18)
   fittings.rod(p+vv*.012,p+vv*.016,.04,'Gas discharge' if x==-3.55 else 'Ceiling',18)
 fittings.publish()
def parquet(col):
 deck=Batch('A01   /   Smoked oak • grazing reflections',col,.001)
 x=-6.3;pitch=.162
 for k in range(56):
  y=-6.4-RNG.random()*1.52
  while y<5.21:
   dy=RNG.uniform(1.34,2.48)
   mat=RNG.choices(['Oak dark','Oak floor','Oak pale'],[5,6,1])[0]
   deck.box((x+(k+.5)*pitch,y+dy*.5,-.031),(pitch-.002,dy-.002,.062),mat)
   y+=dy
 deck.publish()
def build(parent):
 col=collection('31   /   Structure and finishes',parent,5)
 parquet(col);breach(col);panel_wall(col);ceiling(col)

