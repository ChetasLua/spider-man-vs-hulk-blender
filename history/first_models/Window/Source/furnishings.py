"""Office props modeled in native geometry. No pictures on monitors, walls or furniture."""
from kit import *
def console(col):
 top=Batch('C01   /   Black sill console and polished apron',col,.006)
 # The visible sill throws a hard black line beneath the bright facade.
 def level(y):return .517+max(0.,1.31-y)*.136
 # A horizontal slab and a short rising window return.
 top.box((2.266,1.907,.497),(.754,1.214,.041),'Black glass')
 top.box((2.266,1.907,.438),(.74,1.195,.079),'Wenge')
 top.box((2.263,1.921,.216),(.667,1.074,.4),'Wenge')
 for h in [.024,.186,.351]:
  top.box((1.919,1.93,h+.063),(.027,1.045,.131),'Frame')
  top.box((1.889,1.93,h+.091),(.027,.212,.011),'Old brass')
 for y in (1.43,2.42):
  for x in (1.94,2.56):top.box((x,y,.058),(.048,.053,.116),'Anodized')
 pts=[(2.457,1.313,level(1.313)),(2.457,-1.51,level(-1.51)),(2.66,-1.51,level(-1.51)),(2.66,1.313,level(1.313))]
 top.prism(pts,(0,0,-.072),'Black glass','Wenge')
 top.box((2.546,-.11,.22),(.144,2.82,.44),'Wenge')
 top.publish()
def office_desk(col):
 # D=7m, left of the open action corridor; monitor faces aim slightly toward the player marks.
 desk=Batch('C02   /   Walnut writing desk • two deep pedestals',col,.007)
 desk.box((-2.786,1.944,.661),(1.654,.848,.061),'Wenge')
 desk.box((-2.787,1.942,.698),(1.671,.848,.018),'Black glass')
 for x in (-3.394,-2.189):
  desk.box((x,1.963,.337),(.385,.711,.652),'Frame')
  for j in range(3):
   z=.123+j*.205
   desk.box((x,1.58-j*.028,z),(.36,.074,.191),'Wenge')
   desk.box((x,1.534-j*.028,z),(.126,.024,.016),'Old brass')
 desk.box((-2.784,2.286,.436),(1.648,.058,.365),'Walnut ribs')
 desk.publish()
 details=Batch('C03   /   Hinge arms, peripherals, desk light',col,.0013)
 details.box((-2.712,1.642,.718),(.492,.168,.018),'Graphite',(.0,.012,-.105))
 for j in range(5):
  for i in range(16):
   details.box((-2.918+i*.026,1.592+j*.023,.731),(.023,.019,.005),'Rubber')
 details.ball((-2.368,1.63,.733),(.028,.049,.019),'Anodized')
 for k in range(4):
  details.box((-3.39,1.785,.735+k*.025),(.241,.303,.025),['Manila','Wenge','Grey polymer','Dark leather'][k],(.0,.0,-.12+.06*k))
 for q in range(8):
  p=V((-2.225+.005*(q%2),1.655+.011*(q//2),.752))
  details.rod(p,p+V((RNG.uniform(-.027,.027),RNG.uniform(-.03,.03),RNG.uniform(.092,.164))),.0036,'Old brass',6)
 details.rod((-2.224,1.673,.705),(-2.224,1.673,.818),.038,'Deep steel',18)
 p=V((-2.266,1.635,.776))
 details.rod(p+V((0,0,-.043)),p,.095,'Old brass',24)
 details.ball(p+V((0,0,.046)),(.044,.044,.064),'Filament',20,14)
 details.publish()
 light(col,'Desk practical • 2400K',p+V((0,-.103,.097)),kind='POINT',energy=1.9,color='ffa358',size=.062)
 for i,(c,w,h,rz) in enumerate([((-2.661,2.01,1.064),.864,.505,.052),((-3.23,1.875,1.037),.547,.465,-.465)]):
  R=Euler((-.088,.037,rz)).to_matrix()
  def p(x,y,z):return V(c)+R@V((x,y,z))
  b=Batch('C0%d   /   Workstation display • live relief'%(i+4),col,.0011)
  b.box(p(0,0,0),(w,.045,h),'Anodized',R)
  b.box(p(0,-.023,0),(w-.019,.006,h-.023),'Black glass',R)
  b.rod(p(0,.071,.02),p(-.021,.071,-.248),.018,'Anodized')
  b.rod(p(-.021,.071,-.248),p(.13,.111,-.338),.021,'Alloy')
  b.box(p(.104,.112,-.326),(.252,.118,.026),'Graphite',R)
  b.box(p(w*.40,-.028,-h*.472),(.012,.003,.0035),'Green LED',R)
  if not i:
   # A tiny 3D market terminal: luminous tick bars, tiled panels, graph traces.
   b.box(p(.003,-.027,-.002),(w-.046,.003,h-.048),'LCD blue',R)
   for j in range(3):
    x=-.269+.263*j
    b.box(p(x,-.03,.161),(.248,.002,.032),'Strip blue',R)
    for k in range(14):
     z=.126-.019*k
     b.box(p(x,-.0295,z),(.248,.002,.002),'Strip blue',R)
     length=.022+RNG.random()*.082
     b.box(p(x-.118+length*.5,-.032,z+.008),(length,.002,.003),'Panel blue',R)
     b.box(p(x+.053,-.031,z+.007),(.022,.002,.009),'Green LED' if k%5==0 else 'Strip blue',R)
     b.box(p(x+.092,-.031,z+.007),(.036,.002,.004),'Panel blue',R)
   b.line([p(-.36+.024*k,-.034,.03+.028*sin(k*.63)+.021*cos(k*1.71)) for k in range(31)],.0015,'Signal',4)
   b.box(p(.0,-.031,-.168),(.782,.002,.025),'Strip blue',R)
  else:
   b.box(p(0,-.026,0),(w-.036,.003,h-.037),'LCD dark',R)
  b.publish()
def display_case(col):
 case=Batch('C06   /   Twisted vitrines • ribbed cabinet',col,.004)
 X=-4.33;Y=3.374
 for z in (.084,.448,.892,1.273,1.735,1.87):
  case.box((X,Y,z),(.968,.527,.046),'Wenge',(.008,.041,.0))
 for s in (-1,1):
  case.beam((X+s*.435-.043,Y-.24,.033),(X+s*.435+.031,Y-.24,1.928),.053,.051,'Anodized')
  case.box((X+s*.44,Y+.24,.95),(.05,.052,1.908),'Wenge')
 case.box((X-.027,Y+.255,.918),(.875,.052,1.731),'Black glass')
 # Chassis feet and a fallen door.
 case.box((X+.14,Y-.34,1.),(.94,.062,.051),'Anodized',(.0,.37,.0))
 case.publish()
 b=Batch('C07   /   Steel archive • bent doors',col,.003)
 for i,x in enumerate((-4.452,-3.872,-3.322)):
  y=4.48;h=[1.814,2.028,1.031][i]
  b.box((x,y,h*.5),(.609,.503,h),'Deep steel')
  b.box((x,y-.258,h*.5),(.556,.021,h-.103),'Shadow')
  angle=([.12,1.299,-.305][i]);M=Matrix.Rotation(angle,3,'Z')
  def door(a,t,z):return V((x+.26,y-.264,z))+M@V((a-.26,t,0))
  b.box(door(0,0,h*.5),(.542,.038,h-.071),'Deep steel' if i==1 else 'Grey polymer',M)
  for z in (.36,.874,1.418,1.88):
   if z>h:continue
   b.box((x,y-.278,z),(.512,.092,.018),'Alloy')
   b.box(door(-.197,-.029,z-.128),(.022,.039,.115),'Anodized',M)
  b.box((x-.293,y-.257,h*.53),(.022,.066,h*.971),'Alloy')
 b.beam((-4.331,4.32,2.01),(-3.552,4.52,1.954),.069,.11,'Anodized')
 b.beam((-3.395,4.208,.46),(-3.522,4.522,2.014),.047,.08,'Alloy')
 b.publish()
 boxes=Batch('C08   /   Files & equipment cases',col,.002)
 for i in range(24):
  k=i//6;x=X-.309+(i%6)*.119;y=Y+RNG.uniform(-.058,.079);z=[.115,.486,.932,1.317][k]
  h=RNG.uniform(.162,.282);thick=RNG.uniform(.039,.075)
  boxes.box((x,y,z+h/2),(thick,.212,h),RNG.choice(['Old brass','Frame','Grey polymer','Graphite','Wenge']),(.016,RNG.uniform(-.235,.172),0))
  boxes.box((x,y-.107,z+h*.8),(thick*.66,.004,.022),'Paper')
 boxes.publish()
def tripod(col):
 # Chosen by the measured plate center: x=325 px, y≈308 px.
 d=7.93;C=ray(325,308,d)
 b=Batch('C09   /   Survey tripod • telescopic legs',col)
 for j in range(3):
  t=2*pi*j/3-.12;v=V((cos(t),sin(t),0))
  top=C+v*.034
  tip=C+v*.325;tip.z=.025
  mid=top.lerp(tip,.53)
  b.rod(top,mid,.014,'Nickel');b.rod(mid,tip,.0094,'Alloy')
  b.rod(mid.lerp(top,.05),mid.lerp(tip,.057),.021,'Graphite')
  b.rod(tip,tip+V((0,0,-.024)),.018,'Rubber')
  b.rod(C+V((0,0,-.222)),top.lerp(tip,.436),.006,'Anodized')
 b.rod(C+V((0,0,-.255)),C,.018,'Deep steel')
 b.rod(C+V((0,0,-.054)),C+V((0,0,.027)),.044,'Graphite',22)
 b.rod(C+V((0,0,.027)),C+V((0,0,.056)),.033,'Alloy',20)
 b.rod(C,C+V((.20,.14,-.102)),.006,'Nickel')
 b.rod(C+V((.2,.14,-.102)),C+V((.259,.182,-.132)),.012,'Graphite')
 b.publish()
 b=Batch('C10   /   Cinema body • matte box and rails',col,.002)
 p=C+V((0,0,.102));v=V((-.4,-.915,0));R=frame_z(v)
 b.box(p,(.129,.087,.095),'Deep steel',R)
 b.box(p+V((.039,-.023,.043)),(.049,.039,.025),'Anodized',R)
 b.box(p+V((.021,.018,.093)),(.047,.06,.078),'Graphite',R)
 b.rod(p,p+v*.061,.04,'Frame',24)
 b.rod(p+v*.063,p+v*.101,.037,'Anodized',24)
 b.rod(p+v*.104,p+v*.106,.032,'Black glass',24)
 b.circle(p+v*.103,v,.034,.002,'Alloy',20,6)
 b.rod(p+V((.042,-.037,.014)),p+V((.043,-.043,.014)),.003,'Warm LED')
 b.publish()
def seats(col):
 # Bent shells are generated as curved quad grids rather than solid boxes.
 styles=[
  (-1.34,4.03,.0,.0,-.14,'Burnished chair'),(-.025,4.08,.0,.0,.031,'Burnished chair'),
  (.093,1.914,.006,.0,-1.327,'Ivory polymer'),(-.883,2.084,.03,1.537,-.014,'Burnished chair'),
  (1.61,3.21,.0,.0,-.67,'Grey polymer'),(2.107,2.863,.0,.0,.285,'Grey polymer'),
  (-1.546,1.821,.12,1.48,-.49,'Grey polymer'),(.809,1.999,.18,1.62,-.235,'Grey polymer'),
  (1.42,2.358,.0,.0,-.71,'Ivory polymer'),(1.985,-1.991,.0,.0,1.76,'Grey polymer'),
  (1.396,-2.013,.0,.0,-.18,'Grey polymer')]
 for j,(x,y,rv,w,angle,mat) in enumerate(styles):
  base=V((x,y,.018))
  R=Euler((rv,w,angle)).to_matrix()
  if w>1:base.z=.29
  def f(x,y,z):
   buckling=.205*min(1.,max(0.,z/.355)) if j==2 else 0.
   return base+R@V((x,y,z-buckling))
  shell=Batch('C2%02d   /   Bent shell'%j,col)
  frames=Batch('C3%02d   /   Tubular legs'%j,col)
  shape=[(-.242,.394),(-.217,.418),(-.168,.428),(-.097,.416),(.032,.401),(.131,.405),(.181,.429),(.197,.46),(.199,.515),(.208,.568),(.235,.628),(.265,.72),(.275,.785),(.270,.81)]
  rows=[]
  for k,(yy,zz) in enumerate(shape):
   width=.244-.041*math.exp(-((zz-.565)/.058)**2)
   if k in (0,13):width-=.026
   row=[]
   for i in range(17):
    t=i/8-1.;shift=.031*t*t
    row.append(f(t*width,yy-shift*min(1.,max(0.,(zz-.42)*15)),zz+(.021*t*t if k<6 else -.024*t*t)))
   rows.append(row)
  shell.grid(rows,mat)
  o=shell.publish()
  mod=o.modifiers.new('Bent laminate','SUBSURF');mod.levels=1;mod.render_levels=1
  mod=o.modifiers.new('Plywood thickness','SOLIDIFY');mod.thickness=.014;mod.offset=-.5
  for i in [-1,1]:
   upper=f(i*.149,0,.395)
   for t in [-1,1]:
    toe=f(i*.218,t*.226,.012)
    attachment=f(i*.151,t*.141,.373)
    frames.rod(attachment,toe,.011,'Nickel',10)
    frames.rod(toe,f(i*.218,t*.226,-.012),.014,'Rubber',8)
    frames.rod(attachment,upper,.011,'Deep steel',8)
   frames.rod(f(i*.155,.151,.371),f(i*.155,-.151,.371),.012,'Nickel',8)
   frames.rod(f(i*.146,.178,.394),f(i*.146,.205,.546),.0085,'Alloy',9)
   frames.rod(f(i*.146,.2,.522),f(i*.146,.154,.522),.012,'Old brass',10)
  for t in [-1,1]:frames.rod(f(-.15,t*.143,.39),f(.15,t*.143,.39),.012,'Nickel',10)
  back=[rows[k][0] for k in range(6,13)]+list(rows[-1])+[rows[k][-1] for k in reversed(range(6,13))]
  frames.line(back,.005,'Alloy' if mat=='Burnished chair' else 'Anodized',6)
  legs=frames.publish()
  # Seat the turned shells and their toes on the oak, not at an assumed frame height.
  first=min(min(v.co.z for v in o.data.vertices)-.005,min(v.co.z for v in legs.data.vertices))
  for part in (o,legs):
   for vert in part.data.vertices:vert.co.z-=first
   part.data.update()
def build(parent):
 col=collection('33   /   Furniture and apparatus',parent,1)
 emissive('LCD dark','18364e',.25)
 emissive('LCD blue','24688d',.38)
 emissive('Strip blue','5b9abb',.42)
 console(col);office_desk(col);display_case(col);tripod(col)
 seats(collection('34   /   Upended seating',parent,1))

