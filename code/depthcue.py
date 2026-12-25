import os,sys,json,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path("code").resolve()))
import anatomy_hulk as H,titan
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from types import SimpleNamespace
from express import read,write
acc={}
for take,hero in [('Snarl',3143),('Resolve',3294)]:
 bpy.ops.wm.open_mainfile(filepath=str(Path("studio/Stages",take+".blend").resolve()),load_ui=False,use_scripts=False)
 s=bpy.context.scene;s.frame_set(hero);bpy.context.view_layer.update()
 known={};rt={}
 for ob in H._objects(s):
    fam,k=titan._identity(ob) or (None,None)
    if fam!='bust':continue
    v=H._basis(ob.data)
    p=SimpleNamespace(o=ob,v=v,n=len(v),take=take,now=hero,label=k)
    known.setdefault(k,[]).append(p)
 for k,group in known.items():
    p=group[0]
    rt[k]=[len(group),p.n,p.o.name,p.o.parent and p.o.parent.name,[x.name for x in p.o.data.materials if x]]
 face=known['portrait'][0];v=titan._sample(face,hero)
 def mark(o,xyz):
    p=world_to_camera_view(s,s.camera,o.matrix_world@Vector(xyz))
    return [round(p.x*1440),round(810.*(1.-p.y)-105),round(p.z,4)]
 x,y,z=H._anatomical(face)
 u,h,d=H._anatomical(SimpleNamespace(v=v))
 marks={}
 for x0,y0 in [(389,143),(582,161),(452,237),(540,235),(494,229),(433,225),(557,223),(467,245),(495,249),(510,256),(544,264),(468,290),(367,360),(413,355),(460,357),(519,354),(575,367),(468,387),(468,400),(465,445),(333,228),(337,315),(608,333),(370,415),(600,415)]:
    j=np.argmin((x-x0)**2+(y-y0)**2+100000.*(z<115))
    marks['%d-%d'%(x0,y0)]=[mark(face.o,v[j]),[round(float(c),1) for c in [u[j],h[j],d[j]]]]
 for k in ['pupil','upper','lower','white','tear']:
    for p in known[k]:
        pts=titan._sample(p,hero)
        marks[p.o.name]=[mark(p.o,pts.mean(axis=0)),[round(float(a),3) for a in p.v.mean(axis=0)]]
 shading={}
 for k in ('portrait','pectoral','neck','upper','lower','white','iris','pupil','beard','lashes','tear'):
    p=known[k][0]
    for mat in p.o.data.materials:
        if not mat or not mat.use_nodes:continue
        shading[k]=[[n.type,n.label,[(pin.name,pin.links[0].from_node.label if pin.is_linked else round(pin.default_value,4)) for pin in n.inputs if pin.type=='VALUE' and pin.enabled]] for n in mat.node_tree.nodes if n.type in ('BSDF_PRINCIPLED','BUMP','TEX_NOISE')]
 data={}
 for key in (H.COLOUR,H.SHEEN,H.RELIEF,'Titan / saline edge'):
    v=read(face,key)
    if v is not None:data[key]=[round(float(q),4) for q in np.percentile(v,[1,34,65,89,99])]
 acc[take]=dict(rig=rt,shaders=shading,marks=marks,attributes=data,lights={o.name:round(o.data.energy,5) for o in s.objects if o.type=='LIGHT' and not o.hide_render},geometry=[o.name for o in s.objects if o.type=='MESH' and not titan._identity(o)][:100])
 print(take,hero,len(rt))
Path("review/DepthCue.json").write_text(json.dumps(acc))
