import sys,os,bpy,math,json
from pathlib import Path
sys.path.insert(0,str(Path("code").resolve()))
from lab import openfile
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as nt
s=openfile(Path("studio/Stages/Inversion.blend"))
dg=bpy.context.evaluated_depsgraph_get()
def v(p):return [round(n,3) for n in p]
obs=[o for o in s.objects if o.type=='MESH' and any(t in o.name.lower() for t in ['device','charge','cell','emitter','housing','shock','coin','cartridge','module','tumbler','plate','latch','wing','fleck','magnet','gyro','vault','grip','collar','sensor','prong','claw','frame','pickup','arrest','bevel','switch','catch','drum','driver','detonator','pane','steel','battery','debri','box','mill','catch','impact','circuit','timer','transmit','igniter','chip','stud','plug'])]
geo=[o for o in s.objects if o.type=='MESH' and len(o.data.vertices)>30000]
print('PROP',len(obs),[(o.name,o.parent.name if o.parent else '-') for o in obs[:35]])
print('GEO',[(o.name,len(o.data.vertices)) for o in geo][:34])
act=[o for o in s.objects if o.type=='ARMATURE' and len(o.pose.bones)==49]
def pt(p):
    q=nt(s,s.camera,p)
    return (round(q.x*480.),round((1.-q.y)*201.),round(q.z,2))
for f in [1392,1402,1428,1458,1466,1481,1506,1512,1516,1517,1526,1538,1553,1564,1571,1585,1594,1600]:
    s.frame_set(f);bpy.context.view_layer.update()
    print('MARK',f,'C',v(s.camera.matrix_world.translation),v(s.camera.matrix_world.to_3x3()@Vector((0.,0.,-1.))))
    for o in act:
        if (f>1563 and 'Spider' in o.name) or (1516<f<1564 and 'Hulk' in o.name):continue
        def p(key):return o.matrix_world@o.pose.bones[key].head
        print('ROLE',o.name[6:9],v(p('Chest')),v(p('Hand.L')),[pt(p(k)) for k in ['Head','Hand.L','Hand.R','Chest','Pelvis']])
    if f in (1466,1481):
        stack=[]
        for o in s.objects:
            if o.type!='MESH' or o.hide_render:continue
            p=o.matrix_world@(sum([Vector(b) for b in o.bound_box],Vector())/8)
            x,y,z=pt(p)
            if 0<z<4. and 150<=x<385 and -15<=y<=134:stack.append((o.name, o.parent.name if o.parent else '-',(x,y,z)))
        print('MACRO',len(stack),stack[:14])
