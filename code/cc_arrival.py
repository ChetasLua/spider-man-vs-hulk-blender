"""Arrival, shot 38. New street-aligned borough under the downward camera (stone, brick and glass towers with setbacks),
an autumn park at the lower left, haze by distance, anchor webs across the frame, and a corrected pair framing."""
import bpy,math
import numpy as np
from random import Random
from mathutils import Vector as V,Matrix
from keyring import appearance
from cc_kit import group,Lens,mat
G=-430.
def facade():
    m=bpy.data.materials.new('Arr / facade');m.use_nodes=True;t=m.node_tree;L=t.links;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
    def N(k,**q):
        n=t.nodes.new('ShaderNode'+k)
        for a,v in q.items():setattr(n,a,v)
        return n
    def M(op,a,c):
        n=N('Math',operation=op)
        for i,v in enumerate((a,c)):
            if v is None:continue
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:L.new(v,n.inputs[i])
        return n.outputs[0]
    tc=N('TexCoord');p=N('SeparateXYZ');L.new(tc.outputs['Object'],p.inputs[0]);nn=N('SeparateXYZ');L.new(tc.outputs['Normal'],nn.inputs[0])
    tint=N('Attribute',attribute_name='tint');u=M('MULTIPLY',M('ADD',p.outputs[0],p.outputs[1]),.36);v=M('MULTIPLY',p.outputs[2],.29)
    win=M('MULTIPLY',M('MULTIPLY',M('LESS_THAN',M('FRACT',u,None),.46),M('LESS_THAN',M('FRACT',v,None),.56)),M('LESS_THAN',M('ABSOLUTE',nn.outputs[2],None),.5))
    cell=N('CombineXYZ');L.new(M('FLOOR',u,None),cell.inputs[0]);L.new(M('FLOOR',v,None),cell.inputs[1]);w=N('TexWhiteNoise');L.new(cell.outputs[0],w.inputs[0])
    gl=N('ValToRGB');e=gl.color_ramp.elements;e[0].color=(.02,.032,.045,1);e[1].position=1.;e[1].color=(.16,.22,.27,1);L.new(w.outputs[0],gl.inputs[0])
    ns=N('TexNoise');ns.inputs['Scale'].default_value=.06;ns.inputs['Detail'].default_value=6;L.new(tc.outputs['Object'],ns.inputs[0]);mr=N('MapRange');L.new(ns.outputs[0],mr.inputs[0]);mr.inputs[3].default_value=.55;mr.inputs[4].default_value=1.45
    dirt=N('MixRGB',blend_type='MULTIPLY');dirt.inputs[0].default_value=1.;L.new(tint.outputs[0],dirt.inputs[1]);L.new(mr.outputs[0],dirt.inputs[2])
    x=N('MixRGB');L.new(M('MULTIPLY',win,.88),x.inputs[0]);L.new(dirt.outputs[0],x.inputs[1]);L.new(gl.outputs[0],x.inputs[2])
    sun=N('VectorMath',operation='DOT_PRODUCT');L.new(tc.outputs['Normal'],sun.inputs[0]);sun.inputs[1].default_value=(-.62,-.22,.75)
    sh=N('MapRange');L.new(sun.outputs['Value'],sh.inputs[0])
    for i,q in enumerate((-.35,.75,.13,1.30),1):sh.inputs[i].default_value=q
    cl=N('TexNoise');cl.inputs['Scale'].default_value=.0042;cl.inputs['Detail'].default_value=3;L.new(tc.outputs['Object'],cl.inputs[0]);cr=N('MapRange');L.new(cl.outputs[0],cr.inputs[0])
    for i,q in enumerate((.38,.62,.6,1.35),1):cr.inputs[i].default_value=q
    lit=N('MixRGB',blend_type='MULTIPLY');lit.inputs[0].default_value=1.;L.new(x.outputs[0],lit.inputs[1]);L.new(M('MULTIPLY',sh.outputs[0],cr.outputs[0]),lit.inputs[2])
    L.new(lit.outputs[0],b.inputs['Base Color']);L.new(lit.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.75;b.inputs['Roughness'].default_value=.7;b.inputs['Specular IOR Level'].default_value=.25
    lp=N('LightPath');f=N('MapRange');L.new(lp.outputs['Ray Length'],f.inputs[0])
    for i,q in enumerate((500.,4600.,.0,.62),1):f.inputs[i].default_value=q
    em=N('Emission');em.inputs[0].default_value=(.50,.60,.68,1);em.inputs[1].default_value=.7;ms=N('MixShader');L.new(f.outputs[0],ms.inputs[0]);L.new(b.outputs[0],ms.inputs[1]);L.new(em.outputs[0],ms.inputs[2]);L.new(ms.outputs[0],out.inputs[0])
    return m
def mesh(col,name,rows,m,mw):
    d=np.asarray(rows,'f');n=len(d);P=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],'f')
    xyz=d[:,None,:3]+d[:,None,3:6]*P[None]*.5;C=np.array([(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'i')
    f=(C[None]+np.arange(n,dtype='i')[:,None,None]*8).reshape(-1,4);me=bpy.data.meshes.new('Arr / '+name);me.vertices.add(n*8);me.vertices.foreach_set('co',xyz.ravel())
    me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i'))
    a=me.color_attributes.new('tint','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.repeat(np.column_stack((d[:,6:9],np.ones(n,'f'))),8,0).ravel().astype('f'))
    me.materials.append(m);me.update(calc_edges=True);o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.matrix_world=mw;appearance(o,1895,1923);return o
def city(s,col,c):
    R=Random(38);a=c.plane(-10,55,2,G);b=c.plane(112,205,2,G)      # park edge as the lens sees it
    ax=(b-a);ax.z=0;ax.normalize();ay=V((-ax.y,ax.x,0));far=c.plane(300,40,2,G)
    if (far-a).dot(ay)<0:ay=-ay
    mw=Matrix((ax,ay,V((0,0,1)))).transposed().to_4x4()
    if mw.to_3x3().determinant()<0:ax=-ax;mw=Matrix((ax,ay,V((0,0,1)))).transposed().to_4x4()
    mw.translation=(a.x,a.y,G)
    eye=mw.inverted()@c.p;view=(mw.to_3x3().inverted()@c.ray(240,100));view.z=0;view.normalize()
    pal=[(.52,.46,.38),(.60,.55,.47),(.45,.38,.30),(.34,.22,.16),(.40,.29,.22),(.62,.60,.56),(.50,.50,.49),(.30,.34,.38),(.20,.28,.34),(.56,.50,.42),(.66,.62,.54),(.38,.35,.32)]
    roof=[(.30,.29,.27),(.42,.40,.37),(.22,.22,.22),(.52,.50,.46),(.34,.27,.22)];rows=[]
    def tower(x,y,w,d,h):
        t=R.choice(pal);k=R.uniform(.7,1.35);g=sum(t)/3;t=[(v*.55+g*.45*u)*k for v,u in zip(t,(.90,1.,1.13))];z=0.
        n=1 if h<45 else R.randint(1,4);hh=h*(R.uniform(.5,.75) if n>1 else 1.)
        for i in range(n):
            rows.append((x,y,z+hh/2,w,d,hh,*t));z+=hh;rows.append((x,y,z+.4,w*1.02,d*1.02,.8,*[v*1.15 for v in t]));rows.append((x,y,z+.85,w*.93,d*.93,.12,*R.choice(roof)))
            if i<n-1:q=R.uniform(.62,.86);w*=q;d*=R.uniform(.62,.88);hh=(h-z)*(R.uniform(.4,.7) if i<n-2 else 1.)
        for _ in range(R.randint(1,4)):
            e=R.uniform(.12,.34);rows.append((x+R.uniform(-.28,.28)*w,y+R.uniform(-.28,.28)*d,z+1.+h*.012,w*e,d*R.uniform(.12,.34),2.+h*.025,*R.choice(roof)))
        if h>120 and R.random()<.3:rows.append((x,y,z+9,.7,.7,18,.4,.4,.4))
    BX,BY=92.,58.
    for j in range(0,62):
        for i in range(-44,45):
            cx,cy=i*BX,12+j*BY+BY/2;r=V((cx-eye.x,cy-eye.y,0));dist=r.length
            if dist>3900 or r.dot(view)<-60:continue
            if abs(r.cross(view).z)>dist*.75+160:continue
            near=dist<1300;nx,ny=(4,2) if near else (3,2) if dist<2300 else (2,1)
            for p in range(nx):
                for q in range(ny):
                    w=(BX-15)/nx;d=(BY-13)/ny;u=R.random()
                    h=R.uniform(16,48) if u<.55 else R.uniform(45,90) if u<.88 else R.uniform(95,190)
                    h*=1.25
                    tower(cx-(BX-15)/2+w*(p+.5),cy-(BY-13)/2+d*(q+.5),w*R.uniform(.80,.99),d*R.uniform(.84,.99),h)
    m=facade();o=mesh(col,'38 borough',rows,m,mw);n=len(rows)
    g=mesh(col,'38 streets',[(0,1500,-.5,8000,8000,1.,.085,.09,.10)],m,mw)
    rows=[(0,-700,.4,8000,1400,.9,.045,.05,.022)]
    for i in range(12):rows.append((R.uniform(-500,500),R.uniform(-300,-10),.95,R.uniform(60,240),3.,.2,.25,.23,.20))
    pk=mesh(col,'38 park lawn',rows,m,mw);tree(col,mw,eye,R);return n
def tree(col,mw,eye,R):
    m=mat('38 autumn crown',(.2,.1,.03),.95,0);t=m.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');a=t.nodes.new('ShaderNodeAttribute');a.attribute_name='tint'
    t.links.new(a.outputs[0],b.inputs['Base Color']);t.links.new(a.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.35
    import bmesh
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1.);base=np.array([v.co[:] for v in bm.verts],'f');F=np.array([[v.index for v in f.verts] for f in bm.faces],'i');bm.free()
    pal=np.array([(.20,.072,.022),(.26,.11,.025),(.15,.045,.02),(.10,.075,.025),(.055,.065,.025),(.075,.05,.025),(.22,.14,.04)],'f');rng=np.random.default_rng(38)
    n=15000;x=eye.x+rng.uniform(-900,900,n);y=-rng.uniform(4,900,n);r=rng.uniform(3.4,8.4,n);sc=np.column_stack((r,r*rng.uniform(.85,1.15,n),r*rng.uniform(.9,1.3,n)))
    xyz=base[None]*(1+rng.uniform(-.24,.24,(n,len(base),1)))*sc[:,None]+np.column_stack((x,y,r*1.4))[:,None];f=(F[None]+np.arange(n)[:,None,None]*len(base)).reshape(-1,3).astype('i')
    me=bpy.data.meshes.new('Arr / 38 trees');me.vertices.add(n*len(base));me.vertices.foreach_set('co',xyz.astype('f').ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
    q=pal[rng.integers(0,len(pal),n)]*rng.uniform(.22,.62,(n,1))*np.array([[.9,.72,1.1]]);c=np.repeat(np.column_stack((q,np.ones(n))),len(base),0);k=me.color_attributes.new('tint','FLOAT_COLOR','POINT');k.data.foreach_set('color',c.astype('f').ravel())
    me.materials.append(m);me.update(calc_edges=True);o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.matrix_world=mw;appearance(o,1895,1923)
def webs(s,col,c):
    m=bpy.data.materials.new('Arr / web');m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.75,.79,.82,1);b.inputs['Roughness'].default_value=.35;b.inputs['Emission Color'].default_value=(.7,.78,.82,1);b.inputs['Emission Strength'].default_value=.35;b.inputs['Alpha'].default_value=.55
    d=bpy.data.curves.new('Arr / 38 anchor webs','CURVE');d.dimensions='3D';d.bevel_depth=.0006;d.bevel_resolution=2
    for x0,y0,z0,x1,y1,z1 in((20,212,1.45,285,72,2.0),(60,205,1.5,288,84,2.0),(345,35,2.7,500,-6,3.4),(385,62,2.7,500,8,3.2),(372,48,2.8,470,-14,3.4),(392,78,2.6,500,44,3.0)):
        p=d.splines.new('POLY');p.points.add(1);p.points[0].co=(*c.at(x0,y0,z0),1);p.points[1].co=(*c.at(x1,y1,z1),1)
    d.materials.append(m);o=bpy.data.objects.new(d.name,d);col.objects.link(o);appearance(o,1895,1923)
def framing(s):
    H=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name);S=next(o for o in s.objects if o.type=='ARMATURE' and 'Spider' in o.name)
    for f in range(1895,1924):
        s.frame_set(f);H.delta_location=S.delta_location=(0,0,0)
        c=Lens(s,f);k=min(1,max(0,(f-1898)/5));h=H.matrix_world@H.pose.bones['Head'].tail;p=S.matrix_world@S.pose.bones['Head'].tail
        inv=c.m.inverted();zh=-(inv@h).z;zs=-(inv@p).z
        # Hulk 12 % nearer and a little right, Spider-Man up and right on his mark
        keys=[(H,c.at(252,100,1.)-c.at(240,100,1.),zh,-c.ray(335,110)*zh*.12),(S,c.at(240+15*k,100-14*k,1.)-c.at(240,100,1.),zs,V((0,0,0)))]
        for o,d,z,e in keys:o['_d']=list(d*z+e)
        for o in(H,S):o.delta_location=o['_d'];o.keyframe_insert('delta_location',frame=f)
    for o in(H,S):del o['_d']
def apply(s,c):
    if c['take']!='Arrival' or s.get('cc_arrival'):return {}
    out={};col=group(s,'38 / Arrival repair');e=[o for o in s.objects if o.type=='EMPTY' and o.instance_collection and 'Landing' in o.instance_collection.name]
    for o in e:o.animation_data_clear();o.hide_render=True
    out['old']=[o.name for o in e];L=Lens(s,1909);s.camera.data.clip_end=6000
    out['blocks']=city(s,col,L);webs(s,col,L);framing(s)
    s['cc_arrival']=1;s.frame_set(c['start']);print('CC',out,flush=True);return out
