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

def inspect(t):
    s=openfile(Path("studio/Stages")/(t+".blend"));ctx=CASES[t];r=s.render;q=s.cycles
    d=dict(scene=s.name,frames=blocks(ctx),counts=Counter(o.type for o in s.objects),exposure=s.view_settings.exposure,transform=s.view_settings.view_transform,look=s.view_settings.look,shutter=[r.use_motion_blur,r.motion_blur_shutter],gate=r.resolution_y)
    d['lamps']=[[o.name,o.data.type,round(o.data.energy,3),vec(o.data.color),vec(o.matrix_world.translation,2),round(getattr(o.data,'size',getattr(o.data,'shadow_soft_size',0)),3),o.hide_render] for o in s.objects if o.type=='LIGHT']
    d['lightgroups']=[g.name for g in s.view_layers[0].lightgroups]
    d['effects']=[[o.type,o.name,o.label] for o in s.node_tree.nodes if not o.mute] if s.use_nodes else []
    d['world']=[(n.type,n.name) for n in s.world.node_tree.nodes] if s.world and s.world.use_nodes else []
    d['collections']=[[g.name,len(g.objects)] for g in bpy.data.collections]
    d['mats']=[o.name for o in bpy.data.materials]
    d['rigs']={o.name:[k.name for k in o.pose.bones] for o in s.objects if o.type=='ARMATURE'}
    d['mesh']=[[o.name,o.users_collection[0].name if o.users_collection else None,len(o.data.vertices) if o.type=='MESH' else -1,vec(o.matrix_world.translation),vec(o.dimensions),[a.name for a in o.material_slots][:8],o.hide_render] for o in s.objects if o.type in ('MESH','CURVE','CURVES','VOLUME','EMPTY')]
    d['camera']=[]
    for n in select(ctx,'triple'):
        s.frame_set(n);bpy.context.view_layer.update()
        o=s.camera;c=o.data
        d['camera'].append([n,o.name,vec(o.matrix_world.translation),vec(o.matrix_world.to_euler('XYZ')),round(c.lens,2),vec((c.shift_x,c.shift_y)),c.dof.use_dof,round(c.dof.aperture_fstop,2),round(c.dof.focus_distance,3),c.dof.focus_object.name if c.dof.focus_object else None,round(s.view_settings.exposure,3),round(s.render.motion_blur_shutter,3),{a:vec(s.objects[a].matrix_world.translation) for a in d['rigs']}])
    atomic('analysis/Cast/'+t+'.json',d)
    print('READ',t,len(s.objects),len(d['lamps']),flush=True)
if __name__=='__main__':
    for t in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else CASES):inspect(t)
