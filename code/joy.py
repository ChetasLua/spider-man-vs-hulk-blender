import sys,os;sys.path.insert(0,os.path.realpath("code"))
import bpy
from movement import Tracks,Camera,find_cast,V,X,Y,Z,R,beat,ease,suf
bpy.ops.wm.open_mainfile(filepath='/workspace/Fight_Native_R3_1904/studio/Stages/Inversion.blend',load_ui=False)
sc=bpy.context.scene;tracks={}
def bank(o):return tracks.setdefault(o,Tracks(o,1392,1600,{1392,1517,1564})) if o not in tracks else tracks[o]
cast=find_cast(sc,bank,dict(preserved=[],actors=[],errors=[]))
def v(p):return tuple(round(a,3) for a in p)
for f in (1392,1404,1416,1429,1466,1481,1526,1564,1585,1594,1600):
 sc.frame_set(f);bpy.context.view_layer.update()
 c=sc.camera; m=c.matrix_world.copy(); M=m.inverted()
 t=next(o for o in sc.objects if 'transmitter' in o.name.lower())
 print('VIEW',f,v(m.translation),'lens',round(c.data.lens,2),'t',v(M@t.matrix_world.translation),t.hide_render,'scale',v(t.scale))
 p=cast[int(f>=1564)].pose(f)
 print('body',[(k,v(p.rot(k)@-Y),v(M.to_quaternion()@p.rot(k)@-Y)) for k in ('Pelvis','Chest','Head')])
 print('joints',[(k,v(p.at(k))) for k in ('UpperArm.L','UpperArm.R','Hand.L','Hand.R','Chest','Head')])
