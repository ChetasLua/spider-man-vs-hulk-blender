import sys,bpy,os
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'code'));os.chdir(root)
from lab import openfile
from mathutils import Vector
s=openfile(Path('studio/Stages/FirstStrike.blend'))
def vec(x):return [round(v,3) for v in x]
for f in [156,239,277,296,312,346,386,411,414,419,422,425,429,433,440,446,450,454]:
    s.frame_set(f);bpy.context.view_layer.update()
    c=s.camera;M=c.matrix_world.normalized()
    print('CAM',f,vec(M.translation),vec(M@Vector((0,0,-4.))),vec(M.to_3x3()@Vector((1,0,0))),round(c.data.lens,2))
    if f not in [419,312,239]:continue
    for ob in s.objects:
        if ob.hide_render:continue
        if ob.type=='MESH' and ('High gallery' in ob.name or 'Slam •' in ob.name or 'sash' in ob.name or 'gallery •' in ob.name):
            mat=M.inverted()@ob.matrix_world
            points=[mat@Vector(a) for a in ob.bound_box]
            print('SCN',f,ob.name,vec(map(min,zip(*points))),vec(map(max,zip(*points))))
        if ob.type=='LIGHT':print('LIGHT',f,ob.name,round(ob.data.energy,4),vec(M.inverted()@ob.matrix_world.translation))
