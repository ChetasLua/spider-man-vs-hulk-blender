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
s=opens('Collision');s.frame_set(2385);bpy.context.view_layer.update()
payload={}
for o in s.objects:
    col=o.instance_collection
    if not col:continue
    payload[o.name]=dict(hide=o.hide_render,mat=[list(a) for a in o.matrix_world],parent=o.parent.name if o.parent else None,animation=list(anim(o)),collection=col.name,objects=[
      dict(name=q.name,type=q.type,hide=q.hide_render,parent=q.parent.name if q.parent else None,mat=[vec(a,6) for a in q.matrix_world],constraints=[[a.type,getattr(getattr(a,'target',None),'name',None)] for a in q.constraints],keys=list(anim(q))[:8],datakeys=list(anim(q.data))[:9],shapes=[k.name for k in q.data.shape_keys.key_blocks][:16] if getattr(q.data,'shape_keys',None) else [],groups=len(q.data.splines) if q.type=='CURVE' else -1,ends=[vec(q.data.splines[0].points[j].co) for j in (0,-1)] if q.type=='CURVE' and q.data.splines and q.data.splines[0].points else [],materials=[m.name for m in q.material_slots][:6]) for q in col.objects])
atomic('analysis/S49.json',payload)
