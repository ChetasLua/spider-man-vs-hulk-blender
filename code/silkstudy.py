import sys,os,bpy,json,time,math,re,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'code'));sys.dont_write_bytecode=True
from lab import openfile,lampconfig,loadmods,audit,atomic,CASES,blocks,select,SHOTS
from mathutils import Vector,Matrix,Quaternion,Euler
from collections import Counter
def seed(t):
    path=Path('../Fight_Native_R2_1232')
    return path/('critique/Alternates/Performance.blend' if t=='Snarl' else 'studio/Remaster/'+t+'.blend')
def vec(v,n=3):return [round(p,n) for p in v]
def opens(t):return openfile(seed(t))

from gafferdesk import anim
from bpy_extras.object_utils import world_to_camera_view
for t in ['FirstStrike','Corridor','Inversion','Lattice']:
    s=opens(t);info=[]
    for f in {'FirstStrike':[411,425,435,443,448,451,454,455],'Corridor':[653,756,789],'Inversion':[1553],'Lattice':[1714,1838]}[t]:
        s.frame_set(f);bpy.context.view_layer.update()
        cam=s.camera;cam_inv=cam.matrix_world.inverted()
        item=dict(frame=f)
        def project(co):
            p=world_to_camera_view(s,cam,co);return [round(p.x,4),round(.5+(.5-p.y)*s.render.resolution_y/1600,4),round(p.z,4)]
        def position(co):return vec(cam_inv@co,4)+project(co)
        for o in s.objects:
            if o.type=='ARMATURE' and 'Spider' in o.name:
                item['hand']={b.name:position(o.matrix_world@b.head) for b in o.pose.bones if re.search(r'(Hand|Forearm|ring|Middle|Index|Thumb|Wrist).*R',b.name,re.I)}
            if o.type=='EMPTY' and o.instance_collection:
                if o.hide_render:continue
                col=o.instance_collection
                lines=[]
                for q in col.objects:
                    if q.type!='CURVE' or q.hide_render or not len(q.data.splines):continue
                    if not len(q.data.splines[0].points):continue
                    mat=o.matrix_world@Matrix.Translation(-col.instance_offset)@q.matrix_world
                    spl=q.data.splines[0].points
                    lines.append([q.name,len(spl),round(q.data.bevel_depth,6),[position(mat@x.co.xyz) for x in (spl[0],spl[len(spl)//2],spl[-1])]])
                if lines:item['inst_'+o.name]=[len(lines),lines[:3]]
        if t!='FirstStrike':
            item['silks']=[[o.name,o.type,o.hide_render,len(o.data.splines),round(o.data.bevel_depth,5),o.active_material.name if o.active_material else '-'] for o in bpy.data.objects if o.type=='CURVE' and o.data.splines and not o.hide_render][:32]
            item['sparks']=[[o.name,o.type,o.hide_render,anim(o)] for o in s.objects if re.search('Emitter •|GX • corona|flash|burst|[Cc]ontact|[Ff]lare',o.name)][:24]
            item['glow']=[[m.name,anim(m.node_tree)] for m in bpy.data.materials if m.use_nodes and re.search(r'GX 1[2345]|[Ss]park|[Ww]hite|[Ff]lare',m.name)][:18]
        info.append(item)
    atomic('analysis/Lines_'+t+'.json',info)
    print('LINE',t,flush=True)
