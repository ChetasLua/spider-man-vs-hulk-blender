"""Native reconstruction of both POV inserts. Use --second for shot 41."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
import contact,anatomy
opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
a='--second' not in opts
times=S39 if a else S41
name='Relay' if a else 'Reseat'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='RELAY   /   S39' if a else 'RESEAT   /   S41'
cam=camera(sc,times);actor=anatomy.suite(sc,times)
beacon,trajectory=contact.seat(sc,times)
left=contact.left(sc,times,trajectory)
right=contact.right(sc,times)
if '--bare' not in opts:
    import optics
    optics.attach(sc,times)
sc.frame_set(1939 if a else 2018);bpy.context.view_layer.update()
for v in bpy.context.screen.areas:
    if v.type=='VIEW_3D':
        area=v.spaces.active;area.overlay.show_overlays=False;area.region_3d.view_perspective='CAMERA'
        area.shading.type='SOLID';area.shading.color_type='MATERIAL';area.shading.show_cavity=True
        area.region_3d.view_camera_zoom=7.
if (ROOT/'README.md').is_file():bpy.data.texts.new('START HERE').write((ROOT/'README.md').read_text())
bpy.ops.outliner.orphans_purge(do_recursive=True)
print('READY',name,len(sc.objects),sum(len(o.data.vertices) for o in sc.objects if o.type=='MESH'),flush=True)
if '--test' in opts:
    work=ROOT.parent.parent/'work'/'POV'
    work.mkdir(exist_ok=True)
    sc.render.resolution_percentage=20 if '--wide' not in opts else 25
    if sc.use_nodes:
        for p in sc.node_tree.nodes:
            if p.type=='BLUR':p.inputs['Size'].default_value=tuple(x*sc.render.resolution_percentage/100. for x in p.inputs['Size'].default_value)
    sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.samples=2
    if '--sharp' in opts:sc.render.use_motion_blur=False
    for s in opts:
        if not s.isdigit():continue
        sc.frame_set(int(s));sc.render.filepath=str(work/('c'+s+'.png'))
        bpy.ops.render.render(write_still=True)
        print('PROOF',s,flush=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/(name+'.blend')),compress=True)

