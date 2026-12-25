"""1035–1074 | Scan. Reverse bearing on the held Regency opening and pan to Gauntlet f1075."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE),str(BASE.parent/'Relay'),str(BASE.parent/'Gauntlet')]
from stage import *
import forge as g,insert,visor
options=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='DETECT   /   S19a'
sc.frame_start=1035;sc.frame_end=1074;sc.frame_set(1035)
g.setup(sc,(3840,2160),24,False,-.79,True);sc.render.motion_blur_shutter=.457
sc.render.use_motion_blur=True;sc.render.filepath='//Frames/';sc.render.image_settings.color_mode='RGB'
g.world(sc,(.067,.099,.121),.346)
for t,exp in [(1035,-1.546),(1062,-1.45),(1067,-.79),(1074,-.79)]:
    sc.view_settings.exposure=exp;sc.view_settings.keyframe_insert('exposure',frame=t)
# The first shot's physical negative is separated from the reverse-angle by the real camera.
with bpy.data.libraries.load(str(BASE.parent/'Gauntlet'/'Gauntlet.blend'),link=False) as (src,dst):
    dst.collections=['01  /  Floor pickup','02  /  Wet aggregate','03  /  Lost gear','05  /  Daylight']
for c in dst.collections:sc.collection.children.link(c)
for obj in list(sc.objects):
    if obj.name.startswith('24d |'):bpy.data.objects.remove(obj,do_unlink=True)
c=coll(sc,'00  /  Instrument sight')
f=insert.FX_A
a=g.camera('19a | Scanner   •   103.875 mm',c,insert.A_CAM,insert.P+insert.FLOOR@insert.A_ANCHOR,lens=f*.0375)
sc.camera=a
marker=sc.timeline_markers.new('S19   /   Vital scan',frame=1035);marker.camera=a
basis=a.rotation_euler.to_quaternion()
lib=BASE.parent/'Regency'/'scratch'/'Regency975.blend'
with bpy.data.libraries.load(str(lib),link=False) as (src,dst):
    dst.collections=[next(k for k in src.collections if 'Held at 975' in k)]
room=dst.collections[0]
for o in list(room.all_objects):
    if ('Left lift' in o.name and o.type=='EMPTY') or 'Haze' in o.name:o.hide_render=True
c=coll(sc,'04  /  Rupture')
rr=ob(c,'Reprojected hall   /   metric anchor')
rr.instance_type='COLLECTION';rr.instance_collection=room
rr.rotation_euler.z=pi;rr.location=(.003,-9.315,-.013)
hole=rr.location+V((1.07,0.,1.014))
edge=mat('Throat   /   Steel skin',(.036,.051,.057),.712,.49,.93,.004,166.)
glint=mat('Throat   /   Torn edges',(.164,.213,.222),.63,.413,.965,.007,139.)
shadow=mat('Throat   /   Service void',(.007,.012,.016),.053,.73,.59,.004,172.)
# Segmented bucket-shaped access throat, fractured ribs and tangles.
rng=np.random.default_rng(72)
for j in range(8):
    origin=hole+V((-.071*j,-.34*j-.073,-.088*j))
    n=16
    for k in range(n):
        angle=k*2.*pi/n;h=.638+.089*rng.normal()
        block=board(c,'Severed lip',origin+V((.94*h*sin(angle),.112*rng.random(),1.24*h*cos(angle))),
            (.312,.313,.133),edge if rng.random()<.69 else glint,
            R(rng.normal()*13,np.degrees(angle)+rng.normal()*26,rng.normal()*8),.018)
        if j<2 and k in [4,5,8,15]:block.hide_render=True
board(c,'Shaft end',hole+V((-.429,-2.3,-.116)),(2.81,.12,2.611),shadow,bev=.0)
lamp(c,'Service light   /   blue return',hole+V((.036,-.338,.197)),hole+V((-.302,-1.242,-.25)),5.26,.56,(.371,.751,.887),.349)
lamp(c,'Brass bleed',hole+V((-.52,.663,.202)),hole+V((-.801,.0,.369)),2.65,.327,(1.,.561,.226),.442)
# Twisted mailbox post and exposed terminal.
board(c,'Post',hole+V((1.446,2.022,.004)),(.102,.134,2.007),edge,R(y=12.),.006)
board(c,'Anodized edge',hole+V((1.395,2.102,.004)),(.016,.078,2.007),glint,R(y=12.),.003)
board(c,'Kink',hole+V((1.56,2.11,.786)),(.51,.096,.071),edge,R(y=9.),.008)
# Exact tracking coordinates of the far wall while the head-mounted optic is held.
WALL=[(1035,492,267,-.25),(1040,506,268,-.16),(1045,487,276,-.36),(1051,496,268,-.14),
      (1055,490,256,-.07),(1058,465,247,-.03),(1060,443,234,.39),(1061,413,213,.61),
      (1062,381,187,.29),(1063,358,171,.52)]
# Continue the actual tracking move into shot 19 through the same tracked contact.
FLOOR=[(1063,-163.,483.),(1065,-196.,303.),(1067,-166.,189.),(1068,-158.,137.),
       (1069,-146.,125.),(1071,-171.,166.),(1072,-173.,123.),(1073,-162.,111.),(1074,-143.,96.),(1075,-102.,111.)]
def ray(u,v):return unit(((u-480)/f,(270-v)/f,-1.))
def aim(f0):
    u,v,tw=I(WALL,f0)
    far=(hole-insert.A_CAM).to_track_quat('-Z','Y')@ray(u,v).rotation_difference(-Z)@Quaternion(Z,rad(tw))
    u,v=I(FLOOR,f0)
    near=basis@ray(u,v).rotation_difference(-Z)
    return far.slerp(near,smooth((f0-1061.5)/5.17))
for k in range(1035,1076):tx(a,k,None,aim(k))
linear(a)
for t,n in [(1044,'Trace'),(1051,'Departure'),(1063,'Tilt'),(1068,'Baton')]:sc.timeline_markers.new(n,frame=t)
visor.drawings(sc,a,[(0.,0.)],f)
fixed=bpy.data.objects['HUD | Lens markings']
vc=fixed.users_collection[0]
def material(n):return bpy.data.materials['Visor | '+n]
gold=material('display');hot=material('filament');dark=material('ink');wire=material('wire');amber=material('tracking');dim=material('marker')
for o in list(vc.objects):
    if 'Fixed field markings' in o.name:
        o.animation_data_clear();o.hide_render=False;o.hide_viewport=False
for first,last,stamp in [(1035,1038,'57'),(1039,1062,'56'),(1063,1074,'55')]:
    h=visor.HUD(vc,fixed)
    h.type(56,235,'DETONATION IN',3.51,amber,38.);h.rect(57,242,77.5,18.5,amber)
    h.type(62,246,'00:01:'+stamp,10.4,dark,66.1)
    h.bake('Time left   •   '+stamp,first,last)
track=ob(vc,'Detector   /   changing radius',parent=fixed)
for j in [-1,1]:
    h=visor.HUD(vc,track)
    for dx,dy in [(0.,0.),(j*3.1,0.)]:
        for sy in [-1,1]:
            h.stroke(355+j*47+dx,323,355+j*74+dx,323+sy*30,.847,amber)
            h.stroke(355+j*69+dx,323+sy*25,355+j*74+dx,323+sy*30,.914,hot)
    h.bake('Life trace   /   '+str(j),1043,1063)
for k in range(1042,1065):
    u,v,scale=I([(1042,591,259,.13),(1046,555,259,1.18),(1051,564,259,1.04),(1056,557,253,1.08),(1060,477,244,1.03),(1063,390,193,.63),(1064,363,185,.0)],k)
    tx(track,k,V(((u-355)*.001,(323-v)*.001,.000021)),None,float(scale))
h=visor.HUD(vc,track);h.type(432,261,'SEARCHING FOR CONTACT',4.63,gold,116.)
h.type(432,270,'ALERT   /   RAPID MOVEMENT',3.27,amber,91.)
h.rect(432.,278.,103.,.68,hot,.051)
h.bake('Lockout',1048,1063)
for k,(u,v,w,h0) in enumerate([(283,294,83.,52.),(435,288,68.,49.),(441,284,72.,47.),(346,224,122.,69.),(264,186,70.,74.)]):
    h=visor.HUD(vc,fixed);h.box(u,v,w,h0,wire,.48)
    h.bake('Scan crossing %d'%k,1064+k,1066+k)
g.glow(sc,.62,1.47)
bpy.ops.outliner.orphans_purge(do_recursive=True)
sc.frame_set(1051);bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        o=area.spaces.active;o.overlay.show_overlays=False;o.region_3d.view_perspective='CAMERA';o.region_3d.view_camera_zoom=6.3
        o.shading.color_type='MATERIAL';o.shading.show_cavity=True
for lib in list(bpy.data.libraries):
    if not tuple(lib.users_id):bpy.data.libraries.remove(lib)
print('DETECT',len(sc.objects),[x.filepath for x in bpy.data.libraries],flush=True)
for lib in bpy.data.libraries:print('LIB',lib.name,[i.name for i in lib.users_id][:15],flush=True)
if '--survey' in options:
    for uv in [(172,288),(380,310),(477,273),(501,396),(613,409),(750,253),(411,181)]:
        v=a.matrix_world.to_quaternion()@ray(*uv)
        h,p,n,i,o,w=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),a.location+v*.58,v)
        print('RAY',uv,h,o.name if o else '',list(p))
elif '--test' in options:
    sc.render.resolution_percentage=13;sc.cycles.samples=1
    sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.use_motion_blur='--blur' in options
    sc.render.use_persistent_data=True
    if '--gpu' in options:
        gs=bpy.context.preferences.addons['cycles'].preferences;gs.compute_device_type='OPTIX';gs.refresh_devices()
        for dev in gs.devices:dev.use=dev.type=='OPTIX'
        sc.cycles.device='GPU';sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=True
    for n in sc.node_tree.nodes:
        if n.type=='BLUR':n.inputs['Size'].default_value=tuple(.13*u for u in n.inputs['Size'].default_value)
    for k in options:
        if k.isdigit():
            sc.frame_set(int(k));sc.render.filepath=str(BASE.parent.parent/'work'/'Recovery'/('c'+k+'.png'))
            bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'Detect.blend'),compress=True)

