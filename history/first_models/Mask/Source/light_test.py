"""Temporary Cycles light-group probes for a small aperture. Neither the file outputs nor the
compositor are used for the published scene. Each probe contains one physical light's contribution."""
import bpy,sys,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TMP=ROOT/'scratch/energy';TMP.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(ROOT/'Source'))
from physical_lights import install,LIGHTS
s=bpy.context.scene;install(True)
for o in list(bpy.data.collections['09   |   Manhattan • reservoir and basin'].all_objects):o.hide_render=True
s.render.resolution_percentage=13;s.render.film_transparent=True;s.render.use_motion_blur=False;s.camera.data.dof.use_dof=False
s.cycles.samples=25;s.cycles.use_light_tree=True;s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=False
s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.render.use_simplify=True;s.render.simplify_subdivision_render=0
s.render.threads_mode='FIXED';s.render.threads=3
s.use_nodes=True;t=s.node_tree;t.nodes.clear()
node=t.nodes.new('CompositorNodeRLayers');save=t.nodes.new('CompositorNodeOutputFile')
save.base_path=str(TMP);save.format.file_format='OPEN_EXR';save.format.color_depth='16';save.format.color_mode='RGBA';save.format.exr_codec='ZIP'
save.file_slots.clear();paths=['Image']+['Combined_A%02d'%i for i in range(len(LIGHTS))]
for name in paths:
 port=save.file_slots.new(name);t.links.new(node.outputs[name],port)
for f in [int(q) for q in sys.argv[sys.argv.index('--')+1:]]:
 s.frame_set(f);bpy.ops.render.render(scene=s.name)
 channels=[]
 for name in paths:
  path=TMP/(name+str(f)+'.exr')
  im=bpy.data.images.load(str(path),check_existing=False);w,h=im.size;pix=np.empty(w*h*4,np.float32);im.pixels.foreach_get(pix)
  channels.append(pix.reshape(h,w,4)[::-1,:,:3].copy());bpy.data.images.remove(im)
 a=np.stack(channels)
 np.savez_compressed(TMP/('flux%d.npz'%f),im=a.astype('float16'))
 print('PROBED',f,a.shape,np.round(a.mean(axis=(1,2,3)),5),flush=True)

