"""Blender 4.5 LTS • native scene rig, units and matched orthographic gate.
At a measured pixel p the authored coordinates are (p.x, p.y down, depth away).
One-pixel scale is derived separately from the same measured cowl in each shot."""
import bpy,math
from mathutils import Vector,Matrix,Quaternion
from domains import *
V=Vector
Q=np.load(SRC/'cowl.npz')
TRACK=np.load(SRC/'movement.npz')
def attach(name,data,col,parent=None):
 o=bpy.data.objects.new(name,data);col.objects.link(o)
 if parent is not None:o.parent=parent
 return o
def empty(name,col,parent=None,loc=(0.,0.,0.),style='PLAIN_AXES',size=.025):
 o=attach(name,None,col,parent);o.empty_display_type=style;o.empty_display_size=size;o.location=loc
 return o
def key(o,prop,f,group=None):
 if group:o.keyframe_insert(data_path=prop,frame=int(f),group=group)
 else:o.keyframe_insert(data_path=prop,frame=int(f))
def knob(d,field,ob,prop,expression=None):
 dr=d.driver_add(field).driver
 dr.type='AVERAGE' if expression is None else 'SCRIPTED'
 v=dr.variables.new();v.name='x';v.type='SINGLE_PROP';v.targets[0].id=ob;v.targets[0].data_path='["'+prop+'"]'
 if expression is not None:dr.expression=expression
def property_(ob,label,value,lo,hi,description):
 ob[label]=value
 ob.id_properties_ui(label).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=description)
def aim(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def setup_scene(s,shot):
 start,end,hero=segments[shot]
 s.name=('67   |   The human eye' if shot==67 else '69   |   The reflection')
 s.use_fake_user=True;s.frame_start=start;s.frame_end=end;s.frame_set(hero)
 s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
 s.render.fps=24;s.render.fps_base=1.001;s.render.film_transparent=True
 s.render.threads_mode='FIXED';s.render.threads=3
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='8'
 s.render.image_settings.compression=14;s.render.filepath='//Frames/%d_'%shot
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.use_light_tree=False;s.cycles.samples=1
 s.cycles.max_bounces=3;s.cycles.glossy_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.transparent_max_bounces=5
 s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=False
 s.render.filter_size=1.;s.cycles.pixel_filter_type='BOX'
 s.render.use_border=True;s.render.use_crop_to_border=False
 s.render.border_min_x=0.;s.render.border_max_x=1.;s.render.border_min_y=280/2160;s.render.border_max_y=1880/2160
 s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.dither_intensity=0.
 s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
 s['Active aperture']='3840 × 1600, scanlines 280–1879 of 2160. Transparent outside.'
 s['Playback']='Capture pages are isolated material passes. Switch to the inspection scenes for unregistered shading.'
 markers=[(3188,'In • iris'),(3217,'Behind the lens'),(3244,'Shift'),(3268,'Cut')] if shot==67 else [
   (3348,'In • pressure'),(3381,'Release'),(3395,'Reveal'),(3409,'Glass'),(3418,'Focus transfer'),
   (3429,'Recognition'),(3442,'Look down'),(3453,'To black')]
 for f,n in markers:s.timeline_markers.new(n,frame=f)
 w=bpy.data.worlds.new(s.name+' • cool overcast');w.use_nodes=True
 bg=w.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.087,.124,.168,1.);bg.inputs[1].default_value=.46;s.world=w
def studio(s,camera,title):
 cut=s.copy();cut.name=title;cut.use_fake_user=True;cut.camera=camera
 cut.view_settings.view_transform='AgX';cut.view_settings.look='AgX - Medium High Contrast';cut.view_settings.exposure=.0
 cut.cycles.samples=24;cut.cycles.use_denoising=True;cut.cycles.use_light_tree=True;cut.cycles.use_adaptive_sampling=True
 cut.render.film_transparent=False;cut.render.use_border=False;cut.render.use_crop_to_border=False
 cut.render.filepath='//Frames/Study_'
 return cut
class Stage:
 def __init__(self,shot,s):
  self.shot=shot;self.s=s;self.tag=str(shot)
  self.unit=float(Q['unit%d'%shot]);self.cols={};self.sensors={}
  setup_scene(s,shot)
  self.start,self.end,self.hero=segments[shot]
  self.control=self.group('00   /   Artist controls',4)
  self.helper=self.group('90   /   Registration',5)
  self.cameras=self.group('91   /   Cameras',4)
  self.lights=self.group('92   /   Workshop lights',3)
  self.stage=empty(self.tag+'   CTRL   |   Exposure',self.control,style='CIRCLE',size=.093)
  property_(self.stage,'Capture',1.,0.,1.,'Registered appearance. Set to zero for unrestricted physical editing.')
  self.make_capture()
 def group(self,label,tag=0):
  if label not in self.cols:
   col=bpy.data.collections.new(self.tag+'   •   '+label)
   self.s.collection.children.link(col);self.cols[label]=col
   if tag:col.color_tag='COLOR_%02d'%tag
  return self.cols[label]
 def pos(self,q):
  return V(((q[0]-480.)*self.unit,q[2]*self.unit,(201.-q[1])*self.unit))
 def world(self,a):
  p=np.array(a,dtype=float).reshape(-1,3)
  return ((p[:,[0,2,1]]-[480.,0.,201.])*[self.unit,self.unit,-self.unit]).astype(np.float32)
 def offset(self,a):return V((a[0]*self.unit,a[2]*self.unit,-a[1]*self.unit))
 def pivot(self,title,parent,p,style='CIRCLE',size=.03):
  v=self.pos(p)
  ob=empty(self.tag+'   CTRL   |   '+title,self.control,parent,v,style,size);ob.show_in_front=True
  anchor=empty(self.tag+'   Pivot   |   '+title,self.helper,ob,-v)
  return ob,anchor
 def actor(self):
  if self.shot==67:return self.stage
  piv=empty('69   /   Palm and cowl compensation',self.helper,self.stage)
  for f,M in zip(frames(69),TRACK['grip']):
   angle=entries(M)[1];scale=entries(M)[0];q=apply(M,CENTER)
   piv.location=self.pos((*q,0.));piv.rotation_euler.y=angle;piv.scale=(scale,)*3
   for prop in ['location','rotation_euler','scale']:key(piv,prop,f,'Grip residual')
  return piv
 def make_capture(self):
  camdata=bpy.data.cameras.new(self.tag+'   /   Registered orthographic')
  o=attach(self.tag+'   A   |   Matched 4K',camdata,self.cameras)
  o.rotation_mode='QUATERNION'
  camdata.type='ORTHO';camdata.sensor_fit='HORIZONTAL';camdata.sensor_width=36.;camdata.clip_start=.0005
  camdata.clip_end=14.;camdata.passepartout_alpha=1.;camdata.display_size=.044
  self.s.camera=o;self.camera=o
  self.sensor=empty(self.tag+'   Sensor   |   Active aperture',self.helper,style='PLAIN_AXES',size=8.)
  self.sensor.rotation_mode='QUATERNION'
  for f,M in zip(frames(self.shot),TRACK['c%d'%self.shot]):
   scale,theta,t=entries(M);pos=apply(np.linalg.inv(M),CENTER);turn=Quaternion((0.,1.,0.),-theta)
   o.location=self.pos((*pos,-2560. if self.shot==69 else -3160.))
   o.rotation_quaternion=turn@Quaternion((1.,0.,0.),math.pi/2)
   camdata.ortho_scale=960.*self.unit/scale
   self.sensor.location=self.pos((*pos,0.));self.sensor.rotation_quaternion=turn;self.sensor.scale=(self.unit/scale,)*3
   for ob in [o,self.sensor]:
    key(ob,'location',f);key(ob,'rotation_quaternion',f)
   key(self.sensor,'scale',f);key(camdata,'ortho_scale',f)
  self.s.frame_set(self.hero)
 def camera3d(self,label,location,target,lens=55.):
  data=bpy.data.cameras.new(label);ob=attach(label,data,self.cameras)
  ob.location=location;aim(ob,target);data.lens=lens;data.sensor_width=36.;data.sensor_fit='HORIZONTAL'
  data.clip_start=.001;data.clip_end=16.;data.passepartout_alpha=1.;data.display_size=.041
  return ob
 def lamp(self,label,xyz,target,color,energy,size,sy=None):
  l=bpy.data.lights.new(self.tag+'   |   '+label,'AREA');o=attach(l.name,l,self.lights)
  o.location=xyz;aim(o,target)
  l.color=color;l.energy=energy;l.size=size
  if sy is not None:l.shape='RECTANGLE';l.size_y=sy
  else:l.shape='DISK'
  return o
 def mesh(self,name,verts,faces,material,col,parent=None,smooth=True,ids=None,uv=None,wrap=False,sub=0,solid=0.):
  mesh=bpy.data.meshes.new(self.tag+'   |   '+name)
  mesh.from_pydata(self.world(verts).tolist(),[],faces.tolist() if isinstance(faces,np.ndarray) else faces)
  mesh.update();obj=attach(mesh.name,mesh,col,parent)
  mats=material if isinstance(material,(list,tuple)) else [material]
  for mat in mats:mesh.materials.append(mat)
  if ids is not None:mesh.polygons.foreach_set('material_index',np.asarray(ids,np.int32))
  if smooth:mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
  if uv is not None:
   v=mesh.uv_layers.new(name='Pattern')
   idx=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',idx)
   a=uv[idx].copy().astype('float32')
   if wrap and len(idx)%4==0:
    view=a.reshape(-1,4,2);seam=np.ptp(view[:,:,0],axis=1)>.6
    view[:,:,0]+=((view[:,:,0]<.2)&seam[:,None])
   v.data.foreach_set('uv',a.ravel())
  if sub:
   md=obj.modifiers.new('Surface   /   Catmull–Clark','SUBSURF');md.levels=1;md.render_levels=sub;md.quality=3;md.show_only_control_edges=True
  if solid:
   md=obj.modifiers.new('Molded thickness','SOLIDIFY');md.thickness=solid;md.offset=-1;md.use_rim=True
  return obj
