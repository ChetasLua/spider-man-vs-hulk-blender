"""The cut's storm front, park and skyline. Native geometry and a continuous procedural sky, no images."""
from math import pi,cos,sin,sqrt,exp
import random
import bpy,numpy as np
from mathutils import Vector
def obj(c,name,data):
 o=bpy.data.objects.new(name,data);c.objects.link(o);return o
def node(t,kind,label,x,y):
 n=t.nodes.new('ShaderNode'+kind);n.name=n.label=label;n.location=(x,y);return n
def shader(name):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
 if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
 out=node(t,'OutputMaterial','Surface',1120,260)
 return m,t,t.links.new,out
def math1(t,name,op,x,y,*arg):
 n=node(t,'Math',name,x,y);n.operation=op
 for j,v in enumerate(arg):
  if isinstance(v,(int,float)):n.inputs[j].default_value=v
  else:t.links.new(v,n.inputs[j])
 return n.outputs[0]
def noise(t,name,loc,scale,detail,rough,source):
 n=node(t,'TexNoise',name,*loc);n.noise_dimensions='3D'
 n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
 n.inputs['Roughness'].default_value=rough;t.links.new(source,n.inputs[0]);return n.outputs['Fac']
def ramp(t,name,loc,src,pairs):
 n=node(t,'ValToRGB',name,*loc);r=n.color_ramp;r.interpolation='EASE'
 for i,(p,c) in enumerate(pairs):
  el=r.elements[i] if i<2 else r.elements.new(p)
  el.position=p;el.color=(*c,1.)
 t.links.new(src,n.inputs[0]);return n.outputs[0]
def mix(t,name,loc,mode,f,a,b):
 n=node(t,'MixRGB',name,*loc);n.blend_type=mode
 for i,v in enumerate((f,a,b)):
  if isinstance(v,(float,tuple)):n.inputs[i].default_value=v
  else:t.links.new(v,n.inputs[i])
 return n.outputs[0]
def high_sky(c):
 # A deep, continuous sky dome. Its shader depends on elevation and prevailing weather direction,
 # not the active camera, projected coordinates, or the shot duration.
 m,t,link,out=shader('40   /   Occluded sun • autumn squall')
 coord=node(t,'NewGeometry','Sky radius',-1810,330)
 normal=node(t,'VectorMath','Spherical bearing',-1600,330);normal.operation='NORMALIZE';link(coord.outputs['Position'],normal.inputs[0])
 d=normal.outputs[0]
 stretch=node(t,'VectorMath','Distant cloud strata',-1380,10);stretch.operation='MULTIPLY'
 stretch.inputs[1].default_value=(3.15,2.04,14.61);link(d,stretch.inputs[0])
 split=node(t,'SeparateXYZ','Angular elevation',-1380,578);link(d,split.inputs[0])
 light=math1(t,'Storm gradient','MULTIPLY_ADD',-1150,532,split.outputs[0],.087,split.outputs[2])
 upper=noise(t,'Thunderhead',(-1145,171),1.53,6,.602,stretch.outputs[0])
 cirrus=noise(t,'Precipitation',(-1145,-218),5.71,5.5,.502,stretch.outputs[0])
 shift=math1(t,'Shelf undulation','MULTIPLY_ADD',-901,170,upper,.274,-.137)
 edge=math1(t,'Fine margin','MULTIPLY_ADD',-901,-168,cirrus,.081,-.0405)
 height=math1(t,'Rim height','ADD',-684,438,light,shift)
 main=math1(t,'Upper margin','ADD',-458,468,height,edge)
 clouds=ramp(t,'Thunderbank',(-207,543),main,[
  (.0,(.494,.574,.529)),(.057,(.535,.663,.621)),(.132,(.644,.718,.657)),
  (.206,(.377,.468,.448)),(.259,(.202,.303,.303)),(.31,(.147,.229,.248)),
  (.362,(.104,.194,.213)),(.417,(.061,.134,.151)),(.498,(.026,.064,.082)),(.693,(.018,.046,.069))])
 sun=node(t,'VectorMath','Sun behind overcast',-666,-215);sun.operation='DISTANCE';link(d,sun.inputs[0])
 sun.inputs[1].default_value=(-.281,.956,.135)
 corr=node(t,'VectorMath','Slant of the squall',-704,-536);corr.operation='DOT_PRODUCT';corr.inputs[1].default_value=(.235,0.,1.);link(d,corr.inputs[0])
 margin=math1(t,'Gap in the cloud','SUBTRACT',-474,-537,corr.outputs['Value'],.065)
 cross=math1(t,'Height of bright break','ABSOLUTE',-274,-522,margin)
 spread=math1(t,'Sun spread','MULTIPLY_ADD',-148,-368,sun.outputs['Value'],.162,cross)
 glow=node(t,'MapRange','Bright break',51,-453);glow.interpolation_type='SMOOTHSTEP'
 glow.inputs[1].default_value=.021;glow.inputs[2].default_value=.125
 glow.inputs[3].default_value=.927;glow.inputs[4].default_value=0.;link(spread,glow.inputs[0])
 cloud=mix(t,'Southwest edge',(115,351),'MIX',glow.outputs[0],clouds,(.925,.977,.861,1.))
 grain=math1(t,'Distant rain','MULTIPLY_ADD',-10,-245,cirrus,.441,.782)
 env=mix(t,'Soft weather',(409,321),'MULTIPLY',.73,cloud,grain)
 emit=node(t,'Emission','Cloud bank',744,301);link(env,emit.inputs[0]);link(emit.outputs[0],out.inputs[0])
 m.diffuse_color=(.354,.443,.5,1.)
 # Full sphere, inward faces. It is hidden from the workshop viewport, not the render.
 n=72;p=38;verts=[];faces=[]
 for j in range(p+1):
  phi=np.clip((float(j)/p-.5)*pi,-pi*.49997,pi*.49997)
  for i in range(n):
   q=2*pi*i/n
   verts.append((cos(q)*cos(phi)*13200.,sin(q)*cos(phi)*13200.,sin(phi)*13200.))
 for j in range(p):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n
   faces.append((a,a+n,b+n,b))
 me=bpy.data.meshes.new('Stratosphere');me.from_pydata(verts,[],faces);me.materials.append(m)
 o=obj(c,'Weather   /   high cloud and rain',me);o.hide_set(True)
 o.visible_diffuse=False;o.visible_shadow=False;o.visible_glossy=False
def district_material():
 m,t,l,out=shader('40   /   Rain light and mineral sills')
 m.diffuse_color=(.227,.299,.317,1.)
 geo=node(t,'NewGeometry','Building axes',-1632,250)
 sep=node(t,'SeparateXYZ','City grid',-1414,486);l(geo.outputs['Position'],sep.inputs[0])
 a=math1(t,'Wall intervals','ADD',-1203,613,sep.outputs['X'],sep.outputs['Y'])
 def bars(v,y,unit,ratio):
  w=math1(t,'Bay pitch '+str(unit),'MULTIPLY',-993,y,v,unit)
  f=math1(t,'Repeat '+str(unit),'FRACT',-783,y,w)
  return math1(t,'Reveal '+str(unit),'LESS_THAN',-582,y,f,ratio)
 pane=math1(t,'Glazing','MULTIPLY',-354,476,bars(a,599,.64,.694),bars(sep.outputs['Z'],379,.275,.706))
 norm=node(t,'VectorMath','Directional insolation',-1200,74);norm.operation='DOT_PRODUCT'
 norm.inputs[1].default_value=(-.69,.119,.494);l(geo.outputs['Normal'],norm.inputs[0])
 sun=math1(t,'Reflected sky','MULTIPLY_ADD',-982,69,norm.outputs['Value'],.867,1.021)
 plaster=noise(t,'Contamination',(-1200,-221),.291,4.,.631,geo.outputs['Position'])
 weather=math1(t,'Glazing brightness','MULTIPLY_ADD',-739,-193,plaster,1.065,.624)
 fog=node(t,'VertexColor','Aerial perspective',-553,-201);fog.layer_name='Daylight'
 rgb=mix(t,'Weathered cladding',(-332,-11),'MULTIPLY',.722,fog.outputs[0],weather)
 shadow=mix(t,'Lit faces',(-95,63),'MULTIPLY',.845,rgb,sun)
 windows=mix(t,'Windows',(181,288),'MULTIPLY',pane,shadow,(.48,.524,.576,1.))
 bs=node(t,'BsdfPrincipled','Daylight on stone',614,323);bs.inputs['Roughness'].default_value=.746
 bs.inputs['Specular IOR Level'].default_value=.066
 bs.inputs['Emission Strength'].default_value=.957;l(windows,bs.inputs['Emission Color']);l(windows,bs.inputs['Base Color']);l(bs.outputs[0],out.inputs[0])
 return m
class District:
 def __init__(self):
  self.v=[];self.f=[];self.col=[]
 def add(self,verts,faces,hue):
  i=len(self.v);self.v.extend(verts);self.col.extend([(*hue,1.)]*len(verts))
  self.f.extend(tuple(i+k for k in p) for p in faces)
 def box(self,x,y,z,l,w,h,hue):
  p=[(x+l*i,y+w*j,z+k*h) for k in [0.,1.] for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
  self.add(p,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],hue)
 def stand(self,x,y,z,w,h,v,hue):
  p=[(x,y,z+h)]+[(x+cos(a)*w,y+sin(a)*w,z+h*v) for a in np.arange(7)*(2*pi/7)]+[(x,y,z)]
  self.add(p,[(0,j+1,1+(j+1)%7) for j in range(7)]+[(8,1+(j+1)%7,j+1) for j in range(7)],hue)
 def finish(self,c,name,mat):
  me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
  co=me.color_attributes.new('Daylight','FLOAT_COLOR','POINT')
  co.data.foreach_set('color',np.asarray(self.col,'float32').ravel());me.materials.append(mat)
  o=obj(c,name,me);o.display_type='WIRE';o.hide_set(True)
  o.visible_diffuse=False;o.visible_shadow=False
  return o
def skyline(c):
 r=random.Random(1969);U=r.uniform;R=r.random
 mat=district_material();ground=-229.0
 palette=[(.204,.211,.221),(.157,.192,.236),(.684,.638,.562),(.248,.265,.266),(.351,.446,.474),(.512,.482,.47),(.145,.164,.173),(.661,.623,.551),(.111,.13,.143),(.244,.216,.197),(.154,.205,.245)]
 count=0
 # Building setback, spacing, vertical scale and depth subdivisions.
 for label,near,far,step,rows in [
  ('Financial district',1146,1744,21.1,17),('Masonry ridge',1752,2420,24.1,16),
  ('Uptown',2437,3488,35.5,13),('Outer islands',3508,5300,51.,11),('Horizon',5341,8951,77.,8)]:
  block=District()
  for j in range(rows):
   y0=near+(j+.42)*(far-near)/rows
   for i in range(int(-y0*.73/step),int(y0*.982/step)):
    x=i*step+U(-.14,.14)*step;y=y0+U(-.26,.26)*step
    if (x+345.)**2/344.**2+(y-1266.)**2/401.**2<1.:continue
    if R()<.089:continue
    height=(U(21,81)+82*R()**5.7)*min(1.,.92+600/y)
    if x>100:height*=.716
    if y>3320:height*=.79
    d=U(.46,.898)*step;w=U(.46,.923)*step
    light=U(.61,1.08)
    if R()<.065:light*=1.56
    if x>230:light*=.418
    rgb=np.asarray(r.choice(palette))*light
    haze=min(1.,max(.06,(y-883.)/5200.))
    color=rgb*(1.-haze)+np.array([.241,.35,.417])*haze
    sp=exp(-((x/y+.167)/.295)**2)
    beam=exp(-((y-3600.)/675.)**2)*(.12+1.03*sp)+exp(-((y-1689.)/237.)**2)*.351*sp
    color+=beam*np.array([.816,.781,.604])
    color+=np.array([.036,.044,.049])*(.25+.75*R())
    block.box(x,y,ground,d,w,height,color);count+=1
    if R()<.38:
     h=U(.127,.483)*d;block.box(x,y,ground+height,d*.72,w*.77,h,color*1.068)
     if R()<.317:block.box(x,y,ground+height+h,.92,.92,d*U(.61,1.72),color)
  block.finish(c,'City   /   '+label,mat)
 # A dark strip of park, the reservoir, avenues and a broken ring of lower stone towers.
 park=District();park.box(0,3500,ground-8.,10000.,6800.,8.,(.026,.032,.026))
 park.box(-278.,1063.,ground+.11,613.,596.,1.62,(.047,.051,.049))
 for j in range(2911):
  x=U(-854.,1200.);y=U(509.,1478.)
  if (x+353.)**2/193.**2+(y-1472.)**2/188.**2<1.:continue
  h=U(8.,35.);t=U(.71,1.87)
  park.stand(x,y,ground,h*U(.519,1.37),h,.591,np.array(r.choice([(.029,.039,.041),(.047,.039,.03),(.021,.032,.033),(.041,.052,.056)]))*t)
 for j in range(154):
  x=U(-806.,-369.);y=U(687.,1138.)
  if x/y>-.453:continue
  hue=np.array(r.choice(palette))*U(.831,1.39)
  park.box(x,y,ground,U(12.,31.),U(13.,30.),U(23.,132.),hue)
  count+=1
 park.finish(c,'City   /   hill and sycamores',mat)
 pool=District();pts=[(-353.+cos(a)*197.,1472.+sin(a)*199.,ground+1.89) for a in np.arange(69)*2*pi/69]
 pool.add(pts,[tuple(range(len(pts)))],(.299,.433,.473));pool.finish(c,'City   /   reservoir',mat)
 c['Tower count']=count
def build(c):
 high_sky(c);skyline(c)

