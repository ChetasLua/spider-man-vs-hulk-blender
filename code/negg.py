"""Negative G. Parallax cloud of actual ceramic fragments, a falling lintel,
and a returning corona. Every visible element is 3D and free of the camera."""
import bpy,bmesh,random,math
from mathutils import Vector,Euler
from keyring import appearance,scale,card,curves
from lab import SHOTS

def matter(name,col,rough=.7,metal=0.,glow=None):
    m=bpy.data.materials.new('18   /   '+name);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1.)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if glow:
        b.inputs['Emission Color'].default_value=(*col,1.)
        for f,w in glow:
            b.inputs['Emission Strength'].default_value=w
            b.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
    return m
def cage(sc,group,a,b,mid,n,mat,r):
    m=sc.camera.matrix_world.normalized().copy();A=m.to_3x3()
    # Each piece is based on independent faces of a chipped triangular
    # bipyramid; front lip picks up the oblique sun as it turns.
    def chip(i,p,w):
        mesh=bpy.data.meshes.new('18   /   Broken edge')
        sides=3 if i%7 else 5;verts=[];t=[]
        for j in range(sides):
            q=6.283*j/sides
            verts.append((math.sin(q)*r.uniform(.74,1.1),math.cos(q)*r.uniform(.69,1.23),r.uniform(-.18,.18)))
            t.extend([(j,sides,(j+1)%sides),(j,(j+1)%sides,sides+1)])
        verts.extend([(r.uniform(-.6,.5),-.18,.51),(.26,.33,-.43)])
        mesh.from_pydata(verts,[],t);mesh.update()
        for v in mat:mesh.materials.append(v)
        for poly in mesh.polygons:poly.material_index=(i if i%5 else i+poly.index)%len(mat)
        o=bpy.data.objects.new('18   /   Glancing limestone',mesh);group.objects.link(o)
        o.scale=(w*.81,w,w*r.uniform(.11,.66));appearance(o,a,b)
        drift=A@Vector((r.uniform(-.13,.104),r.uniform(-.053,.058),r.uniform(-.09,.19)))
        rot=Vector([r.uniform(0.,6.283) for _ in range(3)])
        spin=Vector([r.uniform(-.16,.16) for _ in range(3)])
        for fr in [a-1,mid,b+1]:
            dt=fr-mid
            o.location=p+drift*dt+Vector((0.,0.,-4.902*(dt/23.976)**2))
            o.rotation_euler=rot+spin*dt
            for name in ['location','rotation_euler']:o.keyframe_insert(name,frame=fr,group='Separation')
    for i in range({45:111,46:97,47:10,48:23}[n]):
        z=r.uniform(*{45:(2.51,19.82),46:(3.78,14.17),47:(2.6,6.7),48:(4.36,18.23)}[n])
        dx=r.uniform(-.643,.632);dy=r.uniform(-.291,.29)
        if n==45 and i%3:dx=.17*dx-.009;dy=dy*.611+.171
        if n==46 and i%2:dx=dx*.424+.127
        w=r.uniform(.0011,.0053) if i%13 else r.uniform(.009,.027)
        if abs(dx)<.25:w*=.57
        chip(i,m@Vector((dx*z,dy*z,-z)),w*z)
def return_current(s,group):
    # Distinct, moving 3D filaments collected on the chest rig.
    col=(.031,1.,.857);a=2311;b=2337;r=random.Random(1890)
    glow=[(2310,0.),(2311,98.),(2312,57.),(2313,27.),(2315,51.),(2318,16.),(2320,4.),(2321,9.),(2324,1.5),(2326,.76),(2329,.097),(2332,0.)]
    mat=matter('Corona • roots',col,.18,.07,[(u,.434*w) for u,w in glow])
    rig=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name and 'Chest' in o.pose.bones)
    m=s.camera.matrix_world.normalized().copy()
    P=rig.matrix_world@rig.pose.bones['Chest'].head;A=m.to_3x3()
    for j in range(16):
        d=bpy.data.curves.new('18   /   Ion return','CURVE');d.dimensions='3D';d.bevel_resolution=1;d.bevel_depth=r.uniform(.0013,.0056)
        q=d.splines.new('POLY');count=17;q.points.add(count-1)
        rho=r.uniform(-.89,.83);angle=r.uniform(0,6.283)
        v0=Vector((r.uniform(-.36,.31),rho*.43,.4))
        v1=Vector((-r.uniform(.31,2.14),r.uniform(.39,1.811),r.uniform(-.61,.94))) if j%3 else Vector((math.cos(angle)*.89,math.sin(angle)*.84,.15))
        for h,pt in enumerate(q.points):
            t=h/(count-1)
            w=math.sin(t*3.141592)
            pt.co=(*(A@(v0.lerp(v1,t)+w*(Vector([r.uniform(-.081,.081) for k in range(3)])+Vector((.11,.113*math.sin(6.*t+j),.19))))),1)
            pt.radius=r.uniform(.67,1.31)*(1.-.828*t)
        o=bpy.data.objects.new('18   /   Returning current',d);d.materials.append(mat);group.objects.link(o)
        f=a+r.randrange(0,7);appearance(o,f,min(b,f+r.randint(3,7)))
        o.location=P
        field=o.constraints.new('COPY_LOCATION');field.target=rig;field.subtarget='Chest';field.target_space='WORLD';field.owner_space='WORLD'
        for fr,k in [(f-1,.29),(f+1,.86),(f+4,1.111),(f+8,1.16)]:
            o.scale=(k,k,k);o.keyframe_insert('scale',frame=fr)

def apply(s,ctx):
    if ctx['take']!='Gravity' or s.get('Lift'):return {}
    group=bpy.data.collections.new('18   /   Negative G');s.collection.children.link(group)
    mat=[matter('Tinned steel',(.149,.189,.21),.21,.72),matter('Stripped sandstone',(.157,.139,.117)),matter('Slag',(.063,.068,.079)),matter('Smoked glass',(.042,.107,.153),.16,.53),matter('Exposed core',(.239,.257,.247))]
    report={'errors':[],'changed':{}}
    for n in range(45,49):
        sh=SHOTS[n-1];s.frame_set(sh['hero']);bpy.context.view_layer.update()
        c=s.camera
        zoom,h,k,dof={45:(1.071,-.063,-.009,.563),46:(.951,.009,.014,.484),47:(1.018,-.026,.004,.547),48:(1.011,-.013,-.016,.59)}[n]
        for prop,m,offset in [('lens',zoom,0.),('shift_x',1.,h),('shift_y',1.,k),('dof.aperture_fstop',dof,0.)]:scale(c.data,prop,m,offset)
        from mathutils import Quaternion
        if n in (45,47,48):
            q=curves(c,'rotation_quaternion')
            if len(q)==4 and len({len(i.keyframe_points) for i in q})==1:
                q.sort(key=lambda f:f.array_index)
                angle={45:-.214,47:.061,48:.044}[n]
                tilt=Quaternion((0.,0.,1.),angle)
                for i in range(len(q[0].keyframe_points)):
                    pts=[f.keyframe_points[i] for f in q]
                    vals=Quaternion([p.co.y for p in pts])@tilt
                    for p,v in zip(pts,vals):
                        jump=v-p.co.y
                        p.co.y+=jump;p.handle_left.y+=jump;p.handle_right.y+=jump
                for f in q:f.update()
        def emit(*a):return card(s,group,n,*a)
        cage(s,group,sh['start'],sh['end'],sh['hero'],n,mat,random.Random(746+n))
        if n==45:
            emit('Fracture stratum',(-3.92,3.37,-21.02),(-1.388,1.832,-19.921),3.184,159.,(.813,.929,1.),72,.51)
            emit('Slab dust',(.028,.51,-5.391),(-.878,.17,-4.62),.741,9.78,(.719,.885,1.),51,.174)
        if n==46:
            emit('Sidelight',(-1.68,1.58,-7.206),(-.731,-.193,-5.89),1.57,54.,(.834,.861,1.),61,.636)
            emit('West glare',(.31,2.01,-11.38),(.997,.104,-9.402),2.164,113.,(.931,.956,1.),61,.386)
        if n==47:
            emit('Field reflection',(-1.17,-.477,-1.64),(-.534,-.35,-2.01),.498,1.72,(.019,.91,1.),61,1.16)
            emit('Late sun',(-.211,.77,-3.196),(1.513,.343,-3.86),.971,1.41,(.716,.913,1.),62,.85)
            emit('Exposed seam',(-.076,1.012,-1.789),(-.533,.099,-2.19),.69,1.43,(.828,.897,1.),46,.351)
        if n==48:
            return_current(s,group)
            emit('Refraction',(-1.016,2.52,-8.91),(-.221,1.101,-7.91),1.61,62.,(.852,.932,1.),69,1.65)
            emit('Backscatter',(4.677,1.512,-8.633),(3.04,.048,-7.91),1.267,102.,(.735,.9,1.),82,.71)
    for o in list(s.objects):
        if o.type!='LIGHT':continue
        if any(v in o.name for v in ['Coil   /   spill','Radiating charge','GX • corona']):o.data.color=(.017,.842,.928)
        for key,w in [('Radiating charge',1.36),('Trailing voltage',1.38),('Coil   /   spill',.72),('GX • corona',1.37),('Rim 2188',.71),('park break',1.36),('45 / lift',.741),('47 / bright limestone',.31),('47 / windward cheek',.645),('47 / blue skylight',.74),('48 / upper bank',1.713)]:
            if key in o.name:
                scale(o.data,'energy',w);report['changed'][o.name]=w;break
    report['added']=len(group.objects)
    s.frame_set(ctx['start']);bpy.context.view_layer.update();s['Lift']='1.2'
    return report
