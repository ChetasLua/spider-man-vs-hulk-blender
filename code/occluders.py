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

for t,tests in [('FirstStrike',{454:[(.192,.84),(.271,.75),(.13,.49),(.244,.55),(.231,.928),(.572,.142),(.73,.088),(.121,.21),(.909,.197)],446:[(.345,.62)],239:[(.887,.32)],286:[(.135,.855)]}),('Corridor',{653:[(.51,.54),(.64,.51),(.38,.54),(.72,.8)]}),('Rush',{2597:[(.42,.21),(.55,.42),(.49,.31)]})]:
    s=opens(t)
    for n,pts in tests.items():
        s.frame_set(n);bpy.context.view_layer.update();c=s.camera;D=bpy.context.evaluated_depsgraph_get()
        o=c.matrix_world.translation;f=c.data.view_frame(scene=s);x0,x1=min(w.x for w in f),max(w.x for w in f);y0,y1=min(w.y for w in f),max(w.y for w in f)
        for xx,yy in pts:
            y=.5+(.5-yy)*1600/s.render.resolution_y
            v=(c.matrix_world.to_quaternion()@Vector((x0+(x1-x0)*xx,y0+(y1-y0)*y,f[0].z))).normalized()
            last=o;row=[]
            for _ in range(20):
                ok,p,N,j,w,m=s.ray_cast(D,last,v,distance=65.)
                if not ok:break
                name='?'
                try:name=w.material_slots[w.data.polygons[j].material_index].name
                except:pass
                if not row or row[-1][0]!=w.name:row.append([w.name,name,round((p-o).length,3)])
                last=p+.002*v
                if len(row)>=7:break
            print('RAY',n,xx,yy,json.dumps(row,ensure_ascii=False),flush=True)
