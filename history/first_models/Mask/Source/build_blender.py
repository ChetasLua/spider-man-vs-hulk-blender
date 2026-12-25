"""Blender 4.5 LTS. Assemble the measured camera clip, rig, physical materials and editable meshes."""
import os,sys,time,json,math,bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
SCRIPT_ROOT=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(SCRIPT_ROOT) if os.path.basename(SCRIPT_ROOT)=='Source' else SCRIPT_ROOT
os.chdir(ROOT)
sys.path.insert(0,SCRIPT_ROOT)
from shading import materials,clay,rgb
data=np.load(os.path.join(SCRIPT_ROOT,'construction.npz'))
M=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
U=.00073
poses=data['poses'];rotations=data['matrices'];F=float(data['focal'])
frames=range(1959,1985);hero=1969
def loc(q):return Vector((M@np.asarray(q))*U)
def coords(a):return (a[...,[0,2,1]]*np.array([U,U,-U])).astype(np.float32)
def add(name,data,col):
 ob=bpy.data.objects.new(name,data);col.objects.link(ob);return ob
def collection(name):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
def empty(name,col,parent=None,location=(0,0,0),style='PLAIN_AXES',size=.02):
 ob=add(name,None,col);ob.parent=parent;ob.empty_display_type=style;ob.empty_display_size=size
 ob.location=location;ob.show_in_front=True;return ob
def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def camera(name,col,hidden=False):
 cd=bpy.data.cameras.new(name);ob=add(name,cd,col);cd.lens=F*36./960;cd.sensor_width=36.
 cd.sensor_fit='HORIZONTAL';cd.clip_start=.005;cd.clip_end=25.;cd.display_size=.04;cd.passepartout_alpha=1.
 ob.rotation_euler=(math.pi*.5,0,0)
 ob.hide_render=hidden;return ob
def key(ob,name,frame):ob.keyframe_insert(data_path=name,frame=frame)
def linear(id):
 try: action=id.animation_data.action
 except:return
 if not action:return
 for f in action.fcurves:
  for k in f.keyframe_points:k.interpolation='LINEAR'
def position(i):
 x,y,s=poses[i,:3]
 return loc(((x-210)/s,(y-200)/s,F/s))
def rot(i):return Matrix(M@rotations[i]@M.T).to_quaternion()
def make_rig():
 global control,parts,helper,cam,lights,offset,cradle,jaw,anchors,projectors,eyes,hero_camera,alt
 control=collection('01   |   Artist controls')
 control.color_tag='COLOR_04'
 parts={k:collection(v) for k,v in [('Head','02   |   Cowl & raised tracery'),('Near','03   |   Right optical assembly'),('Far','04   |   Left optical assembly'),('Torso','05   |   Cervical & shoulder loft')]}
 for c in parts.values():c.color_tag='COLOR_01'
 cam=collection('06   |   Review cameras')
 lights=collection('07   |   Studio lights')
 helper=collection('08   |   Registration • keep enabled')
 helper.color_tag='COLOR_05'
 root=empty('CTRL  /  stage',control,None,location=position(10),style='CIRCLE',size=.17)
 offset=empty('Shot  /  dolly',helper,root)
 cradle=empty('Shot  /  cranial solve',helper,offset)
 cradle.rotation_mode='QUATERNION'
 for i,frame in enumerate(frames):
  offset.location=position(i)-root.location;key(offset,'location',frame)
  cradle.rotation_quaternion=rot(i);key(cradle,'rotation_quaternion',frame)
 linear(offset);linear(cradle)
 neckpos=loc((0,53,22))
 neck=empty('CTRL  /  neck',control,cradle,neckpos,'CIRCLE',.083)
 neck['Purpose']='Pose offset on top of measured camera animation'
 neck.rotation_mode='XYZ';neck.lock_scale=(True,)*3
 head=empty('Cowl origin',helper,neck,-neckpos)
 jaw=empty('CTRL  /  jaw',control,head,loc((0.,29.,-16.)),'CIRCLE',.061)
 jaw.rotation_mode='XYZ';jaw.lock_scale=(True,)*3
 jaw['Purpose']='Local X opens the fabric-covered mandible; subtle adjustments work best.'
 anchors={'Head':head,'Torso':offset};eyes={}
 for side,k in [(-1,'Near'),(1,'Far')]:
  side_name='R' if side<0 else 'L'
  point=loc((side*59.,-25.,-100.))
  ob=empty('CTRL  /  lens '+side_name,control,head,point,'SPHERE',.016)
  ob['Shutter']=0.;ob.id_properties_ui('Shutter').update(min=-.25,max=1.,soft_min=-.1,soft_max=1.,description='Narrow the physical aperture over the captured movement')
  ob['Purpose']='Select Shutter below for the nested vane mechanism.'
  eyes[k]=ob
  anchors[k]=empty('Eyepiece origin '+side_name,helper,ob,-point)
 hero_camera=camera('A  /  Registered 4K',cam);scene.camera=hero_camera
 projectors={}
 for k,anchor in anchors.items():
  ob=camera('Paint sensor  /  '+k,helper,hidden=True)
  ob.parent=anchor;ob.rotation_mode='QUATERNION'
  for i,frame in enumerate(frames):
   q=rot(i).inverted() if k!='Torso' else Quaternion()
   ob.location=q@(-position(i));ob.rotation_quaternion=q@Quaternion((1.,0.,0.),math.pi/2)
   key(ob,'location',frame);key(ob,'rotation_quaternion',frame)
  linear(ob);projectors[k]=ob
 scene.frame_set(hero);bpy.context.view_layer.update()
 C=position(10)
 alt=camera('B  /  Workshop three-quarter',cam)
 alt.location=C+Vector((-.390,-.670,.070));alt.data.lens=45.5;aim(alt,C+Vector((0.,0.,-.025)))
 second=camera('C  /  Back and nape',cam)
 second.location=C+Vector((.400,.838,.148));second.data.lens=52.;aim(second,C+Vector((0.,0.,-.028)))
 return head
def driver(key_block,target):
 d=key_block.driver_add('value').driver;d.type='AVERAGE'
 v=d.variables.new();v.name='Shutter';v.type='SINGLE_PROP';v.targets[0].id=target;v.targets[0].data_path='["Shutter"]'
def configure_mesh(j,record):
 name,k,mats,sub,solid,jawm,caps=record
 vertices=coords(data['v%d'%j]);a=vertices[10] if len(vertices)>1 else vertices[0]
 base=data['v%d'%j];points=base[10] if len(base)>1 else base[0]
 faces=data['f%d'%j].tolist()
 if caps:
  end,n=caps
  if end=='both':faces.append(list(range(n)))
  faces.append(list(reversed(range(len(a)-n,len(a)))))
 mesh=bpy.data.meshes.new(name)
 mesh.from_pydata(a.tolist(),[],faces)
 mesh.update()
 ob=add(name,mesh,parts[k]);ob.parent=anchors[k]
 if type(mats)==str:mats=[mats]
 for m in mats:mesh.materials.append(wardrobe[m])
 npol=len(mesh.polygons)
 mesh.polygons.foreach_set('use_smooth',np.ones(npol,dtype=bool))
 if 'mat%d'%j in data:mesh.polygons.foreach_set('material_index',np.asarray(data['mat%d'%j],np.int32))
 if 'uv%d'%j in data:
  pattern=mesh.uv_layers.new(name='Pattern')
  vi=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',vi)
  uv=data['uv%d'%j][vi].copy()
  if k in ['Head','Torso']:
   face_uv=uv[:len(data['f%d'%j])*4].reshape(-1,4,2)
   seam=np.ptp(face_uv[:,:,0],axis=1)>.6
   face_uv[:,:,0]+=((face_uv[:,:,0]<.2)&seam[:,None])
  pattern.data.foreach_set('uv',uv.astype('float32').ravel())
 mesh.uv_layers.new(name='Sensor')
 if len(vertices)>1:
  block=ob.shape_key_add(name='Rest • hero 1969',from_mix=False)
  for idx,frame in enumerate(frames):
   if frame==hero:continue
   keyblock=ob.shape_key_add(name='Fit  /  %d'%frame,from_mix=False)
   keyblock.data.foreach_set('co',vertices[idx].ravel())
   for fr,weight in [(frame-1,0.),(frame,1.),(frame+1,0.)]:
    keyblock.value=weight
    keyblock.keyframe_insert(data_path='value',frame=fr,group='Source • %d'%frame)
  linear(mesh.shape_keys)
  mesh.shape_keys.name='Performance  /  '+name
  if 'focus%d'%j in data:
   shape=ob.shape_key_add(name='Focus  /  artist offset',from_mix=False)
   shape.data.foreach_set('co',coords(data['focus%d'%j]).ravel())
   shape.slider_min=-.25;driver(shape,eyes[k])
 if sub:
  mod=ob.modifiers.new('Finish  /  Catmull–Clark','SUBSURF');mod.levels=max(1,sub-1);mod.render_levels=sub;mod.quality=3;mod.show_only_control_edges=True
 if solid:
  mod=ob.modifiers.new('Calibrated wall thickness','SOLIDIFY');mod.thickness=solid*U;mod.offset=-1.;mod.use_rim=True
 mod=ob.modifiers.new('Appearance  /  tracked sensor UV','UV_PROJECT')
 mod.uv_layer='Sensor';mod.projector_count=1;mod.projectors[0].object=projectors[k]
 mod.aspect_x=2.4;mod.aspect_y=1.
 if jawm:
  vg=ob.vertex_groups.new(name='Jaw • falloff')
  def ease(v):
   q=np.clip(v,0.,1.);return q*q*(3.-2.*q)
  x,y,z=points.T
  weights=ease((y-27)/68)*ease((57-z)/78)
  quant=np.rint(weights*180).astype(int)
  for n in np.unique(quant):
   if n>0:vg.add(np.nonzero(quant==n)[0].tolist(),float(n/180),'REPLACE')
  mod=ob.modifiers.new('Mandible  /  weighted hinge','HOOK')
  mod.object=jaw;mod.vertex_group=vg.name;mod.falloff_type='NONE';mod.strength=1.
  mod.matrix_inverse=Matrix.Translation(-jaw.location)
 return ob
def setup_lights():
 C=position(10)
 for name,delta,power,size,color in [
 ('Porcelain key',(-.32,-.412,.40),5.4,.46,(1.,.905,.835)),
 ('Cyan return',(.35,-.25,.15),2.1,.36,(.70,.85,1.)),
 ('Overcast rim',(.27,.22,.32),7.3,.30,(.71,.85,1.)),
 ('Edge strip',(-.33,.16,.04),3.6,.23,(1.,.72,.66)),
 ('Eye card',(-.04,-.32,.34),1.15,.16,(.82,.93,1.)),
 ]:
  lamp=bpy.data.lights.new(name,'AREA');lamp.shape='DISK';lamp.energy=power*.425;lamp.size=size;lamp.color=color
  o=add(name,lamp,lights);o.location=C+Vector(delta);aim(o,C)
 world=bpy.data.worlds.new('Cobalt studio');world.use_nodes=True
 bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=rgb('313D51');bg.inputs[1].default_value=.71
 scene.world=world
def main():
 global scene,wardrobe
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene;scene.name='Mask   /   1959 – 1984'
 scene.frame_start=1959;scene.frame_end=1984;scene.frame_set(1969)
 scene.render.resolution_x=3840;scene.render.resolution_y=2160;scene.render.resolution_percentage=100
 scene.render.fps=24;scene.render.fps_base=1.001;scene.render.pixel_aspect_x=1;scene.render.pixel_aspect_y=1
 scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_light_tree=False
 scene.cycles.use_denoising=False;scene.cycles.max_bounces=2;scene.cycles.use_adaptive_sampling=False
 scene.render.threads_mode='FIXED';scene.render.threads=4;scene.render.film_transparent=True
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='8'
 scene.render.filter_size=1.;scene.cycles.pixel_filter_type='BOX'
 scene.render.use_border=True;scene.render.use_crop_to_border=False
 scene.render.border_min_x=0.;scene.render.border_max_x=1.;scene.render.border_min_y=280./2160;scene.render.border_max_y=1880./2160
 scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.render.dither_intensity=0.
 scene.render.filepath='//Frames/Mask_'
 scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='MILLIMETERS'
 for name,fnum in [('Approach',1959),('Pivot',1964),('Hero',1969),('Drop',1978),('Out',1984)]:scene.timeline_markers.new(name,frame=fnum)
 make_rig()
 wardrobe=materials(ROOT);clay()
 for j,row in enumerate(json.loads(str(data['index']))):
  print('Assembling',row[0],flush=True)
  configure_mesh(j,row)
 setup_lights()
 from studio import finish
 finish(scene,cam,offset,lights)
 scene.frame_set(hero);bpy.context.view_layer.update()
 for ob in list(helper.objects)+list(lights.objects)+list(cam.objects):ob.hide_set(True)
 # Keep helper registration cameras present for UV evaluation.
 for ob in list(projectors.values()):ob.hide_set(False)
 for ob in list(control.objects):ob.hide_set(False)
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    space=area.spaces.active;space.overlay.show_overlays=False;space.show_gizmo=False
    space.region_3d.view_perspective='CAMERA';space.region_3d.view_camera_zoom=12
    space.shading.type='SOLID';space.shading.color_type='MATERIAL';space.shading.light='STUDIO'
    space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
    space.clip_start=.001;space.clip_end=50.
 note=os.path.join(ROOT,'NOTES.md')
 if os.path.exists(note):
  txt=bpy.data.texts.new('00   •   Mask | read me');txt.write(open(note,encoding='utf8').read())
 for im in bpy.data.images:
  if im.source=='SEQUENCE':im.filepath='//Paint/Colour.0001.png'
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'Mask.blend'),compress=True,relative_remap=False)
 print('Saved Mask.blend',flush=True)
if __name__=='__main__':main()

