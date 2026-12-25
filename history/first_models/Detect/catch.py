"""S21. An independent rigid glove approaches the rider, slips over his hand, latches and charges."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE),str(BASE.parent/'Relay'),str(BASE.parent/'Unit'),str(BASE.parent/'Gauntlet')]
from stage import *
import attach,dress
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
data={int(k):v for k,v in json.loads((BASE/'catch.json').read_text()).items()}
sc=dress.scene('CATCH   /   S21',1151,1167,ev=-1.41,blur=.371)
sc.render.resolution_y=2160
bg=sc.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.61,.798,.947,1.);bg.inputs['Strength'].default_value=.0378
c=coll(sc,'00  /  Chassis and taking lens')
d=bpy.data.cameras.new('21  |  Catch   •   64 to 61 mm');d.clip_start=.018;d.clip_end=117.;d.sensor_fit='HORIZONTAL';d.sensor_width=36.;d.passepartout_alpha=1.
a=ob(c,d.name,d);sc.camera=a;d.display_size=.119
sc.timeline_markers.new('S21   /   Receive',frame=1151).camera=a
for f,name in [(1153,'Flyby'),(1155,'Snap'),(1157,'Open'),(1163,'Seated')]:sc.timeline_markers.new(name,frame=f)
d.dof.use_dof=True;d.dof.aperture_blades=7;d.dof.aperture_fstop=4.13
def point(f,u,v,d):
    s=data[f];q=M(s['axes']);F=s['lens']/.0375
    return V(s['eye'])+q@V(((u-480.)*d/F,d,(270.-v)*d/F))
for f,row in data.items():
    tx(a,f,V(row['eye']),M(row['axes'])@R(90))
    d.lens=row['lens'];d.keyframe_insert('lens',frame=f)
    d.dof.focus_distance=row['depth']-.088;d.dof.keyframe_insert('focus_distance',frame=f)
linear(a);linear(d)
actors=dress.actors(sc,coll(sc,'01  /  Swing in'),BASE/'catch.npz',{0:[(1151,1167)]},[])
rig=actors[0];rig.scale=(1.075,)*3
socket,ctrl,gx=attach.standoff(rig,side='R',scene=sc,link=False)
attach.release_action(ctrl)
guide=socket.parent;home=socket.rotation_quaternion.to_matrix()@R(61)
# XR is the terminal hinge orientation relative to the character's metacarpal.
rowposes=[(1151,1319,489,.949,18.,12.,-5.),(1152,943.,377.,1.041,23.,15.,5.),
          (1153,686.,300.,1.25,28.,13.,-2.),(1154,334.,220.,1.547,32.,11.,-9.),(1155,211.,177.,1.779,45.,4.,17.)]
hits={}
for f,row in data.items():
    sc.frame_set(f);bpy.context.view_layer.update()
    w=guide.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy()
    xyz=O.copy();rt=home.copy()
    if f<=1155:
        x,y,depth,turn,tilt,roll=I(rowposes,f)
        # Main chassis flying down and left. No cut, replacement geometry or animated visibility.
        rot=M(row['axes'])@R(roll,tilt,turn)@R(14.,0.,0.)
        center=point(f,x,y,depth)
        reach=center-rot@V((.047,.0,.003))
        xyz=w.inverted_safe()@reach
        rt=w.to_3x3().normalized().transposed()@rot
        if f==1155:
            xyz*=.53;rt=rt.to_quaternion().slerp(home.to_quaternion(),.711).to_matrix()
    tx(socket,f,xyz,rt)
    hits[f]=w@xyz
    deploy,jaw,grip,panel,charge=I([(1151,.068,.24,.531,.707,.043),(1153,.266,.55,.797,.876,.051),(1155,.341,.913,.984,.975,.093),
          (1156,.299,.955,.948,.981,.044),(1158,.194,.878,.658,.976,.041),(1161,.144,.817,.221,.986,.027),
          (1163,.086,.783,.105,.955,.027),(1165,.017,.734,.053,.936,.029),(1167,.0,.615,.0,.958,.033)],f)
    for n,v in zip(['deploy','jaw','grip','panel','charge'],[deploy,jaw,grip,panel,charge]):
        ctrl[n]=float(v);ctrl.keyframe_insert(data_path='["'+n+'"]',frame=f,group='Catch and power')
linear(socket);linear(ctrl)
socket.animation_data.action.name='S21  /  Arrival in right wrist basis'
ctrl.animation_data.action.name='S21  /  Dual-jaw retention'
# A recoiling strand remains bound to the two devices until release.
wire=mat('Pickup   /   Silk',(.435,.518,.593),.276,.366,.46,.000028,532.)
for j in range(3):
    c1=ob(c,'Flyback   /   %d'%j)
    seq=[];t=np.linspace(0.,1.,58)
    for f in range(1151,1156):
        start=V(data[f]['wrist']);end=hits[f]
        Q=M(data[f]['axes']);p=[]
        for h in t:
            base=start.lerp(end,h)
            x=sin(h*pi)*(1.001+.12*sin(2*pi*h))
            y=(.092*sin(h*2.*pi+f*.926)+.041*cos(h*3.7*pi+.54*f))*(1.-.146*(f-1151))
            p.append(base+Q@V((0.,-.085*x,x*y+.00191*j*cos(h*15.+j))))
        seq.append(sweep(p,.00119 if not j else .000357,5))
    a1=mesh(c,'Trailing pickup   /  %d'%j,seq[0],rings(len(t),5),wire)
    a1.shape_key_add(name='Tether')
    for i,k in enumerate(seq[1:],1):
        key=a1.shape_key_add(name='Recoil   /   %d'%(1151+i));key.data.foreach_set('co',k.astype('f').ravel())
        for t1,v in [(1150+i,0.),(1151+i,1.),(1152+i,0.)]:key.value=v;key.keyframe_insert(data_path='value',frame=t1)
    show(a1,1151,1155)
# The upper stair window. Genuine steel lattice, glowing panes, bent lighting truss.
c=coll(sc,'02  /  South stairwell')
steel=mat('Balustrade   /   enamel',(.027,.039,.072),.388,.474,.53,.00043,185.)
lead=mat('Lattice   /   cold iron',(.091,.122,.137),.697,.337,.38,.00051,89.)
sky=bpy.data.materials.new('Stairwell  /  sky');sky.use_nodes=True;g=sky.node_tree
e=g.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(.816,.932,1.,1.);e.inputs['Strength'].default_value=14.7
g.links.new(e.outputs[0],g.nodes.get('Material Output').inputs[0]);e.location=(-177,98)
if hasattr(sky.cycles,'emission_sampling'):sky.cycles.emission_sampling='NONE'
for j in range(-2,3):
    x=j*1.514-.38
    board(c,'Southern skylight',(x,3.52,2.217),(1.386,.053,3.79),sky,bev=.0)
    board(c,'Pier',(x-.707,3.414,2.217),(.287,.442,4.32),steel,bev=.015)
    for dx in [-.54,-.18,.18,.54]:board(c,'Steel   /   upright',(x+dx,3.361,2.32),(.016,.045,4.394),lead,bev=.004)
    for k in range(8):board(c,'Steel   /   horizontal',(x,3.365,.475+k*.532),(1.289,.04,.016),lead,bev=.005)
    for dx in [-.563,.563]:board(c,'Frame',(x+dx,3.281,2.216),(.05,.112,4.31),lead,bev=.008)
for x in [-1.53,1.07]:
    for r in [-1.,1.]:board(c,'Scaffold',(x+r*.236,2.249,1.59),(.025,.044,1.45),lead,rot=R(y=-r*34.),bev=.003)
board(c,'Flag',(.0,2.865,.12),(4.857,1.12,.227),steel)
board(c,'Service slabs',(.0,1.191,-.062),(6.53,5.33,.12),steel)
for o in c.objects:o.visible_shadow=False
lamp(c,'Sun   /   east bounce',(1.044,.256,2.42),(.148,.0,1.72),56.,.864,(1.,.853,.767),1.13)
lamp(c,'Sun   /   west bounce',(-1.411,.232,2.067),(.0,.0,1.89),28.,1.041,(.692,.861,1.),1.35)
lamp(c,'Slate fill',(-.418,-1.742,2.421),(-.18,-.095,1.737),5.91,1.44,(.557,.713,.93),.638)
lamp(c,'Rim   /   keylight',(-.163,1.274,2.841),(-.7,.0,1.671),61.,1.89,(.723,.871,.91),.803)
dress.glowstage(sc,.233,.425,4.9)
sc.frame_set(1158);bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=6.
        v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True
bpy.ops.outliner.orphans_purge(do_recursive=True)
for lib in list(bpy.data.libraries):
    if not tuple(lib.users_id):bpy.data.libraries.remove(lib)
print('CATCH',len(sc.objects),len(bpy.data.libraries),flush=True)
if '--test' in args:
    sc.render.resolution_percentage=14;sc.cycles.samples=2;sc.render.use_motion_blur='--blur' in args
    sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.use_persistent_data=True
    for t1 in args:
        if t1.isdigit():
            sc.frame_set(int(t1));sc.render.filepath=str(BASE.parent.parent/'work'/'Recovery'/('c'+t1+'.png'))
            bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'Catch.blend'),compress=True)

