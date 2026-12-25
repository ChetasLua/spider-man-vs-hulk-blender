"""Small native architectural mesh toolkit for the Window unit. Blender 4.5 LTS."""
import os,sys,bpy,math,random
from pathlib import Path
from mathutils import Vector,Matrix,Euler,Quaternion
from math import pi,sin,cos,atan2,sqrt,radians
V=Vector
RNG=random.Random(854171)
F=960*32/36
Y0=-5.21
Z0=1.918
BACK=5.18
XW=2.625
DEPTH=BACK-Y0
def xy(x,d):return (x-480.)*d/F
def hz(y,d):return Z0+(201.-y)*d/F
def ray(x,y,d):return V((xy(x,d),d+Y0,hz(y,d)))
def ceil_height(y):return 3.34+.122*(BACK-y)
def edge_front(x):return XW*F/(x-480.)+Y0
def srgb(h):
 if not isinstance(h,str):return (*h,1.) if len(h)==3 else h
 c=[int(h[x:x+2],16)/255 for x in [0,2,4]]
 return tuple(a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4 for a in c)+(1.,)
def collection(name,parent=None,tag=None):
 c=bpy.data.collections.new(name)
 (parent if parent is not None else bpy.context.scene.collection).children.link(c)
 if tag:c.color_tag='COLOR_%02d'%tag
 return c
def object_(name,data,c):
 o=bpy.data.objects.new(name,data);c.objects.link(o);return o
def aim(ob,point):ob.rotation_euler=(V(point)-ob.location).to_track_quat('-Z','Y').to_euler()
def node(nt,kind,name,x,y):
 a=nt.nodes.new(kind);a.name=a.label=name;a.location=(x,y);return a
def wire(nt,a,source,b,target):nt.links.new(a.outputs[source],b.inputs[target])
def rgbmix(a,b,q):
 return tuple(av*(1-q)+bv*q for av,bv in zip(a,b))
LIB={}
def material(key,color,rough=.5,metal=0.,spec=.33,*,grain=None,emit=None,coat=0.,transmission=0.):
 m=bpy.data.materials.new('P03   •   '+key);m.use_nodes=True;m.diffuse_color=srgb(color)
 if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
 nt=m.node_tree;p=nt.nodes['Principled BSDF'];p.location=(220,220)
 nt.nodes['Material Output'].location=(555,220)
 p.inputs['Base Color'].default_value=srgb(color);p.inputs['Roughness'].default_value=rough
 p.inputs['Metallic'].default_value=metal;p.inputs['Specular IOR Level'].default_value=spec
 p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.24
 if transmission:p.inputs['Transmission Weight'].default_value=transmission
 if emit:
  p.inputs['Emission Color'].default_value=srgb(emit[0])
  p.inputs['Emission Strength'].default_value=emit[1]
 if grain:
  alt,scale,bump=grain
  geo=node(nt,'ShaderNodeNewGeometry','Material datum',-1100,210)
  v=node(nt,'ShaderNodeVectorMath','Grain pitch',-898,210);v.operation='MULTIPLY';v.inputs[1].default_value=scale
  wire(nt,geo,'Position',v,0)
  n=node(nt,'ShaderNodeTexNoise','Patina',-652,210);n.inputs['Scale'].default_value=1.;n.inputs['Detail'].default_value=3.1;n.inputs['Roughness'].default_value=.68
  wire(nt,v,0,n,'Vector')
  r=node(nt,'ShaderNodeValToRGB','Color variation',-393,220)
  r.color_ramp.elements[0].color=srgb(alt);r.color_ramp.elements[0].position=.19
  r.color_ramp.elements[1].color=srgb(color);r.color_ramp.elements[1].position=.82
  wire(nt,n,0,r,0);wire(nt,r,0,p,'Base Color')
  if bump:
   q=node(nt,'ShaderNodeBump','Fine relief',-75,-113)
   q.inputs['Strength'].default_value=.23;q.inputs['Distance'].default_value=bump
   wire(nt,n,0,q,'Height');wire(nt,q,0,p,'Normal')
 LIB[key]=m
 return m
def emissive(key,color,power):
 m=material(key,color)
 nt=m.node_tree;nt.nodes.remove(nt.nodes.get('Principled BSDF'))
 e=node(nt,'ShaderNodeEmission','Luminous finish',45,200);e.inputs[0].default_value=srgb(color);e.inputs[1].default_value=power
 wire(nt,e,0,nt.nodes['Material Output'],0)
 return m
def sheet(key,tint,amount=.14,rough=.16,metal=.48):
 # Smooth thin glass with real specular reflections and a neutral single-pass ray path.
 m=material(key,tint,rough,metal,.55,coat=.19)
 nt=m.node_tree;p=nt.nodes['Principled BSDF'];out=nt.nodes['Material Output'];out.location=(802,175)
 trans=node(nt,'ShaderNodeBsdfTransparent','Thin pane',20,-22)
 trans.inputs[0].default_value=(.958,.986,.994,1.)
 mix=node(nt,'ShaderNodeMixShader','Tinted reflection',525,155)
 f=node(nt,'ShaderNodeFresnel','Grazing angle',-466,-155)
 r=node(nt,'ShaderNodeMapRange','Silvering',-202,-166)
 r.inputs[3].default_value=amount;r.inputs[4].default_value=min(.98,amount+.48)
 wire(nt,f,0,r,0);wire(nt,r,0,mix,0);wire(nt,trans,0,mix,1);wire(nt,p,0,mix,2);wire(nt,mix,0,out,0)
 return m
def light(col,name,loc,target=None,kind='AREA',energy=50.,color='fff5ed',size=1.,height=None,spot=50,spread=None):
 d=bpy.data.lights.new('P03 • '+name,kind);o=object_(d.name,d,col);o.location=V(loc)
 d.color=srgb(color)[:3];d.energy=energy
 if kind=='AREA':
  d.shape='RECTANGLE' if height is not None else 'DISK';d.size=size
  if height is not None:d.size_y=height
  if spread is not None:d.spread=radians(spread)
 else:
  d.shadow_soft_size=size
  if kind=='SPOT':d.spot_size=radians(spot);d.spot_blend=.71
 if target is not None:aim(o,target)
 return o
def frame_z(direction):
 return V(direction).normalized().to_track_quat('Z','Y').to_matrix()
class Batch:
 """One editable named part per batch, with per-face material assignment."""
 def __init__(self,label,col,bevel=0.,parent=None):
  self.name=label;self.col=col;self.v=[];self.f=[];self.m=[];self.smooth=[];self.bevel=bevel;self.parent=parent
 def face(self,ids,material,smooth=False):
  self.f.append(ids);self.m.append(material);self.smooth.append(smooth)
 def poly(self,verts,material,rev=False,smooth=False):
  n=len(self.v);self.v.extend(verts)
  ids=list(range(n,n+len(verts)));self.face(ids[::-1] if rev else ids,material,smooth)
 def raw(self,v,f,mat,smooth=False):
  n=len(self.v);self.v.extend(v)
  for row in f:self.face([n+i for i in row],mat,smooth)
 def box(self,c,dim,mat,R=None):
  if isinstance(R,(tuple,list)):R=Euler(R).to_matrix()
  c=V(c);x,y,z=[s*.5 for s in dim]
  corners=((-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z))
  v=[c+(R@V(p) if R is not None else V(p)) for p in corners]
  self.raw(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
 def beam(self,a,b,w,d,mat,roll=0.):
  a=V(a);b=V(b);axis=b-a
  if axis.length<.000001:return
  R=frame_z(axis)
  if roll:R=R@Matrix.Rotation(roll,3,'Z')
  self.box((a+b)*.5,(w,d,axis.length),mat,R)
 def rod(self,a,b,r,mat,n=12,r2=None,caps=True,smooth=True):
  a=V(a);b=V(b);axis=b-a
  if axis.length<.000001:return
  R=frame_z(axis);U=R.col[0].copy();W=R.col[1].copy();r2=r if r2 is None else r2
  normals=[U*cos(2*pi*i/n)+W*sin(2*pi*i/n) for i in range(n)]
  start=len(self.v);self.v.extend([a+k*r for k in normals]);self.v.extend([b+k*r2 for k in normals])
  for i in range(n):
   u=start+i;v=start+(i+1)%n;self.face([u,v,v+n,u+n],mat,smooth)
  if caps:
   self.face(list(range(start+n-1,start-1,-1)),mat);self.face(list(range(start+n,start+n+n)),mat)
 def line(self,points,r,mat,n=7): 
  for a,b in zip(points,points[1:]):self.rod(a,b,r,mat,n,caps=False)
 def circle(self,c,normal,r,wire_radius,mat,n=32,k=7):
  R=frame_z(normal);p=V(c)
  points=[p+R@V((r*cos(2*pi*j/n),r*sin(2*pi*j/n),0)) for j in range(n+1)]
  self.line(points,wire_radius,mat,k)
 def ball(self,c,rad,mat,segments=16,rings=12):
  c=V(c)
  if isinstance(rad,(int,float)):rad=(rad,rad,rad)
  south=len(self.v);self.v.append(c-V((0,0,rad[2])));n=south+1
  for j in range(1,rings):
   v=pi*(j/rings-.5)
   for k in range(segments):
    u=2*pi*k/segments
    self.v.append((c[0]+rad[0]*cos(u)*cos(v),c[1]+rad[1]*sin(u)*cos(v),c[2]+rad[2]*sin(v)))
  north=len(self.v);self.v.append(c+V((0,0,rad[2])))
  for k in range(segments):
   a=n+k;b=n+(k+1)%segments
   self.face([south,b,a],mat,True)
   for j in range(rings-2):
    self.face([a,b,b+segments,a+segments],mat,True)
    a+=segments;b+=segments
   self.face([a,b,north],mat,True)
 def prism(self,points,offset,mat,edge=None):
  count=len(points);a=len(self.v);self.v.extend(points);self.v.extend([V(p)+V(offset) for p in points])
  self.face([a+j for j in range(count-1,-1,-1)],mat)
  self.face([a+count+j for j in range(count)],mat)
  for j in range(count):
   u=a+j;v=a+(j+1)%count;self.face([u,v,v+count,u+count],edge or mat)
 def grid(self,rows,mat,smooth=True,flip=False):
  n=len(self.v);cols=len(rows[0])
  for row in rows:self.v.extend(row)
  for j in range(len(rows)-1):
   for i in range(cols-1):
    a=n+j*cols+i;face=[a,a+1,a+cols+1,a+cols]
    self.face(face[::-1] if flip else face,mat,smooth)
 def publish(self):
  if not self.v:return None
  m=bpy.data.meshes.new(self.name)
  m.from_pydata(self.v,[],self.f)
  keys=list(dict.fromkeys(self.m));lookup={k:i for i,k in enumerate(keys)}
  for key in keys:m.materials.append(LIB[key] if isinstance(key,str) else key)
  m.polygons.foreach_set('material_index',[lookup[q] for q in self.m])
  m.polygons.foreach_set('use_smooth',self.smooth)
  m.update()
  o=object_(self.name,m,self.col)
  if self.parent:o.parent=self.parent
  if self.bevel:
   md=o.modifiers.new('Edge highlights','BEVEL');md.width=self.bevel;md.segments=2;md.limit_method='ANGLE';md.angle_limit=radians(34);md.harden_normals=True
   normal=o.modifiers.new('Area weighted normals','WEIGHTED_NORMAL');normal.keep_sharp=True
  return o
def palette():
 material('Weathered plaster','b6b7b5',.88,grain=('73756d',(4.2,4.2,3.8),.008))
 material('Ceiling','a9a59c',.82,grain=('8a827b',(4.2,3.2,5.4),.002))
 material('Marble','a2a29c',.46,grain=('6b6c68',(2.,3.2,3.7),.0015))
 material('Rubble','c6b9a0',.8,grain=('7d776d',(31,38,42),.005))
 material('Brick','5c4235',.84,grain=('2f2623',(16.,19.,9.),.012))
 material('Grout','544b41',.78)
 material('Walnut ribs','583d33',.39,grain=('2a211b',(75.,9.,1.2),.0032),coat=.18)
 material('Wenge','3f291e',.36,grain=('110d0a',(3.,28.,37.),.003),coat=.28)
 material('Oak floor','804d2d',.36,grain=('382318',(24.,1.3,6.),.0027),coat=.21)
 material('Oak dark','63381e',.33,grain=('24140b',(23.,1.2,3.),.003),coat=.28)
 material('Oak pale','996542',.4,grain=('462616',(19.,1.08,5.),.002),coat=.24)
 material('Lamp gold','c98649',.26,.74,spec=.58)
 material('Old brass','b5824c',.34,.63,grain=('5f4432',(45.,26.,58.),.0018))
 material('Frame','251d18',.29,.46,coat=.24)
 material('Anodized','272a2d',.28,.63,coat=.24)
 material('Deep steel','0f151b',.32,.52)
 material('Alloy','9ba9b2',.30,.79,spec=.55)
 material('Nickel','d4d5ce',.175,.86,spec=.52)
 material('Grey polymer','737370',.46)
 material('Bent zinc','484d51',.392,.72,spec=.46,grain=('23282b',(25.,18.,84.),.0008))
 material('Burnished chair','231d1d',.571,spec=.207,grain=('0d0c0c',(65.,82.,78.),.00074),coat=.053)
 material('Ivory polymer','eee1cc',.34,grain=('b3a698',(28.,23.,14.),.0004))
 material('Graphite','181617',.41)
 material('Rubber','171c1d',.59)
 material('Shadow','090907',.89,spec=.09)
 material('Cable','191e1f',.4)
 material('Black glass','171c21',.145,.37,.51,coat=.4)
 material('Dark leather','3c2b27',.48,grain=('160f10',(98,96,87),.001),coat=.2)
 material('Paper','d1c3a8',.76)
 material('Manila','91704c',.64)
 material('Gas discharge','798586',.63,emit=('d3e9e6',.38))
 material('Flame amber','b1512c',.42,emit=('ffba69',1.1))
 material('Crystal fracture','b2d0d8',.135,.56,.64,coat=.34,emit=('8ecde2',.02))
 sheet('Partition glass','446276',.091,.103,.395)
 sheet('Clear glass','8eb2be',.064,.1)
 sheet('Smoked shard','aec4cb',.35,.147)
 emissive('Cold horizon','e6fffa',5.7)
 emissive('Pearl facade','e5eee7',4.2)
 emissive('Cloud facade','c3dcde',3.25)
 emissive('Filament','ffd490',9.)
 emissive('Warm glass','ffb35c',3.6)
 m=material('Tipped lamp fabric','db9351',.81,spec=.21,grain=('ad6132',(270.,223.,545.),.00048),emit=('ff8633',1.59))
 nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
 falloff=node(nt,'ShaderNodeLayerWeight','Shade curvature',-391,-398)
 strength=node(nt,'ShaderNodeMapRange','Lamp core',-156,-466)
 strength.inputs[3].default_value=2.18;strength.inputs[4].default_value=.893
 wire(nt,falloff,'Facing',strength,0);wire(nt,strength,0,p,'Emission Strength')
 emissive('Tipped lamp liner','ffc562',4.9)
 emissive('Shade seam','ffd084',1.85)
 emissive('Panel blue','9fd1e9',.59)
 emissive('Signal','b0faff',4.)
 emissive('Green LED','64f2bb',1.7)
 emissive('Warm LED','ff6f23',2.1)

