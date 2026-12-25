"""cc_hammer | shot 62: Hulk reads as a dark, back-lit mass; dusty air between him and the city; flying grit."""
import bpy,math,random,numpy as np
from mathutils import Vector
from cc_pressure import Cam,material,plain,follow
from keyring import scale,appearance
def apply(s,ctx):
    if ctx['take']!='Hammer' or s.get('cc_hammer'):return {}
    s.frame_set(2933);bpy.context.view_layer.update();cam=Cam(s);col=bpy.data.collections.new('CC   /   Hammer');s.collection.children.link(col)
    rig=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name);kids=[o for o in s.objects if o.type in('MESH','CURVES') and (o.parent==rig or o.find_armature()==rig)];done={}
    for o in kids:
        for sl in o.material_slots:
            m=sl.material
            if not m or not m.use_nodes:continue
            if m.name not in done:
                c=m.copy();c.name='CC / backlit '+m.name[:40];done[m.name]=c;nt=c.node_tree
                for b in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
                    i=b.inputs['Base Color'];mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1.;mx.inputs[7].default_value=(.60,.58,.46,1);mx.inputs[6].default_value=i.default_value
                    if i.is_linked:nt.links.new(i.links[0].from_socket,mx.inputs[6])
                    nt.links.new(mx.outputs[2],i);k=b.inputs['Specular IOR Level']
                    if not k.is_linked:k.default_value*=.55
            sl.material=done[m.name]
    hb=rig.matrix_world@rig.pose.bones['Head'].head;d=-(cam.m.inverted()@hb).z
    # thin sheets of lit dust behind him and one in front, soft edged, drifting
    def dust(nt,b):
        nt.nodes.remove(b);L=nt.links;out=nt.nodes['Material Output'];tc=nt.nodes.new('ShaderNodeTexCoord');ns=nt.nodes.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=2.6;ns.inputs['Detail'].default_value=5.;L.new(tc.outputs['Generated'],ns.inputs[0])
        gr=nt.nodes.new('ShaderNodeTexGradient');gr.gradient_type='SPHERICAL';mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Location'].default_value=(-1,-1,0);mp.inputs['Scale'].default_value=(2,2,0);L.new(tc.outputs['UV'],mp.inputs[0]);L.new(mp.outputs[0],gr.inputs[0])
        r=nt.nodes.new('ShaderNodeMapRange');r.inputs[1].default_value=.35;r.inputs[2].default_value=.75;L.new(ns.outputs[0],r.inputs[0])
        m=nt.nodes.new('ShaderNodeMath');m.operation='MULTIPLY';L.new(gr.outputs[1],m.inputs[0]);L.new(r.outputs[0],m.inputs[1])
        k=nt.nodes.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=.75;L.new(m.outputs[0],k.inputs[0])
        t=nt.nodes.new('ShaderNodeBsdfTransparent');e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(.50,.56,.57,1);e.inputs[1].default_value=.75;x=nt.nodes.new('ShaderNodeMixShader');L.new(k.outputs[0],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);L.new(x.outputs[0],out.inputs[0])
    MD=material('CC / lit dust',dust);rn=random.Random(62)
    for i,(px,py,w,h,z) in enumerate([(420,430,900,420,1.35),(1180,420,980,430,1.4),(780,250,1100,520,1.5),(760,640,1300,240,.8)]):
        dd=d*z;V=[cam.world(px+a*w/2,py+b*h/2,dd) for a,b in ((-1,1),(1,1),(1,-1),(-1,-1))];me=bpy.data.meshes.new('CC / dust sheet');me.from_pydata(V,[],[(0,1,2,3)]);u=me.uv_layers.new(name='UV')
        for q,c in enumerate(((0,0),(1,0),(1,1),(0,1))):u.data[q].uv=c
        me.materials.append(MD);o=bpy.data.objects.new('CC / dust sheet %d'%i,me);col.objects.link(o);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
        for f,k in ((2919,-1),(2954,1)):
            o.location=cam.m.to_3x3()@Vector((k*.03*d*(1 if i%2 else -1),k*.02*d,0));o.keyframe_insert('location',frame=f)
        appearance(o,2919,2954)
    MG=material('CC / grit',plain((.03,.032,.032),.9))
    for i in range(70):
        me=bpy.data.meshes.new('CC / grit');r=d*rn.uniform(.0012,.0065);v=[Vector((rn.uniform(-1,1),rn.uniform(-1,1),rn.uniform(-1,1))).normalized()*r*rn.uniform(.6,1.2) for _ in range(7)]
        import bmesh;bm=bmesh.new();[bm.verts.new(q) for q in v];bmesh.ops.convex_hull(bm,input=bm.verts);bm.to_mesh(me);bm.free();me.materials.append(MG)
        o=bpy.data.objects.new('CC / grit %02d'%i,me);col.objects.link(o);t0=rn.uniform(2905,2945);z=d*rn.uniform(.6,1.1);x0=rn.uniform(150,1450);vx=rn.uniform(-14,14);vy=rn.uniform(-30,-12)
        for f in range(2918,2956):
            t=f-t0;o.location=cam.world(x0+vx*t,560+vy*t+.62*t*t if t>-3 else 1200,z);o.rotation_euler=(t*.2+i,t*.31,i);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        appearance(o,2919,2954)
    s['cc_hammer']='1';s.frame_set(ctx['start']);bpy.context.view_layer.update();return {'mats':len(done),'d':d}
