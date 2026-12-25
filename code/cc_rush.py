"""cc_rush | shot 54: low sunlit city under haze, banked cloud, darker rubble and room, crisp Hulk."""
import bpy,random,math
from mathutils import Vector as V
from cc_kit import *
import cc_sky
from cc_pressure import Cam,lamp
from keyring import scale
A,B=2606,2666
def dim(m,k):
    nt=m.node_tree;n=0
    for b in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
        i=b.inputs['Base Color'];mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.name='CC dim';mx.inputs[7].default_value=(k,k,k,1);mx.inputs[6].default_value=i.default_value
        if i.is_linked:nt.links.new(i.links[0].from_socket,mx.inputs[6])
        nt.links.new(mx.outputs[2],i);n+=1
        for f,x in((A-1,0.),(A,1.),(B,1.),(B+1,0.)):mx.inputs[0].default_value=x;mx.inputs[0].keyframe_insert('default_value',frame=f)
        for fc in nt.animation_data.action.fcurves:
            if 'CC dim' in fc.data_path:
                for q in fc.keyframe_points:q.interpolation='CONSTANT'
    return n
def apply(s,ctx):
    if ctx['take']!='Rush' or s.get('cc_rush'):return {}
    out={};col=group(s,'CC / Rush');rng=random.Random(54);u=rng.uniform
    s.frame_set(2640);bpy.context.view_layer.update();e=s.camera.matrix_world.translation;far=[]
    for o in s.objects:
        if o.type in('MESH','CURVE','CURVES') and not o.hide_render:
            bb=[o.matrix_world@V(c) for c in o.bound_box];y=min(p.y for p in bb);sz=max((bb[0]-p).length for p in bb)
            far.append((round(y),round(sz),' '.join(o.name.split())[:40],o))
    city=[q[3] for q in far if q[0]>40 or 'Hudson' in q[2]]
    for o in city:off(o,A,B)
    out['city']=len(city)
    river=lambda y:-430-.27*y+260*math.sin(y/1500);T=[];air=(.42,.51,.54)
    for i in range(30000):
        y=1450*math.exp(rng.uniform(0,2.3));x=y*u(-1.1,1.1);w=u(13,30)*(1+y/6000);r=river(y)
        if r-.12*y-150<x<r+30:continue
        n=noise.noise(V((x*.0011,y*.0011,2)));hh=u(12,45)*(1+max(0,n)*1.8)*(2.2 if rng.random()<.03 else 1);g=rng.choice((.12,.3,.55,.9,1.25))
        if y>1900 and n<-.18:g*=.35;hh*=.4
        T.append((x,x+w,y,y+w*u(.7,1.5),-112,-112+hh,(g*1.35,g*1.18,g*.95)))
    fl=[([(-14000,500,-113),(14000,500,-113),(14000,30000,-113),(-14000,17000,-113)],(.05,.075,.075))]
    ys=[700*1.13**k for k in range(26)]
    for a,b in zip(ys,ys[1:]):fl.append(([(river(a)-.12*a-150,a,-112),(river(a)+10,a,-112),(river(b)+10,b,-112),(river(b)-.12*b-150,b,-112)],(.62,.72,.74)))
    town(col,'Low city 54',(A,B),T,(0,-7.5,1.1),air,6000,sun=(-.7,-.45,.55),seed=54,floor=fl)
    for c in bpy.data.cameras:c.clip_end=max(c.clip_end,30000)
    out['sky']=cc_sky.apply(s,ctx,use=[54],look={'scale':.9,'lift':.17,'seed':(6.3,2.2,0.)})
    for key,k in {'Bounce / right':.35,'Wrap / silver':.7,'High window seam':.5,'Low north bounce':.5,'Shield return':.3,'Breach / reflection':.5,'Floor light / left':.6,'amber slit':.3}.items():
        for o in s.objects:
            if o.type=='LIGHT' and key in ' '.join(o.name.split()):gain(o,k,A,B)
    for o in s.objects:
        if any(k in ' '.join(o.name.split()) for k in('Overcast • drift','54 • Suspension')):off(o,A,B)
    s.frame_set(2636);bpy.context.view_layer.update();cam=Cam(s);dg=bpy.context.evaluated_depsgraph_get();hit={};seen={}
    for k,(x,y) in {'strip':(230,150),'strip2':(230,240),'dark':(100,120),'rub':(1330,480),'rub2':(1450,420),'rail':(250,425)}.items():
        e=cam.m.translation;dr=(cam.world(x,y,1)-e).normalized();q=s.ray_cast(dg,e,dr)
        for _ in range(40):
            if not q[0] or not q[4].data.materials or not any('Volume' in n.bl_idname for m in q[4].data.materials if m and m.use_nodes for n in m.node_tree.nodes):break
            q=s.ray_cast(dg,q[1]+dr*.01,dr)
        if q[0] and k in('strip','strip2','rub','rub2'):
            o=q[4];m=o.data.materials[o.data.polygons[q[3]].material_index] if q[3]<len(o.data.polygons) else None
            if m and m.use_nodes and m.name not in seen:seen[m.name]=dim(m,.30 if 'strip' in k else .55)
        if q[0]:o=q[4];hit[k]=(o.name[:44],round((q[1]-e).length,1),[m.name[:26] for m in o.data.materials][:4])
    out['hit']=hit;out['dim']=seen
    acts=[o for o in s.objects if o.type in('MESH','CURVES') and o.parent and o.parent.type=='ARMATURE']
    out['rigs']=sorted({o.parent.name for o in acts});q=bpy.data.collections.new('CC actors');[q.objects.link(o) for o in acts]
    l=lamp(s,col,cam,'CC / actor fill',(-1400,-900,1.2),(760,330,5.),1.6,30.,(.80,.93,1.),A,B);l.light_linking.receiver_collection=q
    rig=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name and 'Head' in o.pose.bones);pb=rig.pose.bones['Head'];W={}
    for f in range(A,B+1):
        s.frame_set(f);bpy.context.view_layer.update();ax=s.camera.matrix_world.to_3x3()@V((1,0,0));M=rig.matrix_world@pb.matrix;p=M.translation
        W[f]=rig.matrix_world.inverted()@(Matrix.Translation(p)@Matrix.Rotation(math.radians(20),4,ax)@Matrix.Translation(-p)@M)
    pa='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler'
    s.frame_set(A-1);pb.keyframe_insert(pa,frame=A-1)
    for f,M in W.items():s.frame_set(f);pb.matrix=M;pb.keyframe_insert(pa,frame=f)
    s.frame_set(2640);scale(s.camera.data,'dof.aperture_fstop',2.2)
    s['cc_rush']='1';s.frame_set(ctx['start']);bpy.context.view_layer.update();print('AUDIT',out);return out
