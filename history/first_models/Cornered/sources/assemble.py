"""Impact · two performances and two physical cameras for Blender 4.5 LTS. No captured illumination."""
import bpy,numpy as np,math,sys,json
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
POSE=np.load(SRC/'performance.npz');F=POSE['frames']
META=json.loads((SRC/'performance.json').read_text())
SETUP=json.loads((SRC/'stage.json').read_text())
SHELL=np.load(ROOT.parent/'Mask/Source/construction.npz')
TITLE='01   /   Cornered • performers'
def col(name,parent,tag=0):
 c=bpy.data.collections.new(name);parent.children.link(c)
 if tag:c.color_tag='COLOR_%02d'%tag
 return c
def attach(name,data,collection):
 o=bpy.data.objects.new(name,data);collection.objects.link(o);return o
def key(o,path,f):
 o.keyframe_insert(data_path=path,frame=int(f))
def performance(rig,index):
 name=META['cast'][index]['name']
 rig.name=('S' if index==0 else 'H')+'   CTRL   |   '+name
 rig.animation_data_clear()
 for prop in list(rig.keys()):
  if prop in ('Source performance','Contact note'):del rig[prop]
 rig['Coverage']='S59   /   2806–2828    •    S61   /   2849–2918'
 rig['Skin']='Fitted FK performance. Both hands have five independent chains. Soles and occluded body are inferred.'
 rig.scale=(float(POSE['scales'][index]),)*3
 rig.location=(0.,0.,0.);rig.rotation_euler=(0.,0.,0.)
 bones=META['bones'][index];slot={k:j for j,k in enumerate(bones)};data=POSE['actor%d'%index]
 action=bpy.data.actions.new(name+'   /   59 + 61   •   impact, cover and counter')
 rig.animation_data_create();rig.animation_data.action=action
 def curve(pb,prop,value):
  path=pb.path_from_id(prop)
  for axis,a in enumerate(np.asarray(value).T):
   fc=action.fcurves.new(path,index=axis,action_group=pb.name)
   # A held guard on the omitted reverse prevents a previous-shot teleport at shutter-open.
   tx=np.insert(F,23,2848);val=np.insert(a,23,a[23])
   fc.keyframe_points.add(len(tx))
   fc.keyframe_points.foreach_set('co',np.column_stack([tx,val]).astype('float32').ravel())
   for k in fc.keyframe_points:k.interpolation='CONSTANT' if int(round(k.co.x))==2828 else 'LINEAR'
   fc.update()
 for j,k in enumerate(bones):
  pb=rig.pose.bones[k];pb.rotation_mode='QUATERNION';pb.matrix_basis=Matrix.Identity(4)
  base=rig.data.bones[k].matrix_local.copy();inv=base.inverted_safe()
  loc=[];rot=[]
  for row in data:
   relative=Matrix(row[j].tolist())
   if pb.parent:relative=Matrix(row[slot[pb.parent.name]].tolist()).inverted_safe()@relative
   p=inv@relative@base;q=p.to_quaternion()
   if rot and q.dot(rot[-1])<0.:q.negate()
   rot.append(q);loc.append(p.to_translation())
  if np.max(np.abs(np.asarray(loc)))>3.e-6:curve(pb,'location',loc)
  if np.max(np.abs(np.asarray(rot)-[1.,0.,0.,0.]))>1.e-7:curve(pb,'rotation_quaternion',rot)
 rig.animation_data.action_slot=action.slots[0]
 print(name,len(bones),'bones',len(action.fcurves),'channels',flush=True)
def cowl_vertices(arr):
 return ([0.,-.044,1.661]+(arr[:,[0,2,1]]+[0.,0.,10.])*[.000837,.000824,-.000833]).astype('float32')
def mechanism(o,v,j):
 basis=o.shape_key_add(name='Open • neutral',from_mix=False)
 short=o.shape_key_add(name='Defensive squint',from_mix=False);short.slider_min=-.21
 w=v.copy();r=3 if j in (3,4) else 5
 data=SHELL['v%d'%r][10][-100:,:]
 delta=data-data.mean(axis=0)
 delta*=np.array([-.033,-.294,0.])
 if j in [3,5]:
  q=w.reshape(35,100,3);dist=np.linalg.norm(q-q[:1],axis=-1)
  amp=np.clip(dist/np.maximum(dist[-1],1.),0.,1.)**1.33
  q+=delta[None]*amp[:,:,None]
 else:
  amp=np.r_[1.034,1.015,.988,np.linspace(.947,.055,14),.024]
  w[:1800].reshape(18,100,3)[:]+=amp[:,None,None]*delta[None]
 short.data.foreach_set('co',cowl_vertices(w).ravel())
 pulses=[(2806,.27),(2809,.1),(2811,.47),(2814,.652),(2818,.421),(2822,-.05),(2828,-.075),
         (2849,.16),(2858,.023),(2862,-.102),(2867,.407),(2872,.612),(2878,.702),(2883,.812),
         (2888,.53),(2896,.212),(2901,.076),(2907,.515),(2910,.417),(2915,.652),(2918,.545)]
 for f,a in pulses:
  short.value=float(a if r==5 else a*.923);key(short,'value',f)
 if short.id_data.animation_data:short.id_data.animation_data.action.name='Shutter   |   '+o.name
def new_cowl(parent,rig):
 c=col('Cowl   /   calibrated vanes and optical return',parent,1)
 def m(label):return next(m for m in bpy.data.materials if m.name.startswith('S  /  ') and label in m.name)
 red=m('Crimson');web=m('Carbon');rim=m('rolled gasket');groove=m('Anthracite')
 diffuser=m('pearl ceramic').copy();diffuser.name='S  /  Silver optical membrane'
 bs=diffuser.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Strength'].default_value=.129
 bs.inputs['Roughness'].default_value=.346
 bs.inputs['Base Color'].default_value=(.453,.686,.758,1.)
 bs.inputs['Coat Weight'].default_value=.146
 names=('Mask • contoured shell','Relief • facial courses','Relief • occipital return','Right • stepped rail',
        'Right • optical dome','Left • stepped rail','Left • optical dome')
 mats=([red],[web],[web],[rim,groove],[diffuser],[rim,groove],[diffuser])
 for j,(label,material) in enumerate(zip(names,mats)):
  src=SHELL['v%d'%j][10].copy();v=cowl_vertices(src)
  f=SHELL['f%d'%j]
  me=bpy.data.meshes.new('S  /  '+label)
  me.from_pydata(v.tolist(),[],f.tolist());me.update()
  o=attach(me.name,me,c);o.parent=rig
  for m0 in material:me.materials.append(m0)
  if len(material)>1:me.polygons.foreach_set('material_index',np.asarray(SHELL['mat%d'%j],np.int32))
  me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
  co=me.attributes.new('sculpt_coords','FLOAT_VECTOR','POINT');co.data.foreach_set('vector',v.ravel())
  if 'uv%d'%j in SHELL:
   uv=SHELL['uv%d'%j]
   indices=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',indices)
   p=uv[indices].copy().astype('float32')
   if j==0:
    patch=p.reshape(-1,4,2);a=np.ptp(patch[:,:,0],axis=1)>.5;patch[:,:,0]+=((patch[:,:,0]<.25)&a[:,None])
   me.uv_layers.new(name='Thread').data.foreach_set('uv',p.ravel())
  if j>=3:mechanism(o,src,j)
  o.vertex_groups.new(name='Head').add(list(range(len(v))),1.,'REPLACE')
  md=o.modifiers.new('Head   /   coupled to neck chain','ARMATURE');md.object=rig;md.use_deform_preserve_volume=True
  md=o.modifiers.new('Contour   /   Catmull–Clark','SUBSURF');md.levels=1;md.render_levels=1;md.show_only_control_edges=True
  if j>=3:
   md=o.modifiers.new('Edge thickness','SOLIDIFY');md.thickness=.000392;md.offset=-1.
def import_actors(scene):
 root=col(TITLE,scene.collection,4)
 path=ROOT.parent/'Standoff/Standoff.blend'
 with bpy.data.libraries.load(str(path),link=False) as (src,dst):
  dst.collections=['01   /   Spider-Man','02   /   Hulk']
 for c in dst.collections:root.children.link(c)
 scene.frame_set(85);bpy.context.view_layer.update()
 for i,c in enumerate(dst.collections):
  rig=next(o for o in c.all_objects if o.type=='ARMATURE')
  c.name=['S   /   Cover and slip','H   /   Two blows'][i]
  for o in list(c.all_objects):
   if o.type!='MESH':continue
   if i==0 and ('Mask •' in o.name or 'Eyes •' in o.name):
    bpy.data.objects.remove(o,do_unlink=True);continue
   if o.data.shape_keys:o.data.shape_keys.animation_data_clear()
   o.animation_data_clear()
  performance(rig,i)
  if i==0:
   sys.path.insert(0,str(SRC))
   import tailor,detail
   tailor.fit(c);detail.tailor(c,rig);tailor.pleats(c);tailor.grit(c,rig);new_cowl(c,rig)
   detail.diffusion(next(m for m in bpy.data.materials if 'Silver optical membrane' in m.name))
 import dye
 dye.install(root)
 return root
def gate(s):
 c=col('02   /   Cameras   •   isolated gate',s.collection,5)
 cams=[]
 for line in SETUP['cameras']:
  sh,a,b=line['shot'],line['start'],line['end']
  lens=bpy.data.cameras.new('S%d   |   '%sh+('Fall' if sh==59 else 'Guard'))
  lens.sensor_width=36.;lens.sensor_fit='HORIZONTAL';lens.clip_start=.017;lens.clip_end=180.;lens.display_size=.151
  lens.passepartout_alpha=1.
  cam=attach(lens.name,lens,c);cam.location=line['eye'];cam.rotation_mode='QUATERNION'
  base=Matrix(line['matrix']).to_quaternion()
  for row in line['track']:
   f=row['frame'];lens.lens=line['lens']*row['scale'];lens.shift_x=-row['x']/960.;lens.shift_y=row['y']/960.
   cam.rotation_quaternion=base@Quaternion((0,0,1),row['angle'])
   for field in ('lens','shift_x','shift_y'):key(lens,field,f)
   key(cam,'rotation_quaternion',f)
  q=lens.dof;q.use_dof=True;q.aperture_blades=8
  target=Vector((.23,0.,.72) if sh==59 else (.311,-.054,.684))
  q.focus_distance=(target-cam.location).dot(base@Vector((0,0,-1)))
  q.aperture_fstop=3.61 if sh==59 else 1.91
  mark=s.timeline_markers.new(cam.name,frame=a);mark.camera=cam
  cams.append(cam)
 s.camera=cams[0]
 for marker,f in [('Backfall',2808),('Contact',2814),('Guard rises',2826),('S60 • separate setup',2829),
                  ('Shield',2862),('Stone',2867),('First blow',2884),('Recoil',2894),('Second blow',2904),('Slip',2915)]:
  s.timeline_markers.new(marker,frame=f)
def lights(s):
 c=col('03   /   Isolated stage lighting',s.collection,3)
 for n,loc,tgt,p,size,color in [
   ('Raking sky',(-.456,1.391,2.07),(.171,0,.644),64.2,1.41,(.642,.865,1.)),
   ('Scattered cloud',(-.654,-.953,1.96),(.14,.0,.69),19.65,1.69,(.791,.866,1.)),
   ('Warm concrete',(.843,-.793,.29),(.192,.0,.62),4.16,.927,(1.,.694,.474)),
   ('Overcast strip',(1.403,.288,2.422),(.203,.112,.57),25.23,.639,(.831,.9,1.))]:
  l=bpy.data.lights.new(n,'AREA');l.energy=p;l.size=size;l.color=color;l.shape='DISK'
  o=attach('Key   /   '+n,l,c);o.location=loc;o.rotation_euler=(Vector(tgt)-o.location).to_track_quat('-Z','Y').to_euler()
def build():
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.name='S59 + S61   |   Cornered'
 s.frame_start=2806;s.frame_end=2918;s.render.fps=24;s.render.fps_base=1.001;s.use_fake_user=True
 s.render.resolution_x=3840;s.render.resolution_y=1608;s.render.resolution_percentage=100
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.use_denoising=True
 s.cycles.max_bounces=5;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.sample_clamp_indirect=3.
 s.render.threads_mode='FIXED';s.render.threads=3;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.327
 s.render.film_transparent=True;s.render.filepath='//Frames/Cornered-'
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='8'
 s.render.image_settings.compression=12
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.176
 s.world=bpy.data.worlds.new('Broken daylight');s.world.use_nodes=True
 b=s.world.node_tree.nodes.get('Background');b.inputs[0].default_value=(.133,.203,.271,1.);b.inputs[1].default_value=.334
 root=import_actors(s);gate(s);lights(s);s.frame_set(2814);bpy.context.view_layer.update()
 for o in s.objects:
  if o.type in ('ARMATURE','LIGHT','CAMERA'):o.hide_set(True)
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type!='VIEW_3D':continue
   sp=area.spaces.active;sp.overlay.show_overlays=False;sp.show_gizmo=False
   sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=14.
   sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
   sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
 s['Plates']='None. This is the physical performance; geometry only. S60 is a separate setup outside this cut.'
 s['Plane']='Z = .55 + .412*(X−.372); metres, Z up.'
 notes=ROOT/'README.md'
 if notes.exists():bpy.data.texts.new('00   /   Cornered • read first').write(notes.read_text())
 for o in list(bpy.data.actions):
  if not o.users or o.name.endswith('The turn'):o.use_fake_user=False
 bpy.data.orphans_purge(do_recursive=True)
 dest=ROOT/'Cornered.blend' if '--publish' in sys.argv else ROOT/'scratch/Contour.blend'
 dest.parent.mkdir(exist_ok=True,parents=True)
 bpy.context.preferences.filepaths.save_version=0
 print('PERFORMERS:',sum(o.type=='MESH' for o in root.all_objects),'meshes and',sum(len(o.data.vertices) for o in root.all_objects if o.type=='MESH'),'control vertices.',flush=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
 print('PUBLISHED:',dest,flush=True)
build()

