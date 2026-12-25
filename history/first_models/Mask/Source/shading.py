"""Blender-native woven suit, punched diffusers, ceramic shutters and frame-registered RGB paint.
Runs in Blender, not in system Python."""
import os,math
import numpy as np
import bpy
def rgb(h):
 c=[int(h[i:i+2],16)/255. for i in (0,2,4)]
 return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1.,)
def node(nt,kind,title,x,y,width=180):
 a=nt.nodes.new(kind);a.name=a.label=title;a.location=(x,y);a.width=width
 return a
def tile(name,lens=False):
 # Fabrication masks. The image datablocks are generated from the same periodic functions as the bump.
 n=192
 y,x=(np.mgrid[0:n,0:n]+.5)/n
 def wrap(t):return ((t+.5)%1.)-.5
 if lens:
  p=((wrap(x)*2.32)**2+(wrap(y)*2.75)**2)**.5
  q=np.clip((p-.46)/.29,0.,1.)
  z=q*q*(3-2*q)*.74+.15+.1*np.exp(-((p-.77)/.1)**2)
 else:
  # Soft channels around a diamond knit, with a fine biased filament pass.
  u=wrap(x+y);v=wrap(x-y)
  def cell(a,b):
   x=np.abs(wrap(a));y=np.abs(wrap(b))*math.sqrt(3)
   return np.maximum(x,.5*x+.5*math.sqrt(3.)*y)
  field=2*np.minimum(cell(x,y),cell(x-.5,y-.5))
  edge=np.clip((field-.77)/.21,0.,1.)
  interlace=.035*np.cos(12*math.pi*(x+y))+.033*np.cos(14*math.pi*(x-y))
  z=.92-.39*edge*edge*(3-2*edge)-.13*(u*u+v*v)+interlace
 im=bpy.data.images.new(name,width=n,height=n,alpha=False,float_buffer=False)
 im.colorspace_settings.name='Non-Color'
 im.pixels.foreach_set(np.stack([z,z,z,np.ones_like(z)],axis=-1).astype('float32').ravel())
 im.update();im.pack()
 return im
def link(nt,a,out,b,inp):nt.links.new(a.outputs[out],b.inputs[inp])
def calibration_group(root):
 # Near the registered principal ray the source finish takes over. At a deliberate inspection
 # angle the complete sculpt and woven PBR materials are automatically revealed.
 g=bpy.data.node_groups.new('FINISH  |  Calibration & orbit','ShaderNodeTree')
 g.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
 g.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
 inp=node(g,'NodeGroupInput','Physical surface',0,185)
 out=node(g,'NodeGroupOutput','Calibrated response',1410,75)
 uv=node(g,'ShaderNodeUVMap','Sensor UV',-400,-150)
 uv.uv_map='Sensor'
 tex=node(g,'ShaderNodeTexImage','26 isolated actor color pages',-145,-130,230)
 im=bpy.data.images.load(os.path.join(root,'Paint','Colour.0001.png'),check_existing=True)
 im.source='SEQUENCE';im.colorspace_settings.name='sRGB'
 tex.image=im;tex.interpolation='Closest';tex.extension='EXTEND'
 tex.image_user.frame_start=1959;tex.image_user.frame_duration=26;tex.image_user.frame_offset=0;tex.image_user.use_auto_refresh=True;tex.image_user.use_cyclic=False
 link(g,uv,'UV',tex,'Vector')
 surf=node(g,'ShaderNodeEmission','Source RGB • linear',403,-107)
 link(g,tex,'Color',surf,'Color')
 geo=node(g,'ShaderNodeNewGeometry','Shading vectors',-512,-550)
 a=node(g,'ShaderNodeVectorMath','Capture ray',-260,-550);a.operation='NORMALIZE';link(g,geo,'Position',a,0)
 b=node(g,'ShaderNodeVectorMath','Heading agreement',-36,-550);b.operation='DOT_PRODUCT';link(g,a,0,b,0);link(g,geo,'Incoming',b,1)
 proj=node(g,'ShaderNodeMapRange','Orbit falloff  3° → 22°',180,-540)
 proj.interpolation_type='SMOOTHSTEP';proj.clamp=True
 proj.inputs[1].default_value=-math.cos(math.radians(22));proj.inputs[2].default_value=-math.cos(math.radians(3))
 link(g,b,'Value',proj,0)
 value=node(g,'ShaderNodeValue','Reference finish',438,-385);value.outputs[0].default_value=1.
 mul=node(g,'ShaderNodeMath','Calibrated amount',664,-418);mul.operation='MULTIPLY'
 link(g,value,0,mul,0);link(g,proj,0,mul,1)
 path=node(g,'ShaderNodeLightPath','Eye rays only',444,-744)
 fac=node(g,'ShaderNodeMath','Keep bounce light physical',866,-358);fac.operation='MULTIPLY'
 link(g,mul,0,fac,0);link(g,path,'Is Camera Ray',fac,1)
 mix=node(g,'ShaderNodeMixShader','Paint / physical',1120,68)
 link(g,fac,0,mix,0);link(g,inp,0,mix,1);link(g,surf,0,mix,2);link(g,mix,0,out,0)
 return g
def materials(root):
 group=calibration_group(root)
 weave=tile('Fabric  /  double bias');mesh=tile('Optics  /  perforation relief',True)
 result={}
 table={
 'Suit':('Cowl   •   oxblood bias knit','931429','490B15',.52,.0),
 'Torso':('Torso   •   oxblood bias knit','931429','490B15',.54,.0),
 'Mesh lens':('Lens   •   diffusing microgrid','BDC6C7','27343B',.285,.13),
 'Bezel':('Bezel   •   brushed graphite','182430',None,.36,.42),
 'Gasket':('Gasket   •   elastomer','050C11',None,.56,.04),
 'Web':('Emboss   •   black pewter','30343D',None,.42,.48)
 }
 for k,(label,hi,lo,rough,metal) in table.items():
  m=bpy.data.materials.new(label);m.diffuse_color=rgb(hi);m.use_nodes=True
  if hasattr(m.cycles,"emission_sampling"):m.cycles.emission_sampling="NONE"
  nt=m.node_tree;nt.nodes.clear();result[k]=m
  out=node(nt,'ShaderNodeOutputMaterial','Material',685,282)
  grp=node(nt,'ShaderNodeGroup','Finish • automatic orbit',412,282,214);grp.node_tree=group
  bs=node(nt,'ShaderNodeBsdfPrincipled','Physical / '+k,55,278,258)
  bs.inputs['Base Color'].default_value=rgb(hi)
  bs.inputs['Metallic'].default_value=metal
  bs.inputs['Roughness'].default_value=rough
  bs.inputs['Specular IOR Level'].default_value=.19 if k in ('Suit','Torso') else .38
  if k in ('Suit','Torso'):
   bs.inputs['Sheen Weight'].default_value=.046;bs.inputs['Sheen Roughness'].default_value=.72
  if k=='Mesh lens':
   bs.inputs['Coat Weight'].default_value=.23;bs.inputs['Coat Roughness'].default_value=.21
  link(nt,bs,0,grp,0);link(nt,grp,0,out,0)
  if lo:
   uv=node(nt,'ShaderNodeUVMap','Pattern UV',-1090,246);uv.uv_map='Pattern'
   rep=node(nt,'ShaderNodeVectorMath','Pitch',-868,246);rep.operation='MULTIPLY'
   rep.inputs[1].default_value={'Suit':(140,58,1),'Torso':(197,72,1),'Mesh lens':(95,117,1)}[k]
   link(nt,uv,0,rep,0)
   tex=node(nt,'ShaderNodeTexImage','Microtexture',-628,246,183)
   tex.image=mesh if k=='Mesh lens' else weave
   tex.interpolation='Linear';tex.extension='REPEAT';link(nt,rep,0,tex,0)
   ramp=node(nt,'ShaderNodeValToRGB','Substrate and ridge',-380,263,230)
   ramp.color_ramp.elements[0].color=rgb(lo);ramp.color_ramp.elements[1].color=rgb(hi)
   ramp.color_ramp.elements[0].position=.04;ramp.color_ramp.elements[1].position=.965
   link(nt,tex,0,ramp,0);link(nt,ramp,0,bs,'Base Color')
   if k=='Mesh lens':
    link(nt,ramp,0,bs,'Emission Color');bs.inputs['Emission Strength'].default_value=.047
   bump=node(nt,'ShaderNodeBump','Woven relief',-322,-62,178)
   bump.inputs['Strength'].default_value=.35 if k=='Mesh lens' else .45
   bump.inputs['Distance'].default_value=.000065 if k=='Mesh lens' else .00021
   link(nt,tex,0,bump,'Height');link(nt,bump,0,bs,'Normal')
 return result
def clay():
 m=bpy.data.materials.new('Study   •   kaolin')
 m.use_nodes=True;m.use_fake_user=True
 m.diffuse_color=rgb('B7B6B0');p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=rgb('B7B6B0');p.inputs['Roughness'].default_value=.6
 return m

