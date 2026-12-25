"""Offline Blender 4.5 build. Read README before rebuilding."""
from pathlib import Path
import bpy,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from forge import *
import mechanism

options=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
testing='--test' in options
if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
asset,controller=mechanism.build()
if not testing or '--rig' in options:
    bpy.data.libraries.write(str(root/'Gauntlet_Rig.blend'),{asset},fake_user=True,compress=True)
print('RIG',len(asset.all_objects),'objects',
    sum(len(o.data.vertices) for o in asset.all_objects if o.type=='MESH'),'vertices',flush=True)

def catalogue(sc):
    sc.name='02 | GX   •   MECHANISM'
    setup(sc,(1920,1300),9,testing,-1.51)
    world(sc,(.145,.179,.224),.52)
    sc.frame_start=1075;sc.frame_end=2810
    sc.collection.children.link(asset)
    stage=col('GX   /   Product lighting',sc.collection)
    q=Forge();q.box((0,0,-155),(165000,165000,20),material('Stage / obsidian',(.012,.019,.028),.24,.471,.29,.0001,119))
    q.bake('Plinth   /   shadow deck',stage,width=0.)
    c=(.058,0.,.004)
    area('GX | 01 Key',stage,(.33,.33,.54),c,10.7,.81,(1.,.907,.768),.29)
    area('GX | 02 Strip',stage,(-.2,-.25,.33),c,17.5,.85,(.656,.831,1.),.11)
    area('GX | 03 Bounce',stage,(-.34,.38,.122),c,6.9,.21,(.87,.929,1.),.54)
    area('GX | 04 Track',stage,(.46,-.17,.073),c,4.7,.24,(1.,.797,.57),.36)
    area('GX | 05 Low card',stage,(.39,.36,-.094),c,2.5,.25,(.54,.76,1.),.175)
    area('GX | 06 Dark side',stage,(.047,-.41,.024),c,2.04,.629,(.633,.78,.948),.24)
    cam=camera('02   |   Turntable',stage,(.6,.76,.352),c,lens=82.)
    sc.camera=cam
    stops=[
        (1075,33,15,.968,.058),(1105,47,15,.973,.058),(1132,78,12,.987,.058),
        (1155,149,19,1.16,.089),(1164,173,18,1.037,.061),(1304,198,8,1.01,.06),
        (1912,248,17,.971,.064),(2257,314,19,1.09,.093),(2289,338,24,1.151,.113),
        (2516,391,15,1.058,.077),(2604,434,9,1.19,.116),
        (2693,467,14,1.225,.116),(2759,533,16,1.085,.104),(2796,624,33,1.228,.114),
        (2805,646,28,1.069,.073),(2810,655,25,1.048,.068)]
    # Interpolate in polar space. Long Cartesian chords would cut through the prop.
    knots=np.asarray(stops,dtype=float)
    times=sorted(set([row[0] for row in stops]+list(range(1075,2811,6))))
    for f in times:
        ang,alt,r,xc=(np.interp(f,knots[:,0],knots[:,j]) for j in range(1,5))
        r*=float(np.interp(f,[1075,1920,2235,2794,2810],[1.038,1.038,1.087,1.087,1.044]))
        target=V((xc,0,.008));cam.location=target+V((cos(rad(alt))*cos(rad(ang)),cos(rad(alt))*sin(rad(ang)),sin(rad(alt))))*r
        aim(cam,target);cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
    # Avoid Euler discontinuities about the turntable.
    for curve in cam.animation_data.action.fcurves:
        if curve.data_path=='rotation_euler' and curve.array_index==2:
            old=None
            for j,k in enumerate(curve.keyframe_points):
                t=k.co.y
                if old is not None:t-=round((t-old)/TAU)*TAU
                k.co.y=t;old=t;k.interpolation='BEZIER';k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
            curve.update()
    for f,txt in [(1105,'A   |   floor / loaded'),(1155,'B   |   catch'),(1164,'C   |   release'),
        (1912,'D   |   fold'),(2289,'E   |   first pulse'),(2604,'F   |   charge'),
        (2759,'G   |   squeeze'),(2798,'H   |   overload'),(2809,'I   |   dark')]:
        sc.timeline_markers.new(txt,frame=f)
    glow(sc,.49,1.94)
    sc.frame_set(1105)
sc=bpy.context.scene
catalogue(sc)
if '--insert' in options:
    import insert
    cut=insert.assemble(asset,testing)
    bpy.context.window.scene=cut
    cut.frame_set(1105)
if not testing:
    if (root/'README.md').exists():bpy.data.texts.new('START HERE').write((root/'README.md').read_text())
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='BOTH';v.region_3d.view_camera_zoom=5.2
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Gauntlet.blend'),compress=True)


if '--catalogue' in options:
    for f,name in [(1105,'GX01_Brass'),(2604,'GX02_Charge'),(1155,'GX03_Receive')]:
        render(sc,name,f,36 if testing else 100,testing)
if '--insert' in options:
    if '--qa' in options:
        for frame in [1078,1094,1120,1127,1143,1149]:
            render(cut,'GX_check_'+str(frame),frame,16,True)
    if '--floor' in options:
        render(cut,'GX04_Floor',1105,25 if testing else 100,testing)
    if '--launch' in options:
        render(cut,'GX05_Loaded',1138,25 if testing else 100,testing)
        render(cut,'GX06_Flight',1147,25 if testing else 100,testing)
