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
for n,frames in [["Collapse",[2028,2031,2036,2042,2049,2055,2060,2065,2070,2075,2080,2085,2090,2096,2100,2105,2110,2116,2121,2127,2132,2136,2140,2146,2154,2163,2176,2187]],["Gravity",[2188,2194,2201,2209,2218,2223,2228,2235,2242,2248,2254,2263,2271,2278,2284,2288,2291,2294,2299,2304,2307,2309,2312,2317,2320,2325,2334,2341]],["Rush",[2567,2571,2576,2582,2587,2590,2593,2597,2600,2602,2605,2607,2611,2615,2619,2622,2625,2629,2633,2636,2640,2643,2646,2650,2654,2658,2662,2666]],["Collision",[2342,2356,2371,2384,2394,2406,2417,2428,2437,2444,2450,2456,2462,2468,2475,2482,2488,2494,2501,2509,2517]]]:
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
