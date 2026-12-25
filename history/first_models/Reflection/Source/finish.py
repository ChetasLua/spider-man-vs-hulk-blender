"""Native knit, projection, shadowed diffuser and reflection shaders."""
from stage import *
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

class Material:
 def __init__(self,st):
  self.st=st;self.groups={};self.m={};self.images={}
  self.weave=tile(st.tag+'   /   Counterbias knit')
  self.reticule=tile(st.tag+'   /   Punched optical mesh',True)
 def sample(self,g,label,x,y):
  left,top,right,bottom,start,end=GATES[label]
  im=self.images.get(label)
  if not im:
   path=texpath(label);im=bpy.data.images.load(str(path),check_existing=True)
   im.name=label+'   |   Isolated color';im.source='SEQUENCE';im.colorspace_settings.name='sRGB';im.alpha_mode='STRAIGHT'
   self.images[label]=im
  uv=node(g,'ShaderNodeTexCoord','Gate • '+label,x,y)
  uv.object=self.st.sensor
  s=node(g,'ShaderNodeSeparateXYZ','Film axes',x+228,y-9)
  c=node(g,'ShaderNodeCombineXYZ','Film XZ',x+434,y-9)
  link(g,uv,'Object',s,0);link(g,s,'X',c,'X');link(g,s,'Z',c,'Y')
  offset=node(g,'ShaderNodeVectorMath','Crop origin',x+653,y);offset.operation='ADD'
  offset.inputs[1].default_value=(480.-left,bottom-201.,0.)
  scale=node(g,'ShaderNodeVectorMath','Pixel pitch',x+870,y);scale.operation='MULTIPLY'
  scale.inputs[1].default_value=(1./(right-left),1./(bottom-top),1.)
  tex=node(g,'ShaderNodeTexImage',label+' • %d pages'%(end-start+1),x+1085,y,248)
  tex.image=im;tex.interpolation='Closest';tex.extension='CLIP'
  tex.image_user.frame_start=start;tex.image_user.frame_duration=end-start+1;tex.image_user.frame_offset=0
  tex.image_user.use_cyclic=False;tex.image_user.use_auto_refresh=True
  link(g,c,0,offset,0);link(g,offset,0,scale,0);link(g,scale,0,tex,'Vector')
  return tex
 def eye_window(self,g):
  tex=node(g,'ShaderNodeTexCoord','Eye socket',-1660,-1202)
  tex.object=self.st.socket
  strip=node(g,'ShaderNodeVectorMath','Project around optical axis',-1440,-1204);strip.operation='MULTIPLY'
  strip.inputs[1].default_value=(1.,0.,1.);link(g,tex,'Object',strip,0)
  dist=node(g,'ShaderNodeVectorMath','Pupil radius',-1210,-1205);dist.operation='LENGTH';link(g,strip,0,dist,0)
  win=node(g,'ShaderNodeMapRange','Aperture • transmission',-1004,-1204)
  win.clamp=True;win.interpolation_type='SMOOTHSTEP';win.inputs[1].default_value=46.;win.inputs[2].default_value=64.
  win.inputs[3].default_value=.68;win.inputs[4].default_value=0.
  link(g,dist,'Value',win,0)
  return win
 def registered(self,passname,layer=False,mirror=False):
  idx=(passname,layer,mirror)
  if idx in self.groups:return self.groups[idx]
  label=passname+('   •   iris transfer' if layer else '')+('   •   glossy rays' if mirror else '')
  g=bpy.data.node_groups.new('FINISH   |   '+label,'ShaderNodeTree')
  g.interface.new_socket(name='Physical',in_out='INPUT',socket_type='NodeSocketShader')
  g.interface.new_socket(name='Response',in_out='OUTPUT',socket_type='NodeSocketShader')
  entry=node(g,'NodeGroupInput','Physical finish',-97,476);exit=node(g,'NodeGroupOutput','Shaded surface',1717,310)
  source=self.sample(g,passname,-1690,134)
  exposure=node(g,'ShaderNodeEmission','Linear source light',411,130)
  optical=exposure;natural=entry
  if layer:
   # C = [direct diffuser C - T * low ocular signal] + T * eye.
   # The sphere, not the diffuser, is responsible for the low-frequency iris and corneal catchlight.
   eye=self.sample(g,'A_Iris',-1690,-395)
   trans=self.eye_window(g)
   atten=node(g,'ShaderNodeVectorMath','Transmitted ocular light',-282,-395)
   atten.operation='SCALE';link(g,eye,0,atten,0);link(g,trans,0,atten,'Scale')
   veil=node(g,'ShaderNodeVectorMath','Perforation carrier',14,-113)
   veil.operation='SUBTRACT';link(g,source,0,veil,0);link(g,atten,0,veil,1);link(g,veil,0,exposure,0)
   ray=node(g,'ShaderNodeBsdfTransparent','Eye behind the grid',405,-186);link(g,trans,0,ray,0)
   optical=node(g,'ShaderNodeAddShader','Split light through diffuser',663,65);link(g,exposure,0,optical,0);link(g,ray,0,optical,1)
   tr=node(g,'ShaderNodeBsdfTransparent','Workshop aperture',115,722)
   tr.inputs[0].default_value=(.74,.898,.979,1.)
   amt=node(g,'ShaderNodeMath','Workshop transmission',126,924);amt.operation='MULTIPLY'
   amt.inputs[1].default_value=.793;link(g,trans,0,amt,0)
   natural=node(g,'ShaderNodeMixShader','Physical veil',394,517);link(g,amt,0,natural,0);link(g,entry,0,natural,1);link(g,tr,0,natural,2)
  else:link(g,source,0,exposure,0)
  geo=node(g,'ShaderNodeNewGeometry','Ray directions',-335,-876)
  dot=node(g,'ShaderNodeVectorMath','Heading',-100,-876);dot.operation='DOT_PRODUCT'
  dot.inputs[1].default_value=(0.,1. if mirror else -1.,0.);link(g,geo,'Incoming',dot,0)
  facing=node(g,'ShaderNodeMapRange','Registration cone • 1° to 5°',115,-874)
  facing.interpolation_type='SMOOTHSTEP';facing.clamp=True
  facing.inputs[1].default_value=math.cos(math.radians(5.));facing.inputs[2].default_value=math.cos(math.radians(1.))
  link(g,dot,'Value',facing,0)
  path=node(g,'ShaderNodeLightPath','Ray visibility',119,-1195)
  allow=node(g,'ShaderNodeMath','Only the calibrated view',426,-956);allow.operation='MULTIPLY'
  link(g,facing,0,allow,0);link(g,path,'Is Glossy Ray' if mirror else 'Is Camera Ray',allow,1)
  ctrl=node(g,'ShaderNodeValue','Registered exposure',654,-1074);ctrl.outputs[0].default_value=1.
  knob(ctrl.outputs[0],'default_value',self.st.stage,'Capture')
  amount=node(g,'ShaderNodeMath','Artist override',891,-966);amount.operation='MULTIPLY'
  link(g,ctrl,0,amount,0);link(g,allow,0,amount,1)
  valid=node(g,'ShaderNodeMath','Painted area only',1094,-648);valid.operation='MULTIPLY'
  link(g,source,'Alpha',valid,0);link(g,amount,0,valid,1)
  blend=node(g,'ShaderNodeMixShader','Registration / material',1431,344)
  link(g,valid,0,blend,0);link(g,natural,0,blend,1);link(g,optical,0,blend,2);link(g,blend,0,exit,0)
  self.groups[idx]=g
  return g
 def wrap(self,m,page,layer=False,mirror=False):
  nt=m.node_tree
  output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
  src=output.inputs['Surface'].links[0].from_socket
  blend=node(nt,'ShaderNodeGroup','Actor-specific color',output.location.x+93,output.location.y,235)
  blend.node_tree=self.registered(page,layer,mirror)
  nt.links.new(src,blend.inputs[0]);nt.links.new(blend.outputs[0],output.inputs['Surface'])
  output.location.x+=425
  if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
  return m
 def base(self,key,color,rough=.48,metal=.0,wet=0.,spec=.33,sss=.0):
  m=bpy.data.materials.new(self.st.tag+'   /   '+key)
  m.use_nodes=True;m.diffuse_color=rgb(color);self.m[key]=m
  nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
  bs.inputs['Base Color'].default_value=rgb(color)
  bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
  bs.inputs['Specular IOR Level'].default_value=spec;bs.inputs['Coat Weight'].default_value=wet
  bs.inputs['Coat Roughness'].default_value=max(.07,rough*.41)
  if sss:
   bs.inputs['Subsurface Weight'].default_value=sss
   bs.inputs['Subsurface Scale'].default_value=.0026
  return m,nt,bs
 def material(self,key,page,hi,lo=None,*,rough=.48,metal=.0,wet=0.,spec=.33,sss=.0,grain=1300.,relief=.00032,mode=None,layer=False,mirror=False):
  m,nt,bs=self.base(key,hi,rough,metal,wet,spec,sss)
  if lo:
   if mode in ('Knit','Grid'):
    uv=node(nt,'ShaderNodeUVMap','Surface pattern',-1222,186);uv.uv_map='Pattern'
    pitch=node(nt,'ShaderNodeVectorMath','Pattern pitch',-1001,188);pitch.operation='MULTIPLY'
    pitch.inputs[1].default_value=(146.,58.,1.) if mode=='Knit' else (99.,124.,1.)
    tex=node(nt,'ShaderNodeTexImage','Perforations' if mode=='Grid' else 'Counterbias',-758,191)
    tex.image=self.weave if mode=='Knit' else self.reticule;tex.extension='REPEAT';tex.interpolation='Linear'
    link(nt,uv,0,pitch,0);link(nt,pitch,0,tex,'Vector')
   else:
    uv=node(nt,'ShaderNodeTexCoord','Material coordinates',-1261,247)
    tex=node(nt,'ShaderNodeTexNoise','Relief',-923,263,211)
    tex.inputs['Scale'].default_value=grain;tex.inputs['Detail'].default_value=4.1;tex.inputs['Roughness'].default_value=.70
    link(nt,uv,'Object',tex,'Vector')
   ramp=node(nt,'ShaderNodeValToRGB','Shaded relief',-520,213,237)
   ramp.color_ramp.elements[0].color=rgb(lo);ramp.color_ramp.elements[1].color=rgb(hi)
   ramp.color_ramp.elements[0].position=.065 if mode else .205
   ramp.color_ramp.elements[1].position=.929 if mode else .818
   link(nt,tex,0,ramp,0);link(nt,ramp,0,bs,'Base Color')
   bump=node(nt,'ShaderNodeBump','Emboss',-465,-85)
   bump.inputs['Strength'].default_value=.42;bump.inputs['Distance'].default_value=relief
   link(nt,tex,0,bump,'Height');link(nt,bump,0,bs,'Normal')
  if mode=='Grid':
   link(nt,ramp,0,bs,'Emission Color');bs.inputs['Emission Strength'].default_value=.115
  if mode=='Knit':bs.inputs['Sheen Weight'].default_value=.084
  if page:self.wrap(m,page,layer,mirror)
  return m
 def cowl(self):
  sh=self.st.shot;page='A_Cowl' if sh==67 else 'B_Cowl'
  lens='A_Diffuser' if sh==67 else 'B_Cowl'
  self.material('Scarlet knit',page,'9f1527','410c16',mode='Knit',relief=.000187,spec=.24)
  self.material('Black pewter',page,'2b343c','0b0c10',rough=.39,metal=.4,grain=1731.,relief=.000096)
  self.material('Rail',page,'17252e','0c1016',rough=.361,metal=.51,wet=.167,grain=2973.,relief=.000054)
  self.material('Groove',page,'04070b',rough=.503,metal=.04)
  self.material('Diffuser',lens,'bbd7e4','243749',mode='Grid',rough=.284,metal=.16,wet=.24,relief=.000072)
  if sh==67:self.material('Revealing mesh',lens,'accad7','315263',mode='Grid',rough=.285,metal=.15,wet=.29,relief=.000076,layer=True)
 def grip(self):
  palm='A_Pressure' if self.st.shot==67 else 'B_Palm'
  self.material('Palm',palm,'56644b','213126',rough=.537,sss=.031,grain=457.,relief=.00042)
  self.material('Crease',palm,'454c31','202f21',rough=.63,grain=451.,relief=.00018)
  self.material('Pressure vein',palm,'546044','263b30',rough=.514,sss=.031,grain=377.,relief=.00043)
  if self.st.shot==69:
   self.material('Glove','B_Cowl','961528','3c0810',rough=.565,grain=1562.,relief=.00021)
   self.material('Palm seam','B_Cowl','16191c',rough=.38,metal=.43,wet=.16)
 def mirror(self):
  m=bpy.data.materials.new('69   /   Silver • true ray mirror');m.use_nodes=True
  m.diffuse_color=rgb('586872');nt=m.node_tree;nt.nodes.clear()
  bs=node(nt,'ShaderNodeBsdfAnisotropic','Planar silver • real reflection',-60,260)
  bs.inputs['Color'].default_value=(1.,1.,1.,1.);bs.inputs['Roughness'].default_value=0.
  out=node(nt,'ShaderNodeOutputMaterial','Mirror only',267,260);link(nt,bs,0,out,'Surface');self.m['Mirror']=m
  self.material('Chipped plaster','B_Stone','c6b49c','605c4e',rough=.86,grain=48.,relief=.0052)
  self.material('Grout','B_Stone','817469','373434',rough=.893,grain=144.,relief=.0036)
  self.material('Masonry','B_Stone','873e2e','45322b',rough=.72,grain=56.,relief=.005)
  self.material('Exposed steel','B_Stone','564741','282429',rough=.48,metal=.73,grain=135.,relief=.00074)
  self.material('Window bronze','B_Stone','787963','272d2b',rough=.317,metal=.67,grain=330.,relief=.00046)
  self.material('Cold building','B_Return','7d94a7','313f48',rough=.686,grain=12.5,relief=.0026,mirror=True)
  self.material('Rib','B_Return','89a8bc','213142',rough=.386,metal=.628,grain=34.,relief=.0017,mirror=True)
  self.material('Cracked edge','B_Return','a5d2ec','3d586a',rough=.165,metal=.514,wet=.263,grain=167.,relief=.00019)
 def globe(self):
  eye='A_Iris'
  self.material('Sclera',eye,'cdb9ae','986b61',rough=.325,wet=.13,sss=.048,grain=498.,relief=.000083)
  self.material('Iris • dark',eye,'4e2c1b','180f0a',rough=.394,wet=.055,grain=3178.,relief=.000015,spec=.135)
  self.material('Iris • amber',eye,'754325','321d11',rough=.386,wet=.051,grain=3203.,relief=.000017,spec=.139)
  self.material('Iris • olive',eye,'56432e','262018',rough=.396,wet=.053,grain=3154.,relief=.000016,spec=.130)
  self.material('Limbal ring',eye,'160f0e',rough=.345,wet=.052,spec=.124)
  self.material('Pupil',eye,'020304',rough=.267,wet=.14,spec=.209)
  self.material('Catchlight',eye,'ebf8ff',rough=.146,wet=.71)
  self.material('Eye shield',eye,'885c50','5b362c',rough=.553,grain=473.,relief=.000086,sss=.095)
  self.material('Fold',eye,'75463a','301c17',rough=.637,grain=946.,relief=.00012,sss=.031)
  self.material('Gasket',eye,'161a1d','08090d',rough=.524,grain=788.,relief=.00013)
  self.material('Eyebrow',eye,'4b2a1c','1f150e',rough=.58,grain=1213.,relief=.0001)
  self.material('Duct',eye,'955454','522827',rough=.399,wet=.22,grain=811.,relief=.00012)
  self.material('Lash',eye,'231614',rough=.506)
 def __getitem__(self,name):return self.m[name]
