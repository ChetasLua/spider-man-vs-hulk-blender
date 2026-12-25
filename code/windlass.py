"""Windlass / street unit. Dolly parallax, forearm sweep, mineral spall,
transmitter assembly, rim and atmospheric perspective. Metres, world space."""
import bpy,bmesh,math,random
import numpy as np
from math import radians,sin,cos,pi,atan2
from mathutils import Vector,Matrix,Quaternion,Euler
from movement import Tracks,Camera,find_cast,V,X,Y,Z,R,beat,ease,suf
from ballistic import hinge,loop_strands,tow,gate,spline,backbone,ray,swing,leg,polish
from keyring import card,scale,curves,appearance
from lab import SHOTS
from borough import Blocks,shader
def angles(s,out):
    # Work on the existing pairs of rigid armatures, not the optical paths.
    # The camera tracks are baked and keep the same reference points at joins.
    tracks={};cuts={1392,1517,1564}
    def bank(o):return tracks.setdefault(o,Tracks(o,1392,1600,cuts)) if o not in tracks else tracks[o]
    cast=find_cast(s,bank,out)
    assert len(cast)==2
    cam=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
    rope=loop_strands(s,bank,cast[1]);out['loops']=len(rope);out['bind']=0.
    assert len(rope)==4
    marks={};p0={};locked={};step={}
    def fixed(a,h,f):
        pts={}
        # Endpoints that retain the original kinematic binding.
        if f<1517:
            pts['wall']=h.at('Hand.L');pts['heel']=h.at('Foot.R')
            if 1454<=f<=1483:pts['loop']=a.end('Hand.L')
        if 1524<=f<=1563:pts['arrest']=a.end('Hand.L')
        if f>=1564:
            pts['board']=h.at('Hand.R');pts['junction']=h.end('Hand.L')
        return pts
    def dolly(c,p,offset,dx,dy,roll,mag):
        q=c.uv(p)
        if q is None or q.z<.5:return
        near=q.z
        r=c.q@Quaternion(X,radians(offset[1]))@Quaternion(Y,radians(offset[0]))@Quaternion(Z,radians(roll))
        depth=near+offset[2]
        mm=c.l*(depth/near)*mag;u=depth*c.width/(960.*mm)
        vec=V((q.x+2.*dx-480+960*c.sx)*u,(200.5-q.y-2.*dy+960*c.sy)*u,-depth)
        c.write(p=p-r@vec,q=r,l=mm)
        # The stop changes in concert with the dolly so the near actor stays in focus.
        before=c.d.read('dof.focus_distance',c.f,(c.ob.data.dof.focus_distance,))[0]
        c.d.push('dof.focus_distance',c.f,(before+offset[2],),(c.ob.data.dof.focus_distance,))
    def pivot_head(rig,rot,w):
        key='Head'
        if w>1e-5:rig.rotate(key,rot@rig.rot(key),w)
    def wrench(h,c,f):
        # Keep the pivot hand in the wall and the web wrist glued in space.
        # The two admissible hip translations intersect in a convex lens.
        # Tilt the shoulder against gravity first, then solve the largest
        # twist that each real forearm length can accommodate.
        yaw,bank0,counter,tilt=spline(f,[(1564,21.,-19.,47.,-4.),(1575,19.,-14.,58.,-1.),(1585,16.,-10.,59.,8.),(1590,25.,-16.,62.,7.),(1594,56.,-33.,92.,5.),(1597,89.,-48.,115.,-1.),(1600,115.,-56.,128.,-9.)])
        oldloop=hinge(h,f)
        power=ease(f,1587,1598);recoil=ease(f,1596.9,1600.9)
        # The line moves under the stripping hand. The other hand remains
        # embedded in the wall; the terminal ends of the line stay anchored.
        yaw+=power*(17.-5.*recoil)
        bank0+=power*(41.+9.*recoil)
        counter+=-power*48.
        keep={b:h.rot(b) for b in ('Chest','Spine','Pelvis','Head','Neck','Hand.L','Hand.R')}
        anchor=(h.at('UpperArm.L')+h.at('UpperArm.R'))*.5
        reach={}
        for sd in (-1,1):
            su=suf(sd)
            u0,m0,t0=[h.at(key+su) for key in ('UpperArm','Forearm','Hand')]
            reach[sd]=(u0,m0,t0,(u0-m0).length+(m0-t0).length-.0045)
        def translate(k):
            r=R(k*yaw)@keep['Chest']@R(0.,k*tilt,k*bank0)
            q=r@keep['Chest'].inverted()
            m={sd:t0-anchor-q@(u0-anchor) for sd,(u0,m0,t0,r0) in reach.items()}
            return r,m,(m[1]-m[-1]).length<reach[1][3]+reach[-1][3]-.006
        lo=0.;hi=1.
        for k in range(14):
            q=1. if not k else (hi+lo)*.5
            if translate(q)[-1]:lo=q
            else:hi=q
            if lo==1.:break
        lo=lo+(1.-lo)*power
        r,m,ok=translate(lo)
        if not ok and not power:return
        shift=V(.143,.078,-.114)*lo*ease(f,1563,1584)
        # Projection onto the circle of intersection; avoids a one-frame pop
        # near tangency, and avoids extending a humerus even by one millimetre.
        v=m[-1]-m[1];width=v.length
        n=v.normalized()
        a,b=reach[1][3],reach[-1][3]
        def limit(point,base,r):
            d=point-base
            return point if d.length<=r else base+d.normalized()*r
        q=limit(limit(shift,m[1],a),m[-1],b)
        if (q-m[1]).length>a+1.e-6:
            p=(a*a-b*b+width*width)/(2.*width)
            delta=shift-m[1];across=delta-n*delta.dot(n)
            q=m[1]+p*n+across.normalized()*math.sqrt(max(a*a-p*p,0.))
        if power:
            wall=limit(V(.039,.104,.133),m[-1],b-.031)
            q=q.lerp(wall,1.-(1.-power)**4)
        h.rotate('Pelvis',R(.51*lo*yaw)@keep['Pelvis']@R(0.,0.,.24*lo*bank0))
        h.rotate('Spine',R(.77*lo*yaw)@keep['Spine']@R(0.,0.,.65*lo*bank0))
        h.rotate('Chest',r)
        h.rotate('Neck',R(.55*lo*yaw+.45*counter)@keep['Neck']@R(0.,tilt,.54*lo*bank0))
        h.rotate('Head',R(min(counter,yaw*lo+62.))@keep['Head']@R(0.,tilt,.34*lo*bank0))
        h.move(anchor+q-(h.at('UpperArm.L')+h.at('UpperArm.R'))*.5)
        for sd in (-1,1):
            u0,m0,t0,r0=reach[sd]
            pole=m0+(.18*(c.q@Z)-.24*Z if sd==1 else .013*Z)*ease(f,1568,1592)
            if sd==1 and power>0.:
                # The gripping hand drops then comes up under the armpit.
                sh=h.at('UpperArm.L')
                goal=sh+V(.154,-.794,-.596).lerp(V(-.021,-.493,.808),recoil)
                t0=t0.lerp(goal,power)
                pole=pole.lerp(sh+V(.582,-.31,-.276),power)
            h.ik(sd,False,t0,pole,1.,rebuild=True)
            h.rotate('Hand'+suf(sd),keep['Hand'+suf(sd)])
            if sd==1 and power:
                h.wrist(1,V(-.17,-.96,.262).lerp(V(-.129,-.139,.919),recoil),V(.884,-.156,.221),power)
        if f>=1588:
            state=hinge(h,f)
            err=tow(rope,f,oldloop,state,False)
            out['bind']=max(out['bind'],err*1000.)
            locked[f]['junction']=h.end('Hand.L')
        if f in [1565,1585,1593,1596,1597,1600]:
            out.setdefault('turned',{})[str(f)]=[round(lo*yaw,1),[round(x,4) for x in q]]
    for f in range(1392,1601):
        ob=next(b for a,b in reversed(cam) if a<=f)
        c=Camera(ob,bank(ob),bank(ob.data),f)
        assert c.usable
        a,h=cast[0].pose(f),cast[1].pose(f)
        locked[f]=fixed(a,h,f)
        if f<=1516:
            # Inverted tumble. The left hand leaves the frame on the initial
            # half roll; then the last two fingertips collapse under the button.
            u=beat(f,1382,1391,1394,1406)
            v=beat(f,1395,1402,1414,1425)
            w=beat(f,1415,1426,1435,1447)
            q=beat(f,1440,1456,1483,1499)
            recoil=beat(f,1486,1497,1508,1516)
            if u+v+w+q+recoil>0.:
                backbone(a,c,13.*u+7.*v+11.*w-3.*q-43.*recoil,-37.*u-41.*v-26.*w-24.*q-41.*recoil,
                         31.*u+22.*v+18.*q+34.*recoil,-16.*u-19.*w-11.*q-19.*recoil,side=1)
                pivot_head(a,Quaternion(c.q@Z,radians(12.*v-45.*w-17.*q-14.*recoil)),1.)
                pivot_head(a,Quaternion(c.q@Y,radians(-6.*u-1.*v+8.*w+5.*q)),1.)
                if u:
                    swing(a,c,1,(.29,-.327,.34),(-.33,-.09,.118),.72*u,(.13,.21,.39,.43,.14))
                if v:
                    swing(a,c,1,(.419,.067,.343),(-.196,-.076,.53),.85*v,(.119,.071,.31,.401,.129),(-.56,-.44,.29))
                if w:
                    swing(a,c,1,(.426,.138,.304),(-.059,-.276,.039),.73*w,(.78,.76,.83,.84,.56),(.14,.89,.22))
                if q:
                    swing(a,c,-1,(.073,.18,.217),(-.397,.071,.31),.88*q,(.561,.707,.664,.557,.52),(-.11,.33,.83))
                if recoil:
                    leg(a,c,1,(-.064,.286,.549),(-.259,.291,.299),.81*recoil,18.)
                    leg(a,c,-1,(.454,.114,.331),(.178,-.361,.25),.73*recoil,12.)
            # A real thoracic roll, not a spin of the camera around the actor.
            # Preserve the receiver arm from the clavicle down.
            twist,turn=spline(f,[(1392,-69.,-72.),(1398,-38.,-36.),(1403,-12.,11.),
                (1416,27.,-21.),(1428,25.,-27.),(1446,-37.,-4.),(1466,-66.,-16.),(1481,-56.,-13.),
                (1497,-53.,13.),(1506,-61.,6.),(1516,-21.,0.)])
            key='UpperArm.L';u0=a.at(key);m0=a.rot(key)
            bone={b:a.rot(b) for b in ('Pelvis','Spine','Chest','Neck','Head')}
            for b,w in [('Pelvis',.79),('Spine',.913),('Chest',1.)]:
                a.rotate(b,bone[b]@R(w*twist))
            a.rotate('Neck',bone['Neck']@R(.48*twist+.52*turn))
            a.rotate('Head',bone['Head']@R(turn))
            a.rotate(key,m0)
            a.move(u0-a.at(key))
            # The other shoulder holds in the wall. H's right hand sweeps in
            # front of his chest as he misses and collects into a fist.
            miss=beat(f,1384,1392,1397,1418)
            lift=beat(f,1412,1422,1435,1456)
            snap=beat(f,1434,1456,1485,1501)
            dx,dy,dz,px,py,pz=spline(f,[
                 (1392,-1.016,-.469,.588,-.671,-.51,.147),
                 (1404,-.742,-.381,.668,-.633,-.481,.38),
                 (1419,-.404,-.28,.704,-.662,-.369,.45),
                 (1429,-.39,-.469,.49,-.512,-.376,.31),
                 (1443,-.12,-.548,.761,-.516,-.468,.397),
                 (1466,.107,-.397,.724,-.451,-.096,.303),
                 (1486,.24,-.285,.781,-.446,-.079,.335),
                 (1502,.24,-.182,.584,-.381,-.123,.22)])
            torque=min(1.,miss+lift+snap)
            if torque:
                swing(h,c,-1,(dx,dy,dz),(px,py,pz),.88*torque,None)
                h.fingers(-1,(.17,.216,.245,.286,.19),11.,.89*miss)
                h.fingers(-1,(.72,.749,.85,.897,.694),6.,.92*(lift+snap))
                h.rotate('Head',h.rot('Head')@R(5.9,-4.,5.4),.73*torque)
            # Shift the far wall independently in parallax via a real dolly.
            yaw,tilt,dist,x,y,roll,mag=spline(f,[
                (1392,-1.41,-1.46,.371,-6.,-5.,-1.4,1.077),
                (1402,.37,-.94,.361,9.,11.,1.3,1.07),
                (1416,-.248,-.97,.309,-2.,-7.,2.9,1.067),
                (1433,.93,-1.51,.272,9.,-3.,4.1,1.063),
                (1457,-.19,-.821,.109,3.,4.,4.46,1.038),
                (1467,-.311,-.457,.187,4.,-.12,5.11,1.037),
                (1481,-.71,-.831,.139,16.,-1.,-.16,1.011),
                (1494,.07,-1.06,.13,22.,6.,-5.4,1.076),
                (1506,2.3,-2.39,.16,14.,-9.,-5.,1.052),
                (1516,-1.53,-1.26,.29,-42.,-56.,5.7,1.073)])
            dolly(c,a.skull(),(yaw,tilt,dist),x,y,roll,mag)
            if f<1446:
                (dx,dy)=spline(f,[(1392,-.23,.031),(1398,-.09,.046),(1407,-.038,.014),(1419,-.023,.012),(1431,-.022,-.018),(1446,0.,0.)])
                a.move(c.q@V(dx,dy,0.))
        elif f<1564:
            mid=beat(f,1516,1525,1536,1548)
            shift=beat(f,1534,1547,1554,1564)
            if mid or shift:
                backbone(a,c,-26.*mid-6.*shift,19.*mid+11.*shift,29.*mid-8.*shift,18.*mid-11.*shift,side=1)
                leg(a,c,-1,(-.471,-.467,.327),(-.089,.309,.28),.92*mid,19.)
                leg(a,c,1,(-.279,.651,.231),(.207,.374,.61),.78*mid,21.)
                pivot_head(a,Quaternion(c.q@Y,radians(-13.*mid-8.*shift)),1.)
            x,y,roll,zoom=spline(f,[(1517,22.,-8.,7.,1.073),(1526,23.,-20.,-9.,1.22),(1538,11.,-11.,2.9,.921),(1551,1.,-8.,4.66,.963),(1563,-7.,-5.,2.,.918)])
            gate(c,a.at('Chest'),x,y,roll,zoom,rise=1.37*shift)
            # Fold the hips toward the upper rail once the arm takes load.
            if mid:
                b=a.at('UpperArm.L');old=a.rot('UpperArm.L')
                for bone,k in [('Pelvis',.68),('Spine',.895),('Chest',1.),('Head',.761)]:
                    a.rotate(bone,a.rot(bone)@R(-84.*mid*k))
                a.rotate('UpperArm.L',old);a.move(b-a.at('UpperArm.L'))
        else:
            grab=beat(f,1563,1571,1584,1595)
            reel=beat(f,1584,1595,1600,1604)
            # A second operator orbits the planted arm, revealing his face on
            # the outward wrench without compromising the four-point hitch.
            wrench(h,c,f)
            # Remain below the edge of the second operator as the line takes load.
            a.move((c.q@-Y)*1.79*ease(f,1587,1594))
            yaw,tilt,dist,x,y,roll,mag=spline(f,[
                (1564,-2.7,-.3,.056,29.,23.,.81,1.108),
                (1573,-3.4,-.6,.066,32.,15.,.486,1.117),
                (1585,-2.6,.15,.042,3.,6.,.42,1.087),
                (1589,-4.,-.6,.072,30.,17.,.71,1.107),
                (1594,-6.41,-.61,.09,99.,30.,.914,1.087),
                (1597,-9.6,-.66,.12,48.,35.,.81,.967),
                (1600,-18.,-.21,.09,-22.,39.,-.63,.917)])
            dolly(c,h.skull(),(yaw,tilt,dist),x,y,roll,mag)
            cx,cy=spline(f,[(1587,342.,88.),(1594,416.,37.),(1597,407.,21.),(1600,317.,22.)])
            uv=c.uv(h.skull());w=ease(f,1586,1595)
            gate(c,h.skull(),(cx-uv.x*.5)*w,(cy-uv.y*.5)*w)
        if f in (1392,1416,1466,1506,1516,1526,1553,1565,1585,1596,1600):
            def uv(q):
                t=c.uv(q)
                return [round(t.x/2,1),round(t.y/2,1),round(t.z,3)] if t else []
            marks[str(f)]=[uv(a.skull()),uv(h.skull()),uv(h.at('Hand.L')),uv(a.at('Hand.L'))]
        p0[f]=(a,h)
    out['polish']=polish(p0,cuts)
    for pair in p0.values():
        for actor in pair:
            if actor.dirty:actor.write()
    out['keys']=sum(v.commit() for v in tracks.values())
    biggest=0.
    for f in p0:
        after=fixed(cast[0].pose(f),cast[1].pose(f),f)
        for name,p in locked[f].items():
            d=1000.*(after[name]-p).length;biggest=max(biggest,d)
            if d>.56:raise ValueError(('moved contact',f,name,round(d,4)))
    out['max_held_mm']=round(biggest,6);out['marks']=marks
def surface(name,hue,rough=.61,metal=0.,spark=0.):
    m=bpy.data.materials.new('19   /   '+name);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*hue,1.)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if spark:
        b.inputs['Emission Color'].default_value=(*hue,1.);b.inputs['Emission Strength'].default_value=spark
    return m
def unit(group,host,name,mesh,mat,a,b):
    o=bpy.data.objects.new('19   /   '+name,mesh);group.objects.link(o)
    if host:o.parent=host
    if mat:mesh.materials.append(mat)
    appearance(o,a,b)
    return o
def trophy(s,col,out):
    core=next(o for o in s.objects if 'transmitter' in o.name.lower())
    visible=[f for f in range(1392,1517) if not any(c.evaluate(f)>.49 for c in curves(core,'hide_render'))]
    a=min(visible);b=max(visible)
    if a>1397:
        s.frame_set(a);bpy.context.view_layer.update()
        startq=core.matrix_world.to_quaternion().copy()
        startpos=core.location.copy()
        core.keyframe_insert('location',frame=a,group='Turnover')
        rm=core.rotation_mode;key='rotation_quaternion' if rm=='QUATERNION' else 'rotation_euler'
        core.keyframe_insert(key,frame=a,group='Turnover')
        # Free-flight toss from over the broken sill; no tracking constraints.
        for f in range(1396,a):
            s.frame_set(f);bpy.context.view_layer.update()
            c=s.camera;m=c.matrix_world.copy();c=c.data
            x,y,d=spline(f,[(1396,259.,-15.,7.04),(1404,258.,26.,6.46),(1416,246.,29.,5.884),(1427,243.,25.,5.12),(1431,246.,18.,4.62)])
            u=d*c.sensor_width/(c.lens*480.)
            pos=m@V((x-240.+480.*c.shift_x)*u,(100.25-y+480.*c.shift_y)*u,-d)
            # The existing contact trajectory takes over at frame 1431.
            core.location=pos.lerp(startpos,ease(f,1425,1431))
            core.keyframe_insert('location',frame=f,group='Turnover')
            q=Quaternion(V(.53,.746,-.39).normalized(),.154*(f-a))@startq
            if rm=='QUATERNION':core.rotation_quaternion=q
            else:core.rotation_euler=q.to_euler(rm,core.rotation_euler)
            core.keyframe_insert(key,frame=f,group='Turnover')
        a=1397;appearance(core,a,b)
        for k in ['hide_viewport','hide_render']:
            for curve in curves(core,k):
                for point in curve.keyframe_points:
                    if a<point.co.x<b:point.co.y=0.
                curve.update()
        s.frame_set(1392);bpy.context.view_layer.update()
    out['mechanism']=[a,b]
    tin=surface('Cast alloy',(.427,.459,.49),.296,.754)
    bevel=surface('Anodised rim',(.071,.086,.11),.264,.65)
    coremat=surface('Ribbon',(.021,.027,.033),.349,.394)
    pin=surface('Gold lands',(.76,.512,.126),.239,.682)
    light=surface('Indicator',(.933,.253,.008),.293,.175,.44)
    def cylinder(name,x,y,z,r,depth,mat,roll=0.,end=False):
        me=bpy.data.meshes.new(name)
        bm=bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,segments=26 if r>.012 else 9,radius1=r,radius2=r*.951,depth=depth)
        bm.to_mesh(me);bm.free()
        o=unit(col,core,name,me,mat,a,b)
        o.location=(x,y,z);o.rotation_euler=(pi*.5 if not end else 0.,roll,0.)
        mod=o.modifiers.new('Tumbled edge','BEVEL');mod.width=min(.00175,r*.19);mod.segments=2
        return o
    def box(name,x,y,z,w,t,d,m):
        me=bpy.data.meshes.new(name)
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1.);bmesh.ops.scale(bm,verts=bm.verts[:],vec=Vector((w,t,d)));bm.to_mesh(me);bm.free()
        ob=unit(col,core,name,me,m,a,b);ob.location=(x,y,z)
        if min(w,d,t)>.004:
            mod=ob.modifiers.new('Milled fillet','BEVEL');mod.width=min(.0021,min(w,t,d)*.1);mod.segments=3
        return ob
    for side in (-1,1):
        cylinder('Segment • bezel',.0,side*.092,-.092,.081,.031,tin)
        cylinder('Turned socket',.0,side*.112,-.092,.054,.016,bevel)
        cylinder('Silicon',.0,side*.12,-.092,.043,.009,coremat)
        box('Gate',0.,side*.129,-.093,.04,.007,.037,bevel)
        box('Flex PCB',0.,side*.121,-.012,.061,.009,.089,coremat)
        for j in range(12):
            theta=2*pi*j/12+pi/12
            x=.065*cos(theta);z=.065*sin(theta)-.092
            if z<-.037:
                cylinder('Socket',x,side*.108,z,.0093,.006,bevel)
                cylinder('Fastener',x,side*.113,z,.00665,.0055,tin,theta)
                cylinder('Recess',x,side*.118,z,.0034,.004,coremat,theta+.041)
            if j<10:
                x=(j-4.5)*.00415
                box('Ribbon trace',x,side*.127,-.013,.00107,.00121,.085,tin if j%3 else pin)
                box('Gold finger',x,side*.134,-.068,.00137,.00182,.00947,tin)
        for j in (-1,1):
            cylinder('Rail',j*.084,side*.067,.001,.006,.164,tin,0.,True)
            box('Slider',j*.076,side*.073,.081,.018,.033,.036,tin)
            box('Rib',j*.066,side*.117,.1,.031,.028,.071,tin)
            cylinder('Lock',j*.066,side*.137,.107,.0083,.013,bevel)
        box('Power contacts',.0,side*.132,.075,.076,.004,.088,light)
        box('Energy clip',.0,side*.132,.122,.109,.007,.016,tin)
        for j in range(16):
            z=.032+j*.00545
            box('Bus stripe',.0,side*.136,z,.073,.001,.00085,pin)
    out['dimensions']=tuple(round(x,4) for x in core.dimensions)
def chips(s,col,out):
    rng=random.Random(34151);u=rng.uniform
    chalk=surface('Portland cement',(.132,.127,.119),.766)
    clean=surface('Limestone',(.372,.354,.299),.734)
    ash=surface('Aggregate',(.055,.063,.066),.751)
    steel=surface('Zinc',(.255,.267,.287),.267,.543)
    glint=surface('Glass',(.204,.28,.319),.171,.729)
    mats=[chalk,clean,ash,steel,glint]
    # The wall receiver is one irregular semi-conical recess on the vertical
    # parapet and twenty-eight exposed fractured pieces.
    def prism(name,depth,w,z,mat,j):
        me=bpy.data.meshes.new(name);bm=bmesh.new()
        bmesh.ops.create_icosphere(bm,subdivisions=1 if j%4 else 2,radius=1.)
        for v in bm.verts:
            v.co.x*=w*u(.773,1.187);v.co.y*=depth*u(.641,1.107);v.co.z*=z*u(.831,1.09)
        for f in bm.faces:f.material_index=0 if rng.random()>.21 else 1
        bm.normal_update();bm.to_mesh(me);bm.free();me.materials.append(mat);me.materials.append(clean if j%6==1 else chalk)
        return me
    for j in range(28):
        theta=2*pi*j/28
        x=.617+u(.314,.567)*cos(theta);z=1.953+u(.271,.611)*sin(theta)
        mesh=prism('Fault',u(.03,.161),u(.101,.319),u(.074,.26),ash if j%4 else chalk,j)
        o=unit(col,None,'Fracture lip',mesh,None,1392,1516);o.location=(x,u(-.203,-.091),z)
    for j in range(216):
        wall=j<125;hit=j>=125 and j<180
        if wall:
            x,y,z=.587,-.381,1.973;f=rng.randrange(1388,1489);end=min(f+rng.randint(21,54),1516)
        elif hit:
            x,y,z=2.311,-8.202,-2.019;f=rng.randint(1500,1514);end=1516
        else:
            x,y,z=1.354,-8.971,-3.48;f=rng.randint(1515,1520);end=rng.randint(1536,1555)
        w=u(.009,.076)*(1.42 if j%9==0 else .71)
        me=prism('Abraded shard',w*u(.19,.46),w,w*u(.74,1.21),rng.choice(mats[:4] if wall else mats),j)
        ob=unit(col,None,'Ballistic spall',me,None,max(1392 if wall else 1501 if hit else 1517,f),end)
        base=V(x+u(-.266,.351),y+u(-.151,.135),z+u(-.481,.391))
        vel=V(u(-.92,1.21),u(-1.53,-.357),u(-.84,1.32)) if wall else V(u(-3.92,4.558),u(-3.963,1.81),u(-6.7,.582))
        angles=V(u(-1.,1.),u(-1.,1.),u(-1.,1.))
        rates=V(u(-2.,6.),u(-5.,4.),u(-4.51,4.))
        for k in sorted({f-1,f,(f+end)//2,end,end+1}):
            t=(k-f)/23.976;ob.location=base+t*vel-4.9*t*t*Z
            ob.rotation_euler=angles+rates*t
            ob.keyframe_insert('location',frame=k,group='Ballistic');ob.keyframe_insert('rotation_euler',frame=k,group='Ballistic')
    out['fragments']=244
def banks(s,group,out):
    rng=random.Random(7215);u=rng.uniform
    b=Blocks(group,[shader('North stone','tower')]);ground=-181.6
    # Distinct heights, warm sunlit spines, darker industrial roofs and
    # an irregular high-water line above the more distant borough.
    palette=[(.28,.237,.209),(.144,.146,.16),(.483,.466,.406),(.343,.381,.399),(.126,.174,.244),(.122,.107,.133)]
    for i in range(1241):
        x=u(-1690.,-188.);y=u(-866.,104.)
        if x>-381 and y>-95:continue
        w=u(6.,19.);d=u(6.,19.);h=min(172.,u(6.,99.)+rng.expovariate(.024))
        if -550<x<-325 and -290<y<-70:h*=1.09
        elif x<-785:h*=.712
        h=min(h*.399,158.)
        shade=rng.choice(palette)
        b.box(x,y,ground+h*.5,w,d,h,shade,0)
        if i%4:
            b.box(x-.016*w,y+.037*d,ground+h+2.25,w*.82,d*.861,4.51,shade,0)
            if i%7==1:b.box(x-.16*w,y-.09*d,ground+h+6.5,w*.4,d*.536,5.,shade,0)
        if i%8==4:b.box(x,y,ground+h+9.,.42,.42,12.,(.146,.162,.163),0)
    b.finish('04 • River crossing • narrow houses')
    for o in b.objects:appearance(o,1564,1600)
    out['buildings']=b.total
def cloud(group,name,center,extent,hue,density,timeline,frames,drift):
    # A participating medium, softly limited to a 3-D region. Not a billboard.
    mat=bpy.data.materials.new('19   /   '+name);mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear()
    def node(n,x,y):
        t=nt.nodes.new('ShaderNode'+n);t.location=(x,y);return t
    def wire(x,y):nt.links.new(x,y)
    xyz=node('TexCoord',-1220,100).outputs['Generated']
    p=node('TexNoise',-1014,320);wire(xyz,p.inputs[0]);p.inputs['Scale'].default_value=4.4;p.inputs['Detail'].default_value=3.1;p.inputs['Roughness'].default_value=.66
    d=node('VectorMath',-945,-114);d.operation='DISTANCE';wire(xyz,d.inputs[0]);d.inputs[1].default_value=(.5,.5,.5)
    def ramp(src,x,y,a,b,L,H):
        v=node('MapRange',x,y);wire(src,v.inputs[0]);v.clamp=True
        for i,e in enumerate([a,b,L,H],1):v.inputs[i].default_value=e
        return v.outputs[0]
    noise=ramp(p.outputs[0],-729,337,.296,.715,.0,1.83)
    fall=ramp(d.outputs['Value'],-710,45,.031,.488,1.,.0)
    q=node('Math',-464,287);q.operation='MULTIPLY';wire(noise,q.inputs[0]);wire(fall,q.inputs[1])
    pulse=node('Math',-281,242);pulse.operation='MULTIPLY';wire(q.outputs[0],pulse.inputs[0])
    for f,v in timeline:
        pulse.inputs[1].default_value=v*density;pulse.inputs[1].keyframe_insert('default_value',frame=f)
    scatter=node('VolumePrincipled',-38,201)
    scatter.inputs['Color'].default_value=(*hue,1.);scatter.inputs['Anisotropy'].default_value=.167
    wire(pulse.outputs[0],scatter.inputs['Density']);wire(scatter.outputs[0],node('OutputMaterial',323,232).inputs['Volume'])
    me=bpy.data.meshes.new('19   /   '+name)
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1.);bm.to_mesh(me);bm.free()
    ob=unit(group,None,name,me,mat,*frames)
    lo,hi=frames
    for f,t in [(lo-1,0.),((lo+hi)//2,.49),(hi+1,1.)]:
        ob.location=V(*center)+t*V(*drift);ob.keyframe_insert('location',frame=f)
        ob.scale=(.73+.54*t)*V(*extent);ob.keyframe_insert('scale',frame=f)
def relight(s,col,out):
    for n in [26,27,28]:
        sh=SHOTS[n-1];s.frame_set(sh['hero']);bpy.context.view_layer.update()
        def put(*params):return card(s,col,n,*params)
        scale(s.camera.data,'dof.aperture_fstop',{26:.913,27:.329,28:1.086}[n])
        if n==26:
            put('Storm break',(-.192,2.817,-6.587),(2.301,.043,-9.17),2.17,17.91,(.919,.937,.836),62,.64)
            put('Thrown arm',(3.26,1.577,-8.828),(1.872,-.341,-9.16),1.05,6.76,(.874,.947,1.),72,.897)
            put('Silver reflector',(-.598,.724,-1.126),(-.438,.021,-2.225),1.229,5.37,(.813,.893,1.),66,.72)
            put('Heating strip',(.448,.26,-1.471),(.11,.239,-2.2),.349,.246,(.834,.899,1.),61,1.78)
            put('Return over glove',(-1.181,-.58,-2.488),(-.461,-.211,-1.97),.524,.811,(.569,.814,1.),62,1.197)
        if n==27:
            put('Over park',(-2.772,1.284,-8.122),(-.031,.246,-6.858),2.27,52.,(.858,.911,1.),79,.781)
        if n==28:
            put('Back of neck',(-1.532,1.465,-4.163),(.617,-.091,-2.669),1.014,.396,(.774,.855,.861),72,.526)
            put('Upper sill',(-1.991,.923,-3.982),(.719,-.076,-2.748),.422,3.67,(.593,.719,.893),64,.318)
            put('Ridge of triceps',(-.776,.487,-3.719),(.419,-.091,-2.933),.33,1.848,(.957,.851,.81),47,1.33)
            put('Shoulder ridge',(1.434,.27,-1.961),(.879,-.269,-2.833),.441,.177,(.72,.87,1.),57,.827)
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        for t in m.node_tree.nodes:
            if 'midnight yarn' in t.label and t.type=='MIX_RGB' and not t.inputs[2].is_linked:
                t.inputs[2].default_value=(.629,.973,1.341,1.)
    for o in list(s.objects):
        if o.type!='LIGHT':continue
        for t,q in [('Mirror   /   east',.73),('Edge   /   rooftop',.833),('Silk over bicep', .76),('Rake across back',.75)]:
            if t in o.name:scale(o.data,'energy',q);break
    cloud(col,'Receiver dust',(.76,-.53,2.03),(2.31,.981,2.281),(.138,.146,.154),.94,[(1392,1.041),(1419,.82),(1466,.513),(1504,.413),(1516,.361)],(1392,1516),(-.567,-.617,-.94))
    cloud(col,'Cold spray',(2.627,-8.056,-1.54),(1.926,1.536,2.41),(.532,.597,.63),.66,[(1499,.041),(1505,.574),(1514,1.427),(1516,1.377)],(1498,1516),(.567,-.36,-1.061))
    cloud(col,'Rollover',(1.31,-8.94,-2.85),(2.05,1.761,1.84),(.507,.536,.557),.103,[(1517,1.18),(1522,.671),(1529,.18),(1536,0.)],(1517,1536),(-.057,-.083,-1.84))
def apply(s,ctx):
    if s.get('Windlass') or ctx['take']!='Inversion':return {}
    col=bpy.data.collections.new('19   /   Windlass');s.collection.children.link(col)
    out={'errors':[],'preserved':[],'actors':[]}
    angles(s,out);s.frame_set(1392);bpy.context.view_layer.update()
    trophy(s,col,out);chips(s,col,out);banks(s,col,out);relight(s,col,out)
    s.frame_set(1392);bpy.context.view_layer.update()
    out['added']=len(col.objects);s['Windlass']='1.1'
    return out
