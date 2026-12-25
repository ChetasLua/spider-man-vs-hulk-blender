"""Numerical curvature study of rigged portrait (no reference)."""
import sys,bpy,os
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'code'));os.chdir(root)
from lab import openfile,CASES
import numpy as np,anatomy_hulk as H,titan,solace
from types import SimpleNamespace
from bpy_extras.object_utils import world_to_camera_view as project
from mathutils import Vector
s=openfile(Path('studio/Stages/Snarl.blend'))
o=next(o for o in H._objects(s) if titan._identity(o)==('bust','portrait'))
p=SimpleNamespace(take='Snarl',now=3143,n=len(o.data.vertices),v=H._basis(o.data),o=o)
x,y,z=H._anatomical(p);prev=titan._sample(p,3143)
solace.apply(s,CASES['Snarl']);s.frame_set(3143);bpy.context.view_layer.update()
ps=titan._sample(p,3143);A,B,C=H._anatomical(SimpleNamespace(v=ps));print('HEAD',o.matrix_world)
for b in range(160,281,10):
    row=[];col=[]
    for a in range(420,581,10):
        j=np.argmin((x-a)**2+(y-b)**2+np.maximum(0.,122-z)**2)
        q=project(s,s.camera,o.matrix_world@Vector(ps[j]))
        row.append('%03d'%C[j])
        col.append('%d,%d'%(480*q.x,270*(1-q.y)-35))
    print('Z',b,' '.join(row));print('XY',b,' '.join(col[1::3]))
for p in H._objects(s):
    if titan._identity(p) in [('bust','pupil'),('bust','pinna')]:print('POSE',p.name,p.parent and p.parent.name,list(p.rotation_euler))
print('PARENT',o.parent and o.parent.name,list(o.location),list(o.scale),list(o.rotation_euler))
for ob in s.objects:
    if ob.type=='EMPTY':print('EMPTY',ob.name,ob.rotation_mode,list(ob.delta_rotation_euler),list(ob.delta_rotation_quaternion))
