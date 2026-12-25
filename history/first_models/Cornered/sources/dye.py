"""Small stationary surface measurements; no screen coordinate, movie or emission input.
The undeformed rest vector carries the perforations as the limb bends."""
from pathlib import Path
import numpy as np,bpy
HERE=Path(__file__).resolve().parent
MAP=np.load(HERE/'fibres.npz')
def create(label,channel):
 img=MAP[channel].astype('float32')/255.;h,w=img.shape
 im=bpy.data.images.new(label,width=w,height=h,alpha=False,float_buffer=False)
 im.colorspace_settings.name='Non-Color'
 im.pixels.foreach_set(np.stack([img,img,img,np.ones_like(img)],axis=-1).astype('float32').ravel())
 im.update();im.pack()
 return im
def dial(parent,n,value,description):
 parent[n]=value
 parent.id_properties_ui(n).update(min=0.,max=1.,soft_min=0.,soft_max=1.,description=description)
def control(socket,parent,name):
 d=socket.driver_add('default_value').driver;d.type='AVERAGE'
 v=d.variables.new();v.name='strength';v.type='SINGLE_PROP';v.targets[0].id=parent
 v.targets[0].data_path='["'+name+'"]'
def install(actors):
 images={k:create('TEXTILE   /   '+label,k) for k,label in [
  ('red','Scarlet links • 98 px'),('blue','Armour checks • 138 px'),('green','Dermal channels • 224 px')]}
 ctl=bpy.data.objects.new('LOOK   /   Physical finish',None);actors.objects.link(ctl)
 ctl.empty_display_type='PLAIN_AXES';ctl.empty_display_size=.064;ctl.location=(.0,.82,.0)
 dial(ctl,'Dye',.598,'Introduce chroma sampled on the isolated sleeve, chest and palm swatches. Zero restores procedural pigment.')
 dial(ctl,'Surface',.727,'Physical amplitude of the additional static woven and skin detail. Zero removes the extra tile contribution.')
 ctl['Reference']='2814 • red / blue sleeve and sternum   |   3348 • palm'
 for m in list(bpy.data.materials):
  if not m.use_nodes:continue
  is_skin=any(k in m.name for k in ('Moss • body','Tension • raised veins','Keratin'))
  is_suit='Tailored suit' in m.name
  is_red='Crimson' in m.name
  if not (is_suit or is_skin or is_red):continue
  tree=m.node_tree;lk=tree.links.new;bs=tree.nodes.get('Principled BSDF')
  base=bs.inputs['Base Color'];nor=bs.inputs['Normal']
  if not base.links:continue
  old=base.links[0].from_socket;old_n=nor.links[0].from_socket if nor.links else None
  def node(kind,label,x,y):
   n=tree.nodes.new('ShaderNode'+kind);n.name=n.label=label;n.location=(x,y);return n
  def make(name,kind):
   y={'red':-720.,'blue':-1160.,'green':-816.}[kind]
   uv=node('Attribute','Unbent '+kind,-1363,y);uv.attribute_name='sculpt_coords'
   angle=node('VectorRotate','Bias • '+kind,-1122,y);angle.rotation_type='EULER_XYZ'
   angle.inputs['Rotation'].default_value={'red':(.143,.024,.056),'blue':(-.22,.327,.128),'green':(.327,.441,.712)}[kind]
   lk(uv.outputs['Vector'],angle.inputs['Vector'])
   pitch=node('VectorMath','Thread count • '+kind,-893,y);pitch.operation='MULTIPLY'
   pitch.inputs[1].default_value=({'red':23.9,'blue':15.17,'green':32.15}[kind],)*3
   lk(angle.outputs[0],pitch.inputs[0])
   tex=node('TexImage',name,-612,y);tex.image=images[kind];tex.interpolation='Linear'
   tex.projection='BOX';tex.projection_blend=.22;tex.extension='REPEAT'
   lk(pitch.outputs[0],tex.inputs['Vector'])
   return tex.outputs[0]
  def combine(label,v1,v2,fac,op,x,y):
   n=node('MixRGB',label,x,y);n.blend_type=op
   for i,v in enumerate([fac,v1,v2]):
    if isinstance(v,str):control(n.inputs[i],ctl,v)
    elif isinstance(v,(float,tuple)):n.inputs[i].default_value=v
    else:lk(v,n.inputs[i])
   return n.outputs[0]
  # The two tints adapt measured channel ratios rather than retaining film exposure.
  def dye(k):
   raw=MAP[k+'_dye'].astype('float64')
   if k=='blue':raw=.69*raw+.31*MAP['wear_dye']
   normalized=raw/raw.max()
   target=np.array({'red':[1.,.157,.225],'blue':[.205,.618,1.],'green':[.774,1.,.707]}[k])
   level=np.array({'red':[.93,.757,.845],'blue':[.812,1.363,1.586],'green':[.697,.77,.753]}[k])
   result=level*np.clip((normalized/target)**.27,.876,1.13)
   return tuple(result)+(1.,)
  if is_skin:
   signal=make('Grip • dermal strata','green');ink=dye('green')
  else:
   signal=make('Chest • linked knit','red');ink=dye('red')
  if is_suit:
   red=node('Attribute','Dye boundary',-356,-749.);red.attribute_name='tone'
   other=make('Underarm • ribbed weave','blue')
   signal=combine('Panel fabrics',other,signal,red.outputs['Fac'],'MIX',-109,-971)
   ink=combine('Dye variants',dye('blue'),ink,red.outputs['Fac'],'MIX',-83,-575)
  if is_skin:
   dist=.00068;strength=.419;limits=(.742,1.14)
  else:
   dist=.000424;strength=.483;limits=(.394,1.26)
  light=node('MapRange','Diffuse modulation',116,-752)
  for j,v in enumerate([.159,.848,*limits],1):light.inputs[j].default_value=v
  lk(signal,light.inputs[0])
  pigment=combine('Measured dyes',old,ink,'Dye','MULTIPLY',158,272)
  finish=combine('Textile reflectance',pigment,light.outputs[0],'Surface','MULTIPLY',424,233)
  lk(finish,base)
  height=node('Math','Fibres • response',181,-1149);height.operation='MULTIPLY'
  lk(signal,height.inputs[0]);control(height.inputs[1],ctl,'Surface')
  bp=node('Bump','Fine cast relief',412,-648)
  bp.inputs['Distance'].default_value=dist;bp.inputs['Strength'].default_value=strength
  lk(height.outputs[0],bp.inputs['Height'])
  if old_n:lk(old_n,bp.inputs['Normal'])
  lk(bp.outputs['Normal'],nor)
  bs.location=(718,71)
  next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').location=(1139,67)
 return ctl

