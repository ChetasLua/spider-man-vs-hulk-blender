"""Broken concrete, dust and small shared tools for the two exterior repairs."""
import bpy,bmesh,math
from random import Random
from mathutils import Vector,Quaternion
from keyring import appearance
def V(*a):return Vector(a)
def stone(name,dark,light,scale=3.1):
    m=bpy.data.materials.new('CC | '+name);m.use_nodes=True;nt=m.node_tree
    b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.84;b.inputs['Specular IOR Level'].default_value=.18
    co=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');r=nt.nodes.new('ShaderNodeValToRGB');u=nt.nodes.new('ShaderNodeBump')
    n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=7.;n.inputs['Roughness'].default_value=.7
    nt.links.new(co.outputs['Generated'],n.inputs['Vector']);nt.links.new(n.outputs['Fac'],r.inputs['Fac'])
    e=r.color_ramp.elements;e[0].position=.33;e[0].color=(*dark,1.);e[1].position=.68;e[1].color=(*light,1.)
    nt.links.new(r.outputs['Color'],b.inputs['Base Color']);nt.links.new(n.outputs['Fac'],u.inputs['Height'])
    u.inputs['Strength'].default_value=.6;u.inputs['Distance'].default_value=.03;nt.links.new(u.outputs['Normal'],b.inputs['Normal'])
    return m
def chunk(rng,r,flat=.6,rough=0):
    """Angular fracture: hull of random points, optionally broken up again."""
    bm=bmesh.new()
    k=(1.,rng.uniform(flat,1.),rng.uniform(flat*.8,1.))
    for i in range(13 if not rough else 26):
        v=V(rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1)).normalized()*rng.uniform(.72,1.05)
        bm.verts.new((v.x*r*k[0],v.y*r*k[1],v.z*r*k[2]))
    res=bmesh.ops.convex_hull(bm,input=bm.verts[:])
    dead=[g for g in res['geom_interior']+res['geom_unused'] if isinstance(g,bmesh.types.BMVert)]
    if dead:bmesh.ops.delete(bm,geom=list(set(dead)),context='VERTS')
    if rough:
        from mathutils import noise
        bmesh.ops.triangulate(bm,faces=bm.faces[:]);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=rough,use_grid_fill=True)
        for v in bm.verts:
            q=v.co/r;v.co*=1.+.10*noise.fractal(q*2.3,1.,2.,4)+.03*noise.noise(q*9.)
    me=bpy.data.meshes.new('CC chunk');bm.to_mesh(me);bm.free();return me
def place(col,name,me,mat,a,b):
    o=bpy.data.objects.new('CC | '+name,me);col.objects.link(o);me.materials.append(mat);appearance(o,a,b);return o
def fly(o,frames,at,vel,rot,spin,g=0.,t0=None):
    """Linear keys on every second frame of the path; velocity m/s."""
    t0=frames[0] if t0 is None else t0
    for f in frames:
        t=(f-t0)/24.
        o.location=at+vel*t-V(0,0,.5*g*t*t);o.rotation_euler=rot+spin*t
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    for fc in o.animation_data.action.fcurves:
        if fc.data_path in('location','rotation_euler'):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
def shown(o):
    """first and last visible frame from the call-sheet keys"""
    ad=o.animation_data
    if not ad or not ad.action:return None
    k=sorted((p.co.x,p.co.y) for c in ad.action.fcurves if c.data_path=='hide_render' for p in c.keyframe_points)
    on=[f for f,v in k if v<.5]
    return (min(on),max(on)) if on else None
def tint(match,rgb,sat=1.,rough=None,key=None):
    """Multiply (and desaturate) the finished base colour of named materials."""
    done=[]
    for m in bpy.data.materials:
        if not m.use_nodes or m.library or not match(m.name):continue
        nt=m.node_tree
        for b in [n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']:
            p=b.inputs['Base Color'];h=nt.nodes.new('ShaderNodeHueSaturation');x=nt.nodes.new('ShaderNodeMixRGB')
            x.blend_type='MULTIPLY';x.inputs[0].default_value=1.;x.inputs[2].default_value=(*rgb,1.);h.inputs['Saturation'].default_value=sat
            if p.is_linked:nt.links.new(p.links[0].from_socket,h.inputs['Color'])
            else:h.inputs['Color'].default_value=p.default_value
            nt.links.new(h.outputs[0],x.inputs[1]);nt.links.new(x.outputs[0],p)
            for i,n in enumerate((h,x)):n.location=b.location+type(b.location)((-420+200*i,320))
            if key:key(h,x)
            if rough:
                q=b.inputs['Roughness']
                if not q.is_linked:q.default_value=rough
        done.append(m.name)
    return done
