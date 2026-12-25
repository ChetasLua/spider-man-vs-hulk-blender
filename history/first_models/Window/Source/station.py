"""Signal desk and impact dressing visible when looking back into the three windows."""
from kit import *

def signal(col):
 emissive('Phosphor','a2e3d4',.841)
 emissive('Scope','1a4443',.36)
 emissive('Graph slate','33675e',.65)
 material('Loft dust','787675',.88,grain=('302f31',(80.,61.,49.),.001))
 material('Scraped oak','543524',.63,grain=('2c201b',(106.,12.,22.),.0019))
 stand=Batch('E01   /   Instrument cabinet • polished fascia',col,.0045)
 stand.box((2.02,-3.245,.926),(.782,1.361,.052),'Black glass')
 stand.box((2.02,-3.245,.838),(.771,1.324,.134),'Frame')
 stand.box((2.02,-3.245,.412),(.702,1.286,.802),'Anodized')
 for j in range(2):
  y=-2.942-.628*j
  for z,h in ((.263,.423),(.665,.306)):
   stand.box((1.664,y,z),(.032,.589,h),'Deep steel')
   stand.box((1.638,y,z+h*.36),(.02,.461,.015),'Bent zinc')
   stand.box((1.648,y,z-h*.213),(.018,.412,h*.42),'Black glass')
   for k in range(12):
    stand.box((1.633,y+(k-5.5)*.032,z-h*.213),(.011,.007,h*.34),'Anodized')
   stand.box((1.633,y+.201,z+h*.23),(.006,.017,.006),'Warm LED' if j else 'Green LED')
 stand.box((1.661,-3.037,.972),(.178,.486,.028),'Rubber',(.0,.003,-.047))
 for k in range(6):
  for j in range(12):stand.box((1.597+k*.0265,-2.855-j*.033,.991),(.022,.029,.0058),'Graphite')
 stand.publish()
 rig=Batch('E02   /   Counterbalanced monitor arms',col)
 for j,(c,rot,w,h) in enumerate([
   ((2.012,-2.838,1.226),(-.108,-.08,-1.74),.716,.447),
   ((1.926,-3.533,1.268),(-.134,.046,-1.348),.69,.463),
   ((2.217,-2.96,1.691),(.089,-.034,-1.566),.787,.421)]):
  R=Euler(rot).to_matrix()
  def pos(x,y,z):return V(c)+R@V((x,y,z))
  b=Batch('E0%d   /   Scope • editable trace %d'%(3+j,1+j),col,.00065)
  b.box(c,(w,.051,h),'Anodized',R)
  b.box(pos(0,-.027,0),(w-.022,.009,h-.024),'Black glass',R)
  b.box(pos(0,-.032,0),(w-.051,.004,h-.047),'Scope' if j==0 else 'LCD dark',R)
  b.box(pos(0,-.035,h*.394),(w-.066,.002,.027),'Graph slate' if j==0 else 'Strip blue',R)
  b.box(pos(-w*.376,-.039,h*.395),(.074,.001,.007),'Phosphor',R)
  b.box(pos(w*.397,-.035,-h*.458),(.011,.001,.0035),'Green LED',R)
  if j==0:
   for k in range(27):
    z=.122-.0096*k
    for slot in range(9):
     x=(slot-4)*.07
     r=.015+RNG.random()*.04
     b.box(pos(x+r*.5-.027,-.036,z),(r,.001,.0024),'Phosphor' if slot%3==0 else 'Graph slate',R)
   b.line([pos(-.313+k*.014,-.038,.06+.019*sin(k*.79)+.029*cos(k*.338)) for k in range(45)],.0016,'Phosphor',4)
  else:
   for k in range(4):
    x=(k-1.5)*.155
    b.box(pos(x,-.035,.054),(.149,.003,.152),'LCD blue',R)
    for u in range(7):
     b.box(pos(x-.018,-.038,.103-.017*u),(.025+.084*RNG.random(),.001,.003),'Panel blue',R)
    b.box(pos(x,-.035,-.103),(.149,.003,.108),'Strip blue' if k==2 else 'LCD blue',R)
  b.publish()
  foot=V((2.248,c[1]+.021,.956))
  elbow=V((2.318,c[1]-.042,c[2]-.026))
  rig.rod(foot,elbow,.018,'Anodized',12)
  rig.rod(elbow,pos(0,.073,0),.022,'Alloy',12)
  rig.rod(pos(0,.082,0),pos(0,.025,0),.063,'Rubber',12)
  rig.rod(foot,foot+V((0,0,.021)),.073,'Frame',18)
  rig.line([pos(.01,.036,-.085),elbow+V((0,.006,-.108)),foot+V((.08,.003,0)),(2.467,-3.792,.441),(2.45,-3.958,.011),(1.671,-4.071,.01)],.0047,'Cable')
 rig.publish()
 light(col,'Scope • local glow',(1.782,-2.796,1.233),(1.31,-2.201,.963),energy=1.7,size=.551,height=.35,spread=84,color='85dcff')

def scarring(col):
 # Flat chips embedded at floor level keep the actor track clear. The perimeter field has depth.
 b=Batch('E06   /   Impact score • bruised oak and bright flakes',col)
 for j in range(310):
  x=RNG.uniform(-2.477,2.28);y=RNG.uniform(-1.492,1.225)
  if abs(y+.19)<.47 and abs(x-.22)<.974 and j%4:continue
  r=RNG.uniform(.003,.027);a=RNG.uniform(0,2*pi)
  z=.00032+RNG.uniform(.0,.00075)
  n=RNG.choice([3,4,4,5])
  points=[(x+r*RNG.uniform(.62,1.1)*cos(a+2*pi*i/n),y+r*RNG.uniform(.62,1.1)*sin(a+2*pi*i/n),z) for i in range(n)]
  b.poly(points,RNG.choice(['Loft dust','Scraped oak','Bent zinc','Loft dust','Crystal fracture']))
 for j in range(19):
  x=RNG.uniform(-1.648,1.73);y=RNG.uniform(-1.32,1.216)
  l=RNG.uniform(.035,.284);w=RNG.uniform(.0015,.0065)
  b.box((x,y,.00025),(l,w,.0003),'Scraped oak',(0.,0.,RNG.uniform(-1.68,.78)))
 b.publish()
 pile=Batch('E07   /   Shale, wood, fragments of the frame',col)
 for j in range(155):
  x=RNG.uniform(-1.14,2.027);y=RNG.uniform(-2.566,-1.568)
  s=RNG.uniform(.005,.061)
  if y>-1.635:s*=.31
  if j%6:
   pile.box((x,y,s*.26),(1.13*s,.67*s,.455*s),RNG.choice(['Loft dust','Rubble','Scraped oak','Grout']),(.04,.08,RNG.random()*pi))
  else:
   pile.prism([(x,y,.001),(x+s*1.19,y+.074*s,.002),(x+.272*s,y+s*.567,.002)],(0,0,.004),'Smoked shard','Crystal fracture')
 pile.beam((-.921,-1.618,.024),(.343,-1.679,.022),.024,.033,'Deep steel')
 pile.beam((.448,-2.124,.032),(.846,-1.711,.041),.041,.025,'Wenge')
 pile.publish()

def build(root):
 col=collection('38   /   Signal suite and floor marks',root,1)
 signal(col);scarring(col)
