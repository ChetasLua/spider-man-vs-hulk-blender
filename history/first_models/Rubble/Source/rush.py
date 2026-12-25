"""Animated fragment geometry for the close and reverse angles."""
import yard as y
from yard import Vector,Matrix,Euler,Quaternion,pi,sin,cos,U,C,I,R,BASE,STUDIO,np,Batch,cable,key,lights,gate,group,branch,world,slab,surface,glow,bpy,json,obj
def strokes(c):
    # Discharge trails on the floor and behind the large shard. Each fork is a real curve.
    hot=glow('Pulse   /   centre',(.85,1.,1.),15.26)
    gold=glow('Pulse   /   orange',(1.,.402,.109),15.73)
    for k in range(29):
        first=I(2806,2809);last=I(2810,2814);points=I(8,15)
        crv=bpy.data.curves.new('Discharge   /   %03d'%k,'CURVE')
        crv.dimensions='3D';crv.bevel_depth=U(.00057,.00181);crv.bevel_resolution=1
        spl=crv.splines.new('POLY');spl.points.add(points-1)
        crv.materials.append(y.teal if k%4!=0 else hot)
        ob=obj(crv.name,crv,c);gate(ob,[(first,last)])
        angle=U(0,2*pi);dist=U(81.,391.)
        dx,dy=cos(angle)*dist,sin(angle)*dist*.686
        ax=U(695.,863.);ay=U(7.,103.)
        for j,p in enumerate(spl.points):
            w=j/(points-1);p.radius=1.-.918*w
            for f in range(first,last+1):
                t=(f-first)/(last-first)
                u=ax+dx*w*(.363+.634*t)+U(-11.,11.)*(.1+w)
                v=ay+dy*w*(.363+.634*t)+U(-18.,18.)*(.2+w)
                p.co=(*world(f,u,v,1.862+U(-.018,.018)),1.)
                key(p,'co',f)
        for f,q in [(first-1,0.),(first+1,U(.00057,.00181)),(last-1,.00061),(last,0.)]:
            crv.bevel_depth=q;key(crv,'bevel_depth',f)
    lamp=lights(c,'GX   /   afterglow','POINT',world(2814,728,58,1.712),0.,(.061,.861,1.),.18)
    for f,e in [(2806,317.),(2809,156.),(2812,12.),(2814,.34),(2819,.33),(2821,.511),(2828,0.)]:
        lamp.data.energy=e;key(lamp.data,'energy',f)
    for j in range(86):
        a=I(2807,2819);end=I(a+3,a+9)
        src=Vector(world(2814,U(694.,791.),U(-19.,37.),1.947))
        v=Vector((U(-1.1,.74),U(-.74,.17),U(-.74,1.07)))
        frag=Batch('Cinder   /   %03d'%j,c)
        frag.pole((0,0,0),v.normalized()*U(.0013,.019),U(.00027,.0011),.00008,gold,4)
        o=frag.finish();gate(o,[(a,end)])
        for f in range(a,end+1):
            t=(f-a)/23.976;o.location=src+v*t+Vector((0,0,-4.903*t*t))
            o.scale=(1.-.87*(f-a)/(end-a),)*3
            key(o,'location',f);key(o,'scale',f)
def rebar(c,item):
    crv=bpy.data.curves.new(item['name'],'CURVE');crv.dimensions='3D'
    crv.bevel_depth=.0065;crv.bevel_resolution=3;crv.resolution_u=6
    crv.materials.append(y.oxide)
    spl=crv.splines.new('BEZIER');spl.bezier_points.add(4)
    for j,p in enumerate(spl.bezier_points):
        p.handle_left_type='AUTO';p.handle_right_type='AUTO'
        for k,points in item['frames'].items():
            f=int(k);p.co=world(f,*points[j],item['depth_m']+.013*sin(j*2.4));key(p,'co',f)
    o=obj(crv.name,crv,c);gate(o,[(item['start'],item['end'])])
def stone(c,item):
    # The silhouette defines the bevel loop. A front shoulder, backed wall and taper
    # keep a 3D contour with usable contact shadows even on the fast foreground wipes.
    body=item['frames'];seq=list(map(int,body))
    p=len(body[str(seq[0])]);d=item['depth_m']
    rng=np.random.default_rng(seq[0])
    dr=rng.uniform(-.029,.029,size=p);dx=rng.uniform(.758,.971,size=p)
    angle=rng.uniform(.0,2.*pi);turn=0. if seq[0]==2849 else .216
    def points(f):
        verts=[];co=np.asarray(body[str(f)])
        center=co.mean(axis=0)
        phase=angle+(f-seq[0])*turn
        for r,z in [(.297,-.115),(.897,-.054),(1.,0.),(.916,.086)]:
            for j,(x0,y0) in enumerate(co):
                s=r*(dx[j] if r!=1. else 1.)
                x,y0=center+(np.array([x0,y0])-center)*s
                zd=d+z+dr[j]+.17*(x-center[0])*.00073*cos(phase)
                verts.append(world(f,x,y0,zd))
        return np.asarray(verts,'f')
    faces=[tuple(range(p)),tuple(reversed(range(3*p,4*p)))]
    for k in range(3):
        for j in range(p):
            a=k*p+j;b=k*p+(j+1)%p
            faces.extend(((a,a+p,b+p),(b,b+p,a)))
    mesh=Batch('Cover   /   '+item['name'],c,.0014)
    mesh.mesh(points(seq[0]),faces,y.soot if d<.711 else y.grit)
    o=mesh.finish();gate(o,[(seq[0],seq[-1])]);o.visible_shadow=d>.89
    for m in [y.cement,y.mortar,y.blocks,y.grit,y.soot]:o.data.materials.append(m)
    for tri in o.data.polygons:
        if tri.index>=p*2:tri.material_index=C([1,2,3,3,4,5,5])
    for tri in o.data.polygons:
        if tri.index<2*p+2:tri.material_index=5
    # A real ridged edge, not a flat silhouette. Relief travels with the body.
    sub=o.modifiers.new('Chipping   /   tessellation','SUBSURF')
    sub.subdivision_type='SIMPLE';sub.levels=1;sub.render_levels=4
    ref=bpy.data.textures.new('Coarse facets   /   '+item['name'],type='CLOUDS')
    ref.noise_scale=.0151;ref.noise_depth=3;ref.noise_type='HARD_NOISE'
    disp=o.modifiers.new('Chipping   /   exposed stone','DISPLACE');disp.texture=ref;disp.strength=.018;disp.mid_level=.45
    o.shape_key_add(name='Rest')
    for i,f in enumerate(seq):
        keyframe=o.shape_key_add(name=f'Shear    /    {f}')
        keyframe.data.foreach_set('co',points(f).ravel())
        for at,v in [(f-1,0.),(f,1.),(f+1,0.)]:
            keyframe.value=v;key(keyframe,'value',at)
    for curve in o.data.shape_keys.animation_data.action.fcurves:
        for q in curve.keyframe_points:q.interpolation='LINEAR'
def strikes(c):
    marks=json.loads((STUDIO/'Cornered/sources/occlusion.json').read_text())
    for part in marks['parts']:
        if part['kind']=='polyline':rebar(c,part)
        else:stone(c,part)
def blown(c,earliest,end,n,label):
    for k in range(n):
        f=I(earliest,end)
        grain=k>n*.184
        obj1=Batch(label+'   /   %03d'%k,c)
        r=U(.0014,.0061) if grain else U(.007,.053)
        obj1.chip((0.,0.,0.),(1.57*r,.79*r,r),C([y.cement,y.grit,y.blocks,y.soot]),None,4 if grain else 6)
        dust=obj1.finish();gate(dust,[(earliest,end)])
        if earliest==2919:
            p=Vector(world(f,U(-26,976.),U(-13.,403.),U(2.,6.11)))
        elif earliest==3013:p=Vector(world(f,U(-26,976.),U(-13.,403.),U(2.,5.15)))
        else:p=Vector(world(f,U(-26,976.),U(-13.,403.),U(.74,1.71)))
        vel=Vector((U(-1.18,1.31),U(-.68,.68),U(-2.1,.688)))*(.24 if grain else 1.)
        gravity=U(.287,.876) if grain else U(2.248,4.903)
        omega=Vector((U(.18,5.),U(.18,7.),U(-6.,4.2)))
        for j in [earliest-1,*range(earliest+4,end,5),end+1]:
            dt=(j-f)/23.976
            dust.location=p+vel*dt-Vector((0,0,gravity*dt*dt))
            dust.rotation_euler=omega*(dt+k*.137);key(dust,'location',j);key(dust,'rotation_euler',j)
def action(root,early):
    c=group('08   /   Impact unit',root)
    if early:
        strokes(branch(c,'59    /    motor burn-out',[59]))
        strikes(group('61    /    collapsing lintels',c))
        blown(c,2849,2918,174,'Crushed aggregate')
    else:
        blown(c,2919,2954,129,'Toe of the strike')
        blown(c,3013,3059,161,'Fallout')

