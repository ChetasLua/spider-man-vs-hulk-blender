"""Recovery / close insert, catch and thumb-switch pressure
Animation and physical lighting refinements after the Balance stage.
World-space rigid cues, no source images and no render-time callbacks.
"""
import bpy
from math import radians,sin,cos,atan2
from random import Random
from mathutils import Vector,Quaternion
from movement import (V,X,Y,Z,R,rail,ease,beat,unit,suf,Tracks,Camera,
                      align,planar,find_cast,limit)
from air import focus
import atrium as A
import balance as B
import anatomy_spider as S

def linear(o,path=None):
    if not o.animation_data or not o.animation_data.action:return
    for fc in o.animation_data.action.fcurves:
        if path and fc.data_path!=path:continue
        if fc.data_path in ('hide_render','hide_viewport'):continue
        for p in fc.keyframe_points:p.interpolation='LINEAR'
def span(o,lo,hi):
    for f,hidden in [(lo-1,True),(lo,False),(hi,False),(hi+1,True)]:
        o.hide_render=o.hide_viewport=hidden
        for path in ('hide_render','hide_viewport'):o.keyframe_insert(path,frame=f)
    A.constant(o)
def ramp(data,prop,points):
    for f,q in points:
        setattr(data,prop,q);data.keyframe_insert(prop,frame=f)
    linear(data,prop)
def lamp(col,name,p,t,power,colr,size,ab,spread=111.,dim=None,kind='AREA'):
    ob=A.lamp(col,A.ALL,'Insert   /   '+name,p,t,power,colr,size,kind,spread)
    if ob.data.type=='AREA':ob.data.spread=radians(spread)
    if ab:span(ob,*ab)
    if dim:ramp(ob.data,'energy',[(f,x*power) for f,x in dim])
    return ob
def aperture(s,cues):
    s.render.use_motion_blur=True
    for f,v in cues:
        s.render.motion_blur_shutter=v
        s.keyframe_insert('render.motion_blur_shutter',frame=f)
    linear(s,'render.motion_blur_shutter')
def staged(c,u,v,d):
    return c.p+c.q@V((u-480+960*c.sx)*d*c.width/(c.l*960),
                       (200.5-v+960*c.sy)*d*c.width/(c.l*960),-d)
def sample(c,v):
    pt=c.uv(v)
    return [round(a,3) for a in pt] if pt is not None else []

def key_web(o,bank,f,d1,d2):
    # The carrier line is built on local Z and must still terminate at the glove
    # when the shell and the metacarpals travel at different speeds.
    t=bank(o);q=t.qread('rotation_quaternion',f,o.rotation_quaternion)
    scl=Vector(t.read('scale',f,o.scale))
    origin=Vector(t.read('location',f,o.location))
    ray=(q@Z)*scl.z+d2-d1
    t.push('location',f,origin+d1,o.location)
    t.push('rotation_quaternion',f,ray.to_track_quat('Z','Y'),o.rotation_quaternion)
    t.push('scale',f,(scl.x,scl.y,max(.0001,ray.length)),o.scale)

def receive(c,s,h,ctrl,bank,filaments,report):
    f=c.f;A0=c.q@X;up=c.q@Y;out=c.q@Z
    t=bank(ctrl)
    p=Vector(t.read('location',f,ctrl.location))
    q=t.qread('rotation_quaternion',f,ctrl.rotation_quaternion)
    # Reverse from the welder. The rider throws his weight off the supporting
    # knee; pivot the ribcage over the saddle without pulling the giant's feet.
    l=s.at('Hand.L');r=s.at('Hand.R');el=s.at('Forearm.R')
    saved_l=s.rot('Hand.L');saved_r=s.rot('Hand.R')
    brace=beat(f,471,475,477,480)
    w,angle,yaw,pitch,x,y=rail(f,[
        (472,.87,-5.,-7.,13.,  8., 19.),
        (474,1.,-9.,-12.,14., 15., 26.),
        (476,.97,-5.,-17.,9.,  7., -6.),
        (478,.91,2.,-19.,6.,  10.,-11.),
        (480,.66,5.,-14.,14.,  -6.,-8.)])
    # Lower the near shoulder with a roll about the sternum rather than a
    # translation through the floor. Carry the planted glove through that roll.
    pivot=h.at('Chest')
    roll=Quaternion(A0,radians(6.35*w))@Quaternion(out,radians(-1.42*w))
    h.rotate('Chest',roll@h.rot('Chest'))
    seat=pivot+roll@(s.at('Pelvis')-pivot)
    s.move(limit(seat-s.at('Pelvis'),.068))
    s.rotate('Spine',Quaternion(out,radians(angle*.28))@s.rot('Spine'))
    s.rotate('Chest',Quaternion(up,radians(-6*brace))@
             Quaternion(out,radians(angle*.31))@s.rot('Chest'))
    s.rotate('Head',Quaternion(up,radians(yaw*.46))@Quaternion(A0,radians(pitch*.87))@s.rot('Head'))
    s.ik(1,False,pivot+roll@(l-pivot),s.at('Forearm.L')+A0*.19+up*.098,1.,keep_tip=True)
    s.rotate('Hand.L',roll@saved_l)
    p0=c.uv(r)
    delta=c.back(x+16,y+19*ease(f,474,477),p0.z)
    s.ik(-1,False,r+delta,el+up*(.044*ease(f,474,477))-A0*.065,1.,keep_tip=True)
    s.rotate('Hand.R',saved_r)
    snap=beat(f,471,474,478,480)
    throw=A0*(-.805)+up*(-.071+.481*ease(f,474,477))+out*.521
    s.wrist(-1,throw,up*.39-out*.96,.795*snap)
    s.fingers(-1,(.061,.654,.595,.061,.126),11.4,snap)
    s.fingers(-1,(.351,.446,.527,.563,.542),4.1,ease(f,478,480))
    if f<=478:
        # Re-time the trajectory at the light. The downstage filament already
        # has inertia; do not pull its far end out of the web-shooter.
        a,b=rail(f,[(472,-1262.,1054.),(474,-539.,725.),(475,-270.,514.),
                    (476,-6.,330.),(477,226.,197.),(478,374.,170.)])
        rp=c.uv(p); nd=staged(c,a,b,rp.z)
        dp=limit(nd-p,.293)*ease(f,474,476)
        t.push('location',f,p+dp,ctrl.location)
        for o in filaments:key_web(o,bank,f,dp,s.at('Hand.R')-r)
    else:
        # Seat in the palm only after the web has collapsed.
        dp=s.at('Hand.R')-r
        socket=(s.end('Index.03.R')+s.end('Thumb.03.R'))*.5
        dp+=limit(socket-p-dp,.049)
        t.push('location',f,p+dp,ctrl.location)
    if f in [474,477,478,479]:
        report['catch'][str(f)]={'shell':sample(c,p+dp),'throw':sample(c,s.at('Hand.R')),
                'mask':sample(c,s.skull()),'second':sample(c,h.skull())}

# Aperture witness points are measurements of the blocking in millimetre-scale
# perspective. The point on the die, unlike the wrist, follows the trapezius.
timing=[
    (481,685.,161.,1.051, 7., -.8,  .8),
    (482,651.,158.,.954,  9., -.4, 1.2),
    (484,542.,185.,.759, 13.,  1., 1.6),
    (486,512.,151.,.682, 13.,  3., .5),
    (488,460.,139.,.622, 15.,  4., -.6),
    (490,357.,146.,.592, 16.,  3., -1.3),
    (492,309.,127.,.568, 16.,  4., -2.3),
    (493,360.,146.,.563, 16.,  5., -2.6),
    (494,394.,167.,.551, 17.,  7., -1.8),
    (496,544.,232.,.556, 19., 10.,  .7),
    (498,573.,206.,.579, 21., 11., 1.6),
    (500,519.,197.,.601, 22., 12., 1.2),
    (503,481.,174.,.648, 22., 13., .4),
    (506,454.,153.,.683, 23., 16., .9),
    (508,450.,147.,.701, 22., 16., .3),
    (510,455.,146.,.727, 22., 15., 1.6),
    (512,579.,131.,.740, 21., 12., 3.4),
    (513,701.,151.,.771, 20.,  7., 3.8),
    (514,826.,187.,.872, 19.,  3., 3.5),
    (515,888.,239.,.982, 20.,  0., 1.3),
    (516,952.,291.,1.072,24.,  1., 1.),
    (519,972.,311.,1.272,27.,  4., -.8)]

def shoulder(c,s,h,ctrl,bank,report):
    f=c.f
    l=s.at('Hand.L');lq=s.rot('Hand.L');el=s.at('Forearm.L')
    feet={sd:s.at('Foot'+suf(sd)) for sd in (-1,1)}
    t=bank(ctrl)
    case=Vector(t.read('location',f,ctrl.location))
    q=t.qread('rotation_quaternion',f,ctrl.rotation_quaternion)
    contact=ease(f,492,497)
    tap=beat(f,495,497,498,500)+.71*beat(f,502,505,506,507)+.93*beat(f,507,508,509,511)
    press=beat(f,493,497,511,514)
    # Three-quarter reverse, dropping to a tangent to the deltoid. The camera
    # is keyed in the world: no constraints or camera-relative actors at render.
    # Arc the raised pinch closer to the blade. Flatten the toss before
    # planting; this changes the airborne grip and not the seated coordinate.
    side,fall,travel=rail(f,[(481,-.016,.063,.008),(484,-.075,.122,.025),
                    (487,-.109,.144,.038),(490,-.093,.16,.047),
                    (492,-.047,.169,.063),(493,-.032,.157,.048),
                    (494,-.019,.114,.025),(495,-.009,.052,.014),
                    (496,.0,.0,.0)])
    case=case+c.q@V(side,-fall,-travel)
    if f<=496:t.push('location',f,case,ctrl.location)
    light=case+q@V(0.,.014,.0114)
    u,v,d,pitch,yaw,roll=rail(f,timing)
    # Keep the back wall high enough to see the dull sky, without losing
    # the glistening surface to the horizon at the base of his neck.
    pitch*=rail(f,[(481,.59),(488,.397),(493,.326),(496,.315),(506,.411),
                  (512,.424),(514,.53),(516,.694),(519,.73)])[0]
    yaw*=.842
    turn=Quaternion(Z,radians(yaw))@c.q@Quaternion(X,radians(pitch))@Quaternion(Z,radians(roll))
    c.write(q=turn,l=c.l*rail(f,[(481,1.013),(488,1.024),(493,1.027),
                            (497,1.073),(508,1.094),(513,1.067),(519,1.044)])[0])
    eye=c.p+light-staged(c,u,v,d)
    up=c.q@Y;right=c.q@X;out=c.q@Z
    # Move off the circuit with his recoil. Switch the dolly target to the
    # moving mask as it crosses the vertical blinds, not to the empty wrist.
    tail=ease(f,513,515)
    if tail:
        sx,sy,sd=rail(f,[(513,12.,144.,.704),(514,75.,167.,.764),(515,207.,193.,.833),
                    (516,268.,232.,.872),(518,368.,276.,.925),(519,388.,277.,.94)])
        eye=eye.lerp(c.p+s.skull()-staged(c,sx,sy,sd),tail)
        d=d*(1.-tail)+sd*tail
    c.write(p=eye)
    focus(c,d-.015*press,5.64)
    # Compress the cervical arch, roll his head away from the needle; the
    # counter on the next pulse follows the hand without moving the implant.
    bow=beat(f,481,485,488,492)*3.4+press*5.3+tap*3.9
    h.rotate('Neck',Quaternion(right,radians(bow))@h.rot('Neck'))
    h.rotate('Head',Quaternion(up,radians(-press*5.6+tap*4.1))@h.rot('Head'))
    # The shoulder rises under the support. Make the index and small finger
    # land at different times, keeping the weight on the distal phalanges.
    lean=beat(f,481,484,491,494)
    oldhead=s.skull().copy()
    if lean:
        tx,ty,td=rail(f,[(481,135.,148.,1.28),(484,47.,145.,.907),
                   (487,84.,151.,.892),(488,78.,143.,.871),(490,-11.,114.,.871),
                   (491,-125.,110.,.917),(493,-245.,81.,.951)])
        toward=staged(c,tx,ty,td)
        # Neck correction about the base, with the burst remaining articulated.
        settle=limit(toward-oldhead,.098)*lean
        s.move(settle)
        for sd in (-1,1):
            s.ik(sd,True,feet[sd],s.at('Shin'+suf(sd)),1.,keep_tip=True)
        neck=s.at('Neck')
        oldhead=s.skull()
        delta=limit(toward-oldhead,.073)*lean
        s.rotate('Neck',align(oldhead-neck,oldhead+delta-neck)@s.rot('Neck'),.688)
        s.rotate('Head',Quaternion(up,radians(-7.2*lean))@s.rot('Head'))
    if f<=515:
        w=s.at('Hand.R');elbow=s.at('Forearm.R')
        old=s.rot('Hand.R')
        # Curl the smaller fingers first while the cartridge rolls onto its
        # back. The thumb remains longer than the fourth and fifth fingers.
        s.fingers(-1,(.364+.074*tap,.458,.497,.538,.396),3.2,.708*press)
        s.fingers(-1,(.05,.116,.181,.168,.281),9.1,.48*(1.-ease(f,481,484)))
        idx=s.end('Index.03.R')
        thumb=s.end('Thumb.03.R')
        grip=(idx+thumb)*.5
        lock=ease(f,493,497)
        grip=grip.lerp(idx,lock)
        # Solve the approach first, then roll the hand around the pinch axis
        # so that the silhouette has a real knuckle arch over the amber point.
        slope,rake,twist,weight=rail(f,[
            (481,.38,-.14,.36,.44),(483,.711,-.021,.54,.597),
            (486,1.11,-.104,.703,.653),(489,1.297,-.173,.71,.67),
            (492,1.39,-.22,.86,.653),(494,.74,-.334,.661,.682),
            (496,.232,-.269,.396,1.),(498,.107,-.193,.288,1.),
            (501,.226,-.238,.291,1.),(506,.11,-.183,.24,1.),
            (510,.065,-.174,.255,1.),(512,.235,-.156,.381,.97),
            (514,.818,-.271,.476,.21),(515,.93,-.126,.536,.0)])
        direction=unit(right+up*slope+out*rake)
        delta=align(grip-w,direction)
        knuckle=(s.at('Index.01.R')+s.at('Middle.01.R'))*.5
        offset=planar(delta@(knuckle-w),direction)
        tn=planar(up*(1.-.43*twist)+out*twist,direction)
        phi=atan2(direction.dot(offset.cross(tn)),offset.dot(tn))
        # Avoid introducing roll discontinuities on the straight, open reach.
        phi=min(.888,max(-.888,phi))
        rotation=Quaternion(direction,phi*(.36+.64*lock))@delta
        rotation=Quaternion((1.,0.,0.,0.)).slerp(rotation,weight)
        target=case+q@V(.0,.001,.002)-up*.011+right*.001
        # Index pad just shy of the raised T. Track the back normal, not the lens.
        stop=case+q@V(-.0095,.0027,.0196-.0021*tap)
        target=target.lerp(stop,contact)
        target=target.lerp(grip,ease(f,512,515))
        goal=target-rotation@(grip-w)
        pole=elbow+up*(.014*press)+out*(.071*press)-right*.083
        s.ik(-1,False,goal,pole,1.,keep_tip=True)
        s.rotate('Hand.R',rotation@old)
        correction=limit(goal-s.at('Hand.R'),.057)
        if correction.length>.00001:
            s.move(correction)
            for sd in (-1,1):
                s.ik(sd,True,feet[sd],s.at('Shin'+suf(sd)),1.,keep_tip=True)
        if 497<=f<=512:
            report['index_offset_mm'][str(f)]=round(1000.*(s.end('Index.03.R')-stop).length,2)
    s.ik(1,False,l,el+right*(-.038*press)-up*(.011*press),1.,keep_tip=True)
    s.rotate('Hand.L',lq)
    s.fingers(1,(.203,.242,.242+.09*tap,.303,.231),7.15,.673*beat(f,482,487,512,516))
    if f in [481,484,488,490,493,496,500,506,512,515,518]:
        report['pressure'][str(f)]={'die':sample(c,light),'mask':sample(c,s.skull()),
                    'giant':sample(c,h.skull()),'hold':sample(c,s.at('Hand.L')),
                    'wrist':sample(c,s.at('Hand.R')),'finger':sample(c,s.end('Index.03.R')),
                    'mcp':sample(c,s.at('Index.01.R'))}

def posterior(sc,report):
    from anatomy_hulk import _basis,g,gate
    import numpy as np
    # Fold the lower edge of the trapezius over the shoulder blade. The die
    # socket and his bracing glove have relief keep-outs in the dorsal chart.
    for o in list(sc.objects):
        if o.type!='MESH' or o.library:continue
        me=o.data;kind=me.get('H2_organic_12','')
        if kind not in ('live:body','live:vasculature') or not me.shape_keys:continue
        v=_basis(me);x,y,z=v.T
        a=np.abs(x);r=np.sign(x)
        back=gate(y,.071,.187)*gate(z,1.765,1.912)*gate(z,2.423,2.327)
        keep=(1-g(x+.154,.049)*g(z-2.259,.044))*(1.-g(x-.305,.058)*g(z-2.311,.041))
        support=back*keep
        arc=z+.42*(a-.247)+.006*np.sin(a*26.)+.007*x
        ridge=g(a-.231,.208)*g(arc-2.263,.052)
        fold=g(a-.267,.173)*g(arc-2.202,.021)
        tendon=g(a-.087,.036)*g(z-2.231,.142)
        blade=g(a-.294,.133)*g(z-2.118-.367*(a-.29),.081)
        detail=np.sin(z*140.+a*46.+np.sin(a*40.))*ridge
        lat=g(a-.357,.132)*g(z-1.987-.63*(a-.339),.098)
        delt=g(a-.536,.135)*g(z-2.202,.117)
        turn=g(a-.338,.163)*g(z-2.156+.443*(a-.349),.015)
        skin=.00115*np.sin(67.*x+.621*np.cos(11.*z))*np.cos(69.*z+12.*x)
        dy=(.019*ridge-.012*fold+.011*tendon+.013*blade+.009*lat+.008*delt
              -.010*turn+.00129*detail-.009*g(a,.017)+skin)*support
        dz=(.012*ridge-.004*blade-.005*fold+.008*delt)*support
        dx=(.009*blade+.014*delt+.004*lat)*support*r
        flex=(.0039*ridge+.0132*blade+.009*delt+.0038*tendon)*support
        for tag,offset,dynamic in [
            ('Subscapular crease',np.stack((dx,dy,dz),axis=-1),False),
            ('Grip reaction',np.stack((r*.29*flex,flex,.83*flex),axis=-1),True)]:
            sk=o.shape_key_add(name='Catch  /  '+tag,from_mix=False)
            sk.data.foreach_set('co',np.ascontiguousarray(v+offset,dtype='f').ravel())
            sk.value=1.
            if dynamic:
                for f,w in [(472,.341),(474,.603),(478,.321),(480,.08),(481,.617),
                    (488,.306),(493,.137),(495,.258),(497,.853),(500,.533),(504,.319),
                    (506,.694),(508,.406),(510,.619),(513,.95),(516,.435),(519,.019)]:
                    sk.value=w;sk.keyframe_insert('value',frame=f)
        # Introduce local warm and cold tones, rather than tinting the specular.
        attr=me.attributes.get('H2 / dermis')
        if attr and attr.domain=='POINT':
            col=np.empty((len(v),4),dtype='f');attr.data.foreach_get('color',col.ravel())
            band=.062*np.cos(104*z+14*x)*np.sin(x*47)+.092*np.sin(21.*x+17.*z)
            tone=(.112*ridge-.386*fold-.245*turn+.059*detail+band)*back
            col[:,:3]*=(1.+tone)[:,None]
            attr.data.foreach_set('color',col.ravel())
        me.update()
        report['surface'].append([o.name,len(v)])
    for m in bpy.data.materials:
        if not B.tag(m.name).startswith('h2 / skin • live tissue'):continue
        bs=B.bsdf(m)
        if not bs:continue
        B.material_tint(m,(.821,.996,.616),'Moss • neck')
        # Vary oily ridges at two scales. Triple-scale normal stack is attached
        # to the metric bind coordinates, never the taking camera.
        g=m.node_tree;n=S.Nodes(g)
        chart=n.attr('H2 / rest m')
        warp=n.node('VectorMath','Along fibres');warp.operation='MULTIPLY'
        n.put(warp,0,chart);n.put(warp,1,(.54,1.9,2.31))
        bed=n.noise(warp.outputs[0],55.7,3.37,'Fascial grain')
        spots=n.noise(chart,344.,2.46,'Sebum beads')
        wet=n.smooth(n.add(spots,n.mul(.76,bed)),.71,1.099,.128,.561,'Brow of drop')
        n.put(bs,'Coat Weight',wet)
        n.put(bs,'Coat Roughness',n.smooth(spots,.265,.779,.271,.127,'Pore specular'))
        n.put(bs,'Roughness',n.smooth(bed,.294,.716,.563,.302,'Tension gloss'))
        for slot,w,dist,channel in [
             ('Normal',.514,.00184,bed),('Coat Normal',.653,.00093,spots)]:
            prior=bs.inputs[slot]
            b=n.node('Bump','Grip • '+slot)
            if prior.is_linked:n.put(b,'Normal',prior.links[0].from_socket)
            n.put(b,'Height',channel);n.put(b,'Distance',dist)
            n.put(b,'Strength',w);n.put(bs,slot,b.outputs[0])
        n.finish(next(q for q in g.nodes if q.type=='OUTPUT_MATERIAL'))

def gate(sc,col,report):
    # Oxidised shoes and embedded crumbs beside the little contact module.
    rng=Random(5276);U=rng.uniform
    A.mat('Catch - rubber','121113',.591,.157,'2b221b',(359.,528.,137.))
    A.mat('Catch - corrosion','593324',.475,.239,'251b16',(617.,391.,423.))
    A.mat('Catch - flake','2f2520',.243,.468)
    A.mat('Catch - mineral','61514a',.201,.412)
    Q=Quaternion(Z,radians(-21.6))
    b=A.Batch(col,'Catch • weathered heel',bevel=.001)
    origin=V(9.,0.,.0)
    b.box(origin+Q@V(-.088,-.06,.024),(.049,.046,.045),'Catch - rubber',Q.to_matrix())
    b.box(origin+Q@V(-.082,-.061,.041),(.052,.046,.009),'Catch - corrosion',Q.to_matrix())
    b.box(origin+Q@V(-.079,-.06,.044),(.049,.045,.006),'Catch - rubber',Q.to_matrix())
    span(b.finish(),456,471)
    b=A.Batch(col,'Catch • broken oxide',bevel=0.)
    for i in range(397):
        a=U(-.058,-.046);d=U(-.089,.122)
        k=origin+Q@V(a,d,.00006)
        r=min(.00341,.00029+rng.expovariate(1510.))
        B.fragment(b,k,r,U(.38,1.42)*r,rng.choice(['Catch - corrosion',
                         'Catch - corrosion','Catch - flake','Catch - mineral']),rng)
    for i in range(69):
        a=U(-.067,-.059);d=U(-.077,.107)
        m=origin+Q@V(a,d,.0194+U(-.0007,.0009))
        b.rod(m,m+Q@V(.0005,U(.0009,.0064),-.00064),
              U(.00019,.00058),'Catch - corrosion',6)
    span(b.finish(),456,471)
    for o in sc.objects:
        if o.type!='MESH' or o.data.library:continue
        lab=B.tag(o.name)
        if lab in {'filament %02d'%i for i in range(5)}:
            for k in o.data.vertices:
                k.co.x*=1.33;k.co.y*=1.33
            o.data.update()
        if lab.startswith('channel /'):
            for slot in o.material_slots:
                if slot.material and 'raised iron' in B.tag(slot.material.name):
                    slot.material=A.MAT['Catch - corrosion']
    for m in bpy.data.materials:
        name=B.tag(m.name)
        if 'iron-rich screed' in name:
            B.material_tint(m,(.779,.674,.579),'Old floor • burnt umber')
            bs=B.bsdf(m)
            if bs:
                bs.inputs['Specular IOR Level'].default_value=.168
                bs.inputs['Roughness'].default_value=.594
        if 'pearl silk' in name:B.material_tint(m,(1.02,1.12,1.186),'Strand • reflection')
    lamp(col,'Hip • thin cool edge',origin+V(.027,.219,.082),origin,.045,
            (.514,.821,1.),(.119,.016),(456,471),73.)

def lighting(sc,col,report):
    report['practicals']=B.power(sc,{'Sodium key':.776,'Window edge':1.07,'Traveller':.497,
        'Gate • sodium rake':.44,'Reverse • sun strip':.441,'West • bracelet snatch':.31,
        'West • cyan projector':.481,'Welder / theatre left':.361,'Cold rim / radiator':.39,
        'Hard light / east bank':.601,'Spill / exposed tungsten':.501,'Kicker / wet muscle':.663,
        'East • shoulder rim':.729,'West • sweat grazing strip':.398,'Contact • amber pulse':1.34})
    for k,v in [('B • recovery cone',.191),('B • recovery aureole',1.283),
                ('B • recovery spill',1.584)]:
        m=A.MAT.get(k)
        if m and m.node_tree:
            tree=m.node_tree
            n=tree.nodes.get('Emission Strength · local')
            if n:n.inputs[1].default_value*=v
            if k.endswith('cone'):
                n=tree.nodes.get('Density · local')
                if n:n.inputs[1].default_value*=.37
    for m in bpy.data.materials:
        name=B.tag(m.name)
        if name=='veiled slats' and B.bsdf(m):
            B.bsdf(m).inputs['Emission Strength'].default_value=2.978
        if name in ('veiled sky','clear sky'):
            for n in B.mat_nodes(m,'EMISSION'):
                n.inputs['Strength'].default_value*=1.18
    # On the reverse the light hits the far contour; the near half of
    # both performances is underexposed. Key the diffuse lobe only.
    for m in bpy.data.materials:
        name=B.tag(m.name)
        giant=name.startswith('h2 / skin • live tissue')
        if not giant and not name.startswith('r2 · s / '):continue
        bs=B.bsdf(m)
        if not bs or m.library:continue
        tree=m.node_tree;n=S.Nodes(tree);port=bs.inputs['Base Color']
        source=port.links[0].from_socket if port.is_linked else tuple(port.default_value)
        dark=(.102,.124,.131,1.) if giant else (.297,.309,.336,1.)
        fill=n.mix(1.,source,dark,'Silhouette • west bank','MULTIPLY')
        n.put(bs,'Base Color',fill)
        w=fill.node.inputs[0]
        for f,v in [(472,1.),(479,.984),(480,1.),(481,.284),(490,.133),(493,.123),
                    (496,.486),(506,.416),(512,.39),(516,.085),(519,.10)]:
            w.default_value=v;w.keyframe_insert(data_path='default_value',frame=f)
        fill.node.location=bs.location+Vector((-.223e3,423.))
    # Separate the shoulder crest from the cuff with a rectangular wet rim.
    # A second warm floor return catches the red glove only as it comes in.
    scene09=(481,519)
    lamp(col,'Louver • shoulder crest',(-1.247,12.815,3.112),(-.126,12.136,2.367),
         9.63,(.838,1.,.924),(.087,.961),scene09,69.,
         [(481,.76),(488,.88),(493,.94),(496,1.26),(506,1.08),(513,1.12),(515,.49),(519,.391)])
    lamp(col,'Louver • west strip',(-1.212,11.779,2.796),(-.235,12.059,2.365),
         2.98,(.704,.821,1.),(.252,.044),scene09,83.,
         [(481,.347),(488,.562),(493,.26),(496,.77),(502,.99),(515,.489)])
    lamp(col,'Scratch • varnish',(-.32,13.527,2.886),(-.08,12.202,2.32),
         4.1,(1.,.986,.792),(.364,.084),scene09,55.,
         [(481,.943),(488,1.16),(493,.57),(496,1.03),(500,.87),(509,1.054),
          (512,.51),(515,.33),(519,.09)])
    lamp(col,'Warm floor • glove',(-.411,11.295,2.393),(-.259,11.778,2.677),
         .891,(1.,.461,.332),(.273,.331),(481,493),83.,
         [(481,.04),(484,.56),(488,.989),(492,.215),(493,.046)])
    lamp(col,'Wet rim • behind visor',(-.608,10.703,2.969),(-.224,11.519,2.963),
         4.29,(.683,.803,.871),(.263,.087),(472,480),74.)
    # The shutter follows angular speed and speed of the pulling cable.
    aperture(sc,[(456,.343),(461,.42),(465,.34),(466,.537),(469,.458),
                 (471,.394),(472,.331),(475,.288),(477,.352),(478,.338),
                 (480,.358),(481,.498),(483,.349),(486,.297),(488,.473),
                 (491,.396),(493,.326),(495,.472),(496,.436),(497,.296),
                 (501,.331),(508,.382),(511,.43),(512,.613),(515,.56),(518,.39),(519,.281)])

def apply(scene,ctx):
    if ctx.get('take')!='Recovery':return {}
    report={'actors':[],'preserved':[],'surface':[],'pressure':{},'catch':{},
            'index_offset_mm':{},'practicals':{}}
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],
                 key=lambda t:t[0])
    cuts={f for f,x in marks};banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,456,519,cuts)
        return banks[o]
    cast=find_cast(scene,bank,report)
    ctrl=B.get(scene,'BEACON | CONTROL','EMPTY')
    if not ctrl or len(cast)!=2:raise ValueError(('Recovery / rigs and switch',report))
    lines=[o for o in scene.objects if B.tag(o.name) in ('filament 11','filament 12','filament 13')
                   and o.rotation_mode=='QUATERNION' and o.parent is None]
    for f in range(472,520):
        ob=next((o for a,o in reversed(marks) if a<=f),scene.camera)
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable:raise ValueError(('Physical camera not direct',ob.name))
        s=cast[0].pose(f);h=cast[1].pose(f)
        if f<481:receive(c,s,h,ctrl,bank,lines,report)
        else:shoulder(c,s,h,ctrl,bank,report)
        if s.dirty:s.write()
        if h.dirty:h.write()
    report['keys']=sum(t.commit() for t in banks.values())
    col=A.make_collection(scene,'09 • Catch / switch pressure')
    posterior(scene,report)
    gate(scene,col,report)
    lighting(scene,col,report)
    report['added']=len(col.objects)
    scene.frame_set(456)
    print('RESEAT',report['added'],'objects',report['surface'],
          'contact mm',report['index_offset_mm'],'witnesses',report['pressure'],flush=True)
    return report
