"""Native pickup / the pendulum. Perspective rails in the 480 x 201 story gate.
No image access. The grapple sockets drive web curves in the same FK bake."""
from math import pi,radians,sin,cos
import bpy
from mathutils import Vector,Quaternion
from movement import V,X,Y,Z,R,unit,ease,rail,beat,suf,align,limit
from air import axis_frame,focus
import loom,atrium as setkit

def hermite(f,knots):
    if f<=knots[0][0]:return knots[0][1:]
    if f>=knots[-1][0]:return knots[-1][1:]
    for i,(a,b) in enumerate(zip(knots,knots[1:])):
        if f<=b[0]:
            p=knots[max(i-1,0)];q=knots[min(i+2,len(knots)-1)]
            dt=b[0]-a[0];t=(f-a[0])/dt
            def part(j):
                dx=(b[j]-p[j])/(b[0]-p[0])*dt if (b[j]-a[j])*(a[j]-p[j])>=0 else 0.
                dy=(q[j]-a[j])/(q[0]-a[0])*dt if (q[j]-b[j])*(b[j]-a[j])>=0 else 0.
                return (1.-3*t*t+2*t**3)*a[j]+(3*t*t-2*t**3)*b[j]+dx*t*(1.-t)**2+dy*t*t*(t-1.)
            return tuple(part(j) for j in range(1,len(a)))
def ray(c,u,v,d):
    return c.p+c.q@V((u-240+480*c.sx)*d*c.width/(c.l*480),(100.25-v+480*c.sy)*d*c.width/(c.l*480),-d)
def hand(s,c,sd,offset,pole,direction,dorsal,amount=1.,fist=False):
    sh=s.at('UpperArm'+suf(sd))
    s.ik(sd,False,sh+c.q@V(*offset),sh+c.q@V(*pole),amount,rebuild=True)
    s.wrist(sd,c.q@V(*direction),c.q@V(*dorsal),amount)
    s.fingers(sd,(.81,.93,.94,.92,.72) if fist else (.061,.803,.916,.079,.185),8.5,amount)
def foot(s,c,sd,offset,knee,toe):
    hip=s.at('Pelvis')
    s.ik(sd,True,hip+c.q@V(*offset),hip+c.q@V(*knee),rebuild=True)
    i='Foot'+suf(sd)
    s.rotate(i,align(s.end(i)-s.at(i),c.q@V(*toe))@s.rot(i))

def near_pass(s,c,f,h):
    u,v,d,tilt,bend,az,bank,aim=hermite(f,[
        (1601,173,238,2.687,78,.53,24,7.25,-.294),
        (1603,195,283,2.33,83,.61,13,8.2,-.284),
        (1605,255,271,1.812,81,.43,-12,8.7,-.219),
        (1607,311,187,1.384,55,.36,-26,9.7,-.182),
        (1609,383,119,1.193,42,.23,-25,10.7,-.162),
        (1611,493,36,1.132,37,.116,18,11.35,-.131),
        (1613,561,-39,1.162,42,.068,48,12.7,-.082),
        (1616,817,-244,1.732,68,.128,108,14.42,.026)])
    # A pan up and clockwise, at the exit the horizon bisects the frame.
    t=ease(f,1601,1616)
    q=V(-.52+.154*t,-.84-.069*t,aim).to_track_quat('-Z','Y')@Quaternion(Z,radians(bank))
    c.write(V(.074+.247*t,-9.15-.363*t,41.36+2.367*t),q,29.35-1.24*t)
    focus(c,max(.54,d-.145),3.16)
    base=loom.subject(s,c,(u,v),d,tilt,az,bend,27.,.86)
    s.rotate('Head',base@R(-4.+19.*t,24.+4.8*t,6.-13.*t))
    gx,gy,gz,_=hermite(f,[(1601,110,145,2.21,.55),(1603,123,127,1.91,.2),(1605,139,92,1.51,.17),(1608,256,47,1.01,.08),(1610,371,53,.877,.09),(1614,588,-221,1.361,.24),(1616,739,-271,1.84,.44)])
    wrist=ray(c,gx,gy,gz)
    sh=s.at('UpperArm.R')
    s.ik(-1,False,wrist,sh+q@V(-.41,.042,.085),rebuild=True)
    s.wrist(-1,q@V(-.593,-.776,.07),q@V(-.43,.284,.91))
    s.fingers(-1,(.6,.86,.79,.6,.591),4.9)
    u1,v1,z1=hermite(f,[(1601,.18,-.44,-.16),(1603,.41,-.124,.055),(1605,.464,.421,.15),(1608,.386,.399,.295),(1613,.274,.4,-.387)])
    hand(s,c,1,(u1,v1,z1),(.24,-.163,-.066),(u1,v1,.131),(-.1,.281,.91),fist=True)
    for side in (-1,1):
        foot(s,c,side,(-.599-.164*side,-.532-.171*side,.093+.177*side),(-.34*side,-.43,.284*side),(-.391,-.73,.113))
    s.write()

def corner(s,c,f,h):
    # A 155-degree crane throw, tracing the actual piers, then the leading hand.
    u,v,d,ph,spin,shape=hermite(f,[
        (1661,311,115,11.92,141,-24,.14),(1665,287,99,10.85,138,-27,.11),(1668,307,92,7.22,127,-41,.07),
        (1671,332,111,5.045,115,-63,.09),(1673,305,114,3.79,94,-82,.17),(1675,218,79,3.326,49,-134,-.217),
        (1677,72,7,3.075,1,-193,-.089),(1680,17,-48,3.795,-8,-195,-.11),
        (1683,70,2,5.74,-7,-216,-.13),(1686,132,58,8.14,82,-256,.374),
        (1689,172,69,9.9,161,-285,.57),(1692,200,69,9.99,193,-343,.561),(1695,231,75,10.93,178,-384,-.113)])
    # Position and angle in front of the tower. The edge wipes out of shot
    # because the camera physically comes around the shallow projecting bay.
    az,elev,x,y,z,roll,mm=hermite(f,[
        (1661,-5.4,-.073,-7.7,-2.68,2.8,2.,38.4),(1665,-4.,-.157,-7.41,-2.814,2.967,2.56,39.87),
        (1670,1.2,-.299,-7.01,-3.267,3.538,3.,39.),
        (1674,25.,-.122,-5.024,-4.082,3.664,6.,38.1),
        (1678,68.,.009,-.52,-5.87,2.712,10.,35.),
        (1682,119.,.066,5.295,-6.43,1.508,4.1,34.9),
        (1685,138.7,.121,8.212,-6.103,1.024,-2.,38.79),
        (1690,152.45,.228,10.77,-5.38,.689,-7.66,40.1),
        (1695,153.,.248,11.284,-5.88,.618,-8.18,42.7)])
    a=radians(az)
    q=V(cos(a),sin(a),elev).to_track_quat('-Z','Y')@Quaternion(Z,radians(roll))
    t=ease(f,1678,1686);centre=h.at('Chest')
    c.write(V(x,y,z),q,mm)
    # Keep the chest low on screen as focus hands off from the swinging actor.
    if t:
        cx,cy=hermite(f,[(1678,542.,97.),(1681,347.,94.),(1684,247.,97.),(1688,284.,111.),(1695,322.,110.)])
        dH=(centre-c.p).dot(q@(-Z))
        goal=ray(c,cx,cy,dH)
        c.write(p=c.p+(centre-goal)*t)
    if f>1680:d=min(d,(centre-c.p).length*1.07)
    if f>=1692:
        # Far right sash of the recessed window.
        finalD=(.129-c.p.y)/max(.02,(ray(c,u,v,1.)-c.p).y)
        d+=(max(4.,finalD)-d)*ease(f,1692,1695)
    if 1669<f<1693:
        vy=(ray(c,u,v,1.)-c.p).y
        if vy>0:d=min(d,max(2.53,(-.47-c.p.y)/vy))
    focus(c,d,max(2.5,3.037+7.*ease(f,1682,1695)))
    base=loom.subject(s,c,(u,v),d,ph,spin,shape,47.,.95,h.at('Chest'))
    press=beat(f,1664,1669,1672,1676)
    tip=beat(f,1676,1681,1688,1694)
    n=s.at('UpperArm.R')
    arm=unit(centre-n).lerp(q@V(-.387,-.199,-.347),press*.864)
    arm=arm.lerp(q@V(.54,-.301,-.158),tip*.872)
    s.ik(-1,False,n+unit(arm)*.598,n+q@V(-.091,-.43,.21),rebuild=True)
    s.wrist(-1,arm,q@V(.097,.85,.203))
    if f<1676:
        hand(s,c,1,(-.226,.506,-.102),(.223,.459,.156),(-.733,.765,.074),(.31,.049,.934),fist=True)
        openleg=ease(f,1662,1670)
        foot(s,c,-1,(.66,-.218-.073*openleg,.014),(.472,-.333,.329),(.526,.016,.05))
        foot(s,c,1,(.397+.253*openleg,.068-.146*openleg,-.162),(.337,-.371,-.181),(.48,.113,.184))
    else:
        x1,y1,z1=hermite(f,[(1676,.381,.284,-.418),(1680,-.021,.286,-.361),(1684,.201,-.238,.322),(1688,.212,.083,.184),(1691,.513,.171,.069),(1695,.877,.016,-.011)])
        for sd in (-1,1):
            foot(s,c,sd,(x1,y1+sd*.12,z1*sd),(.407,.149*sd,.271*sd),(.29,.033,.2*sd))
        hand(s,c,1,(.248,.184,.223),(-.15,.42,.1),(.207,.059,-.417),(.035,.166,.539))
    s.write()

def reverse(s,c,f,h):
    # Preserve momentum through the tuck. Keep the right arm coupled to the knot.
    u,v,d,ph,spin,inc,cx,cy,dep=hermite(f,[
        (1874,165,220,8.753,107,96,-.1,237,40,9.64),
        (1877,165,149,7.23,89,155,-.079,245,39,9.77),
        (1880,141,124,5.51,99,108,.12,263,46,10.322),
        (1883,115,171,3.84,87,115,.24,283,52,11.602),
        (1885,127,185,3.204,121,110,.177,294,66,11.71),
        (1888,157,150,2.989,222,10,.165,290,70,11.184),
        (1890,193,119,3.46,218,5,.023,282,84,10.062),
        (1892,225,94,4.853,200,-15,-.411,282,97,9.731),
        (1894,251,66,6.927,166,-34,-.627,281,94,9.676)])
    aim=h.at('Chest');t=ease(f,1876,1885)
    c.aim(aim,V(.041,.99,.552+.13*t),dep,33.4,cx*2.,cy*2.,-3.12+4.7*t)
    focus(c,d,7.35+9.*ease(f,1887,1894))
    base=loom.subject(s,c,(u,v),d,ph,spin,inc,58.,1.,aim)
    sh=s.at('UpperArm.R')
    weight=ease(f,1884,1889)
    d1=unit(aim-sh).lerp(c.q@V(.512,-.04,-.219),beat(f,1876,1880,1884,1887)*.74).lerp(c.q@V(.321,-.346,.015),weight*.98)
    s.ik(-1,False,sh+unit(d1)*.561,sh+c.q@V(-.114,-.315,.321),rebuild=True)
    s.wrist(-1,d1,c.q@V(.138,.911,.154))
    ox,oy,oz=hermite(f,[(1874,.341,.379,.092),(1877,-.278,.453,-.047),(1881,.096,.419,.051),(1884,-.068,.224,-.019),(1888,-.491,.211,-.037),(1894,-.601,.034,.056)])
    hand(s,c,1,(ox,oy,oz),(-.322,.343,.197),(.168,.316,-.161),(-.15,.011,1.),fist=True)
    for sd in (-1,1):
        x,y,z=hermite(f,[(1874,-.167*sd,-.692,.067*sd),(1877,.165+sd*.258,-.183,.121*sd),
            (1880,.405,.12*sd-.317,.259*sd),(1884,.315,.167*sd-.029,.157*sd),(1886,.517,.257+.134*sd,.164*sd),
            (1888,.492+.121*sd,.433-.193*sd,.005),(1891,.512+.095*sd,.36-.098*sd,-.469),
            (1894,.35+.046*sd,.081-.119*sd,-.702)])
        w=ease(f,1884,1889)
        foot(s,c,sd,(x,y,z),(.443,.113+.182*sd,.181*sd),(.479,.126+.281*w,-.112))
    s.write()

def pier(s):
    A=setkit
    A.mat('Cut stone • noon','a39482',.574,.06,other='656b70',grain=(18.,16.,43.))
    A.mat('Cut stone • groove','4d4a43',.736,.08,other='938675',grain=(45.,33.,5.))
    A.mat('Cut stone • cap','b7ac9e',.652,.047,other='9e9685',grain=(82.,64.,13.))
    b=A.Batch(s.collection,'Proscenium   /   upper return',bevel=.0057)
    for j in range(-10,14):
        zz=j*.77+.282;h=.764
        b.box((-4.49,-1.286,zz),(1.152,2.997,h),'Cut stone • noon')
        for x in (-4.979,-4.038):b.box((x,-2.786,zz),(.047,.041,h),'Cut stone • groove')
        for y in (-2.646,-2.572,-1.986,-1.887):
            b.box((-5.078,y,zz),(.039,.078,h),'Cut stone • cap')
    ob=b.finish();loom.expose(ob,1661,1695)
def apply(scene,ctx):
    if ctx['take']!='Lattice':return {}
    import knot,office,timerface,metro
    orig=loom.race,loom.against_wall,loom.interior,loom.gloves,loom.die
    def race(sp,c,f,k,h):
        if k==29:return near_pass(sp,c,f,h)
        if k==31:return corner(sp,c,f,h)
        if k==37:return reverse(sp,c,f,h)
        return office.race(sp,c,f,k,h)
    def stone(f,k,c,h,r):return (knot.against_wall if k in (32,34,35) else orig[1])(f,k,c,h,r)
    try:
        loom.race=race;loom.against_wall=stone;loom.interior=office.interior
        loom.gloves=timerface.gloves;loom.die=timerface.die
        r=loom.apply(scene,ctx)
    finally:loom.race,loom.against_wall,loom.interior,loom.gloves,loom.die=orig
    r['skyline']=metro.apply(scene,ctx)
    r['details']=knot.finish(scene,r)
    pier(scene)
    dress(scene,r)
    scene.frame_set(1601)
    return r

def dress(s,r):
    from movement import Tracks
    from random import Random
    from bpy_extras.object_utils import world_to_camera_view
    # Mechanical latch retracted during the wrap. Retain the individual POV hand pass.
    marks={m.frame for m in s.timeline_markers if m.camera}
    ctrl=next((o for o in s.objects if o.name.startswith('GX | CONTROL')),None)
    if ctrl:
        keys=Tracks(ctrl,1601,1894,marks)
        for f in (*range(1601,1696),*range(1845,1895)):
            for key,v in (('deploy',.126),('jaw',.518),('grip',.076),('charge',.004),('panel',.27)):
                if key in ctrl:keys.push('["'+key+'"]',f,(v,),(float(ctrl[key]),))
            keys.push('scale',f,(.829,.857,.878),ctrl.scale)
            keys.push('location',f,(-.083,0.,.004),ctrl.location)
        r['retracted']=keys.commit()
    strip=next((o for o in s.objects if o.name.startswith('Silver') and 'Ceiling strip' in o.name),None)
    if strip:
        light=strip.data;base=light.energy
        for f,g in [(1601,.5),(1616,.5),(1617,.21),(1660,.21),(1661,.52),(1718,.52),(1719,.79),(1790,.79),(1791,.52),(1844,.52),(1845,.71),(1873,.71),(1874,.5),(1894,.5)]:
            light.energy=base*g;light.keyframe_insert('energy',frame=f)
        if light.animation_data and light.animation_data.action:
            for c in light.animation_data.action.fcurves:
                if c.data_path=='energy':
                    for pt in c.keyframe_points:pt.interpolation='CONSTANT'
    # A new projecting crown. The edge is in world space in front of the damaged bay.
    rr=Random(1624);u=rr.uniform;A=setkit
    A.mat('Specular • lead','678284',.22,.64,other='354854',grain=(14.,23.,2.),em=.154)
    A.mat('Specular • sky','bacdd5',.167,.719,em=.723)
    A.mat('Specular • slit','313740',.19,.53,em=.098)
    s.frame_set(1877);bpy.context.view_layer.update()
    c=s.camera;mat=c.matrix_world;eye=mat.translation
    # Locate the sash by ray/plane intersection then integrate gravity in metres.
    E=c.data.view_frame(scene=s)
    def cross(u,v,y):
        l=E[3].lerp(E[0],u/480);m=E[2].lerp(E[1],u/480)
        v=mat.to_quaternion()@l.lerp(m,v/201)
        if abs(v.y)<1e-4:raise ValueError('parallel')
        return eye+v*((y-eye.y)/v.y)
    centre=cross(158,163,-.151)
    r['ejection_point']=list(centre)
    # Fractured sash outlining the vent. No primitive centered on the lens.
    b=A.Batch(s.collection,'Western bay • blast trim',bevel=.003)
    for dir in [-1,1]:
        x=centre.x+.756*dir
        b.box((x,-.146,centre.z),(.052,.057,2.389),'Specular • lead')
        for j in range(6):
            y=centre.z-1.14+.422*j
            w=u(.075,.611)
            b.box((x-dir*.5*w,-.162,y),(w,.062,.022),'Specular • lead',(0.,u(-.132,.127),u(-.192,.075)))
    loom.expose(b.finish(),1874,1894)
    for j in range(61):
        w=u(.018,.18);h=w*u(.45,1.635);t=u(.003,.008)
        b=A.Batch(s.collection,'Split lite • %02d'%j)
        key=rr.choice(('Specular • lead','Specular • lead','Specular • slit','Specular • sky'))
        v=((-w/2,0,h/2),(.371*w,t,.38*h),(.537*w,0,-.355*h),(-w/2,-.1*t,-.55*h))
        i=b.push(v);b.poly((i,i+1,i+2,i+3),key);o=b.finish()
        birth=1875+rr.randrange(4);loom.expose(o,birth,1894)
        p=centre+V(u(-.501,.491),-.09,u(-.756,.643))
        vel=V(u(-2.44,2.38),-u(1.49,4.13),u(-1.42,2.56))
        rates=V(u(-7.3,7.52),u(-6.41,6.77),u(-9.54,9.71))
        for f in [birth-1,birth,birth+3,birth+6,birth+9,birth+13,birth+16,1895]:
            dt=(f-birth)*1001/24000
            o.location=p+vel*dt+V(0.,0.,-4.905*dt*dt)
            o.rotation_euler=tuple(rates*dt)
            o.keyframe_insert("location",frame=f);o.keyframe_insert("rotation_euler",frame=f)
    for m in list(bpy.data.materials):
        if not m.node_tree:continue
        if m.name.startswith('GX ') and ('ionized air' in m.name or 'hot fleck' in m.name):
            g=m.node_tree
            for terminal in list(g.nodes):
                if terminal.type!='OUTPUT_MATERIAL' or not terminal.inputs['Surface'].is_linked:continue
                src=terminal.inputs['Surface'].links[0].from_socket
                null=g.nodes.new('ShaderNodeBsdfTransparent');sw=g.nodes.new('ShaderNodeMixShader')
                sw.inputs[0].default_value=.004
                g.links.new(null.outputs[0],sw.inputs[1]);g.links.new(src,sw.inputs[2]);g.links.new(sw.outputs[0],terminal.inputs['Surface'])
    s.frame_set(1601)
