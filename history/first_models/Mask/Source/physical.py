"""Build only from the editable native character file. The output has no source footage or sequences."""
from pathlib import Path
import math,sys,bpy,json,numpy as np
from mathutils import Vector,Matrix,Quaternion
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
sys.path.insert(0,str(SRC))
import physical_sky
from shading import rgb
F=range(1959,1985)
TRACK=json.loads((SRC/'sky_track.json').read_text())
s=bpy.context.scene
def col(label,s,parent=None,color=4):
 c=bpy.data.collections.new(label);c.color_tag='COLOR_%02d'%color;(parent or s.collection).children.link(c);return c
def drop():
 for scene in list(bpy.data.scenes):
  if scene!=s:bpy.data.scenes.remove(scene,do_unlink=True)
 for mat in list(bpy.data.materials):
  if not mat.use_nodes:continue
  t=mat.node_tree
  for n in list(t.nodes):
   if n.type=='GROUP' and 'Calibration' in n.node_tree.name:
    src=n.inputs[0].links[0].from_socket;out=n.outputs[0].links[0].to_socket
    t.nodes.remove(n);t.links.new(src,out);out.node.location=(471,244)
 for o in list(bpy.data.objects):
  if o.type=='LIGHT' or (o.type=='CAMERA' and o!=s.camera):
   bpy.data.objects.remove(o,do_unlink=True);continue
  if o.type!='MESH':continue
  for mod in list(o.modifiers):
   if mod.type=='UV_PROJECT':o.modifiers.remove(mod)
  if o.data.uv_layers.get('Sensor'):o.data.uv_layers.remove(o.data.uv_layers.get('Sensor'))
  if o.data.uv_layers.get('Pattern'):o.data.uv_layers.active=o.data.uv_layers.get('Pattern')
 for im in list(bpy.data.images):
  if im.source in ('SEQUENCE','MOVIE'):bpy.data.images.remove(im,do_unlink=True)
 for t in list(bpy.data.texts):bpy.data.texts.remove(t,do_unlink=True)
 for mat in list(bpy.data.materials):
  if 'kaolin' in mat.name:mat.use_fake_user=False
 del bpy.data.objects['CTRL  /  stage']['Sensor']
 s.world=bpy.data.worlds.new('40   /   Rain on glass');s.world.use_nodes=True
 bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.462,.61,.741,1.);bg.inputs[1].default_value=.041
 bpy.data.orphans_purge(do_recursive=True)
 for c in bpy.data.collections:
  if c.name.startswith('07'):c.name='07   |   Storm light'
  if c.name.startswith('06'):c.name='06   |   Principal camera'
  if c.name.startswith('08'):c.name='08   |   Camera and movement'
def setup():
 s.name='40   /   Over the reservoir'
 s.render.resolution_x=3840;s.render.resolution_y=1608;s.render.resolution_percentage=100
 s.render.use_border=False;s.render.use_crop_to_border=False;s.render.film_transparent=False
 s.render.threads_mode='FIXED';s.render.threads=3;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.326
 s.render.image_settings.color_mode='RGB';s.render.filepath='//Frames/Reservoir-'
 s.render.dither_intensity=.789;s.render.filter_size=1.27;s.cycles.pixel_filter_type='BLACKMAN_HARRIS'
 s.cycles.use_denoising=True;s.cycles.use_light_tree=True;s.cycles.samples=32;s.cycles.use_adaptive_sampling=True
 s.cycles.adaptive_threshold=.017;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
 s.cycles.sample_clamp_indirect=3.75
 s['Finish']='Geometry and physical shaders. No projected image or sequence. Camera stills use the active 3840 × 1608 gate.'
 s.camera.name='40   /   Drop • principal'
 s.camera.data.clip_end=16100.;s.camera.data.dof.use_dof=True;s.camera.data.dof.aperture_fstop=8.43
 s.camera.data.dof.aperture_blades=8
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;sp.clip_start=.001;sp.clip_end=16500.;sp.region_3d.view_camera_zoom=17.
def boom():
 # The measured principal ray is preserved by the rig. Azimuth and bank animate together,
 # so the built, independent skyline rolls in parallax rather than being a picture in the camera.
 root=bpy.data.objects['CTRL  /  stage']
 c=bpy.data.collections['08   |   Camera and movement']
 pivot=physical_sky.obj(c,'Rig   /   Bank and elevation',None)
 pivot.empty_display_type='ARROWS';pivot.empty_display_size=.083;pivot.rotation_mode='QUATERNION'
 pivot.hide_set(True);root.parent=pivot;s.camera.parent=pivot
 lens=s.camera.data;F0=lens.lens*960./36.
 offset=bpy.data.objects['Shot  /  dolly']
 for tr in TRACK:
  f=int(tr['frame']);s.frame_set(f)
  slope=.252+float(tr['angle'])
  inter=293.+tr['y']-.252*tr['x']
  h=inter+.252*480.-201.
  roll=-math.atan(slope)
  tilt=math.atan(h*math.cos(roll)/F0)
  yaw=math.atan((tr['x']+.251*tr['y'])/F0)
  pivot.rotation_quaternion=Quaternion((0.,0.,1.),yaw)@Quaternion((1.,0.,0.),tilt)@Quaternion((0.,1.,0.),roll)
  pivot.keyframe_insert(data_path='rotation_quaternion',frame=f)
  depth=(root.location+offset.location).y
  lens.dof.focus_distance=depth-.059; lens.dof.keyframe_insert(data_path='focus_distance',frame=f)
 for o in [pivot,lens]:
  if o.animation_data:
   for curve in o.animation_data.action.fcurves:
    for k in curve.keyframe_points:k.interpolation='LINEAR'
 s.frame_set(1969);bpy.context.view_layer.update()
def shine():
 for m in bpy.data.materials:
  if not m.use_nodes:continue
  t=m.node_tree
  for name in ('Suit','Torso'):
   b=t.nodes.get('Physical / '+name)
   if b is not None:
    ramp=t.nodes.get('Substrate and ridge').color_ramp
    ramp.elements[0].color=rgb('370619');ramp.elements[1].color=rgb('9D1631')
    b.inputs['Specular IOR Level'].default_value=.101;b.inputs['Sheen Weight'].default_value=.018
    b.inputs['Roughness'].default_value=.455
    t.nodes.get('Pitch').inputs[1].default_value=(126.,37.,1.) if name=='Suit' else (176.,53.,1.)
    ramp.elements[0].position=.337;ramp.elements[1].position=.907
    if name=='Torso':
     ao=t.nodes.new('ShaderNodeAmbientOcclusion');ao.name='Contact   /   cowl shadow';ao.samples=4;ao.inputs['Distance'].default_value=.181;ao.location=(-540.,652.)
     mix=t.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.961;mix.location=(-203.,647.)
     t.links.new(b.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);t.links.new(ao.outputs['AO'],mix.inputs[2]);t.links.new(mix.outputs[0],b.inputs['Base Color'])
    t.nodes.get('Woven relief').inputs['Strength'].default_value=.512
  b=t.nodes.get('Physical / Mesh lens')
  if b:
   b.inputs['Emission Strength'].default_value=.078
   ramp=t.nodes.get('Substrate and ridge').color_ramp;ramp.elements[1].color=rgb('BFD7D9');ramp.elements[0].color=rgb('1A3842')
   b.inputs['Roughness'].default_value=.478;b.inputs['Coat Weight'].default_value=.066
   b.inputs['Specular IOR Level'].default_value=.246
  b=t.nodes.get('Physical / Web')
  if b:
   b.inputs['Base Color'].default_value=rgb('12334A');b.inputs['Metallic'].default_value=.356
   b.inputs['Specular IOR Level'].default_value=.384;b.inputs['Roughness'].default_value=.318
  b=t.nodes.get('Physical / Bezel')
  if b:
   b.inputs['Base Color'].default_value=rgb('021D2D');b.inputs['Metallic'].default_value=.392
   b.inputs['Specular IOR Level'].default_value=.126;b.inputs['Roughness'].default_value=.361
 from physical_lights import install
 install()
def run():
 drop();setup();boom();shine()
 city=col('09   |   Manhattan • reservoir and basin',s,None,5)
 physical_sky.build(city)
 readme=ROOT/'PHYSICAL.md'
 if readme.exists():bpy.data.texts.new('00   /   Over the reservoir').write(readme.read_text())
 s.frame_set(1969);bpy.context.view_layer.update()
 dest=ROOT/('Physical.blend' if '--publish' in sys.argv else 'scratch/Cloud.blend')
 dest.parent.mkdir(exist_ok=True,parents=True)
 bpy.context.preferences.filepaths.save_version=0
 bpy.data.orphans_purge(do_recursive=True)
 assert not bpy.data.libraries and all(i.packed_file and i.source=='FILE' for i in bpy.data.images)
 print('Packed',len(bpy.data.images),'towers',city['Tower count'],'objects',len(s.objects),flush=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
run()

