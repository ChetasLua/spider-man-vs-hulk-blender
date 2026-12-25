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

def anim(x):
    if not x or not x.animation_data or not x.animation_data.action:return {}
    return Counter(f.data_path for f in x.animation_data.action.fcurves)
def snap(s,n,inspect):
    s.frame_set(n);bpy.context.view_layer.update()
    o=s.camera;c=o.data;vm=o.matrix_world.inverted_safe()
    def P(w):return vec(vm@w)
    l=[]
    for q in s.objects:
        if q.type!='LIGHT' or q.hide_render or q.data.energy<.0001:continue
        lamp=q.data
        l.append([q.name,lamp.type,round(lamp.energy,4),P(q.matrix_world.translation),vec(vm.to_3x3()@q.matrix_world.to_3x3().normalized()@Vector((0,0,-1))),vec(lamp.color),round(getattr(lamp,'size',getattr(lamp,'shadow_soft_size',0)),3),bool(anim(lamp)),len(q.constraints)])
    cov={}
    for a in (x for x in s.objects if x.type=='ARMATURE'):
        cov[a.name]={b.name:P(a.matrix_world@b.head) for b in a.pose.bones if re.search(r'(Head|[Pp]elvi|Chest|Spine|[Nn]eck|foot|Foot|[Hh]and|[Ll]eg|[Tt]oe|[Ee]ye|[Jj]aw|[Ss]houlder|[Ww]rist|[Ff]ist)',b.name)}
    focus=[]
    for q in s.objects:
        if q.type!='MESH' or q.hide_render or not re.search(r'[Ss]clera|[Pp]upil|[Cc]ornea|[Ii]ri[sd]|[Ff]ace|[Ll]ens|[Hh]ead|[Hh]ood|[Mm]ask|[Ee]yes|cowl|[Vv]isor|[Mm]outh|[Hh]air|[Ww]eb|[Ss]ilk|[Ff]og|[Rr]im|[Hh]aze|[Gg]lare|[Ss]houlder|[Bb]row|[Bb]loom|[Gg]low|[Dd]iffuser|[Ll]ight|[Cc]on(e|ic)|[Ff]lare|[Rr]age',q.name):continue
        v=[vm@q.matrix_world@Vector(w) for w in q.bound_box];cen=sum(v,Vector())/8
        focus.append([q.name,vec(cen),vec(np.ptp(v,axis=0)),q.active_material.name if q.active_material else ''])
    s3={}
    for x in bpy.data.collections:
        if x.name in inspect or s.get('Take ID')!='FirstStrike' or not x.name.startswith('Web'):continue
        inspect[x.name]=[[q.name,q.type,q.hide_render,vec(q.matrix_world.translation),vec(q.dimensions),[m.name for m in q.material_slots],getattr(q.data,'bevel_depth',None),len(q.data.vertices) if q.type=='MESH' else -1,anim(q),anim(q.data)] for q in x.objects]
    for m in bpy.data.materials:
        if not m.use_nodes or not re.search(r'GX|[Ww]eb|[Ss]ilk|[Hh]aze|[Bb]loom|[Gg]low|[Ss]pot|[Ee]ffect|[Ff]lare|[Bb]last|[Ff]lash|[Ww]hite|[Cc]onic|[Gg]auntlet|[Aa]rc|[Ll]ine|[Tt]hread|[Dd]ust|[Gg]lass|[Dd]ay well|[Ll]umen|[Rr]elay|[Tt]ower',m.name):continue
        pl=[]
        for nod in m.node_tree.nodes:
            for i in nod.inputs:
                if i.name not in ('Emission Strength','Strength','Density') or not hasattr(i,'default_value'):continue
                if not i.is_linked and i.default_value<1e-6:continue
                pl.append((nod.name,i.name,i.default_value if not i.is_linked else i.links[0].from_node.name))
        if pl:s3[m.name]=pl
    return dict(cam=[o.name,c.type,c.sensor_width,c.lens,c.dof.focus_distance,c.dof.aperture_fstop,c.dof.use_dof,c.dof.focus_object.name if c.dof.focus_object else '-',c.ortho_scale,anim(c),anim(o),len(o.constraints),c.clip_end],lights=l,bones=cov,detail=focus,emit=s3)
if __name__=='__main__':
    for t in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else CASES):
        s=openfile(Path('studio/Stages')/(t+'.blend'));d={};q={'extra':d}
        for n in select(CASES[t],'single'):q[n]=snap(s,n,d)
        atomic('review/Current'+t+'.json',q);print('DESK',t,len(q),flush=True)
