"""Inspect native rig controls for finishing, no renders."""
from pathlib import Path
import bpy,os,sys,numpy as np,json
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1];os.chdir(root)
D=Path('critique/MotionDesk');D.mkdir(exist_ok=True,parents=True)
def xyz(v):return [round(float(x),6) for x in v]
def clip(s,r):
    c=world_to_camera_view(s,s.camera,r)
    return xyz((480*c.x,100.25+(.5-c.y)*s.render.resolution_y/8.,c.z))
for n,frames in [('Snarl',[3143]),('Resolve',[3295]),('Slab',[2835,2841]),('Catch',list(range(1151,1168))),('Recovery',[473,481,491,503,517])]:
    bpy.ops.wm.open_mainfile(filepath=str((Path('studio/Remaster')/(n+'.blend')).resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.frame_set(frames[0]);bpy.context.view_layer.update()
    info={}
    for o in s.objects:
        a=info[o.name]=dict(parent=o.parent.name if o.parent else None,type=o.type,local=xyz(o.location),world=xyz(o.matrix_world.translation),rotation=xyz(o.rotation_euler),quaternion=xyz(o.rotation_quaternion),worldQ=xyz(o.matrix_world.to_quaternion()),scale=xyz(o.scale),visible=not o.hide_render)
        if o.type=='LIGHT':a.update(power=o.data.energy,color=xyz(o.data.color))
        if o.type=='MESH':
            m=o.data;bb=m.shape_keys
            vertices=bb.key_blocks[0].data if bb else m.vertices
            if not len(vertices):continue
            v=np.zeros(len(vertices)*3,'f');vertices.foreach_get('co',v);v=v.reshape(-1,3)
            a.update(verts=len(vertices),bounds=[xyz(v.min(0)),xyz(v.max(0))],materials=[mat.name for mat in m.materials if mat][:9])
            if bb:a.update(keys={k.name:round(k.value,6) for k in bb.key_blocks})
    moving={}
    for f in frames:
        s.frame_set(f);bpy.context.view_layer.update();q=s.camera;d=q.data
        t=moving[f]=dict(lens=d.lens,shift=[d.shift_x,d.shift_y],sensor=d.sensor_width,focus=d.dof.focus_distance,stop=d.dof.aperture_fstop,position=xyz(q.matrix_world.translation),quaternion=xyz(q.matrix_world.to_quaternion()),rigs={})
        for ob in s.objects:
            if ob.type=='ARMATURE':
                t['rigs'][ob.name]={b.name:[xyz(ob.matrix_world@b.head),clip(s,ob.matrix_world@b.head)] for b in ob.pose.bones if b.name.split('.')[0] in ('Head','Chest','UpperArm','Hand','Pelvis','Forearm','Thigh','Shin','Foot','Neck','Index','Thumb')}
    fn=D/(n+'_probe.json');fn.write_text(json.dumps({'objects':info,'frames':moving},indent=1,ensure_ascii=False))
    print('PROBED',n,fn.stat().st_size,flush=True)
