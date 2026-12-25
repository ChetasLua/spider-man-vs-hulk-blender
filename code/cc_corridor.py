"""Corridor, shots 12 to 14. Smooth enamel panels, a square opening with pale haze behind Hulk, a thin radial
spark burst, corrected first frames and roll (12); dark wet floor, no orange toe light (13); fine webs, milky entry (14)."""
import bpy,math
import numpy as np
from random import Random
from mathutils import Vector as V,Matrix,Quaternion
from keyring import appearance,curves
from cc_kit import group,Lens
def const(fcs):
    for f in fcs:
        for k in f.keyframe_points:k.interpolation='CONSTANT'
def boxes(col,name,rows,mats,bevel=.006):
    P=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)];C=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    v=[];f=[];k=[]
    for a,b,m in rows:
        j=len(v);c=[(p+q)/2 for p,q in zip(a,b)];h=[abs(q-p)/2 for p,q in zip(a,b)]
        v+=[tuple(c[i]+h[i]*p[i] for i in range(3)) for p in P];f+=[tuple(j+i for i in q) for q in C];k+=[m]*6
    me=bpy.data.meshes.new('Corr / '+name);me.from_pydata(v,[],f)
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',k);o=bpy.data.objects.new(me.name,me);col.objects.link(o)
    if bevel:
        d=o.modifiers.new('edge','BEVEL');d.width=bevel;d.segments=2;d.limit_method='ANGLE'
    return o
GLOW=[(623,(.52,.68,.68),.50),(632,(.48,.66,.70),.44),(637,(.40,.55,.60),.17),(641,(.25,.42,.46),.05),(649,(.22,.40,.42),.03),(650,(1.,.30,.10),.05),(651,(1.,.30,.10),.09),(656,(1.,.30,.10),.08),
      (660,(1.,.42,.24),.06),(666,(.95,.62,.48),.13),(669,(.8,.66,.58),.17),(672,(.48,.62,.68),.17),(674,(.6,.6,.6),.15),(676,(1.,.48,.27),.17),(678,(.7,.6,.55),.14),(680,(.46,.62,.66),.17),(690,(.42,.56,.60),.13),(700,(.42,.56,.60),.12),(705,(.52,.66,.70),.24),(710,(.55,.68,.72),.27)]
def enamel(name,c,rough,gain=1.):
    m=bpy.data.materials.new('Corr / '+name);m.use_nodes=True;t=m.node_tree;L=t.links;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    g=t.nodes.new('ShaderNodeNewGeometry');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.,.5,1.6);L.new(g.outputs['Position'],mp.inputs[0])
    n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.3;n.inputs['Detail'].default_value=9;n.inputs['Roughness'].default_value=.68;L.new(mp.outputs[0],n.inputs[0])
    r=t.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements;e[0].position=.28;e[1].position=.72;e[0].color=(*[v*.19 for v in c],1);e[1].color=(*[v*.46 for v in c],1);L.new(n.outputs[0],r.inputs[0])
    y=t.nodes.new('ShaderNodeMixRGB');y.blend_type='MULTIPLY';y.inputs[0].default_value=1.;L.new(r.outputs[0],y.inputs[1]);L.new(y.outputs[0],b.inputs['Base Color'])
    for f,q in((623,(.86,.98,1.06)),(634,(.82,.97,1.08)),(639,(.38,.50,.58)),(649,(.34,.46,.55)),(650,(1.10,.52,.26)),(657,(1.05,.50,.27)),(662,(1.,.70,.52)),(670,(.95,.88,.85)),(680,(.82,.95,1.04)),(710,(.82,.96,1.06))):
        y.inputs[2].default_value=(*q,1);y.inputs[2].keyframe_insert('default_value',frame=f)
    b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.35
    x=t.nodes.new('ShaderNodeMixRGB');x.blend_type='MULTIPLY';x.inputs[0].default_value=1.;L.new(r.outputs[0],x.inputs[1]);L.new(x.outputs[0],b.inputs['Emission Color'])
    for f,q,s in GLOW:
        x.inputs[2].default_value=(*q,1);x.inputs[2].keyframe_insert('default_value',frame=f)
        b.inputs['Emission Strength'].default_value=s*gain*2.6;b.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
    return m
def emit(name,c,s):
    m=bpy.data.materials.new('Corr / '+name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);e.inputs[1].default_value=s
    o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs[0]);return m
def smoke():
    m=bpy.data.materials.new('Corr / lit smoke');m.use_nodes=True;t=m.node_tree;t.nodes.clear();L=t.links
    g=t.nodes.new('ShaderNodeNewGeometry');n=t.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=.95;n.inputs['Detail'].default_value=7;n.inputs['Distortion'].default_value=1.1
    for f in(623,711):n.inputs['W'].default_value=(f-623)*.02;n.inputs['W'].keyframe_insert('default_value',frame=f)
    L.new(g.outputs['Position'],n.inputs['Vector']);r=t.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements
    e[0].position=.36;e[0].color=(.035,.085,.08,1);e[1].position=.66;e[1].color=(.50,.62,.54,1);q=e.new(.5);q.color=(.17,.29,.26,1);L.new(n.outputs[0],r.inputs[0])
    b=t.nodes.new('ShaderNodeEmission');L.new(r.outputs[0],b.inputs[0]);o=t.nodes.new('ShaderNodeOutputMaterial');L.new(b.outputs[0],o.inputs[0])
    for f,s in((623,1.5),(636,1.3),(645,1.1),(651,1.3),(668,1.1),(676,.6),(690,.6),(710,.4)):b.inputs[1].default_value=s;b.inputs[1].keyframe_insert('default_value',frame=f)
    return m
def panels(s,col):
    R=Random(12);M=[enamel('door enamel',(.58,.60,.57),.42),enamel('door enamel worn',(.46,.49,.47),.5,.85),enamel('dark reveal',(.10,.11,.11),.6,.5),enamel('steel trim',(.40,.42,.42),.28,.7)]
    rows=[]
    def wall(x,sgn,y0,y1):
        y=y0
        while y<y1-.2:
            w=min(R.uniform(.92,1.5),y1-y);d=R.choice((0.,0.,.035));a=x+sgn*d
            rows.append(((a,y+.012,.10),(a+sgn*.05,y+w-.012,2.92),R.choice((0,0,1))))
            rows.append(((x+sgn*.07,y-.02,.0),(x+sgn*.09,y+w+.02,3.05),2))
            if R.random()<.6:rows.append(((a-sgn*.025,y+w-.13,1.0),(a,y+w-.09,1.24),2))
            if R.random()<.5:
                for i in range(7):rows.append(((a-sgn*.006,y+.2,2.35+i*.045),(a,y+w-.3,2.365+i*.045),2))
            y+=w
        rows.append(((x-sgn*.02,y0,0.),(x+sgn*.05,y1,.1),3));rows.append(((x-sgn*.03,y0,2.93),(x+sgn*.05,y1,3.0),3))
    wall(1.58,1,-26.6,-1.7);wall(-1.72,-1,-26.6,-20.9);wall(-1.72,-1,-9.0,-1.7);wall(-1.76,-1,-17.6,-9.1)
    for i in range(11):rows.append(((-1.70,-17.2+i*.72,.05),(-1.64,-17.14+i*.72,3.0),2 if i%3 else 3))
    for z in(1.05,1.16,2.3,2.62):rows.append(((-1.63,-17.6,z),(-1.58,-9.1,z+.05),2 if z<2 else 3))
    y=-26.6
    while y<-9.1:
        w=R.uniform(1.4,2.3);w=min(w,-9.1-y);rows.append(((.62,y+.012,3.0),(1.62,y+w-.012,3.05),R.choice((0,0,1))));y+=w
        if w<.2:break
    for i in range(4):rows.append(((-1.7,-17.6+i*1.28,3.0),(.6,-16.34+i*1.28,3.05),(0,1,0,0)[i]))
    rows.append(((.08,-12.45,3.0),(.6,-9.1,3.05),0))
    for a,b in((-6.6,-4.3),(-4.28,-1.8)):rows.append(((-1.7,a,3.0),(1.6,b,3.05),0))
    # the square opening Hulk breaks through
    Y=-9.0;h=1.34
    for a,b,m in(((-2.3,Y,-.1),(-h,Y+.16,3.9),0),((h,Y,-.1),(2.3,Y+.16,3.9),0),((-h,Y,2.74),(h,Y+.16,3.9),0),
                 ((-h-.02,Y-.05,0.),(-h+.06,Y+.2,2.76),3),((h-.06,Y-.05,0.),(h+.02,Y+.2,2.76),3),((-h,Y-.05,2.68),(h,Y+.2,2.76),3)):rows.append((a,b,m))
    o=boxes(col,'12 enamel corridor',rows,M);appearance(o,623,710)
    q=boxes(col,'12 lit smoke behind the breach',[((-2.3,-1.62,-.1),(2.3,-1.6,3.9),0)],[smoke()],0);q.visible_shadow=False;appearance(q,623,710)
    return len(rows)
def sparks(s,col):
    hot=[emit('spark white',(1.,.72,.38),26.),emit('spark orange',(1.,.34,.08),14.),emit('spark ember',(1.,.17,.03),6.)]
    def burst(f0,f1,px,z,at,n,reach,rad,seed,name):
        c=Lens(s,at);p=c.at(*px,z);R=Random(seed);D=[]
        for i in range(n):
            d=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized();D.append((d,R.uniform(.25,1.)**1.5*reach,R.uniform(-3.,f1-f0-1.),R.uniform(3.,7.),R.choice((0,1,1,1,2)),R.uniform(.5,1.)))
        for f in range(f0,f1+1):
            v=[];fc=[];k=[];s.frame_set(f);eye=s.camera.matrix_world.translation
            for d,sp,b,life,m,w in D:
                t=(f-f0-b)/life
                if not 0<t<1:continue
                pos=lambda u:p+d*sp*(1-(1-u)**2)-V((0,0,.35*u*u))
                a,e=pos(max(0,t-.09)),pos(t);sd=(e-a).cross(eye-e).normalized()*rad*w*(1-t*.6);j=len(v)
                v+=[a,e-sd,e+(e-a)*.08,e+sd];fc.append((j,j+1,j+2,j+3));k.append(m if t<.6 else 2)
            if not fc:continue
            me=bpy.data.meshes.new('Corr / %s %d'%(name,f));me.from_pydata([tuple(q) for q in v],[],fc)
            for m in hot:me.materials.append(m)
            me.polygons.foreach_set('material_index',k);o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.visible_shadow=False;appearance(o,f,f)
        return p
    p=burst(649,664,(366,104),4.1,653,1300,.85,.0023,5,'relay burst')
    q=burst(673,681,(135,95),3.6,676,700,1.1,.008,6,'second burst')
    l=bpy.data.lights.new('Corr / second burst','POINT');o=bpy.data.objects.new(l.name,l);col.objects.link(o);o.location=q;l.color=(1.,.36,.12);l.shadow_soft_size=.15
    for f,e in((672,0.),(675,120.),(677,90.),(680,0.)):l.energy=e;l.keyframe_insert('energy',frame=f)
    n=0
    for o in s.objects:
        if o.name.startswith(('12 / Copper relay','Spark • arc')):
            o.animation_data_clear() if not curves(o,'location') else None;o.hide_render=True;n+=1
            for c in curves(o,'hide_render'):c.mute=True
    return n
ROLL=[(623,0.),(644,0.),(648,-3.),(650,7.),(653,17.),(656,5.),(660,-5.),(664,-4.),(668,4.),(672,14.),(676,16.),(680,2.),(685,9.),(690,12.),(695,8.),(700,3.),(705,0.),(710,3.)]
def lin(f,t):
    for a,b in zip(t,t[1:]):
        if a[0]<=f<=b[0]:
            u=(f-a[0])/(b[0]-a[0]);u=u*u*(3-2*u);return [p+(q-p)*u for p,q in zip(a[1:],b[1:])]
    return list(t[0][1:] if f<t[0][0] else t[-1][1:])
def roll(s):
    c=next(m.camera for m in s.timeline_markers if m.camera and m.frame==623);M={}
    for f in range(623,711):s.frame_set(f);M[f]=c.matrix_world.to_quaternion().copy()
    if c.parent or c.constraints or c.rotation_mode!='QUATERNION':return 'skipped %s'%c.rotation_mode
    for f,q in M.items():
        c.rotation_quaternion=q@Quaternion((0,0,1),math.radians(lin(f,ROLL)[0]));c.keyframe_insert('rotation_quaternion',frame=f)
    return 'ok'
# head x y depth, then the wanted head-to-pelvis direction, 480 x 200
WIPE=[(624,340.,60.,.72,-1.,-.3),(625,250.,-45.,.92,-1.,.05),(628,185.,14.,1.0,-1.,.0),(632,235.,40.,1.7,-.85,.55),(634,272.,60.,1.95,-.8,.62)]
def wipe(s):
    r=next(o for o in s.objects if o.type=='ARMATURE' and 'Spider' in o.name);r.rotation_mode='QUATERNION';r.delta_rotation_quaternion=(1,0,0,0)
    keys={}
    for f in range(624,635):
        s.frame_set(f);bpy.context.view_layer.update();c=s.camera;m=c.matrix_world.normalized();L=Lens(s,f);inv=m.inverted()
        h=r.matrix_world@r.pose.bones['Head'].tail;pv=r.matrix_world@r.pose.bones['Pelvis'].head
        x,y,d,ux,uy=lin(f,WIPE);a=inv.to_3x3()@(pv-h);now=math.atan2(a.y,a.x);want=math.atan2(-uy,ux)
        t=(want-now+math.pi)%(2*math.pi)-math.pi
        if f>=632:t*=(635-f)/4
        R=Quaternion(m.to_3x3()@V((0,0,1)),t);H=L.at(x,y,d);k=r.matrix_world.translation.copy()
        keys[f]=(H+R@(k-h)-k,R)
    I=(V((0,0,0)),Quaternion());keys[623]=I;keys[635]=I;last=None
    for f in sorted(keys):
        d,q=keys[f]
        if last and last.dot(q)<0:q=-q
        last=q;r.delta_location=d;r.delta_rotation_quaternion=q;r.keyframe_insert('delta_location',frame=f);r.keyframe_insert('delta_rotation_quaternion',frame=f)
    for fc in r.animation_data.action.fcurves:
        if fc.data_path.startswith('delta'):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return len(keys)
COOL=[(623,1.6),(633,1.4),(639,.2),(648,.16),(649,.15),(650,.07),(657,.09),(662,.35),(668,.6),(672,.7),(690,.75),(705,.8),(710,.8)]
def lights(s):
    # one evaluated pass: hold the cool pools back while the relay burns, and no red source left in shot 13
    names={}
    for o in s.objects:
        if o.type=='LIGHT' and not o.name.startswith(('Corr','R3 | 13')) and o.data.users==1:names[o.name]=(o,[])
    for f in range(623,840):
        s.frame_set(f)
        for o,L in names.values():
            c=o.data.color;red=c[2]<.55*c[0];e=o.data.energy
            near=.25 if f<711 and o.matrix_world.translation.x>1.25 else 1.
            L.append((f,e*(1. if f>764 else 0. if red and (f>=711 or f<650) else near*(.8 if red else lin(f,COOL)[0] if f<711 else 1.))))
    for o,L in names.values():
        if max(v for _,v in L)<=0 and not curves(o.data,'energy'):continue
        for f,v in L:o.data.energy=v;o.data.keyframe_insert('energy',frame=f)
    return len(names)
def key(s,col):
    c=next(m.camera for m in s.timeline_markers if m.camera and m.frame==623)
    l=bpy.data.lights.new('Corr / dust key','AREA');l.shape='DISK';l.size=1.2;l.color=(.80,.95,.92);o=bpy.data.objects.new(l.name,l);col.objects.link(o);o.parent=c;o.location=(.9,.7,.5);o.rotation_euler=(-.12,.16,0)
    for f,e in((622,0.),(623,0.),(624,25.),(626,240.),(633,260.),(638,0.),(681,0.),(686,45.),(698,40.),(710,55.),(711,0.)):l.energy=e;l.keyframe_insert('energy',frame=f)
def veil(s,col):
    m=bpy.data.materials.new('Corr / 14 milk');m.use_nodes=True;t=m.node_tree;t.nodes.clear();L=t.links
    tc=t.nodes.new('ShaderNodeTexCoord');n=t.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=2.2;n.inputs['Detail'].default_value=4;L.new(tc.outputs['Object'],n.inputs['Vector'])
    for f in(765,839):n.inputs['W'].default_value=(f-765)*.03;n.inputs['W'].keyframe_insert('default_value',frame=f)
    r=t.nodes.new('ShaderNodeMapRange');L.new(n.outputs[0],r.inputs[0]);r.inputs[1].default_value=.34;r.inputs[2].default_value=.68;r.inputs[3].default_value=.45;r.inputs[4].default_value=1.
    g=t.nodes.new('ShaderNodeMath');g.operation='MULTIPLY';L.new(r.outputs[0],g.inputs[0])
    for f,v in((765,.17),(768,.14),(773,.05),(778,.0),(806,.0),(815,.05),(839,.03)):g.inputs[1].default_value=v;g.inputs[1].keyframe_insert('default_value',frame=f)
    a=t.nodes.new('ShaderNodeBsdfTransparent');e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(.36,.50,.50,1);e.inputs[1].default_value=.6
    x=t.nodes.new('ShaderNodeMixShader');L.new(g.outputs[0],x.inputs[0]);L.new(a.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);o=t.nodes.new('ShaderNodeOutputMaterial');L.new(x.outputs[0],o.inputs[0])
    c=next(q.camera for q in s.timeline_markers if q.camera and q.frame==765)
    me=bpy.data.meshes.new('Corr / 14 milk');me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);me.materials.append(m)
    p=bpy.data.objects.new(me.name,me);col.objects.link(p);p.parent=c;p.location=(0,0,-.42)
    for k in('visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'):setattr(p,k,False)
    appearance(p,765,839)
def apply(s,c):
    if c['take']!='Corridor' or s.get('cc_corridor'):return {}
    out={};col=group(s,'12-14 / Corridor repair')
    out['roll']=roll(s);out['wipe']=wipe(s);out['panels']=panels(s,col);out['sparks']=sparks(s,col)
    n=0
    for o in s.objects:
        if o.type=='CURVE' and o.name.startswith(('Drag','Restraint','Spent')):o.data.bevel_depth*=.5;n+=1
    out['webs']=n
    # 13: no orange under the toes, a harder back light and a wet floor
    for o in s.objects:
        if o.type!='LIGHT' or not o.name.startswith('R3 | 13'):continue
        g=0. if 'under boot' in o.name else 3. if 'back of shin' in o.name else 2. if 'blue floor' in o.name else 1.
        if not g:
            o.animation_data_clear();o.data.animation_data_clear();o.data.energy=0;o.hide_render=True;continue
        ch=curves(o.data,'energy')
        if ch:
            for f in ch:
                for k in f.keyframe_points:k.co.y*=g;k.handle_left.y*=g;k.handle_right.y*=g
        else:o.data.energy*=g
    out['lights']=lights(s)
    w=bpy.data.materials.new('Corr / 13 wet floor');w.use_nodes=True;t=w.node_tree;b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.045,.06,.07,1);b.inputs['Specular IOR Level'].default_value=.7
    g=t.nodes.new('ShaderNodeNewGeometry');n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=3.2;n.inputs['Detail'].default_value=8;t.links.new(g.outputs['Position'],n.inputs[0])
    r=t.nodes.new('ShaderNodeMapRange');t.links.new(n.outputs[0],r.inputs[0]);r.inputs[1].default_value=.35;r.inputs[2].default_value=.65;r.inputs[3].default_value=.10;r.inputs[4].default_value=.42;t.links.new(r.outputs[0],b.inputs['Roughness'])
    u=t.nodes.new('ShaderNodeBump');u.inputs['Distance'].default_value=.004;u.inputs['Strength'].default_value=.35;t.links.new(n.outputs[0],u.inputs['Height']);t.links.new(u.outputs[0],b.inputs['Normal'])
    o=boxes(col,'13 wet floor',[((-2.2,-30.,-.02),(2.2,-15.,.0035),0)],[w],0);appearance(o,711,764)
    veil(s,col);key(s,col)
    for o in s.objects:
        if o.name.startswith('12–13 /') and o.type=='MESH':
            for f in curves(o,'hide_render'):f.mute=False
            if o.animation_data and o.animation_data.action:
                for f in list(o.animation_data.action.fcurves):
                    if f.data_path=='hide_render':o.animation_data.action.fcurves.remove(f)
            for f,h in((622,True),(710,True),(711,False),(764,False),(765,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
            const(curves(o,'hide_render'))
    m=bpy.data.materials.get('14 / Thunder • silver fibrils')
    if m:
        t=m.node_tree;q=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output);k=q.inputs[0].links[0].from_socket;a=t.nodes.new('ShaderNodeBsdfTransparent');x=t.nodes.new('ShaderNodeMixShader');x.inputs[0].default_value=.55
        t.links.new(a.outputs[0],x.inputs[1]);t.links.new(k,x.inputs[2]);t.links.new(x.outputs[0],q.inputs[0])
    for f,v in((765,.35),(766,.62),(768,.62),(771,.4)):s.render.motion_blur_shutter=v;s.render.keyframe_insert('motion_blur_shutter',frame=f)
    s['cc_corridor']=1;s.frame_set(c['start']);print('CC',out,flush=True);return out
