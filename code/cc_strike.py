"""FirstStrike repair, shots 3, 5 and 6. Runs on studio/Stages/FirstStrike.blend.
Reframes through the lens shift, darkens the giant and the room, dresses shot 3
and cuts a real slatted sun across the mask in shot 6."""
import bpy,random
from math import radians
from mathutils import Vector,Quaternion
from movement import Tracks,Camera,unit,V
from roll import spline,point
from needle import Mason,bsdf,tint
A,B=132,455
CUTS={132,195,270,286,411}
def span(o,a,b):
    for f,h in((131,True),(a,False),(b+1,True)):
        o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    for c in o.animation_data.action.fcurves:
        for k in c.keyframe_points:k.interpolation='CONSTANT'
def curve(block,path,index=-1):
    ad=block.animation_data
    if ad and ad.action:
        bag=None
        if ad.action_slot and len(ad.action.layers):
            bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
        return next((c for c in (bag.fcurves if bag else ()) if c.data_path==path and (index<0 or c.array_index==index)),None)
def scale(block,path,fn,a=A,b=B):
    """Multiply a scalar by fn(frame), one key per frame, existing motion kept."""
    c=curve(block,path);base=getattr(block,path)
    vals=[(c.evaluate(f) if c else base)*fn(f) for f in range(A,B+1)]
    for f,v in zip(range(A,B+1),vals):
        setattr(block,path,v);block.keyframe_insert(path,frame=f)
    for k in curve(block,path).keyframe_points:
        if A<=k.co.x<=B:k.interpolation='CONSTANT' if int(k.co.x)+1 in CUTS else 'LINEAR'
def lens(cam,rows,a,b):
    """rows: frame, picture shift right, picture shift down in 480 px units."""
    d=cam.data
    for path,i,sg in(('shift_x',0,-1.),('shift_y',1,1.)):
        c=curve(d,path);base=getattr(d,path)
        vals=[(c.evaluate(f) if c else base)+sg*spline(f,rows)[i]/480. for f in range(a,b+1)]
        for f,v in zip(range(a,b+1),vals):
            setattr(d,path,v);d.keyframe_insert(path,frame=f)
def mat(name,c,rough=.7,emit=0.,metal=0.):
    m=bpy.data.materials.new('Strike / '+name);m.use_nodes=True;bs=bsdf(m)
    bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if emit:
        bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=emit
    return m
def camera(s,marks,f):
    s.frame_set(f);o=next(c for t,c in reversed(marks) if t<=f)
    c=Camera(o,Tracks(o,A,B,CUTS),Tracks(o.data,A,B,CUTS),f)
    ref=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    c.p=ref.matrix_world.translation.copy();c.q=ref.matrix_world.to_quaternion()
    return c
def at(c,x,y,d):return c.p+point(c,x,y,d)
def ground(s):
    g=bpy.context.evaluated_depsgraph_get();p=Vector((0,0,.8))
    slab=next(o for o in s.objects if 'Waxed stone' in o.name).evaluated_get(g)
    return max((slab.matrix_world@Vector(k)).z for k in slab.bound_box)
def dress(s,col,c,out):
    z0=ground(s);out['floor']=round(z0,3)
    R=random.Random(3911);u=R.uniform
    soot=mat('dead black',(.003,.003,.0035),1.);bsdf(soot).inputs['Specular IOR Level'].default_value=0.
    M=[mat('charred pine',(.05,.034,.024),.62),mat('split plaster',(.33,.36,.36),.85),
       mat('black steel',(.012,.014,.016),.42,metal=.5),mat('chair shell',(.15,.18,.185),.5)]
    side=c.q@V(1,0,0);side.z=0;side.normalize()
    away=c.q@V(0,0,-1);away.z=0;away.normalize()
    def floor(x,d):
        p=at(c,x,150,d);p.z=z0;return p
    b=Mason(col,'Strike / 03 fallen shelving',M,71)
    pile=floor(158,5.6)
    for i in range(34):
        p=pile+side*u(-.62,.62)+away*u(-.5,.5);k=1 if R.random()<.34 else (2 if R.random()<.3 else 0)
        h=.52*(1-abs((p-pile).dot(side))/.8)
        size=(u(.7,1.7),u(.05,.2),u(.018,.04)) if k!=1 else (u(.45,.95),u(.24,.5),.016)
        b.box((p.x,p.y,z0+u(.05,.12)+h*u(.1,1.)),size,k,(u(-.3,.3),u(-.62,.62),u(-.9,1.1)))
    for i in range(150):
        p=floor(u(118,372),u(4.4,7.2))
        k=R.choice((0,0,1,2));e=u(.03,.15)
        b.box((p.x,p.y,z0+.012),(e,e*u(.3,.9),u(.006,.03)),k,(u(-.12,.12),u(-.12,.12),u(0,6.28)))
    span(b.finish(.002),195,269)
    b=Mason(col,'Strike / 03 stacking chairs',M,72)
    for x,d,yaw in((342,7.,.2),(377,7.05,-.35),(402,6.9,.5),(172,7.1,-.2),(198,7.05,.3)):
        p=floor(x,d);q=Quaternion((0,0,1),yaw+u(-.2,.2))
        def bx(v,dim,k,tilt=0.):b.box(p+q@Vector(v),dim,k,(tilt,0,q.to_euler().z))
        bx((0,0,.45),(.44,.42,.028),3);bx((0,.2,.69),(.43,.026,.34),3,.16)
        for i in(-1,1):
            for j in(-1,1):b.shaft(p+q@V(.19*i,.17*j,.45),p+q@V(.23*i,.23*j,0.),.011,.011,2,6)
    span(b.finish(.004),195,269)
    # Dark door pillar over the pale post, and the small desk lamp on the left.
    b=Mason(col,'Strike / 03 door pillar',[soot],73)
    p=at(c,80,100,2.55);yaw=c.q.to_euler().z
    b.box((p.x,p.y,z0+1.9),(.235,.03,3.8),0,(0,0,yaw));span(b.finish(.004),195,269)
    glow=mat('warm globe',(1.,.52,.2),.5,9.)
    p=at(c,16,119,2.45);b=Mason(col,'Strike / 03 globe',[glow],74)
    b.shaft(p-V(0,0,.02),p+V(0,0,.0),.034,.038,0,18);b.shaft(p,p+V(0,0,.024),.038,.02,0,18);span(b.finish(),195,269)
    trace=mat('green trace',(.1,.7,.5),.5,.5);b=Mason(col,'Strike / 03 wall trace',[trace],75)
    for j in range(7):
        y=52+j*4.6;e0=u(0,14);pts=[at(c,394+e0,y,7.3),at(c,462-u(0,16),y-7.,7.3)]
        for a,e in zip(pts,pts[1:]):b.shaft(a,e,.0022,.0022,0,4)
    span(b.finish(),195,269)
def sun(s,col,c,head,receivers,path):
    U,up,w=c.q@V(1,0,0),c.q@V(0,1,0),c.q@V(0,0,1)
    d=unit(up*.52+w*.78-U*.42);src=head+d*2.3
    l=bpy.data.lights.new('Strike / 06 slatted sun','SPOT');o=bpy.data.objects.new(l.name,l);col.objects.link(o)
    o.location=src;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    l.energy=110.;l.color=(1.,.93,.84);l.shadow_soft_size=.004;l.spot_size=radians(7.6);l.spot_blend=.35
    group=bpy.data.collections.new('Strike / red suit')
    for r in receivers:group.objects.link(r)
    o.light_linking.receiver_collection=group;span(o,411,441)
    ax=unit(U-d*U.dot(d));st=unit(d.cross(ax))
    from mathutils import Matrix
    e=Matrix((ax,st,d)).transposed().to_euler();b=Mason(col,'Strike / 06 louvre',[mat('louvre',(.01,.01,.01))],76)
    for i in range(-24,25):b.box(head+d*1.15+st*(i*.0135),(1.5,.0088,.002),0,e)
    g=b.finish();g.visible_camera=False;span(g,411,441)
    for f,m in path:
        for q in(o,g):q.delta_location=m-head;q.keyframe_insert('delta_location',frame=f)
# Window bank of shot 6, in 480 x 200 picture marks: frame, then per opening the
# top left, top right and bottom left corner. A, B, C run from left to right.
BANK=[
(411,(-290,-20,-92,-20,-300,220),(-20,-20,178,-20,-20,220),(228,8,290,30,226,150)),
(416,(-245,-20,-50,-15,-260,220),(40,-20,232,-10,30,220),(282,35,345,55,275,150)),
(421,(-190,-20,15,-10,-225,220),(140,-20,345,5,105,220),(365,78,460,108,355,200)),
(425,(-120,-15,85,-5,-165,220),(205,-12,378,38,165,220),(448,92,540,115,435,220)),
(428,(-60,-10,137,5,-110,220),(248,20,435,75,215,220),(530,120,620,145,520,240)),
(431,(-5,5,180,33,-45,225),(290,48,478,85,265,225),(600,130,690,150,590,250)),
(434,(55,50,218,58,5,225),(330,50,520,68,312,230),(660,130,750,150,650,250)),
(437,(133,85,280,82,90,230),(362,65,540,60,355,235),(700,130,790,150,690,250)),
(439,(180,100,320,92,150,235),(403,66,580,55,400,240),(740,130,830,150,730,250)),
(441,(225,125,350,110,205,240),(442,70,620,50,440,245),(780,130,870,150,770,250)),
(445,(310,160,415,125,295,255),(505,78,690,50,505,252),(820,130,910,150,810,250))]
def fade(name,c,e):
    """Camera-side emitter that dissolves into the standing set at 440-445."""
    m=bpy.data.materials.new('Strike / '+name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    a=nt.nodes.new('ShaderNodeBsdfTransparent');b=nt.nodes.new('ShaderNodeEmission');x=nt.nodes.new('ShaderNodeMixShader')
    o=nt.nodes.new('ShaderNodeOutputMaterial');b.inputs[0].default_value=(*c,1);b.inputs[1].default_value=e
    nt.links.new(a.outputs[0],x.inputs[1]);nt.links.new(b.outputs[0],x.inputs[2]);nt.links.new(x.outputs[0],o.inputs[0])
    for f,v in((411,1.),(440,1.),(445,0.)):
        x.inputs[0].default_value=v;x.inputs[0].keyframe_insert('default_value',frame=f)
    return m
def bank(s,col,marks):
    R=random.Random(66);quads=[]  # opening, u0,u1,v0,v1, depth, material
    M=[fade('plaster dusk',(.55,.72,.8),.016),fade('casing',(.5,.68,.78),.035),fade('daylight 0',(1.,.985,.92),1.7),
       fade('daylight 1',(1.,.98,.9),1.3),fade('daylight 2',(.95,.98,.95),.9),fade('sash',(.62,.76,.82),.3)]
    for w in range(3):
        quads.append((w,-.09,1.09,-.09,1.06,2.31,1));n=30;x=0.
        while x<1.:
            e=min(1.,x+R.uniform(.018,.05));quads.append((w,x,e,0.,1.,2.29,R.choice((2,2,3,3,4))));x=e
        for i in(.25,.5,.75):quads.append((w,i-.008,i+.008,0.,1.,2.27,5))
        for i in range(1,7):quads.append((w,0.,1.,i/7-.006,i/7+.006,2.27,5))
    faces=[];mats=[0]
    for i in range(len(quads)+1):faces.append((4*i,4*i+1,4*i+2,4*i+3))
    mats+=[q[6] for q in quads]
    def verts(f):
        c=camera(s,marks,f);v=[at(c,x,y,2.36) for x,y in((-260,-160),(740,-160),(740,360),(-260,360))]
        W=[spline(f,[(r[0],*map(float,r[1+w])) for r in BANK]) for w in range(3)]
        for w,u0,u1,v0,v1,d,_ in quads:
            a=W[w]
            for u,q in((u0,v0),(u1,v0),(u1,v1),(u0,v1)):
                v.append(at(c,a[0]+(a[2]-a[0])*u+(a[4]-a[0])*q,a[1]+(a[3]-a[1])*u+(a[5]-a[1])*q,d))
        return v
    me=bpy.data.meshes.new('Strike / 06 window bank');me.from_pydata(verts(411),[],faces)
    for m in M:me.materials.append(m)
    for p,k in zip(me.polygons,mats):p.material_index=k
    o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.shape_key_add(name='Basis',from_mix=False)
    for f in range(412,447):
        k=o.shape_key_add(name='F%d'%f,from_mix=False)
        for q,v in zip(k.data,verts(f)):q.co=v
        for ff,x in((f-1,0.),(f,1.),(f+1,0. if f<446 else 1.)):
            k.value=x;k.keyframe_insert('value',frame=ff)
    for c in me.shape_keys.animation_data.action.fcurves:
        for q in c.keyframe_points:q.interpolation='LINEAR'
    for a in('visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'):setattr(o,a,False)
    span(o,411,445)
def slam(s,col,c):
    u=c.q@V(1,0,0);w=c.q@V(0,0,1);v=c.q@V(0,1,0)
    for o in s.objects:
        n=o.name
        if n.startswith(('Ivory silk','Brass • wire rim','Diffuser • pearl','Lamp holder')) or 'Shade • wire frame' in n or 'overturned silk drum' in n or 'segmented status bus' in n:
            o.animation_data_clear();o.hide_render=True
    M=[mat('peach silk',(1.,.62,.43),.8,1.15),mat('peach silk end',(1.,.74,.57),.8,1.75),mat('hot core',(1.,.86,.7),.8,3.2),mat('turned brass',(.05,.03,.02),.4)]
    b=Mason(col,'Strike / 05 silk drum',M,81);p=at(c,103,115,5.1);ax=unit(u*.86+w*.42-v*.1)
    b.shaft(p-ax*.3,p+ax*.24,.25,.3,0,40);b.shaft(p+ax*.241,p+ax*.244,.285,.285,1,40)
    b.shaft(p+ax*.245-v*.03,p+ax*.247-v*.03,.07,.07,2,24);b.shaft(p-ax*.36,p-ax*.3,.05,.07,3,16)
    o=b.finish();o.visible_shadow=False;span(o,286,410)
    b=Mason(col,'Strike / 05 plotted trace',[mat('cyan plot',(.12,.75,.68),.5,.45)],82)
    for i in range(6):b.shaft(at(c,203,50+i*9,9.3),at(c,262,43+i*7,9.3),.004,.004,0,4)
    for i in range(9):
        x=204+i*6.6;b.shaft(at(c,x,49-i*.9,9.3),at(c,x,72+(i*37%29),9.3),.0035,.0035,0,4)
    span(b.finish(),286,410)
    b=Mason(col,'Strike / 05 torn ductwork',[mat('blued duct',(.07,.11,.135),.36,metal=.3),mat('duct shadow',(.004,.005,.006),.9)],83)
    for i in range(9):
        b.shaft(at(c,-60,92+i*17,1.25-.02*i),at(c,146-i*4,184+i*9,1.75-.03*i),.028,.02,0,14)
    b.shaft(at(c,138,214,1.6),at(c,171,126,1.72),.012,.008,1,8);b.shaft(at(c,-40,100,1.3),at(c,40,140,1.42),.016,.014,1,8)
    span(b.finish(),310,356)
def apply(s,ctx):
    if ctx.get('take')!='FirstStrike' or s.get('Strike / baked'):return {}
    keep=s.frame_current;out={}
    marks=sorted([(int(m.frame),m.camera) for m in s.timeline_markers if m.camera],key=lambda r:r[0]);cam=dict(marks)
    col=bpy.data.collections.new('03-06 / Strike repair');s.collection.children.link(col)
    c3=camera(s,marks,239);dress(s,col,c3,out)
    # Spider-Man at the right of frame when shot 6 opens, then to his mark.
    rigs=[o for o in s.objects if o.type=='ARMATURE']
    spider=next(o for o in rigs if 'Spider' in o.name)
    for f in range(410,432):
        c=camera(s,marks,f) if f>410 else None
        x,y=spline(f,[(411,112.,24.),(413,103.,22.),(417,66.,8.),(421,28.,-6.),(424,9.,-9.),(431,0.,0.)]) if c else (0.,0.)
        k=c.width*1.2/(480.*c.l) if c else 0.
        d=(c.q@V(x*k,-y*k,0.)) if c else V(0,0,0)
        for o in rigs:
            assert not o.parent
            o.delta_location=d;o.keyframe_insert('delta_location',frame=f)
    for o in rigs:
        for q in o.animation_data.action.fcurves:
            if q.data_path=='delta_location':
                for k in q.keyframe_points:
                    if k.co.x<411:k.interpolation='CONSTANT'
    lens(cam[286],[(286,-38.,0.),(303,-45.,0.),(318,-8.,0.),(327,0.,0.),(346,0.,0.),(356,-30.,0.),(365,-48.,0.),(375,-34.,0.),(385,-22.,0.),(410,-22.,0.)],286,410)
    lens(cam[411],[(411,0.,0.),(437,0.,0.),(455,0.,0.)],411,455)
    for o in list(s.objects):
        n=o.name
        if n.startswith(('H  /  Hair','H2   /   Groom','Titan  /  bilateral')):
            c=curve(o,'hide_render')
            o.hide_render=False if c is None else o.hide_render
            if c is None:o.keyframe_insert('hide_render',frame=A)
            o.hide_render=True;o.keyframe_insert('hide_render',frame=411)
            for k in curve(o,'hide_render').keyframe_points:k.interpolation='CONSTANT'
    front=lambda f:.3 if f<436 else .3+.7*min(1.,(f-436)/9.)
    done=set()
    for o in s.objects:
        if o.type!='LIGHT' or o.data.name in done:continue
        n=o.name;g=None
        if any(k in n for k in('High glass','Giant edge')):g=lambda f:.5 if 286<=f<=410 else 1.
        elif any(k in n for k in('Shoulder rake','Book bounce','Pearl')):g=lambda f:.6 if 286<=f<=410 else 1.
        elif any(k in n for k in('Collar bounce','Split from hall')):g=lambda f:.3
        elif n.startswith('R3 | 03') or 'Face chisel' in n:g=lambda f:.55
        elif 'Web shot' in n or n.startswith('R3 | 06') or 'side window' in n:g=lambda f:front(f) if f>=411 else 1.
        elif 'clerestory' in n:g=lambda f:.55+.45*max(0.,min(1.,(f-438)/7.)) if f>=411 else 1.
        if g:done.add(o.data.name);scale(o.data,'energy',g)
    for m in bpy.data.materials:
        if not m.use_nodes or m.library:continue
        n=m.name;bs=bsdf(m)
        if 'Torn umber' in n and bs:tint(m,bs,'Base Color',(.42,.34,.29),'umber')
        elif n.startswith('A2 · Waxed stone') and bs:tint(m,bs,'Base Color',(.38,.4,.42),'soot')
        elif 'Window-side diffusion' in n or 'diffuse sky air' in n:
            q=m.node_tree.nodes.get('Density · local')
            out[n]=bool(q)
            if q:q.inputs[1].default_value*=.55
        elif n.startswith('Tungsten filament') and bs:bs.inputs['Emission Strength'].default_value*=.25
        elif 'Ice glass' in n:
            for q in m.node_tree.nodes:
                k={'EMISSION':'Strength','BSDF_PRINCIPLED':'Emission Strength'}.get(q.type)
                if k and not q.inputs[k].is_linked:
                    v=q.inputs[k].default_value
                    for ff,e in((411,.3),(438,.3),(445,1.)):
                        q.inputs[k].default_value=v*e;q.inputs[k].keyframe_insert('default_value',frame=ff)
    c6=camera(s,marks,424);head=spider.matrix_world@spider.pose.bones['Head'].tail if 'Head' in spider.pose.bones else c6.p
    out['head']=[round(v,3) for v in head]
    red=[o for o in s.objects if o.type=='MESH' and o.parent==spider]
    path=[]
    for f in range(411,442):
        s.frame_set(f);path.append((f,(spider.matrix_world@spider.pose.bones['Head'].tail).copy()))
    sun(s,col,c6,head,red,path)
    bank(s,col,marks);slam(s,col,camera(s,marks,345))
    s['Strike / baked']='1';s.frame_set(keep);print('STRIKE',out,flush=True);return out
