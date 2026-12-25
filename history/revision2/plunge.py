"""Gravity / freefall and electrical recoil. Native Blender shot unit 45-48.

Requires movement first. A world-space fractured floor and its inertial trails
travel independently of the lens. Electrical plasma can be edited per spline.
There are no media, image maps, scene strips or projection surfaces.
"""
import bpy
from math import sin,cos,pi,radians,atan2
from mathutils import Vector,Quaternion,Euler
from random import Random
from movement import V,X,Y,Z,Tracks,Camera,find_cast,ease,beat,rail,unit
from air import focus
import atrium as A

START,END=2188,2341
def visible(o,a,b):
    for f,flag in [(a-1,True),(a,False),(b,False),(b+1,True)]:
        o.hide_render=o.hide_viewport=flag
        for k in ('hide_viewport','hide_render'):o.keyframe_insert(k,frame=f)
    A.constant(o)

def linear(o):
    if not o.animation_data:return
    ac=o.animation_data.action
    if ac:
        for c in ac.fcurves:
            if c.data_path not in ('hide_render','hide_viewport'):
                for p in c.keyframe_points:p.interpolation='LINEAR'

def palladio():
    # Material variation exists in the object, rather than a frame atlas.
    for tag,color,weather,grain in [
            ('Travertine','dfd5bd','938c7a',(3.71,5.81,7.8)),
            ('Sand wash','a59a86','505053',(2.8,9.6,3.2)),
            ('Portland','7b7467','30323b',(4.3,5.9,3.1)),
            ('Grit','656562','313941',(6.3,2.2,7.1)),
            ('Fracture','464d52','25282a',(3.7,4.5,2.9))]:
        mat=A.mat(tag,color,.829,.03,weather,grain,em=.316 if tag=='Travertine' else .119)
        for n in mat.node_tree.nodes:
            if n.type=='BUMP':
                n.inputs['Distance'].default_value=.013
                n.inputs['Strength'].default_value=.47
    A.mat('Foundry','414954',.382,.779)
    A.mat('Rebar','55362a',.543,.725)
    A.mat('Tear','808583',.442,.634)
    A.mat('Rubber','15191b',.86,.18)
    A.mat('Cobalt','23435c',.109,.629)
    A.mat('Pale shard','88aaa9',.148,.681)
    A.mat('Iron','252831',.544,.71)
    A.mat('Spall','c2c3b7',.72,.112,em=.134)
    A.mat('Amber','e88a32',.34,.211,em=.617)
    A.mat('Quench','366ad2',.146,.521,em=.98)

def lump(b,r,p,s,m):
    # A small split stone with two independently chipped rims.
    u=r.uniform;sz=r.choice([4,5,6,7]);rot=Euler((u(-1,1),u(-1.5,1.5),u(-pi,pi))).to_matrix()
    ring=[]
    for j in range(sz):
        a=2*pi*(j+u(-.135,.135))/sz
        ring.append(V(s[0]*u(.31,.61)*cos(a),s[1]*u(.33,.61)*sin(a),0.))
    base=b.push(Vector(p)+rot@(q*u(.74,1.19)+Z*h*s[2]*u(.29,.63))
                for h in (-1,1) for q in ring)
    for j in range(sz):
        here=base+j;there=base+(j+1)%sz
        b.poly((here,there,here+sz),m)
        b.poly((there,there+sz,here+sz),m)
    for j in range(1,sz-1):
        b.poly((base,base+j+1,base+j),m)
        b.poly((base+sz,base+sz+j,base+sz+j+1),m)

def shear(b,r,p,w,d,h,face,rough=.121):
    # Fractures expressed as a ruled mesh across the slab. The rough edge
    # receives protruding quenched rods, stones and separate chip materials.
    u=r.uniform;origin=Vector(p);cols=max(6,int(11*w))
    left=u(-.22,.04);right=u(-.05,.14)
    for i in range(cols+1):
        x=w*(i/cols-.5);a=i/cols
        wear=rough*(u(.09,.91)+.53*sin(i*.51)+.162*cos(i*1.23))
        x+=left*(1.-a)**12+right*a**12
        du=min(.32*d,wear)
        k=b.push([origin+V(x,-d*.5+du,-h*.5+u(-.038,.032)),
                  origin+V(x,d*.5+u(-.022,.022),-h*.5),
                  origin+V(x,d*.5+u(-.017,.026),h*.5),
                  origin+V(x,-d*.5+du+u(-.048,.041),h*.5-u(.013,.056))])
        if not i:b.poly((k+3,k+2,k+1,k),'Fracture')
        if i==cols:b.poly((k,k+1,k+2,k+3),'Fracture')
        if i:
            for j,m in enumerate(['Portland','Grit',face,r.choice(['Sand wash','Grit','Portland'])]):
                y=(j+1)%4
                b.poly((k-4+j,k-4+y,k+y,k+j),m)
        foot=origin+V(x,-d*.5+du,0)
        if i%2==1:
            a=foot+V(u(-.061,.057),u(-.34,-.17),u(-.08,.095))
            tip=a+V(u(-.143,.174),u(-.28,.004),u(-.198,.16))
            b.line([foot+.179*Y,a,tip],u(.008,.016),'Rebar')
        for q in range(2):
            z=u(.031,.151)
            lump(b,r,foot+V(u(-.035,.048),u(-.073,.041),u(-.51,.43)*h),
                 (z*.84,z*1.44,z),r.choice(['Grit','Portland','Travertine']))
    for i in range(int(w*4)):
        x=u(-.46,.46)*w
        start=origin+V(x,-d*.5+.119,h*.5-.008)
        pts=[start+V(.04*sin(4*x+.713*j),j*.041,.022*u(.38,1.08)) for j in range(r.randint(3,11))]
        b.line(pts,.0042,'Fracture',4)

def portal(col,r):
    # A whole steel mullion bay, looking down through two broken window panes.
    b=A.Batch(col,'46  /  Fallen core • split window and conduit')
    for sd in (-1,1):
        y=sd*1.83
        shear(b,r,(0,y,-.006),4.58,.776,.36,'Travertine',.176)
        b.box((0,y+.019,.179),(4.217,.576,.066),'Travertine')
        b.box((0,y+.153*sd,-.191),(4.45,.369,.246),'Fracture')
        b.box((0,y+.308*sd,.109),(4.13,.086,.143),'Sand wash')
        b.box((0,sd*1.476,.077),(4.207,.061,.104),'Iron')
        b.box((0,sd*1.421,.13),(4.23,.061,.023),'Tear')
        for i in range(3):
            b.box((0,sd*(1.539+.071*i),-.284),(4.5,.047,.119),'Foundry')
        x=sd*2.106
        b.box((x,0,0),(.264,3.19,.34),'Grit')
        b.box((x-sd*.136,0,.104),(.084,3.01,.119),'Foundry')
        b.box((x-sd*.208,0,.104),(.024,3.01,.101),'Tear')
        b.box((sd*1.02,0,-.13),(.032,2.97,.077),'Iron')
        for i in range(4):
            b.box((sd*.988,.726*i-1.01,-.132),(1.913,.032,.066),'Foundry')
        for n in range(33):
            x=r.uniform(.235,1.936)*sd
            edge=sd*1.451
            base=b.push([(x,edge,-.006),(x+r.uniform(.012,.109),edge,-.006),
                         (x+r.uniform(-.083,.105),edge-sd*r.uniform(.043,.506),r.uniform(-.046,.034))])
            b.poly((base,base+1,base+2),r.choice(['Pale shard','Cobalt','Grit']))
    b.box((0,0,.087),(.473,3.6,.316),'Sand wash')
    # The surviving upper cavity catches a few blue and amber glints.
    for i,x in enumerate((.34,.52,.64,1.17,1.26,1.76)):
        b.box((x,.215+.083*cos(i*5.13),-.401),(.066+.022*sin(i),.047,.036),
              'Quench' if i%3 else 'Amber',(.016*i,.08*i,-.131*i))
    for sd in (-1,1):
        b.box((sd*1.1,-.33,-.183),(1.786,.064,.073),'Cobalt')
        b.box((sd*1.1,.365,-.177),(1.786,.072,.073),'Pale shard')
    b.box((0,0,.254),(.34,3.287,.08),'Portland')
    for sd in [-1,1]:
        b.box((sd*.153,0,.253),(.051,3.278,.119),'Tear')
        b.box((sd*.22,0,.141),(.025,3.211,.076),'Rubber')
    for y in (-1.09,.16,.88):
        b.box((0,y,.311),(.084,.292,.04),'Iron')
    for k in range(4):
        b.box((.726,2.075,.433+k*.065),(.573-.024*k,.44,.092),'Foundry')
    b.box((.727,2.074,.694),(.568,.469,.074),'Sand wash')
    b.box((.762,2.009,.738),(.126,.364,.027),'Iron')
    for i in range(6):
        b.line([(-2.04,.58,.166),(-2.29,.05,.22+i*.021),(-2.22,-.325,.41+i*.075),
                (-2.307,-.532,.931+i*.063)],.011,'Rebar',5)
    return b.finish()

def crossbeam(col,r,title,w,top):
    b=A.Batch(col,title)
    shear(b,r,(0,0,0),w,.898,.391,top,.19)
    b.box((0,.097,.229),(w-.27,.593,.097),'Grit')
    b.box((0,.17,-.264),(w-.11,.264,.234),'Foundry')
    for j in (-1,1):
        b.box((0,.17,-.266+j*.126),(w-.06,.362,.042),'Iron')
        b.box((0,.17+j*.17,-.22),(w-.09,.032,.059),'Tear')
    for j in range(int(w*1.52)):
        x=.622*j-.49*w
        b.box((x,.08,.235),(.604,.621,.051),r.choice(['Sand wash','Grit','Portland']))
        b.box((x,.083,.265),(.512,.476,.017),'Portland')
        for q in (-1,1):b.rod((x+q*.195,.223,.254),(x+q*.195,.223,.294),.021,'Iron',6)
    return b.finish()

def trajectory(o,lo,hi,t0,origin,velocity,accel,q,omega):
    # Ballistic motion in metres and seconds; one measured world-space release.
    visible(o,lo,hi)
    o.rotation_mode='QUATERNION'
    for f in range(lo-1,hi+2,2):
        t=(f-t0)*1001./24000.
        o.location=origin+velocity*t+accel*(.5*t*t)
        o.rotation_quaternion=q@Euler(tuple(t*v for v in omega)).to_quaternion()
        o.keyframe_insert('location',frame=f)
        o.keyframe_insert('rotation_quaternion',frame=f)
    linear(o)
def resolve(c,u,v,d):
    # Convert a surveyed mark to a single world coordinate at release.
    return c.p+c.q@V((u-240+480*c.sx)*d*c.width/(c.l*480),
                       (100.25-v+480*c.sy)*d*c.width/(c.l*480),-d)

def masonry(col,shots,report):
    r=Random(381);u=r.uniform
    c=shots[2278]
    origin=resolve(c,267,106,11.69)
    velocity=V(12.21,7.16,-34.65)
    accel=V(-3.54,.67,-9.71)
    q=c.q@Euler((-.099,.104,.131)).to_quaternion()
    box=portal(col,r)
    trajectory(box,2228,2291,2278,origin,velocity,accel,q,(.231,-.262,.078))
    report['witness_core']=[round(v,4) for v in origin]
    report['facade_mesh_vertices']=len(box.data.vertices)
    # Loose half-floor falls ahead of the intact bay.
    beam=crossbeam(col,r,'46  /  Plunging terrace',7.316,'Sand wash')
    secondary=resolve(c,158,158,9.36)
    trajectory(beam,2228,2291,2278,secondary,V(11.48,7.86,-27.89),
               V(.35,.233,-3.74),c.q@Euler((.154,.133,-.828)).to_quaternion(),(.46,.127,-1.062))
    shear2=crossbeam(col,r,'46  /  Parted column',5.889,'Portland')
    c2=shots[2259]
    trajectory(shear2,2228,2291,2259,resolve(c2,152,67,9.66),V(6.36,8.15,-25.8),V(0.,-.152,-4.41),
               c2.q@Euler((-.25,.209,1.618)).to_quaternion(),(.11,-.51,.068))
    # At the release the concrete is tumbling beside the torn parapet.
    c3=shots[2214]
    lintel=crossbeam(col,r,'45  /  Release • cornice',5.63,'Grit')
    trajectory(lintel,2188,2227,2214,resolve(c3,332,67,10.36),V(6.,-1.47,-5.15),V(0.,0.,-7.6),
               c3.q@Euler((.15,.326,.473)).to_quaternion(),(.58,.551,-.323))
    # Larger blocks have individual rigid trajectories. Fine shrapnel flies in
    # small whorls to avoid huge object counts on the pressure shutter.
    for j in range(57):
        b=A.Batch(col,'46  /  Aggregate • %02d'%j)
        w=u(.062,.418)
        for i in range(r.randint(4,9)):
            s=w if i==0 else w*u(.05,.397)
            p=V(0.,0.,0.) if i==0 else V(u(-.91,.82),u(-.74,.684),u(-.73,.94))
            lump(b,r,p,(s*1.39,s*.75,s),r.choice(['Sand wash','Fracture','Grit','Portland']))
        pos=origin+V(u(-6.42,6.12),u(-4.454,4.397),u(-3.22,1.91))
        trajectory(b.finish(),2228,2291,2278,pos,velocity+V(u(-2.3,2.1),u(-2.17,2.9),u(-.49,.79)),
                   V(0.,0.,-u(8.3,10.2)),q,(u(-3.,2.),u(-2.6,3.),u(-2.2,2.)))

def stage(c,sp,h,r):
    f=c.f
    if f<=2227:
        # Pivot around the falling stuntman, not the principal point. The fall
        # starts steep, then swings round to level with the incoming giant.
        w=beat(f,2184,2194,2197,2207)
        p=sp.at('Pelvis')
        if w>0:
            old=c.uv(p)
            q=c.q@Quaternion(Z,radians(-20.3*w))
            c.write(q=q,l=c.l*(1.+.053*w))
            if old is not None:
                c.write(p=c.p+p-resolve(c,old.x*.5+6.9*w,old.y*.5-1.9*w,old.z))
            sp.ik(1,True,p+c.q@V(-.34,-.457,-.39),p+c.q@V(.128,-.401,.51),.963*w)
            sp.ik(-1,True,p+c.q@V(-.193,-.161,.234),p+c.q@V(-.353,.198,.036),.88*w)
        if f<=2200:
            goal=p
        elif f<2204:
            goal=p.lerp(h.at('Chest'),ease(f,2200,2204))
        else:
            goal=h.at('Chest')
        focus(c,max(.67,(goal-c.p).length),9.8)
    elif f<=2291:
        p=sp.at('Pelvis')
        w=beat(f,2268,2276,2279,2286)
        if w>0:
            sp.ik(-1,True,p+c.q@V(-.116,-.637,-.38),p+c.q@V(-.226,-.33,.311),.846*w)
            sp.ik(1,True,p+c.q@V(.312,.168,-.43),p+c.q@V(.407,-.154,-.052),.688*w)
        focus(c,max(.7,(p-c.p).length),10.2)
    elif f<=2310:
        p=sp.at('Pelvis');w=beat(f,2296,2304,2306,2309)
        if w>0:
            old=c.uv(p)
            # Open the shoulder line to the lens. The old forearm and
            # right shoulder axes are preserved, then translate the body
            # back to the original powered wrist, leaving its pose intact.
            wrist=sp.at('Hand.R').copy()
            right=sp.rot('UpperArm.R').copy()
            skull=sp.rot('Head').copy()
            chest=sp.rot('Chest')
            axis=unit(chest@Z)
            dorsal=unit(chest@Y)
            view=unit(c.p-sp.at('Chest'))
            angle=atan2(axis.dot(dorsal.cross(view)),dorsal.dot(view))
            turn=Quaternion(axis,max(-.47,min(.47,angle))*.948*w)
            sp.rotate('Chest',turn@chest)
            sp.rotate('UpperArm.R',right)
            sp.rotate('Head',skull)
            sp.move(wrist-sp.at('Hand.R'))
            p=sp.at('Pelvis')
            c.write(l=c.l*(1.+.098*w))
            if old is not None:
                c.write(p=c.p+p-resolve(c,old.x*.5+.81*w,old.y*.5+8.87*w,old.z))
            # The right arm and the gauntlet stay locked to the contact solve.
            sp.ik(1,True,p+c.q@V(.294,-.427,.098),p+c.q@V(.649,-.197,.342),.994*w)
            sp.ik(-1,True,p+c.q@V(-.518,-.69,.057),p+c.q@V(-.331,-.45,.115),.853*w)
            sh=sp.at('UpperArm.L')
            sp.ik(1,False,sh+c.q@V(.138,-.263,-.396),sh+c.q@V(.14,-.337,.064),.83*w)
        focus(c,max(.77,(sp.at('Chest')-c.p).length),11.6)
    else:
        w=beat(f,2311,2315,2319,2326)
        p=sp.at('Pelvis')
        if w>0:
            sp.ik(1,True,p+c.q@V(-.314,-.158,.196),p+c.q@V(-.398,.183,.071),.912*w)
            sp.ik(-1,True,p+c.q@V(-.361,-.782,-.17),p+c.q@V(-.163,-.523,.251),.789*w)
        focus(c,max(.9,(p-c.p).length),9.1)
    if sp.dirty:sp.write()
    if f in (2195,2214,2236,2259,2278,2306,2317,2337):
        data={}
        for who,obs in [('S',sp),('H',h)]:
            for key in ('Pelvis','Head','Hand.R','Hand.L','Foot.R','Foot.L'):
                pt=c.uv(obs.at(key))
                if pt:data[who+' '+key]=[round(pt.x/2,1),round(pt.y/2,1),round(pt.z,2)]
        r['projection_samples'][f]=data

def plasma(col,shots,actors,bank,r):
    # Branches spiral around live limbs. The field is keyed on the actual
    # 3D curve control points, leaving no dependencies on Python at render.
    rnd=Random(436);u=rnd.uniform
    mats=[A.mat('Nitrogen','17cedf',.31,.115,em=4.716),
          A.mat('Ozone','37f1f2',.124,.281,em=6.71),
          A.mat('Spark','a3fafa',.121,.241,em=8.117)]
    limbs=[('Chest','UpperArm.R','Forearm.R','Hand.R'),
           ('Chest','UpperArm.L','Forearm.L','Hand.L'),
           ('Chest','Pelvis','Thigh.R','Shin.R','Foot.R'),
           ('Chest','Pelvis','Thigh.L','Shin.L','Foot.L'),
           ('Thigh.L','Pelvis','Chest','Neck','Head')]
    width={'Pelvis':.383,'Chest':.49,'Neck':.276,'Head':.201,'UpperArm':.24,'Forearm':.188,
           'Hand':.141,'Thigh':.247,'Shin':.169,'Foot':.114}
    lights=[];locations={}
    frames=list(range(2311,2326))
    for f in frames:
        h=actors[f]
        locations[f]={b:h.at(b) for seq in limbs for b in seq}
    for n in range(23):
        route=limbs[n%len(limbs)]
        twist=u(.193,1.16);offset=(n//5)*2.07+u(-.4,.4)
        cu=bpy.data.curves.new('48   /   Ion rollover %02d'%n,'CURVE')
        cu.dimensions='3D';cu.bevel_depth=u(.0028,.0072)
        cu.bevel_resolution=1;cu.use_fill_caps=True
        cu.materials.append(mats[2 if n%7==0 else int(n%3==1)])
        spl=cu.splines.new('POLY')
        count=21
        spl.points.add(count-1)
        lo=2311+rnd.randint(0,3);hi=rnd.randint(2320,2325)
        ob=bpy.data.objects.new(cu.name,cu);col.objects.link(ob)
        visible(ob,lo,hi)
        tr=bank(cu)
        for j,pt in enumerate(spl.points):
            t=j/(count-1);blend=t*(len(route)-1)
            idx=min(len(route)-2,int(blend));ratio=blend-idx
            a,b=route[idx:idx+2]
            radius=(1-ratio)*width[a.split('.')[0]]+ratio*width[b.split('.')[0]]
            pt.radius=.106+.903*sin(t*pi)**.48
            for f in range(lo,hi+1):
                p,q=locations[f][a],locations[f][b]
                ax=unit(q-p)
                # Radial basis is continuous in the limb's frame, rather
                # than generated afresh by an arbitrary longitudinal cross.
                h=actors[f]
                cross=h.rot(a)@X
                side=unit(ax.cross(cross),Y)
                front=unit(side.cross(ax),Z)
                phi=offset+twist*11*t+(f-2314)*.741+u(-.26,.26)
                pulse=beat(f,2310,2314,2318,2326)
                v=p.lerp(q,ratio)
                v+=(sin(phi)*side+cos(phi)*front)*(radius*u(1.021,1.186)+.068*pulse)
                v+=V(u(-.069,.069),u(-.069,.069),u(-.069,.069))
                tr.push(pt.path_from_id('co'),f,(*v,1.),tuple(pt.co))
        r['limb_filaments']+=1
    A.volume('Electric envelope','21e0f9',.865,.089,fall=1.969)
    halo=A.mist(col,A.ALL,'Electric envelope',(0,0,0),(1.872,1.716,1.602))
    visible(halo,2311,2325)
    for j in range(2):
        lamp=A.lamp(col,A.ALL,'48  /  Radiating charge %s'%j,(0,0,0),None,71.,(.026,.864,1.),.534,'POINT')
        visible(lamp,2311,2325)
        lights.append(lamp)
    for f in frames:
        h=actors[f]
        w=rail(f,[(2311,1.31),(2313,1.66),(2315,1.08),(2317,.914),(2319,.78),(2322,.48),(2325,.06)])[0]
        centre=h.at('Chest').lerp(h.at('Pelvis'),.414)
        halo.location=centre+V(.04,-.286,.119)
        halo.scale=(.98*w,.71*w,.89*w)
        halo.keyframe_insert('location',frame=f);halo.keyframe_insert('scale',frame=f)
        for j,ob in enumerate(lights):
            ob.location=centre+V((j*2-1)*.553,-.644 if j else .342,.576 if j else -.48)
            ob.data.energy=(105.-j*52.)*w*(.9+.12*sin(f*2.626+j))
            ob.keyframe_insert('location',frame=f);ob.data.keyframe_insert('energy',frame=f)
    for o in lights:linear(o);linear(o.data)
    linear(halo)
    # Stronger radial burst in the final instant of the dive; preserve
    # existing contact animation and never reparent the glove to the camera.
    for o in list(bpy.context.scene.objects):
        if not o.name.startswith('Air   /   concussion'):continue
        tr=bank(o)
        for f in range(2284,2292):
            factor=1.+.287*ease(f,2285,2290)
            old=tr.read('scale',f,o.scale)
            tr.push('scale',f,tuple(x*factor for x in old),tuple(o.scale))
        r['coil']=o.name

def atmosphere(col,r):
    # Finite dusty air near the failed structure, not a fog layer over the lens.
    A.volume('Limestone dust','bac6ce',.043,.147,fall=1.41)
    A.volume('Glacier','9ec4df',.0138,.0268,fall=1.53)
    for lo,hi,pt,shape,mat in [
        (2188,2227,(-.37,-1.267,-4.16),(6.92,2.042,8.116),'Limestone dust'),
        (2292,2310,(-239.614,-2.48,-6.418),(5.724,2.431,8.13),'Limestone dust'),
        (2311,2341,(503.611,21.49,.311),(39.4,19.32,16.8),'Glacier')]:
        fog=A.mist(col,A.ALL,mat,pt,shape)
        visible(fog,lo,hi)
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        if not m.name.startswith(('Skyline    ','Rooftops   /','Glimmer   /','River   /')):continue
        for nd in m.node_tree.nodes:
            if nd.type!='EMISSION':continue
            c=nd.inputs['Color'].default_value
            nd.inputs['Color'].default_value=(c[0]*.419,c[1]*.586,c[2]*.702,1.)
            r['horizon_materials']+=1
    # Shrink the false-near scale of the existing skyline by moving the near
    # bank down; preserve the actual geometry, piers, distant river and sky.
    for ob in bpy.data.objects:
        if ob.name.startswith(('South bank   /','Island   /   spires')) and not ob.library:
            ob.location.z-=6.412 if 'South bank' in ob.name else 4.91
    # Edge light catches the falling material on the dark, upward angle.
    for lo,hi,pos,dst,shape,watts,color in [
        (2188,2227,(-3.17,-15.06,-23.85),(-.17,-13.35,-24.54),(1.227,2.27),283.,(.944,.923,1.)),
        (2188,2227,(-3.68,-9.41,-8.08),(.29,-6.92,-10.79),(2.619,2.437),465.,(.871,.96,.991)),
        (2292,2310,(-245.7,-6.15,-7.2),(-241.43,-6.27,-9.73),(1.334,1.126),146.,(.297,.773,1.))]:
        lamp=A.lamp(col,A.ALL,'Rim %d'%lo,pos,dst,watts,color,shape)
        visible(lamp,lo,hi)

def kickback(scene,col,shots,cast,bank,rec):
    # Clear the near slab from the returning hand; the original wipe crossed
    # the recoil itself. All location deltas are baked into the rigid bodies.
    rec['slab_edits']=[]
    for ob in list(scene.objects):
        normal=' '.join(ob.name.split())
        if normal.startswith('Displaced / steel panel'):
            lo,hi=2236,2259
            offsets=(1.992,1.786,.0)
        elif normal.startswith('Sheared slab / 05'):
            lo,hi=2331,2341
            offsets=(1.308,.44,1.147)
        elif normal.startswith('Sheared slab / 04'):
            lo,hi=2328,2341
            offsets=(-.58,.41,-.813)
        else:continue
        track=bank(ob)
        if not track.ok:continue
        for f in range(lo,hi+1):
            xyz=Vector(track.read('location',f,ob.location))
            weight=1.-ease(f,2236,2249) if hi==2259 else ease(f,2330,2336)
            track.push('location',f,xyz+Vector(offsets)*weight,ob.location)
        rec['slab_edits'].append(ob.name)
    # Separate side of the same transom on the opposite edge of the shot.
    r=Random(6032)
    beam=crossbeam(col,r,'48  /  Return wipe • concrete',5.147,'Fracture')
    c=shots[2337]
    trajectory(beam,2322,2341,2337,resolve(c,17,115,3.844),V(-4.516,1.05,-6.2),
               V(-.51,0.,-8.56),c.q@Euler((-.32,.009,1.263)).to_quaternion(),(.421,.418,-1.302))
    split=crossbeam(col,r,'45  /  Counterweight • cornice',4.478,'Grit')
    c=shots[2214]
    trajectory(split,2188,2227,2214,resolve(c,117,162,12.5),V(-6.15,-3.72,-4.88),
               V(-.21,.16,-8.33),c.q@Euler((.168,-.173,-.73)).to_quaternion(),(.622,-.214,.923))
    # Cold residual electricity around the actual gauntlet at the far end
    # of the impact run. The wrist pose is never altered or reattached.
    A.volume('Flyback','37d2f9',4.32,.124,fall=1.71)
    glow=A.mist(col,A.ALL,'Flyback',(0,0,0),(.73,.61,.83))
    light=A.lamp(col,A.ALL,'48  /  Trailing voltage',(0,0,0),None,51.,(.03,.665,1.),.231,'POINT')
    visible(glow,2326,2341);visible(light,2326,2341)
    for f in range(2326,2342):
        w=rail(f,[(2326,.042),(2330,.176),(2335,.96),(2337,.87),(2341,.39)])[0]
        sp=cast[0].pose(f)
        centre=sp.at('Hand.R').lerp(sp.at('Forearm.R'),.216)
        glow.location=centre
        glow.scale=(w,w,w)
        light.location=centre+V(-.083,-.12,.175);light.data.energy=45.*w
        for obj in (glow,light):obj.keyframe_insert('location',frame=f)
        glow.keyframe_insert('scale',frame=f);light.data.keyframe_insert('energy',frame=f)
    for o in (glow,light,light.data):linear(o)
    # Shape the cloud-source spectrum, including the diffuse daylight on
    # stone, at each location. No compositor or camera-facing solid is used.
    world=scene.world
    if world and world.use_nodes and not world.library:
        g=world.node_tree
        bg=next((n for n in g.nodes if n.type=='BACKGROUND' and n.inputs['Color'].is_linked),None)
        if bg:
            old=bg.inputs['Color'].links[0].from_socket
            tint=g.nodes.new('ShaderNodeHueSaturation')
            tint.label='Storm front / colour temperature'
            tint.location=(bg.location.x-178,bg.location.y-203)
            g.links.new(old,tint.inputs['Color']);g.links.new(tint.outputs[0],bg.inputs['Color'])
            for f,sat,val in [(2188,.248,1.117),(2227,.248,1.117),(2228,.973,1.),
                    (2291,.973,1.),(2292,.634,.981),(2310,.634,.981),(2311,.811,.847)]:
                for prop,w in [('Saturation',sat),('Value',val)]:
                    sock=tint.inputs[prop];sock.default_value=w;sock.keyframe_insert('default_value',frame=f)

def apply(scene,ctx):
    if ctx['take']!='Gravity':return {}
    rec={'actors':[],'preserved':[],'projection_samples':{},'limb_filaments':0,
         'horizon_materials':0,'gauntlet_delta_mm':0.}
    marks=sorted([(m.frame,m.camera) for m in scene.timeline_markers if m.camera],key=lambda a:a[0])
    assert marks and {m[0] for m in marks}>={2188,2228,2292,2311},'Four camera markers required'
    banks={};cuts={m[0] for m in marks}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,START,END,cuts)
        return banks[o]
    cast=find_cast(scene,bank,rec)
    if 0 not in cast or 1 not in cast:raise ValueError(('Missing stunt cast',rec))
    col=A.make_collection(scene,'07   /   Gravity • fracture & charge')
    shots={};actors={}
    for f in range(START,END+1):
        ob=next(o for a,o in reversed(marks) if a<=f)
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable:raise ValueError(('Camera not direct',ob.name))
        sp=cast[0].pose(f);h=cast[1].pose(f)
        wrist=(sp.at('Hand.R'),sp.end('Hand.R'))
        stage(c,sp,h,rec)
        delta=max((sp.at('Hand.R')-wrist[0]).length,(sp.end('Hand.R')-wrist[1]).length)
        rec['gauntlet_delta_mm']=max(rec['gauntlet_delta_mm'],delta*1000.)
        shots[f]=c
        if 2311<=f<=2325:actors[f]=h
    assert rec['gauntlet_delta_mm']<.5,rec['gauntlet_delta_mm']
    palladio()
    masonry(col,shots,rec)
    plasma(col,shots,actors,bank,rec)
    atmosphere(col,rec)
    kickback(scene,col,shots,cast,bank,rec)
    rec['keys']=sum(b.commit() for b in banks.values())
    rec['new_objects']=len(col.objects)
    rec['new_mesh_vertices']=sum(len(o.data.vertices) for o in col.objects if o.type=='MESH')
    scene.frame_set(START)
    print('PLUNGE / added',rec['new_mesh_vertices'],'vertices,',rec['limb_filaments'],'limb discharges; wrist movement in mm',rec['gauntlet_delta_mm'],flush=True)
    return rec
