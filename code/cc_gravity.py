"""Shots 45 to 48: tower rolled to the reference angle with a roof, rubble nest, planted park and roofs, Hulk mark, low hazy city."""
import bpy,random,math,bmesh
from mathutils import Vector as V,Matrix,Euler,Quaternion
from cc_kit import *
def apply(s,ctx):
    if ctx['take']!='Gravity' or s.get('CC'):return {}
    now=s.frame_current;out={};col=group(s,'CC / Gravity');rng=random.Random(45);u=rng.uniform
    names=lambda *k:[o for o in bpy.data.objects if any(o.name.startswith(x) for x in k)]
    hulk=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name)
    # ---- 45
    L=Lens(s,2195);A=hulk.matrix_world@hulk.pose.bones['Chest'].head;ax=(A-L.p).normalized();turn=Quaternion(ax,math.radians(47))
    T=Matrix.Translation(A)@turn.to_matrix().to_4x4()@Matrix.Translation(-A)
    hub=bpy.data.objects.new('CC / Tower roll',None);col.objects.link(hub);hub.matrix_world=T;back=turn.inverted()
    d=back@L.ray(395,30);o0=A+back@(L.p-A);roof=(o0+d*((0-o0.y)/d.y)).z;out['roof']=round(roof,1)
    wall=[o for o in names('South wall','Corner return','A2 · Pressure / severed lintels 2188','Restraint','45 / Torn silk') if o.parent is None]
    out['wall']=len(wall)
    for o in wall:
        o.parent=hub
        if o.type=='MESH' and o.name.startswith(('South wall','Corner return')):
            b=bmesh.new();b.from_mesh(o.data);w=[v for v in b.verts if (o.matrix_basis@v.co).z>roof];bmesh.ops.delete(b,geom=w,context='VERTS');b.to_mesh(o.data);b.free()
    con=[mat('Nest concrete',(.10,.103,.104),.92,1.6,.6,.05),mat('Nest break',(.27,.262,.245),.92,4.,.5,.05),mat('Nest iron',(.05,.047,.045),.6,0)]
    h=Heap('Parapet',con);h.box(-9,60,-.9,1.2,roof-1.6,roof+.5,1);h.done(col,(2188,2227)).parent=hub
    for o in names('Sheared slab    /    00','Corner return','Parapet   /   east','Fall    /    45'):off(o,2188,2227)
    H0=(A-L.p).dot(L.m.to_3x3()@V((0,0,-1)))
    path={}
    for f in range(2187,2229):
        s.frame_set(f);path[f]=hulk.matrix_world@hulk.pose.bones['Chest'].head-A
    s.frame_set(2195)
    for g in range(5):
        h=Heap('Rubble nest %d'%g,con)
        for i in range(17):
            t=u(0,6.283);r=u(.1,1)**.55;x=222+92*r*math.cos(t);y=88+98*r*math.sin(t);z=H0+u(4.6,10.);p=L.at(x,y,z)
            w=u(.55,1.8) if i%4 else u(1.8,3.2);q=w*u(.3,.8);R=Euler((u(-3,3),u(-3,3),u(-3,3))).to_matrix().to_4x4();M=Matrix.Translation(p)@R
            ol=jag([V((-w,-q)),V((-.2*w,-q*1.1)),V((w,-q*.8)),V((w*.9,q)),V((.1*w,q*.8)),V((-w*.9,q*.9))],2,.17,rng)
            h.slab(ol,M,u(.16,.42),rng,0,1,.5)
            for k in range(rng.randint(2,7)):
                a=M@V((u(-w,w),rng.choice((-q,q)),0));h.rod(a,a+R.to_3x3()@V((u(-.2,.2),u(-.5,.5),u(-.2,.2))),.012,2)
            for k in range(5):h.rock(p+V((u(-w,w),u(-w,w),u(-w,w)))*1.3,u(.05,.24),k%3==0,rng)
            if i%5==0:
                a=L.at(x+u(-40,40),y+u(-40,40),z+u(-.3,1));b=a+(R.to_3x3()@V((u(2,4.5),0,0)));e=(b-a).normalized()
                n=e.orthogonal().normalized()*.13;h.rod(a+n,b+n,.045,2);h.rod(a-n,b-n,.045,2);h.rod(a,b,.03,2)
        o=h.done(col,(2188,2227),A)
        sp=[u(-.07,.07) for _ in range(3)]
        for f in path:
            t=(f-2195)/24;o.rotation_euler=[t*q for q in sp];o.location=A+path[f];o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        linear(o)
    for i,(x,y,z,r) in enumerate([(225,70,H0+11,5.2),(180,120,H0+11,4.),(270,130,H0+11,4.)]):
        p=L.at(x,y,z);smoke(col,'Nest dust %d'%i,(2188,2227),[(f,p+path[f],(r*(1+(f-2188)*.004),)*3,.38) for f in path],(.2,.195,.185),21+i,2.2,emit=.05)
    def lamp(n,a,b,p,to,size,watts,c):
        d=bpy.data.lights.new('CC / '+n,'AREA');d.energy=watts;d.size=size;d.color=c;o=bpy.data.objects.new(d.name,d);col.objects.link(o);o.location=p;o.rotation_euler=(to-p).to_track_quat('-Z','Y').to_euler();appearance(o,a,b)
    lamp('Sky on the nest',2188,2227,L.at(-60,40,H0-7),L.at(225,95,H0+7),9,560,(.86,.95,1.))
    lamp('Sky on the tower',2188,2227,L.at(620,240,7),L.at(390,110,27),12,1900,(.86,.96,1.))
    h=Heap('Sky chips',con)
    for i in range(110):
        x,y=u(-20,200),u(-10,215);z=u(7,22);h.rock(L.at(x,y,z),z*.0032*(1+5*u(0,1)**5),i%4==0,rng,(1,.6,.8))
    o=h.done(col,(2188,2227),L.at(90,100,14))
    p=o.location.copy()
    for f in(2188,2228):t=(f-2195)/24;o.location=p+V((0,0,-1.2*t));o.rotation_euler=(.12*t,.1*t,.05*t);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    linear(o)
    # ---- 46: ground
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        if 'Park air' in m.name:
            for n in m.node_tree.nodes:
                if n.bl_idname=='ShaderNodeVolumePrincipled':
                    i=n.inputs['Density']
                    if i.is_linked:
                        q=m.node_tree.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=.4;m.node_tree.links.new(i.links[0].from_socket,q.inputs[0]);m.node_tree.links.new(q.outputs[0],i)
                    else:i.default_value*=.4
    crown=[mat('Crown %d'%i,c,.95,.35,.5,.0) for i,c in enumerate([(.082,.052,.022),(.058,.044,.021),(.04,.043,.023),(.12,.072,.026),(.028,.034,.021),(.058,.042,.021)])]
    h=Heap('Autumn canopy',crown);pond=lambda x,y:((x-238)/46)**2+((y-52)/12)**2<1
    n=0
    while n<8500:
        x,y=u(160,350),u(15.5,96)
        if pond(x,y) or abs(y-27-.12*(x-250))<1.6:continue
        k=int(noise.noise(V((x*.05,y*.05,3)))*4+u(1,4))%6;r=u(.8,1.9);c=V((x,y,-13.6+u(-1,1.4)))
        h.rock(c,r,k,rng,(1,1,.75));h.rock(c+V((u(-1,1),u(-1,1),u(.2,1)))*r*.6,r*.62,(k+n%2)%6,rng,(1,1,.8));n+=1
    h.done(col,(2228,2291))
    for o in names('Grid   /   park','A2 · 46 / Park between concrete canyons'):off(o,2228,2291)
    for o in names('Grid   /   emergency response','Emergency   /'):o.delta_location.y+=15.5
    way=[mat('Road',(.026,.03,.034),.8,.4,.3,0),mat('Kerb',(.13,.13,.125),.9,.6),mat('Lane',(.4,.4,.38),.8,0)]+[mat('Car %d'%i,c,.35,0) for i,c in enumerate([(.35,.36,.36),(.02,.022,.025),(.16,.17,.18),(.3,.2,.03),(.12,.02,.018)])]
    h=Heap('Park road',way);h.box(90,420,2.6,15.6,-17.2,-16.5,1);h.box(90,420,4,14,-16.6,-16.38,0)
    for x in range(90,420,5):
        for y in(6.4,11.4):h.poly([(x,y,-16.36),(x+2.4,y,-16.36),(x+2.4,y+.16,-16.36),(x,y+.16,-16.36)],2)
    h.poly([(90,8.9,-16.36),(420,8.9,-16.36),(420,9.1,-16.36),(90,9.1,-16.36)],2)
    for y in(5.1,7.6,10.3,12.7):
        x=100
        while x<410:
            x+=u(6,17);k=rng.choice((3,3,4,4,5,5,6,7));h.box(x,x+4.5,y-.9,y+.9,-16.2,-15.3,k);h.box(x+1,x+3.6,y-.75,y+.75,-15.3,-14.7,4 if k!=4 else 5,k)
    h.done(col,(2228,2291))
    blink=[]
    for n_,c in(('blue',(.05,.16,1.)),('red',(1.,.03,.02))):
        m=bpy.data.materials.new('CC / Strobe '+n_);m.use_nodes=True;b=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=7;blink.append(m)
    h=Heap('Police cars',[way[3],way[4]]+blink)
    for i in range(9):
        x=268+i*3.6+u(-1,1);y=u(4.6,13);h.box(x,x+2.,y,y+4.4,-16.2,-15.2,i%2);h.box(x+.1,x+.95,y+1.8,y+2.4,-15.1,-14.7,2);h.box(x+1.05,x+1.9,y+1.8,y+2.4,-15.1,-14.7,3)
        if i%2:
            d=bpy.data.lights.new('CC / Strobe %d'%i,'POINT');d.energy=420;d.color=(.08,.22,1.) if i!=3 else (1.,.1,.07);d.shadow_soft_size=.6;o=bpy.data.objects.new(d.name,d);col.objects.link(o);o.location=(x+1,y+2,-11.5);appearance(o,2228,2291)
    h.done(col,(2228,2291))
    w=mat('Pond',(.012,.03,.034),.12,0);h=Heap('Pond',[w]);h.poly([(238+46*math.cos(a*.21)*(1+.1*math.sin(a*1.7)),52+12*math.sin(a*.21)*(1+.14*math.sin(a*2.3)),-14.8) for a in range(30)]);h.done(col,(2228,2291))
    top=[mat('Roof %d'%i,c,.9,.25,.4,0) for i,c in enumerate([(.075,.078,.08),(.12,.115,.105),(.05,.055,.06),(.17,.165,.155),(.11,.06,.045),(.03,.033,.036)])]
    h=Heap('Close roofs',top)
    for row in range(7):
        y0=1.5-row*14.4;x=150
        while x<370:
            w=u(6,15);z=-17+u(7,17)+(u(8,16) if rng.random()<.12 else 0);k=rng.randrange(5);d=u(10.5,12.5)
            if int(x/44)!=int((x+w)/44):x=(int(x/44)+1)*44+4;continue
            h.box(x,x+w-.25,y0-d,y0,-17,z,k,rng.randrange(5))
            for a in((x,x+.35,y0-d,y0),(x+w-.6,x+w-.25,y0-d,y0),(x,x+w-.25,y0-d,y0-d+.35),(x,x+w-.25,y0-.35,y0)):h.box(*a,z,z+.8,3)
            for q in range(rng.randint(2,6)):
                a,b=x+u(1,w-3),y0-u(2,d-1);h.box(a,a+u(.8,2.6),b,b+u(.8,2.4),z,z+u(.6,2.6),rng.randrange(6))
            x+=w
    h.done(col,(2228,2291))
    # broken concrete carried by the falling pieces
    lime=[mat('Pale slab',(.2,.196,.182),.93,2.6,.6,.06),mat('Pale break',(.34,.325,.295),.93,5.,.5,.04),con[2]]
    L=Lens(s,2278)
    def carry(who,px,z,thick,grooves=()):
        host=next((o for o in names(who)),None)
        if not host:return
        W=[L.at(x,y,z) for x,y in px];c=sum(W,V())/len(W);M=L.m.to_3x3().to_4x4();M.translation=c;inv=M.inverted()
        h=Heap('Broken '+who[-14:],lime);ol=jag([(inv@p).to_2d() for p in W],3,.13,rng);h.slab(ol,M,thick,rng,0,1,.5)
        for i in range(0,len(ol),4):
            a=M@ol[i].to_3d();h.rock(a,u(.05,.2),i%8==0,rng)
            if i%12==0:h.rod(a,a+(a-c).normalized()*u(.1,.45),.013,2)
        S=max((p-c).length for p in W)
        for q in range(4):
            e=u(0,6.28);A0=V((math.cos(e),math.sin(e)))*S*.9;B0=V((math.cos(e+2.6+u(-.7,.7)),math.sin(e+2.6)))*S*u(.2,.8);ln=[p for p in jag([A0,(A0+B0)/2,B0],4,.2,rng,False)]
            from mathutils.geometry import intersect_point_tri_2d as _
            def ins(p):
                k=False
                for i in range(len(ol)):
                    a,b=ol[i],ol[i-1]
                    if (a.y>p.y)!=(b.y>p.y) and p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x:k=not k
                return k
            for a,b in zip(ln,ln[1:]):
                if not(ins(a) and ins(b)):continue
                n=V((a.y-b.y,b.x-a.x)).normalized()*u(.006,.02);h.poly([M@V((*(a+n),thick*.5+.03)),M@V((*(a-n),thick*.5+.03)),M@V((*(b-n),thick*.5+.03)),M@V((*(b+n),thick*.5+.03))],2)
        for x0,x1 in grooves:
            for a,b in((x0,x1),):h.rod(M@V((*(inv@L.at(*a,z)).to_2d(),thick*.5+.02)),M@V((*(inv@L.at(*b,z)).to_2d(),thick*.5+.02)),.05,2)
        o=h.done(col,(2228,2291),c);bpy.context.view_layer.update();o.parent=host;o.matrix_parent_inverse=host.matrix_world.inverted()
    carry('A2 · 46  /  Plunging terrace',[(92,152),(122,108),(150,92),(186,120),(232,196),(190,215),(120,198)],9.6,.35)
    carry('A2 · 46  /  Fallen core',[(200,68),(262,54),(338,40),(346,62),(330,76),(262,80),(206,84)],10.1,.4)
    carry('A2 · 46  /  Fallen core',[(252,160),(318,150),(352,156),(350,176),(300,184),(254,180)],10.1,.4)
    carry('A2 · 46  /  Fallen core',[(366,26),(384,20),(412,27),(446,120),(440,138),(414,140)],14.5,.6,[((380,28),(424,136)),((388,28),(432,134)),((400,28),(440,130))])
    for o in names('A2 · 46  /  Parted column'):off(o,2262,2291)
    # ---- 47: Hulk stays a body length further out until the blow
    L=Lens(s,2306);p=hulk.matrix_world@hulk.pose.bones['Chest'].head;z=(p-L.p).dot(L.m.to_3x3()@V((0,0,-1)));goal=L.at(392,84,z*1.42);dv=goal-p
    for f,k in((2291,0),(2292,0),(2297,.04),(2300,.25),(2303,.72),(2306,1),(2308,.62),(2310,.12),(2311,0)):
        hulk.delta_location=dv*k;hulk.keyframe_insert('delta_location',frame=f)
    for fc in hulk.animation_data.action.fcurves:
        if fc.data_path=='delta_location':
            for k in fc.keyframe_points:k.interpolation='CONSTANT' if k.co.x in(2291,2310) else 'BEZIER';k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
    out['hulk47']=[round(x,2) for x in dv]
    for o in names('Scraped   /'):off(o,2299,2310)
    # ---- 48
    for o in names('Island   /   spires','South bank   /   tier','A2 · 48 / Upper East Side','Hudson   /   river','Sheared slab    /    04','Sheared slab    /    03','A2 · Failure / cement'):off(o,2311,2341)
    for m in bpy.data.materials:
        if m.use_nodes and 'Failure / cement' in m.name:
            for n in m.node_tree.nodes:
                if n.bl_idname=='ShaderNodeVolumePrincipled':
                    i=n.inputs['Density'];q=m.node_tree.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=.16
                    if i.is_linked:m.node_tree.links.new(i.links[0].from_socket,q.inputs[0])
                    else:q.inputs[0].default_value=i.default_value
                    m.node_tree.links.new(q.outputs[0],i)
    B=[];rg=random.Random(48);air=(.25,.42,.52)
    for i in range(26000):
        d=420*math.exp(rg.uniform(0,3.1));a=rg.uniform(-1.25,.95);x,y=506+d*math.sin(a),d*math.cos(a);w=rg.uniform(7,17)*(1+d/1500)
        tall=rg.random()<.035;hh=rg.uniform(10,38)*(2.6 if tall else 1);g=rg.choice((.03,.07,.14,.25,.42));t=rg.uniform(-.03,.04)
        B.append((x,x+w,y,y+w*rg.uniform(.7,1.6),-250,-250+hh,(g+t,g,g-t)))
    town(col,'Low city 48',(2311,2341),B,(506,-9,.5),air,3800,seed=48,floor=[([(-14000,100,-250),(14000,100,-250),(14000,16000,-250),(-14000,16000,-250)],(.03,.05,.06))])
    for c in bpy.data.cameras:c.clip_end=max(c.clip_end,30000)
    s['CC']='gravity';s.frame_set(now);return out
