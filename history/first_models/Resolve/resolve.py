"""Full gate, native S68 performance. The saved Resolve.blend is self-contained."""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'Snarl')]
from motion import *
import rafters
T=range(3269,3348);K=UNIT/250.;SRC=HERE/'reference'
GRID=np.loadtxt(SRC/'structure.csv',delimiter=',',skiprows=1)
options=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test='--test' in options
def map_gate(x,y,d):return V(((x-466.)*K,d,(155.-y)*K))
def configure(sc):
    g.setup(sc,(3840,2160),16,False,0.,True)
    sc.render.threads=2
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.render.use_motion_blur=True;sc.render.filepath='//frames/Resolve_'
    sc.frame_start=T[0];sc.frame_end=T[-1]
    c=col(sc,'00   /   Fitted close lens')
    cam=g.camera('S68 | Resolve • parallel gate',c,O,Y,176.)
    cam.data.type='ORTHO';cam.data.ortho_scale=960.*K
    cam.data.sensor_fit='HORIZONTAL';cam.data.display_size=.17;cam.data.clip_start=.041
    for f,sx,sy,roll,dx,dy in GRID:
        key(cam,int(f),map_gate(480.-dx,270.-dy,0.),r(x=90.))
        sc.render.motion_blur_shutter=interp([(3269,.287),(3276,.273),(3286,.219),(3295,.091),
            (3307,.193),(3315,.441),(3317,.287),(3323,.257),(3331,.164),(3337,.216),(3347,.301)],f)[0]
        sc.render.keyframe_insert(data_path='motion_blur_shutter',frame=int(f))
    sc.camera=cam;linear(cam);action_name(cam,'Camera | Beam tracking')
    for f,k in [(3269,'01 | Teeth'),(3277,'02 | Jaw drop'),(3286,'03 | Release'),(3295,'04 | Glance'),
       (3307,'05 | Knitted brow'),(3315,'06 | Blink'),(3317,'07 | Pinch'),(3326,'08 | Seal'),
       (3331,'09 | Dip'),(3338,'10 | Rise'),(3347,'11 | Cut')]:sc.timeline_markers.new(k,frame=f)
    return cam
def performer(sc):
    dest=col(sc,'01   /   Hulk • eye level')
    with bpy.data.libraries.load(str(HERE.parent/'Giant'/'Giant.blend'),link=False) as (a,b):
        b.collections=[next(n for n in a.collections if phrase in n) for phrase in ['RIG','Relightable mesh instances']]
    rig,parts=b.collections;dest.children.link(rig);dest.children.link(parts)
    def handle(prefix):return next(o for o in rig.all_objects if o.name.startswith(prefix))
    base=handle('00 | Base');shoulder=handle('02 | Posture')
    placement=empty(dest,'CTRL | S68 placement',None,.287)
    placed=empty(dest,'Lift | Fixed to stage',placement,.109)
    placed.scale=(UNIT,)*3
    base.parent=placed;shoulder.parent=placed;shoulder.animation_data_clear()
    for f,sx,sy,roll,dx,dy in GRID:
        key(placed,int(f),map_gate(466.-dx,155.-dy,B))
        key(shoulder,int(f),V((sx/250.,0.,-sy/250.)),r(y=roll))
    linear(shoulder);linear(placed);action_name(shoulder,'Hulk | Breathing and shoulder web')
    action_name(placed,'Hulk | Stage lock')
    objects=list(parts.all_objects)
    for o in objects:
        if 'Pinna' in o.name and o.name.endswith('L'):o.location+=V((-.079,.034,.017))
        if not o.data.shape_keys:continue
        deformation(o)
        for k in list(o.data.shape_keys.key_blocks)[1:]:
            if 'Snarl' not in k.name:continue
            for f,x,v in [(3269,.82,.67),(3273,.64,.58),(3277,.42,.48),(3281,.221,.319),
                    (3288,.061,.125),(3295,0.,0.),(3308,.04,.08),(3317,.12,.236),(3327,.0,.05),
                    (3335,.025,.083),(3347,.016,.051)]:
                k.value=x if 'crowns' in k.name else v
                k.keyframe_insert(data_path='value',frame=f)
    print('HULK',len(objects),'parts',flush=True)
    return objects
def ortho_uv(sc,ob,box,layer,base=False,coords=None):
    cam=sc.camera
    q=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    vertices=ob.data.vertices if base or len(q.data.vertices)!=len(ob.data.vertices) else q.data.vertices
    if coords is None:
        coords=np.empty(len(vertices)*3,dtype='f')
        vertices.foreach_get('co',coords)
        coords=coords.reshape(-1,3)
    assert len(coords)==len(ob.data.vertices)
    m=np.asarray(cam.matrix_world.inverted_safe()@q.matrix_world,dtype='d')
    xyz=np.einsum('ij,kj->ik',coords,m[:3,:3])+m[:3,3]
    px=480.+xyz[:,0]*960./cam.data.ortho_scale
    py=270.-xyz[:,1]*960./cam.data.ortho_scale
    x,y,x2,y2=box
    uv=np.stack([(px-x)/(x2-x),(y2-py)/(y2-y)],axis=-1)
    idx=np.empty(len(ob.data.loops),dtype=np.int32)
    ob.data.loops.foreach_get('vertex_index',idx)
    dest=ob.data.uv_layers.new(name=layer,do_init=False)
    dest.data.foreach_set('uv',np.asarray(uv[idx],dtype=np.float32).ravel())
def register(sc,actor,bay):
    finish.project=ortho_uv
    control=finish.slider(col(sc,'04   /   Finish • fixed model UVs'))
    face=[o for o in actor if not any(t in o.name for t in ('Pectoral','Nape','Silk','Groom'))]
    back=[o for o in actor if any(t in o.name for t in ('Pectoral','Nape','Silk'))]
    opts=[
       (3269,190,[(3269,.988),(3270,.974),(3273,.887),(3275,.438),(3277,.0)]),
       (3277,173,[(3270,0.),(3273,.319),(3275,.81),(3277,.988),(3282,.939),(3285,.873),(3290,.49),(3294,.0)]),
       (3295,169,[(3280,0.),(3285,.387),(3291,.894),(3295,.994),(3302,.984),(3308,.943),(3311,.828),(3315,.073),(3317,.0)]),
       (3317,146,[(3310,0.),(3313,.397),(3315,.936),(3317,.985),(3321,.982),(3324,.711),(3328,.0)]),
       (3331,158,[(3321,.0),(3324,.479),(3326,.921),(3331,.989),(3335,.93),(3339,.781),(3345,.0)]),
       (3347,188,[(3335,.0),(3338,.271),(3341,.764),(3345,.956),(3347,.989)])]
    refs=[(f,SRC/('Face%d.png'%f),(x,69,x+575,470),w,1.) for f,x,w in opts]
    finish.calibrate(sc,face,refs,control,'Face')
    paints=finish.calibrate(sc,back,[(3295,SRC/'Strands3295.png',(0,69,960,470),.975,1.)],control,'Harness')
    for m in paints:
        t=m.node_tree
        for n in t.nodes:
            if n.type=='TEX_IMAGE' and n.image and 'Harness /' in n.image.name:n.extension='EXTEND'
        core=next(n for n in t.nodes if n.type=='MIX_SHADER' and n.label=='Study / calibrated')
        shade=t.nodes.new('ShaderNodeBsdfDiffuse');shade.location=(core.location.x-472,core.location.y+362)
        shade.inputs[0].default_value=(.005,.012,.013,1.)
        fade=t.nodes.new('ShaderNodeMixShader');fade.location=(core.location.x-243,core.location.y+311)
        fade.inputs[0].default_value=.772
        t.links.new(core.inputs[1].links[0].from_socket,fade.inputs[1]);t.links.new(shade.outputs[0],fade.inputs[2]);t.links.new(fade.outputs[0],core.inputs[1])
    finish.calibrate(sc,bay,[(3295,SRC/'Overhead3295.png',(0,69,960,276),.973,1.)],control,'Rafters')
    return control
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='RESOLVE   /   S68'
configure(sc);actor=performer(sc)
rafters.VIEWS[3143]=SimpleNamespace(p=map_gate)
bay=rafters.build(sc);rafters.lights(sc)
look=register(sc,actor,bay)
sc.frame_set(3295)

if not test:
    if (HERE/'README.md').exists():bpy.data.texts.new('START HERE').write((HERE/'README.md').read_text())
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='BOTH';v.region_3d.view_camera_zoom=7.1
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Resolve.blend'),compress=True)
else:
    sc.render.resolution_percentage=25 if '--wide' in options else 17
    sc.cycles.samples=2
    if '--sharp' in options:sc.render.use_motion_blur=False
    for s in options:
        if s.startswith(('x','p')) and s[1:].isdigit():f=int(s[1:]);look['pigment']=.0
        elif s.isdigit():f=int(s);look['pigment']=1.
        else:continue
        look.update_tag();sc.frame_set(f);sc.render.filepath=str(HERE/'build'/('c'+s+'.png'))
        bpy.ops.render.render(write_still=True)
        print('PROOF',s,flush=True)

