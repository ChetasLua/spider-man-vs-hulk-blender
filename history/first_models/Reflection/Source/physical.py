"""Strip all time-varying color, preserve the physical optics. Run in a newly opened Reflection.blend."""
from pathlib import Path
import bpy,sys,numpy as np
ROOT=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).name=='Reflection.blend'
s=next(scene for scene in bpy.data.scenes if scene.name.startswith('67 '))
h=next(scene for scene in bpy.data.scenes if scene.name.startswith('82 '))
bpy.context.window.scene=s
for other in list(bpy.data.scenes):
 if other not in [s,h]:bpy.data.scenes.remove(other)
# Leave the physically transmitted ocular diaphragm intact; eliminate even disconnected image inputs.
for m in list(bpy.data.materials):
 if not m.use_nodes:continue
 tree=m.node_tree
 for grp in list(tree.nodes):
  if grp.type!='GROUP' or grp.label!='Actor-specific color':continue
  G=grp.node_tree
  if 'iris transfer' in G.name:
   outlet=G.nodes['Shaded surface']
   G.links.new(G.nodes['Physical veil'].outputs[0],outlet.inputs[0])
   connected=set()
   def visit(n):
    if n in connected:return
    connected.add(n)
    for socket in n.inputs:
     for edge in socket.links:visit(edge.from_node)
   visit(outlet);G.animation_data_clear()
   for n in list(G.nodes):
    if n not in connected:G.nodes.remove(n)
   G.name='67   /   Natural eye transmission';G.nodes['Workshop transmission'].inputs[1].default_value=.475
   grp.name=grp.label='Iris aperture and physical veil'
   continue
  source=grp.inputs[0].links[0].from_socket
  for edge in list(grp.outputs[0].links):tree.links.new(source,edge.to_socket)
  tree.nodes.remove(grp)
for release in ('67','69'):
 ctl=bpy.data.objects[release+'   CTRL   |   Exposure']
 del ctl['Capture'];ctl.name=release+'   CTRL   |   Stage'
for sc,code,title,ev in [(s,67,'The human eye',-1.38),(h,69,'In the glass',-.16)]:
 sc.name='%d   |   %s • physical'%(code,title);sc.use_fake_user=True
 sc.render.filepath='//Frames/Physical_%d_'%code
 sc['Playback']='Native surfaces only. No projected color or moving textures.'
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.view_settings.exposure=ev
 sc.cycles.samples=22;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True
 sc.cycles.adaptive_threshold=.052;sc.cycles.use_light_tree=True
 sc.cycles.sample_clamp_indirect=3.7
 sc.frame_set(3217 if code==67 else 3429)
for o in s.objects:
 if o.type!='LIGHT':continue
 if 'Cape return' in o.name:o.data.energy*=.21
 if 'Cloud' in o.name:o.data.energy*=.617
 if 'Flag edge' in o.name:o.data.energy*=1.34
s.camera.data.dof.use_dof=True;s.camera.data.dof.focus_distance=.419
s.camera.data.dof.aperture_fstop=47.2;s.camera.data.dof.aperture_blades=9
# Reciprocal lattice measured in the 424-pixel central lens crop. This is static
# manufactured surface UV, not a camera-projection node or a photographed image.
unit=float(np.load(ROOT/'Source/cowl.npz')['unit67'])
for o in s.objects:
 if o.type!='MESH' or 'diffuser' not in o.name:continue
 d=o.data;tab=d.uv_layers.get('Pattern')
 if not tab:continue
 co=np.empty(len(d.vertices)*3,np.float32);d.vertices.foreach_get('co',co)
 co=co.reshape(-1,3)[:,[0,2]]*[4./unit,-4./unit]
 pitch=co@np.array([[22.,13.],[-13.,21.]])/424.
 idx=np.empty(len(d.loops),np.int32);d.loops.foreach_get('vertex_index',idx)
 tab.data.foreach_set('uv',pitch[idx].astype('float32').ravel())
for m in list(bpy.data.materials):
 if not m.name.startswith('67'):continue
 if 'Revealing mesh' in m.name or 'Diffuser' in m.name:
  ramp=m.node_tree.nodes.get('Shaded relief')
  if ramp:
   ramp.color_ramp.elements[0].color=(.008,.046,.077,1.)
   ramp.color_ramp.elements[1].color=(.196,.46,.613,1.)
  bs=m.node_tree.nodes['Principled BSDF']
  bs.inputs['Emission Strength'].default_value=.067 if 'Revealing mesh' in m.name else .426
  bs.inputs['Coat Weight'].default_value=.017
  bs.inputs['Metallic'].default_value=.012
  bs.inputs['Specular IOR Level'].default_value=.103
  bs.inputs['Roughness'].default_value=.497
  m.node_tree.nodes['Pattern pitch'].inputs[1].default_value=(1.,1.,1.)
 if 'Catchlight' in m.name:
  bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Emission Color'].default_value=(.57,.87,1.,1.)
  bs.inputs['Emission Strength'].default_value=2.85
 if 'Scarlet knit' in m.name:
  m.node_tree.nodes['Pattern pitch'].inputs[1].default_value=(182.,75.,1.)
  m.node_tree.nodes['Emboss'].inputs['Strength'].default_value=.285
for txt in list(bpy.data.texts):bpy.data.texts.remove(txt)
readme=bpy.data.texts.new('00   /   Physical • optics and portrait')
readme.write("""Two physical Cycles scenes. No movies, sequences, actor projections or other animated image inputs.
67 | F3188–3268. The eye is behind a real aperture. Adjust 67 CTRL | Near eyepiece > Shutter, or Gaze trim.
69 | F3348–3453. The camera racks over the glove and parapet to a ray reflection. The actual bust is behind the taking camera.
Both are 3840 × 2160, active rows 280–1879, transparent outside. 24000/1001 fps. Center hero frames 3217 and 3429.
The 4K grain image on the reflected face provides a static high-frequency detail signal, not the photographic emission.
Source/build.py creates the editable calibrated parent project. Source/physical.py creates this independent packed version.
""")
bpy.context.preferences.filepaths.save_version=0
bpy.data.orphans_purge(do_recursive=True)
for im in bpy.data.images:
 print('IMAGE:',im.name,im.source,'packed:',bool(im.packed_file))
 assert im.source not in ('MOVIE','SEQUENCE')
 if im.source=='FILE':assert im.packed_file
assert not bpy.data.libraries and not bpy.data.movieclips
for g in bpy.data.node_groups:assert not g.name.startswith('FINISH'),g.name
path=ROOT/'Physical.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
print('PUBLISHED',path)

