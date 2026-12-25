"""S60 assembly. No script needed to play Slab.blend."""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shot import *
import lift
opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test='--test' in opts
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='SLAB   /   S60'
configure(sc)
h=lift.large(sc);s=lift.small(sc)
ctrl=finish.slider(col(sc,'08   /   Finish • pigment'))
if '--physical' not in opts:lift.register(sc,h,ctrl)
if '--quick' in opts:
    light=col(sc,'09 | provisional')
    g.area('Sun',light,(-4.,-3.,4.),(-2.,.0,1.967),175.,3.61,(.774,.897,1.))
    g.area('Bounce',light,(2.71,-2.44,3.37),(-2.,.0,1.967),187.,3.1,(.591,.736,.908))
    g.world(sc,(.723,.816,.82),.38)
else:
    import ceiling,fall
    ground,joists,pier=ceiling.dress(sc)
    block,geo=fall.breakout(sc)
    ceiling.light(sc)
    if '--physical' not in opts:
        ceiling.coat(sc,joists,pier,ctrl)
        fall.coat(sc,geo,ctrl)
sc.frame_set(2841)
if not test:
    if (HOME/'README.md').exists():bpy.data.texts.new('START HERE').write((HOME/'README.md').read_text())
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='BOTH';v.region_3d.view_camera_zoom=7.1
    bpy.ops.wm.save_as_mainfile(filepath=str(HOME/'Slab.blend'),compress=True)
else:
    sc.render.resolution_percentage=25 if '--wide' in opts else 17
    sc.cycles.samples=2
    if '--sharp' in opts:sc.render.use_motion_blur=False
    for s in opts:
        if not s.isdigit():continue
        sc.frame_set(int(s));sc.render.filepath=str(HOME/'build'/('c'+s+'.png'))
        bpy.ops.render.render(write_still=True)
        print('PROOF',s,flush=True)

