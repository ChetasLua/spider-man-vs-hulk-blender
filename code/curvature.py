import os,sys,json,bpy
from pathlib import Path
root=Path(__file__).resolve().parents[1];os.chdir(root);sys.path.insert(0,str(root/'code'))
from lab import openfile
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as project
import numpy as np, anatomy_hulk as H,titan
from types import SimpleNamespace
from collections import Counter
for take,frame in [('Snarl',3143),('Resolve',3315)]:
    s=openfile(Path('studio/Stages/'+take+'.blend'));s.frame_set(frame);bpy.context.view_layer.update()
    ev=bpy.context.evaluated_depsgraph_get()
    cam=s.camera;inv=cam.matrix_world.normalized().inverted()
    data={'objects':{},'lights':[],'cam':[cam.data.lens,cam.data.shift_x,cam.data.shift_y,cam.data.dof.aperture_fstop]}
    for o in s.objects:
        if o.type=='LIGHT' and not o.hide_render:
            data['lights'].append([o.name,round(o.data.energy,6),[round(i,3) for i in inv@o.matrix_world.translation]]);continue
        if o.type!='MESH' or not (titan._identity(o) or [''])[0]=='bust':continue
        id=titan._identity(o)[1]
        v=H._basis(o.data);w=o.evaluated_get(ev);key=o.data.shape_keys
        if id not in data['objects']:data['objects'][id]=[]
        box=np.array([inv@w.matrix_world@Vector(a) for a in w.bound_box]);lo,hi=box.min(axis=0),box.max(axis=0)
        data['objects'][id].append([o.name,len(v),np.round(np.array((lo,hi)),4).tolist(),[n.name for n in o.data.materials if n]])
        if id!='portrait':continue
        data['keys']=[[k.name,round(k.value,3)] for k in key.key_blocks]
        p=SimpleNamespace(v=v,n=len(v),o=o,take=take,now=frame)
        x,y,z=H._anatomical(p);pts=titan._sample(p,frame);xyz=H._anatomical(SimpleNamespace(v=pts))
        probes=[]
        for xc,yc in [(389,143),(582,161),(495,220),(445,230),(535,230),(553,359),(467,366),(468,397),(356,370),(285,268),(643,279),(450,420),(493,125),(388,115),(570,124),(600,218)]:
            k=np.argmin((x-xc)**2+(y-yc)**2+np.maximum(0.,93-z)**2)
            pos=w.matrix_world@Vector(pts[k]);q=project(s,cam,pos)
            probes.append([[xc,yc],[round(float(c[k]),1) for c in xyz],np.round(list(inv@pos),4).tolist(),[round(480*q.x,1),round(200*(1.-q.y),1)]])
        data['points']=probes
    Path('work/curvature'+take+'.json').write_text(json.dumps(data,ensure_ascii=False))
    print('STUDY',take,len(data['objects']),len(data['lights']),data['cam'],flush=True)
