"""Tall Wall – second-unit climb, loss of purchase and long fall (Blender 4.5).
Additional native FK, relative muscle shapes, layered stone and moving volumes.
Run on the local Collapse take after rupture. No media or scene handlers.
"""
from math import sin, cos, radians, sqrt
from random import Random
import numpy as np
import bpy
from mathutils import Vector as V
import atrium as A
import movement as M
import anatomy_hulk as H
import anatomy_spider as S
import rupture as R

X,Y,Z=M.X,M.Y,M.Z
ease,beat,rail=M.ease,M.beat,M.rail
name=S.label
TAG='Tall Wall / 4.4'
rng=Random(4037)


def lens(c,f,j):
    """Dolly across the line, holding a physical focus mark during each move.
    Pan with the hips at the point of release; keep the distant fall in the clear."""
    if j==42:
        focus=V((.13,-.85,2.196))
        drift=V((-.027,.236,.009))
        dx,dy,l=rail(f,[(2028,5,1,1.018),(2036,-2,0,1.012),(2043,6,1,1.023),
                         (2049,3,2,1.024),(2056,-3,-2,1.007),(2066,4,-1,1.019)])
        c.ob.data.dof.aperture_fstop=6.24
    elif j==43:
        focus=V((.12,-.84,1.52))
        leave=ease(f,2109,2122)
        drift=V((.18,-.727+.59*leave,.073))
        dx,dy,l=rail(f,[(2067,9,1,.981),(2076,10,1,.974),(2091,4,1,.954),
                         (2106,3,1,.939),(2110,8,0,.954),(2113,15,-1,.969),
                         (2116,26,1,.979),(2118,37,1,.994),(2121,66,1,1.006),(2123,82,4,1.)])
    else:
        focus=V((0.,0.,0.))
        drift=M.O
        dx,dy,l=rail(f,[(2124,29,-1,1.012),(2133,26,-1,1.013),(2141,21,-1,1.013),
                         (2154,14,0,1.011),(2171,10,1,1.),(2187,8,1,.993)])
    if drift.length>0:
        v=focus-c.p
        c.write(p=c.p+drift,q=M.align(v,v-drift)@c.q)
    c.write(l=c.l*l)
    c.sx-=dx/480.;c.sy+=dy/480.
    c.d.push('shift_x',f,(c.sx,),(c.ob.data.shift_x,))
    c.d.push('shift_y',f,(c.sy,),(c.ob.data.shift_y,))


def follow(c,point,x,y,cap):
    mark=c.uv(point)
    if mark is None:return M.O.copy()
    return M.limit(c.back(2.*x-mark.x,2.*y-mark.y,mark.z),cap)


def grip(p,sd,eff,slip,w):
    """Replant against the outer face. Use actual joint lengths, including the
    distal phalanges, to find the clearance of the four loaded fingertips."""
    n=M.suf(sd)
    near=sd<0
    keys=[b for b in p.r.rest if b.endswith(n) and b.startswith(
          ('UpperArm','Forearm','Hand','Index.','Middle.','Ring.','Little.','Thumb.'))]
    rest={b:p.local(b).copy() for b in keys}
    if near:
        pos=V((.811,-.306,1.993-.032*slip))
        axis=V((.947,.168,.265))
        out=V((.088,-.993,.121))
        curls=(.296+.084*eff,.343+.083*eff,.387+.079*eff,.418+.069*eff,.509)
        pole=V((1.174,-.881+.057*eff,1.616-.136*eff))
    else:
        pos=V((-.682,-.287,2.301-.026*slip))
        axis=V((-.351,.179,.932))
        out=V((-.196,-.982,.087))
        curls=(.358,.387,.434,.472,.425)
        pole=V((-1.253,-.738,1.758))
    fingers=[d for d in ('Index','Middle','Ring','Little')
             if d+'.03'+n in p.r.rest and d+'.01'+n in p.r.rest]
    def reach():
        p.ik(sd,False,pos,pole,rebuild=True)
        p.wrist(sd,axis,out)
        p.fingers(sd,curls,2.84 if near else 3.16)
        return [p.end(d+'.03'+n).y for d in fingers]
    # The mean pressure plane, not just the longest digit, sets the wrist.
    # Roll each knuckle separately onto the local fracture without changing
    # segment lengths. A few millimetres of purchase seat each fingertip.
    levels=(-.112,-.116,-.12,-.118) if near else (-.094,-.103,-.102,-.1)
    tips=reach()
    pos.y=A.clamp(pos.y+(sum(levels[:len(tips)])-sum(tips))/max(1,len(tips)),-.321,-.251)
    reach()
    for digit,y in zip(fingers,levels):
        root=digit+'.01'+n
        base=p.at(root)
        ray=p.end(digit+'.03'+n)-base
        depth=A.clamp(y-base.y,-.995*ray.length,.995*ray.length)
        lateral=M.planar(ray,Y)*sqrt(max(0.,ray.length_squared-depth**2))
        turn=M.align(ray,lateral+Y*depth)
        p.rotate(root,turn@p.rot(root),min(1.,.342/max(.001,turn.angle)))
    contact=max((p.end(d+'.03'+n).y for d in fingers),default=-.134)
    if w<1.:
        after={b:p.local(b).copy() for b in keys}
        for b in keys:p.setq(b,rest[b].slerp(after[b],w))
    return round(float(contact),4)


def load_bearer(f,j,c,h,w):
    """Counter-rotate the rib cage and the skull. Shoulder advances before
    the chin while both hands are planted, not after the stone has gone."""
    close=j==42
    effort,turn,nod,tilt=rail(f,[
        (2028,.52,147.,14.,-4.),(2032,.79,143.,1.,-5.),(2036,.92,146.,-6.,1.),
        (2041,.37,153.,6.,3.),(2046,.64,164.,15.,-5.),(2050,.77,166.,18.,-9.),
        (2053,.86,149.,2.,-4.),(2056,1.,137.,-38.,-6.),(2060,.82,152.,-24.,-2.),
        (2064,.37,153.,9.,1.),(2067,.56,143.,14.,2.),(2075,.91,138.,11.,-6.),
        (2085,.74,163.,16.,2.),(2092,.49,121.,5.,6.),(2104,.86,147.,13.,-2.),
        (2111,1.,114.,-27.,-7.)])
    slip=beat(f,2102,2109,2112,2117)
    if close:
        tx,ty,twist=rail(f,[(2028,262,68,-18),(2031,225,61,-15),(2036,206,54,-9),
            (2042,257,60,-11),(2049,264,87,-14),(2055,182,59,-6),
            (2060,185,57,-8),(2065,260,64,-16)])
        # Keep a clear span from the near deltoid to the palm. Bow the
        # neck forward before the loaded head turn, rather than translating
        # the whole torso up whenever the silhouette of the chin rises.
        ax,ay=rail(f,[(2028,204,121),(2031,179,113),(2036,172,116),
              (2042,210,126),(2049,226,143),(2053,179,131),(2056,166,133),
              (2060,174,131),(2065,211,123)])
        h.rotate('Chest',M.R(twist*.76,0.,-1.3)@h.rot('Chest'),w)
        h.rotate('Neck',M.R(0.,-9.,0.)@h.rot('Neck'),w)
        h.rotate('Head',M.R(turn,nod+3.,tilt),w*.747)
        skull=follow(c,h.skull(),tx,ty+4.,.131)
        socket=follow(c,h.at('UpperArm.R'),ax,ay,.164)
        h.move((skull*.452+socket*.527+V((.051,-.019,.014)))*w)
    else:
        rise=rail(f,[(2067,.116),(2076,.181),(2084,.092),(2092,.073),
                     (2098,.013),(2105,-.037),(2111,.021)])[0]
        h.move(V((-.046,.088-.193*slip,rise))*w)
        h.rotate('Spine',M.R(-4.7,4.3,1.6)@h.rot('Spine'),w)
        h.rotate('Chest',M.R(-8.5,3.8,-1.9)@h.rot('Chest'),w)
        h.rotate('Head',M.R(turn,nod,tilt),.754*w)
    # Limit backward slippage when both sockets have reached full extension.
    # The chest may settle but must never pull an entire hand off the wall.
    for sd,lock in [(-1,(.811,-.298,1.993)),(1,(-.682,-.291,2.301))]:
        a,b,d=M.chain(sd,False)
        length=(h.at(a)-h.at(b)).length+(h.at(b)-h.at(d)).length
        v=V(lock)-h.at(a)
        h.move(M.unit(v)*A.clamp(v.length-length+.014,0.,.159)*w)
    for sd in (-1,1):
        front=sd<0
        release=beat(f,2076,2081,2087,2099) if not front else 0.
        step=V((.749,-.364,.808)) if front else V((-.332,-.283,.326))
        step+=V((-.18,-.48,-.18))*release
        pole=h.at('Thigh'+M.suf(sd))+V((.712 if front else -.741,1.547,.79 if front else -.187))
        h.ik(sd,True,step,pole,.932*w,rebuild=True,keep_tip=True)
        foot='Foot'+M.suf(sd)
        direction=V((.079 if front else -.072,.653-.36*release,-.792))
        h.rotate(foot,M.align(h.end(foot)-h.at(foot),direction)@h.rot(foot),.782*w)
    return [grip(h,sd,effort,slip,w) for sd in (-1,1)]


def rider(f,j,c,s,h,old,w):
    """Trade weight between the soles. The right leg wraps the *near* flank:
    in the rotated carrier's bind frame this corresponds to negative X."""
    close=j==42
    slap=beat(f,2036,2042,2049,2054)
    pull=beat(f,2050,2055,2059,2064)
    brace=beat(f,2042,2049,2051,2055)+beat(f,2055,2064,2069,2079)
    recoil=beat(f,2074,2080,2086,2094)
    if close:
        u,v,gx,gy,bend,look=rail(f,[
            (2028,182,47,131,74,12,23),(2031,148,46,103,79,4,30),
            (2036,104,34,100,96,-7,23),(2042,153,49,138,96,3,25),
            (2049,161,53,154,92,6,34),(2055,140,61,86,78,13,29),
            (2060,125,28,93,87,1,15),(2065,173,27,150,70,3,22)])
        s.rotate('Chest',M.R(0,-bend*.76,2.1)@s.rot('Chest'),w)
        s.rotate('Head',M.R(147.-12.*pull,look,2.4-7.*pull),w*.758)
        adjust=follow(c,s.skull(),u,v,.151)
        s.move((adjust*.84+V((.072+.037*brace,.014,-.006)))*w)
    else:
        tuck=beat(f,2067,2076,2083,2093)+beat(f,2089,2096,2108,2113)
        s.move((M.limit(h.at('Chest')-old,.203)*.731+
              V((-.177-.068*tuck,.054+.068*tuck,-.095-.127*tuck)))*w)
        s.rotate('Chest',M.R(-7.,-8.*tuck,-3.)@s.rot('Chest'),w)
        s.rotate('Head',M.R(132.-9.*recoil,23.-27.*recoil,-5.),w*.711)
    for sd in (-1,1):
        near=sd<0
        n=M.suf(sd)
        hip=s.at('Thigh'+n)
        # One foot swings out between contacts. The other stays hooked.
        if near:
            if close:
                height=rail(f,[(2028,1.431),(2034,1.403),(2041,1.411),(2046,1.703),
                               (2049,1.791),(2055,1.424),(2060,1.508),(2065,1.799)])[0]
            else:height=1.758-.071*recoil
            anchor=R.bind_landmark(h,'Spine',(-.36,.327,height))
            anchor+=V((.021,-.052,-.016))
            pole=hip+V((.637,.092+.208*brace,.377+.456*brace))
        else:
            anchor=R.bind_landmark(h,'Spine',(.288,.31,1.913-.236*brace))
            pole=hip+V((-.594,.384,.21))
        s.ik(sd,True,anchor,pole,w,rebuild=True,keep_tip=True)
        axis=s.end('Foot'+n)-s.at('Foot'+n)
        goal=V((-.17 if near else .15,.902,-.113 if near else -.486))
        s.rotate('Foot'+n,M.align(axis,goal)@s.rot('Foot'+n),w*.971)
    # Far hand rides the trapezius; loaded wrist and its entire GX socket
    # follow the new arm solve. No changes to the mechanism's drive train.
    shoulder=R.bind_landmark(h,'Chest',(.217,.233,2.289))
    hand=shoulder+V((-.011,-.084,.074))
    pole=s.at('UpperArm.L')+V((-.352,.015,-.193))
    s.ik(1,False,hand,pole,w,rebuild=True)
    s.wrist(1,V((.058,.683,-.727)),V((-.13,-.673,.771)),w)
    if close:
        hand=s.at('Hand.R').copy()
        hand+=follow(c,hand,gx-8.,gy+1.,.327)*.899
        hand+=X*(.204-.036*slap)
        pole=s.at('UpperArm.R')+V((.535,-.381,-.171+.262*pull+.134*(1.-slap)))
        s.ik(-1,False,hand,pole,.972*w,rebuild=True)
        s.wrist(-1,c.q@V((.751+.157*slap,-.205-.193*pull,.422-.298*slap)),
                c.q@V((-.294,.702,.66)),.871*w)
    else:
        hand=R.bind_landmark(h,'Chest',(-.167,.276,2.304))+V((.035,-.098,.057))
        s.ik(-1,False,hand,s.at('UpperArm.R')+V((.413,-.211,-.248)),w,rebuild=True)
        s.wrist(-1,V((-.138,.697,-.714)),V((.619,-.524,.332)),w*.917)


def load_lines(col,book,lo,hi,rep):
    """Re-tension the physical strands on their existing attachment tracks.
    Keep the animated far-end trajectories, including the release of the sill."""
    changed=0
    for ob in col.objects:
        if ob.type!='CURVE' or not name(ob.name).startswith('tension / '):continue
        try:i=int(ob.name.rsplit('–',1)[1].split('.')[0])
        except (ValueError,IndexError):continue
        if i not in range(21):continue
        cr=ob.data
        if len(cr.splines)!=1 or cr.splines[0].type!='POLY':continue
        pts=cr.splines[0].points
        bank=M.Tracks(cr,lo,hi,set())
        if not bank.ok or len(pts)<2:continue
        paths=[p.path_from_id('co') for p in pts]
        cr.bevel_depth*=.759 if lo==2028 else 1.269
        kind=('hand','back','ankle','hip','spine','spine','ankle')[i//3]
        for f,(start,end) in book.items():
            drift=end[kind]-start[kind]
            if kind=='spine':
                # Lay a cable below the near elbow rather than across both faces.
                drift+=V((.236,-.055,-.181 if i<15 else -.112))*(1.-ease(f,2108,2115))
            for a,p in enumerate(pts):
                u=a/(len(pts)-1)
                data=bank.read(paths[a],f,p.co)
                pos=V(data[:3])+drift*(1.-u)
                bank.push(paths[a],f,(*pos,data[3]),p.co)
        changed+=bank.commit()
    rep['web_keys']+=changed


def performance(sc,sets,cams,rep):
    banks={};cuts={2028,2067,2124}
    def bank(o):
        if o not in banks:banks[o]=M.Tracks(o,2028,2187,cuts)
        return banks[o]
    cast=M.find_cast(sc,bank,rep)
    if 0 not in cast or 1 not in cast:
        rep['preserved'].append('No independent FK pair')
        return
    for j,a,b in [(42,2028,2066),(43,2067,2123),(44,2124,2187)]:
        camera=cams[j]
        book={}
        for f in range(a,b+1):
            c=M.Camera(camera,bank(camera),bank(camera.data),f)
            if not c.usable:continue
            lens(c,f,j)
            s,h=cast[0].pose(f),cast[1].pose(f)
            old=R.carrier(h)
            chest=h.at('Chest')
            w=1.-ease(f,2108,2115)
            gap=[]
            if w>0:
                gap=load_bearer(f,j,c,h,w)
                rider(f,j,c,s,h,chest,w)
            if j==42:
                d=c.uv(h.skull()).z*.47+c.uv(s.skull()).z*.32+c.uv(h.at('Hand.R')).z*.21
                c.d.push('dof.focus_distance',f,(d-.055,),(camera.data.dof.focus_distance,))
            if j==43 and f>=2110:
                # Separate into opposing arcs once the feet are clear.
                t=ease(f,2110,2121)
                h.move(V((-.028,.268,-.036))*t)
                s.move(V((.023,.194,-.178))*t)
            if j==44:
                s.move(V((-.017,-.267-1.151*ease(f,2127,2151),1.173-.58*ease(f,2146,2178))))
                # Leave the building at a shallow angle. The far arm leads
                # the spin and the knees close against the torso on the roll.
                h.move(V((0.,-.214-1.598*ease(f,2125,2154),.221)))
            if j!=44:book[f]=(old,R.carrier(h))
            if f in (2028,2036,2042,2049,2055,2065,2070,2090,2100,2110,2116,2121,2127,2163):
                def point(p):
                    q=c.uv(p)
                    return [round(q.x*.5,2),round(q.y*.5,2),round(q.z,3)] if q else None
                rep['marks'].append([f,point(h.skull()),point(h.at('UpperArm.R')),
                    point(h.at('Forearm.R')),point(h.at('Hand.R')),point(s.skull()),
                    point(s.at('Hand.R')),point(s.at('Foot.R')),gap])
            for p in (h,s):
                if p.dirty:p.write()
        if book:load_lines(sets[j],book,a,b,rep)
    rep['fk_lens_keys']=sum(t.commit() for t in banks.values())


# ───── Attach all new relief to the A-rest. No independent floating tendons. ─────
def field_body(v):
    x,y,z=v.T
    a,s=np.abs(x),np.sign(x)
    G,HN=H.g,H.gate
    # Axial and perpendicular coordinates of humerus and radius/ulna.
    u=.7547096*(a-.456)-.656059*(z-2.226)
    r=.656059*(a-.456)+.7547096*(z-2.226)
    t=.642788*(a-.87109)-.766044*(z-1.86517)
    b=.766044*(a-.87109)+.642788*(z-1.86517)
    d=-y-.020
    radius=np.maximum(.073,np.hypot(d,r))
    fore_rad=np.maximum(.061,np.hypot(d,b))
    angle=np.arctan2(r,d)
    phi=np.arctan2(b,d)
    arm=HN(a,.302,.509)*HN(u,-.251,-.079)*HN(u,.598,.478)
    fore=HN(t,-.044,.091)*HN(t,.444,.353)*HN(a,.68,.887)
    # Independent deltoid heads, lat insertion, compressed axillary fold.
    crest=G(u-.063,.177)
    side=HN(r,-.064,.123)
    cap=crest*(.56+.44*side)
    low=G(u-.335,.143)
    ant=HN(d,-.021,.13)
    post=HN(d,.016,-.111)
    acro=G(u+.011,.139)*HN(r,.038,.176)
    midline=u-.193-.043*np.cos(angle*2.+.394)-.006*np.sin(5.*angle)
    cleft=G(midline,.022)
    split=G(r-.102+.284*(u-.327),.021)*G(u-.335,.157)
    high=G(r-.143+.136*(u-.263),.039)*low
    striae=(np.cos(12.*angle-.73+3.4*u)*.54+np.sin(17.*angle+8.*u)*.46)
    deltoid=arm*(.0131*cap+.006*acro+.0034*crest*striae-.0087*cleft)
    muscle=arm*(low*(.0042+.0031*ant+.0054*post)-.0081*split+.006*high)
    # Brachioradialis and long digital extensors. Angular grooves wrap the
    # forearm; they narrow and converge before the original rigid wrist.
    helix=phi-.86*t+.056*np.sin(17.*t+.7*s)
    bundle=.42*np.cos(6.*helix)+.36*np.sin(9.*helix+.26*s)+.22*np.cos(13.*helix+.3*s)
    radial=G(t-.158,.155)
    ext=fore*(.0043+.0076*radial+.0089*bundle+.0056*G(np.sin(helix-.88),.27)*radial)
    # Shallow branching veins: variable width with a trough to either side.
    # Cosine distance makes this continuous across the polar seam.
    veins=np.zeros_like(x)
    channel=np.zeros_like(x)
    for number in range(6):
        seed=.323+number*1.037
        root=seed+.221*np.sin(t*12.2+number)+.063*np.sin(43.*t+seed)+.027*np.cos(86.*t+seed*s)
        centre=root+.41*t+.147*s
        for branch in range(2):
            cc=centre if branch==0 else centre+(t-.207)*(-3.81 if number%2 else 3.61)
            fall=fore*G(t-(.186+.031*np.sin(seed)),.231)
            if branch:fall=fall*HN(t,.129,.206)*HN(t,.387,.296)*.657
            width=(.0126 if not branch else .0088)*(1.+.175*np.sin(t*56.+seed))
            off=2.*np.sin((phi-cc)*.5)*fore_rad
            veins+=fall*G(off,width)
            channel+=fall*G(off,width*2.02)
        arm_centre=seed-.742*u+.214*np.sin(u*10.1+seed)+.061*np.sin(40.9*u+.44*number)
        off=2.*np.sin(.5*(angle-arm_centre))*radius
        fall=arm*G(u-.307,.241)
        veins+=fall*G(off,.0124)
        channel+=fall*G(off,.0219)
    rise=(.0077*veins-.00225*channel)
    dr=deltoid+muscle+rise*arm
    db=ext+rise*fore
    # The trapezius runs up into the neck; do not widen the neck opening.
    trap=H.ellipse(a,z,.252,2.277,.206,.094,-.343)*HN(y,-.082,.135)
    back=H.ellipse(a,z,.289,2.094,.186,.211,.266)*HN(y,.052,.201)
    ax=H.ellipse(a,z,.369,1.963,.067,.178,.61)*HN(y,-.042,.061)
    dx=s*(.656059*r/radius*dr+.766044*b/fore_rad*db+.0087*back+.012*ax)
    dy=-d/radius*dr-d/fore_rad*db+.019*trap+.021*back+.009*ax
    dz=.7547096*r/radius*dr+.642788*b/fore_rad*db+.017*trap
    delta=H.xyz(dx,dy,dz)
    # Separate low-amplitude contraction; carrier load falls away on release.
    tension=arm*(.0047*low+.003*cap-.0034*cleft)
    wrist=fore*(.0032*radial+.0028*bundle)
    strain=H.xyz(s*(.656059*r/radius*tension+.766044*b/fore_rad*wrist),
                 -d/radius*tension-d/fore_rad*wrist+.004*trap,
                 .7547096*r/radius*tension+.642788*b/fore_rad*wrist+.006*trap)
    valley=arm*(.648*cleft+.47*split)+fore*.316*(1.-bundle)+.288*(channel-veins)
    return delta,strain,veins,valley


def field_hand(v):
    # Local A-rest palm plane, continuous from the radial attachment. The
    # terminal beds are untouched so the original nail meshes remain seated.
    x,y,z=v.T
    a,s=np.abs(x),np.sign(x)
    t=(a-1.1584)*.642788-(z-1.52275)*.766044
    r=(a-1.1584)*.766044+(z-1.52275)*.642788
    gate=H.gate(t,-.021,.066)*H.gate(t,.322,.204)
    # Both rest hands present their dorsum along the negative radial axis
    # (the rig's -Y cross distal, multiplied by the handedness).
    dorsal=H.gate(r,.051,-.047)
    fold=H.g(t-.216,.026)
    tendons=np.zeros_like(x)
    for k in (-.085,-.029,.029,.084):
        path=k*(.49+2.07*t)+.0037*np.sin(40.*t+19.*k)
        tendons+=H.g(y+.018-path,.011+.009*H.g(t-.215,.04))
    thick=gate*(.093*r-dorsal*(.0054*tendons+.0051*fold))
    delta=H.xyz(.766044*s*thick,.087*gate*(y+.018),.642788*thick)
    return delta,None,gate*tendons*dorsal,gate*dorsal*fold*.232


def shape(ob,v,delta,title,curve=None):
    me=ob.data
    prev=ob.active_shape_key_index
    try:
        if not me.shape_keys:ob.shape_key_add(name='Basis',from_mix=False)
        key=ob.shape_key_add(name='TW / '+title,from_mix=False)
        key.relative_key=me.shape_keys.reference_key
        key.data.foreach_set('co',np.ascontiguousarray(v+delta,dtype='f').ravel())
        key.value=1.
        if curve:
            for f,t in curve:
                key.value=t
                key.keyframe_insert(data_path='value',frame=f,group='Tall Wall / tendon load')
    finally:ob.active_shape_key_index=prev


def sculpt(sc,rep):
    pulse=[(2028,.55),(2034,.961),(2041,.401),(2048,.73),(2053,.861),
           (2056,1.),(2062,.55),(2068,.712),(2076,.955),(2084,.76),
           (2093,.591),(2106,.866),(2110,1.),(2115,.153),(2127,.216),
           (2154,.328),(2187,.085)]
    visited=set()
    for ob in sc.objects:
        if ob.type!='MESH' or ob.library or ob.data.library:continue
        me=ob.data
        role=me.get(H.STAMP,'')
        if role not in ('live:body','live:vasculature','live:hand') or me in visited:continue
        if me.shape_keys and (me.shape_keys.library or not me.shape_keys.use_relative):continue
        visited.add(me)
        v=H._basis(me)
        delta,tension,veins,valley=field_hand(v) if role=='live:hand' else field_body(v)
        length=np.linalg.norm(delta,axis=1)
        delta*=np.minimum(1.,.056/np.maximum(length,.001))[:,None]
        shape(ob,v,delta,'Loaded palm' if role=='live:hand' else 'Deltoid and extensor mass')
        if tension is not None:shape(ob,v,tension,'Arms under tension',pulse)
        for key,values in [('TW / raised',veins),('TW / fissure',valley)]:
            attr=me.attributes.get(key) or me.attributes.new(key,'FLOAT','POINT')
            attr.data.foreach_set('value',np.ascontiguousarray(H.sat(values),dtype='f').ravel())
        me.update()
        rep['correctives'].append([ob.name,len(v),round(float(length.max()),4)])


def skin(m):
    bs=R.tone(m,(.97,.945,.939),'Warm from exertion')
    if not bs:return
    g=m.node_tree
    u=S.Nodes(g)
    rest=u.attr(H.REST)
    vein=u.attr('TW / raised','Fac')
    crease=u.attr('TW / fissure','Fac')
    stains=u.noise(rest,18.9,4.6,'Wet and dry skin')
    pore=u.noise(rest,132.,3.8,'Cellular breakup')
    gloss=u.noise(rest,54.3,3.9,'Water caught in creases')
    tone=u.smooth(stains,.245,.726,.717,1.247,'Mineral smudges')
    skin=bs.inputs['Base Color'].links[0].from_socket
    base=u.mix(1.,skin,u.mul(tone,u.sub(1.,u.mul(.35,crease))),'Buried muscle boundaries','MULTIPLY')
    base=u.mix(u.mul(vein,.211),base,(.085,.114,.072,1.),'Taut vessels')
    u.put(bs,'Base Color',base)
    h=u.add(u.mul(vein,.78),u.add(u.mul(pore,.25),u.mul(stains,.77)))
    bump=u.node('Bump','Damp mineral skin')
    u.put(bump,'Strength',.52);u.put(bump,'Distance',.00385)
    u.put(bump,'Height',h)
    normal=bs.inputs['Normal']
    if normal.is_linked:u.put(bump,'Normal',normal.links[0].from_socket)
    u.put(bs,'Normal',bump.outputs['Normal'])
    u.put(bs,'Specular IOR Level',.293)
    u.put(bs,'Roughness',u.smooth(u.add(stains,u.mul(.81,pore)),.663,1.097,.558,.368,'Oily high points'))
    u.put(bs,'Coat Weight',u.smooth(gloss,.303,.669,.051,.219,'Patchy sweat'))
    u.put(bs,'Coat Roughness',u.smooth(pore,.268,.698,.39,.234,'Sweat bead glints'))
    water=u.node('Bump','Film over pores')
    u.put(water,'Height',pore);u.put(water,'Distance',.000815)
    u.put(water,'Strength',.398);u.put(water,'Normal',bump.outputs['Normal'])
    u.put(bs,'Coat Normal',water.outputs[0])
    S.wipe_disconnected(g)
    u.finish(next(q for q in g.nodes if q.type=='OUTPUT_MATERIAL'))


def surfaces(sc,rep):
    pants=set()
    for o in sc.objects:
        if o.type!='MESH':continue
        if name(o.name).startswith(('h / torn corduroy','h / waistband','h / belt loops','h / fly and')):
            for m in o.data.materials:
                if m:pants.add(m)
    for m in list(bpy.data.materials):
        if m.library or not m.use_nodes:continue
        tag=name(m.name)
        if m in pants:
            # The damp trousers are a brown-black rather than a second skin.
            R.tone(m,(.328,.381,.363),'Damp corduroy')
        elif tag.startswith('h2 / skin • live tissue'):
            skin(m)
        elif tag.startswith('h2 / face • live tissue'):
            R.tone(m,(1.062,1.009,.951),'Blood in the cheek')
        elif tag.startswith('r2 · s / '):
            key=tag.split(' / ',1)[1]
            if key in ('structural knit','compression','crimson','cowl','glove'):
                bs=R.tone(m,(.742,1.033,1.158) if key in ('structural knit','compression')
                          else (.736,.882,.987),'Cold sky reflections')
                if not bs:continue
                u=S.Nodes(m.node_tree)
                blue=key in ('structural knit','compression')
                if key=='structural knit':
                    # The cloth itself carries the red/navy point attribute.
                    ink=u.smooth(u.attr('tone','Fac'),.467,.533)
                    u.put(bs,'Roughness',u.add(.421,u.mul(ink,.116)))
                    u.put(bs,'Coat Weight',u.sub(.092,u.mul(ink,.072)))
                    u.put(bs,'Specular IOR Level',u.sub(.306,u.mul(ink,.092)))
                else:
                    u.put(bs,'Roughness',.419 if blue else .514)
                    u.put(bs,'Coat Weight',.09 if blue else .013)
                u.put(bs,'Coat Roughness',.327)
                u.finish(next(q for q in m.node_tree.nodes if q.type=='OUTPUT_MATERIAL'))
            elif key=='optical grille':R.tone(m,(.682,.771,.793),'Storm overhead')
        elif tag.startswith('ashlar / '):
            R.tone(m,(1.03,1.014,.988),'Limestone in open shade')
        elif tag.startswith('threads / cloud reflection'):
            for n in m.node_tree.nodes:
                if n.type!='EMISSION':continue
                power=n.inputs['Strength']
                old=power.default_value
                for f,amount in [(2028,.687),(2066,.687),(2067,1.257),(2123,1.257)]:
                    power.default_value=old*amount
                    power.keyframe_insert(data_path='default_value',frame=f)
    rep['corduroy']=[m.name for m in pants]


# ───── Exterior: first face of the wall, backing, mass release and air. ─────
def stock():
    # Use the actual adjacent limestone. The old substrates remain behind
    # the new facing and become visible as each mechanically keyed unit falls.
    offers={'TW shell':'ashlar / silver oyster','TW grey':'ashlar / limestone',
            'TW iron':'pitted rebar','TW core':'structural frames',
            'TW spall':'fractured lintel','TW reveal':'scoring / reveal',
            'TW trim':'extruded aluminium'}
    colors=('948e82','797a77','574a3c','544f4b','80786d','252328','6c7983')
    for (key,prefix),color in zip(offers.items(),colors):
        m=next((x for x in bpy.data.materials if name(x.name).startswith(prefix)),None)
        if m:A.MAT[key]=m
        else:A.mat(key,color,.67,.034,'383c41',(11.,19.,13.))
    A.mat('TW chalk','aaa596',.749,.039,'616362',(8.,21.,6.))
    A.mat('TW lead','4b515a',.588,.394,'2a2925',(8.,31.,6.))


def fragment(batch,p,d,k,mat=None):
    u=rng.uniform
    R.rock(batch,V(p),(d*u(.729,1.47),d*u(.416,.972),d*u(.713,1.128)),
           mat or rng.choice(('TW core','TW grey','TW spall','TW chalk','TW lead')),
           (u(-.58,.54),u(-.91,.848),u(-.61,.52)),k)


def purchase(col):
    # Local stone at the fingertip knots. The outer face is at y=-.146;
    # the four tips sink a few centimetres into separate scallops. A narrow
    # ledge runs beneath the heel of the hand along the undamaged panel.
    b=A.Batch(col,'TW / fractured stone purchase',bevel=.0013)
    b.box((1.185,-.117,1.982),(.366,.057,.331),'TW core')
    b.box((1.206,-.132,1.858),(.321,.067,.046),'TW grey')
    b.box((1.212,-.124,1.819),(.327,.051,.033),'TW reveal')
    for i in range(4):
        z=1.899+.073*i
        x=1.139-.017*abs(i-2)
        b.box((x,-.142,z),(.165,.026,.048),'TW reveal')
        for k in range(10):
            a=x+.073+.018*sin(2.611*k+.643*i)
            r=.011+.009*(.5+.5*sin(k*2.16+i))
            fragment(b,(a,-.149,z+.042*cos(k*1.77)),r,4,'TW core' if k%3 else 'TW grey')
    b.finish()


def lip(col,x,z,width,height,f,i):
    """A slab, its lime mortar, anchor wire and the comminuted outer edge
    fall as one body. Use a centre of gravity near the rear mounting bolt."""
    b=A.Batch(col,'TW / limestone cassette %02d'%i)
    u=rng.uniform
    w,h=width*.5,height*.5
    stone='TW grey' if i%3 else 'TW shell'
    b.box((0.,.031,0.),(width-.017,.199,height-.012),'TW core')
    b.box((0.,-.094,0.),(width-.013,.089,height-.016),stone)
    b.box((0.,-.127,-h+.015),(width-.017,.037,.009),'TW reveal')
    b.box((w-.011,-.125,0.),(.012,.029,height-.021),'TW reveal')
    for k in range(26):
        run=u(-.948,.949)
        size=u(.017,.083)
        if k%3==0:p=V((w-.026,u(-.109,.032),h*run))
        else:p=V((w*run,u(-.104,.044),-h+.031))
        fragment(b,p,size,rng.randint(4,6))
    for sign in (-1,1):
        source=V((w*sign*.734,.088,h*.746))
        mid=source+V((-.061,.131,.092))
        end=mid+V((.071*sign,.178,.251))
        b.rod(source,mid,.012,'TW iron',6)
        b.rod(mid,end,.011,'TW iron',6,.007)
    # Fine radial split from broken key. Real crevices turn away around
    # the bevel, with tiny unlit cuts and a bright fractured edge.
    for k in range(3):
        start=V((w*.742,-.144,-h*.855))
        travel=V((u(-.78,.053),0.,u(.122,.677)))
        old=start
        for n in range(1,9):
            j=n/8.
            tip=start+travel*j+V((u(-.024,.024),0.,u(-.021,.021)))
            b.rod(old,tip,.0043-.0026*j,'TW reveal',4,.0036-.0026*j)
            if n<5:b.rod(old-Z*.005,tip-Z*.005,.0017,'TW chalk',4)
            old=tip
    ob=b.finish()
    base=V((x,-.116,z))
    velocity=V((u(-.51,.41),u(-1.07,-.41),u(-2.96,-1.36)))
    spin=V((u(-1.4,-.513),u(-.812,.916),u(-.917,.47)))
    for dt in (-8,0,2,4,7,11,16,22,32,44,61):
        t=max(.0,dt/24.)
        ob.location=base+velocity*t-Z*(4.897*t*t)
        ob.rotation_euler=tuple(spin*t)
        for prop in ('location','rotation_euler'):ob.keyframe_insert(data_path=prop,frame=f+dt)
    R.linear(ob,('location','rotation_euler'))
    return ob


def falling_dust(col,m,start,stop,point,radii,v,fall,expand):
    base=V(point);vel=V(v)
    ob=A.mist(col,A.ALL,m,base,radii)
    phase=rng.uniform(-1.1,1.1)
    frames=[]
    for d in (-3,0,3,6,9,12,15,18,22,27,35,41,59,79,105):
        t=max(0.,d/24.)
        size=.009 if d<0 else min(1.68,.097+expand*(sqrt(t)+.127*t))
        if stop<=2123:
            size*=max(.008,1.-ease(d,8 if start==2076 else 12,16 if start==2076 else 26))
        p=base+vel*t-Z*(fall*t*t)
        p.x+=.17*sin(phase+2.75*t)*t
        frames.append((start+d,p,(size,size*(.951+.059*t),size*(1.056+.127*t))))
        ob.rotation_euler=(.083*t,phase*.28+.117*t,.136*t)
        ob.keyframe_insert(data_path='rotation_euler',frame=start+d)
    R.shape(ob,*frames)
    R.linear(ob,('rotation_euler',))
    R.turn_on(ob,start-3,min(stop,start+26) if stop<=2123 else stop)


def blast(col,point,f,scale,i):
    """A short radial burst, then a longer gravity-driven dust trail."""
    u=rng.uniform
    for band in range(2):
        b=A.Batch(col,'TW / impact %02d · %d'%(i,band))
        for k in range(43):
            radius=scale*(.008+.091*rng.random()**3.61)
            p=V((u(-.41,.429),u(-.105,.133),u(-.316,.294)))*scale
            fragment(b,p,radius,4)
        o=b.finish()
        q=V(point)
        velocity=V((u(-1.19,.852),u(-3.716,-.856),u(-3.982,.21)))
        spin=V((u(-2.,1.),u(-.38,.32),u(-.753,.44)))
        for d in (0,2,5,9,14,21,31,46,65):
            t=d/24.
            o.location=q+velocity*t-Z*(4.903*t*t)
            o.rotation_euler=tuple(spin*t)
            o.scale=(min(2.3,.31+t*2.061),)*3
            for prop in ('location','rotation_euler','scale'):o.keyframe_insert(data_path=prop,frame=f+d)
        R.turn_on(o,f,2123)
        R.linear(o,('location','rotation_euler','scale'))


def near_wall(col,rep):
    # Reduce the old single block wipe to individual lintels moving through
    # the ash. The old coherent mass and all three velocity components remain.
    for ob in list(col.objects):
        tag=name(ob.name)
        if tag.startswith('rupture / '):
            try:
                t,k=tag.split(' / ')[1].split(' . ')
                t,k=int(t),int(k)
            except (IndexError,ValueError):continue
            if t==2081 and k in (0,5):
                ob.delta_scale=(.391,.486,.336)
                ob.delta_location+=V((.017,-.231,.186 if k==0 else .542))
            elif k<33:ob.delta_scale=(.566,.64,.578)
        elif 'billow 43' in tag:
            ob.delta_scale=(.868,.781,.851)
            ob.delta_location+=V((.019,.105,-.028))
        elif tag.startswith('spall / '):
            ob.delta_location+=V((.481,.109,.123))
            ob.delta_scale=(.782,.73,.82)
    # Four courses below the failing sill, four above it. Stagger release
    # by course so that the backing reveals progressively right-to-left.
    timeline=((2061,2061),(2066,2065),(2079,2068),(2092,2070),
              (2103,2068),(2107,2097),(2110,2107),(2112,2112))
    for row,starts in enumerate(timeline):
        for ix,f in enumerate(starts):
            lip(col,4.753+1.358*ix,-3.08+.88*row,1.357,.879,f,2*row+ix)
    rep['released_panels']=16
    slate=R.cloud_material('TW / chalk plume','71808a',1.763,.051,1.37,4.344,2065,2123)
    ash=R.cloud_material('TW / masonry cloud','586472',1.824,.046,1.567,4.417,2065,2123)
    smoke=R.cloud_material('TW / backlit dust','566373',1.671,.051,1.561,4.124,2065,2123)
    # Physical release sites on the joints above, lintel wipe and final
    # outward air surge. Dust and fragments have separate accelerations.
    sites=[
        (2067,(5.969,-.326,.741),(.78,.618,1.137),(-.114,-.874,-1.414),2.92,1.64,ash),
        (2070,(4.891,-.338,2.531),(.973,.713,1.381),(-.158,-1.581,-.314),1.713,1.617,smoke),
        (2076,(3.543,-.691,3.517),(1.478,1.126,1.227),(-1.27,-6.614,-3.863),3.06,1.381,smoke),
        (2084,(5.811,-.347,1.313),(.938,.618,1.468),(-.17,-.803,-1.25),1.66,1.34,ash),
        (2093,(4.917,-.42,1.572),(.814,.483,1.462),(-.177,-.539,-1.372),1.485,1.358,slate),
        (2100,(4.526,-.352,1.714),(.768,.576,1.379),(-.299,-.396,-1.682),1.67,1.294,ash),
        (2109,(3.281,-.317,1.727),(1.782,.906,1.714),(-.759,-.841,-1.398),1.813,1.438,slate)]
    for i,(f,p,d,v,k,r,m) in enumerate(sites):
        falling_dust(col,m,f,2123,p,d,v,k,r)
        if i!=2:blast(col,p,f,.625,i)
    blast(col,(.84,-.416,2.012),2111,.382,len(sites))
    for m in (ash,slate,smoke):
        for n in A.MAT[m].node_tree.nodes:
            if n.type=='TEX_NOISE':n.inputs['Detail'].default_value=2.781
    rep['near_clouds']=len(sites)


def far_wall(col,rep):
    """A staggered shear at the street corner, backed by the existing
    missing floors. The dust is released from several depths of structure."""
    u=rng.uniform
    for m in list(bpy.data.materials):
        if not m.use_nodes or not name(m.name).startswith('plume / '):continue
        for n in m.node_tree.nodes:
            if n.bl_idname!='ShaderNodeVolumePrincipled':continue
            n.inputs['Color'].default_value=(.284,.309,.322,1.)
            n.inputs['Emission Color'].default_value=(.219,.237,.247,1.)
            n.inputs['Anisotropy'].default_value=.181
    # Sections with slab, broken curtain rail, glass jamb and individual pins
    # read as building pieces, not cubes, even from a distance of 100 metres.
    for i,(f,x,z,w,h) in enumerate([(2118,5.,6.,2.2,3.03),(2127,11.,4.8,3.31,4.32),
              (2130,17.,.974,2.14,3.44),(2136,9.,3.2,1.24,2.872),
              (2147,18.,2.44,2.26,4.48),(2153,21.,1.64,2.12,3.61)]):
        b=A.Batch(col,'TW / pitching return %02d'%i)
        for sign in (-1,1):
            b.box((sign*w*.438,0.,0.),(.124*w,.416,h),'TW grey')
            b.box((sign*w*.364,-.136,.0),(.061,.277,h),'TW trim')
        for y in (-.478,.477):
            b.box((0.,.074,y*h),(w,.644,.157*h),'TW core')
        b.box((0.,.072,0.),(.121,.144,h),'TW iron')
        for k in range(4):b.box((0.,.067,h*(k*.204-.304)),(.787*w,.211,.078),'TW trim')
        for k in range(42):
            p=(u(-.48,.468)*w,u(-.261,.321),h*rng.choice((.41,-.41))+u(-.164,.122))
            fragment(b,p,u(.091,.311),5)
        o=b.finish()
        base=V((x,u(-.712,-.061),z-.529))
        vel=V((u(-1.613,1.627),u(-3.171,-2.12),u(-6.03,-3.41)))
        spin=V((u(-1.08,-.48),u(-1.67,1.41),u(-.721,.62)))
        for dt in (-4,0,6,13,21,31,43,57,71,84):
            t=max(0.,dt/24.)
            o.location=base+vel*t-Z*(3.711*t*t)
            o.rotation_euler=tuple(spin*t)
            for path in ('location','rotation_euler'):o.keyframe_insert(data_path=path,frame=f+dt)
        R.linear(o,('location','rotation_euler'))
    smoke=R.cloud_material('TW / cold crushed stone','656b6f',.298,.013,1.46,4.617,2115,2187)
    clay=R.cloud_material('TW / powdered brick','766f69',.271,.013,1.498,4.435,2115,2187)
    # Blow out in successive bays, with a lighter final leading edge.
    marks=[(2113,5.,6.41),(2121,22.,2.71),(2136,12.,5.26),
           (2142,10.,-3.61),(2153,21.,-2.19)]
    for i,(f,x,z) in enumerate(marks):
        p=(x,u(-.671,.461),z)
        d=(u(3.71,5.72),u(1.717,2.71),u(2.739,4.817))
        v=(u(-.713,1.168),u(-1.817,-1.339),u(-2.718,-1.918))
        falling_dust(col,smoke if i%3 else clay,f,2187,p,d,v,u(.71,1.124),u(.95,1.16))
    rep['far_clouds']=len(marks)


def skyline(col,rep):
    """Build stepped masonry and glazed landmarks in the existing city grid.
    Long view: pale office crown at the end of the boulevard, low mill roofs
    and cooler, less contrasty aerial perspective on the distant terraces."""
    host=next((o for o in col.objects if o.type=='MESH' and
             'downtown •' in name(o.name) and len(o.data.materials)>=14),None)
    if not host:return
    mats=list(host.data.materials)
    # The most distant upland formerly read as an unbroken crenellated
    # wall. Lower and compress only its remote roof range, leaving the
    # original streets and lower floors on the same physical ground plane.
    for ob in col.objects:
        if ob.type!='MESH' or 'downtown •' not in name(ob.name) or ob.data.library:continue
        me=ob.data
        xyz=np.empty(3*len(me.vertices),dtype='f')
        me.vertices.foreach_get('co',xyz)
        x,y,z=xyz.reshape((-1,3)).T
        band=H.gate(y,1912.,2541.)
        roof=H.gate(z,-119.,-58.)
        height=-17.+.39*(z+17.)+1.71*np.sin(x*.021)
        z+=band*roof*(height-z)
        if np.any(band):
            me.vertices.foreach_set('co',xyz)
            me.update()
    for m in mats[:8]:
        if not m or not m.use_nodes:continue
        for n in m.node_tree.nodes:
            if n.type=='EMISSION':
                n.inputs['Color'].default_value=(.185,.288,.391,1.)
                n.inputs['Strength'].default_value=.811
            elif n.type=='MIX_SHADER' and n.inputs[0].is_linked:
                fade=n.inputs[0].links[0].from_node
                if fade.type=='MAP_RANGE':
                    for k,v in enumerate((394.,2261.,.032,.941),1):fade.inputs[k].default_value=v
            elif name(n.name).startswith('lit office') and n.type=='MIX_RGB':
                n.inputs[2].default_value=(.596,.528,.392,1.)
    b=R.Block(col,mats)
    towers=[(12.,793.,-13.,19.,24.,3),(-144.,1220.,-31.,20.,29.,7),
            (-72.,1647.,-37.,25.,22.,2),(-216.,1159.,-39.,26.,21.,5)]
    for i,(x,y,top,w,d,k) in enumerate(towers):
        h=top+128.
        low=-128.
        for n,(part,size) in enumerate(((.606,1.21),(.237,1.),(.108,.761),(.049,.487))):
            a=w*size;c=d*size;r=part*h
            b.box(x,y,low+.5*r,a,c,r,k)
            b.box(x,y,low+r,a+.53,c+.53,.711,9)
            for sign in (-1,1):
                b.box(x+sign*(a*.5-.473),y,low+.5*r,.943,c+.92,r,8)
            if n<2:
                for j in range(6):
                    x0=x+a*(j/5.-.5)
                    b.box(x0,y-c*.5,low+.5*r,.246,.291,r,8)
                if not i:
                    for j in range(int(r/3.2)):
                        b.box(x,y-c*.5,low+(j+.51)*3.2,a+.13,.464,.541,8)
            low+=r
        if i%2==0:
            b.spire(x,y,top,.179*w,3.16,8)
            b.box(x,y,top+4.2,.282,.282,9.61,11)
        if not i:
            for x0 in (x-3.17,x+3.17):
                b.box(x0,y,top+1.35,.378,.377,4.2,8)
    b.emit('Downtown • receding setback crowns',host.rotation_quaternion.to_matrix(),
           host.location.copy(),rep)
    rep['landmarks']=len(towers)


def atmosphere(sc,rep):
    """Distort and re-layer the outdoor unit's own angular noise field.
    Only the sky changes; the studio world strength and exposure are retained."""
    if not sc.world or not sc.world.use_nodes:return
    g=sc.world.node_tree
    u=S.Nodes(g)
    layers=list(g.nodes)
    for n in layers:
        if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
            value=n.inputs[1].default_value
            if value[2]<5. or not n.inputs[0].is_linked:continue
            n.inputs[1].default_value=(2.635,2.127,5.361)
            old=n.inputs[0].links[0].from_socket
            w=u.node('TexNoise','Wind curl · angular field')
            u.put(w,'Vector',old);u.put(w,'Scale',4.117)
            u.put(w,'Detail',3.9);u.put(w,'Roughness',.615)
            bias=u.node('VectorMath','Wind curl · centred')
            bias.operation='SUBTRACT';u.put(bias,0,w.outputs['Color']);u.put(bias,1,(.5,.5,.5))
            offset=u.node('VectorMath','Curl · altitude')
            offset.operation='MULTIPLY';u.put(offset,0,bias.outputs[0]);u.put(offset,1,(.062,.068,.117))
            final=u.node('VectorMath','Bend the cloud deck')
            final.operation='ADD';u.put(final,0,old);u.put(final,1,offset.outputs[0])
            u.put(n,0,final.outputs[0])
        elif n.type=='TEX_NOISE':
            n.inputs['Detail'].default_value=5.218
            n.inputs['Roughness'].default_value=.558
            if n.inputs['Scale'].default_value>4.:n.inputs['Scale'].default_value=3.247
        elif n.type=='MIX_RGB' and not n.inputs[0].is_linked:
            if n.blend_type=='MIX':n.inputs[0].default_value=.297
            elif n.blend_type=='MULTIPLY':n.inputs[0].default_value=.872
        elif n.type=='VALTORGB':
            stops=n.color_ramp.elements
            if len(stops)==7:
                colors=[(.135,.154,.172),(.263,.322,.348),(.428,.537,.574),
                        (.907,.964,.971),(1.515,1.487,1.318),(2.123,2.037,1.854),(2.615,2.527,2.361)]
            elif len(stops)==9:
                colors=[(.151,.203,.251),(.196,.251,.287),(.371,.487,.501),
                        (.964,1.105,1.12),(1.437,1.574,1.394),(1.131,1.31,1.316),
                        (.601,.786,.826),(.323,.468,.597),(.192,.324,.427)]
            else:continue
            for e,rgb in zip(stops,colors):e.color=(*rgb,1.)
    output=next((n for n in g.nodes if n.type=='OUTPUT_WORLD'),None)
    if output:u.finish(output)
    rep['sky']='Angular cloud layers / physical world'


def daylight(sc,rep):
    col=A.make_collection(sc,'TW / Wall unit photographic lights')
    # Open the short side of the face, but save the brightest wet glints
    # for the deltoid, the close fist and the loaded seam of the costume.
    def area(j,n,p,q,watts,color,size,cone):
        # The narrow fold of a real area lamp concentrates a nominal watt.
        # These are accent sources, not a second daylight exposure.
        gain={42:.047,43:.163,44:.532}[j]
        ob=A.lamp(col,A.ALL,'TW / '+n,p,q,watts*gain,color,size)
        if hasattr(ob.data,'spread'):ob.data.spread=radians(cone)
        R.turn_on(ob,*{42:(2028,2066),43:(2067,2123),44:(2124,2187)}[j])
        return ob
    for ob in sc.objects:
        if ob.type!='LIGHT' or ob.data.library:continue
        tag=name(ob.name)
        if ob.data.animation_data:continue
        if 'cold shoulder 42' in tag:ob.data.energy*=.873
        if 'hot tendons 42' in tag:ob.data.energy*=.811
        if 'west • air bounce 42' in tag:ob.data.energy*=.76
        if 'release • wet shirt 42' in tag:ob.data.energy*=.692
        if tag.endswith(' 43') and tag.startswith('a2 · '):ob.data.energy*=.412
    area(42,'Silver cloud on the shoulder',(-.528,-2.714,3.731),
         (.474,-1.01,2.164),151.,(1.,.939,.832),(.487,1.429),52.)
    area(42,'Knuckle plane',(.291,-1.04,3.472),(.863,-.381,1.992),
         49.,(.826,.899,1.),(.208,1.033),45.)
    area(42,'Knitted silk',(.632,-3.716,2.094),(.361,-1.643,1.921),
         82.,(.597,.762,.981),(.412,1.453),44.)
    area(42,'Crown against the stone',(-.481,-.26,3.677),(.139,-.76,2.564),
         44.,(.676,.841,.973),(.713,.261),58.)
    area(43,'Scattered daylight across limestone',(4.891,-4.898,4.916),
         (4.872,-.167,1.588),498.,(.837,.919,1.),(2.81,3.41),74.)
    area(43,'Smoke backscatter',(-1.62,-3.758,4.461),
         (1.623,-.436,1.992),69.,(.693,.843,.98),(1.14,2.718),72.)
    area(44,'Western opening in the storm',(6.427,-13.88,15.74),
         (12.632,-.392,1.977),2830.,(.958,.931,.899),(8.694,11.317),78.)
    # Local strips on the floor returns give depth to the final shear.
    area(44,'Side of the exposed floor',(22.21,-7.162,5.611),
         (19.517,-.846,-1.324),871.,(.758,.873,1.),(3.44,9.78),74.)
    rep['unit_lights']=len(col.objects)
    rep['accent_gain']={'42':.047,'43':.163,'44':.532}


def apply(scene,ctx):
    rep=dict(version=TAG,take=ctx.get('take'),actors=[],preserved=[],correctives=[],
             web_keys=0,marks=[],district_vertices=0,district_faces=0)
    if ctx.get('take')!='Collapse':return dict(rep,skip='Different unit')
    if scene.get(TAG) or scene.get('Tall Wall / 4.3'):
        return dict(rep,skip='Already installed; start from the rupture scene')
    if scene.frame_start>2028 or scene.frame_end<2187:return dict(rep,skip='Partial cut')
    sets={};cams={}
    for j in (42,43,44):
        inst=R.query(scene,j)
        cam=R.camera(scene,j)
        if not inst or not cam or inst.instance_collection.library:
            return dict(rep,skip='Independent local stages required')
        sets[j]=inst.instance_collection;cams[j]=cam
    current,sub=scene.frame_current,scene.frame_subframe
    state=R.R.getstate()
    rng.seed(4037);R.R.seed(719137)
    try:
        performance(scene,sets,cams,rep)
        sculpt(scene,rep)
        surfaces(scene,rep)
        stock()
        purchase(sets[42]);purchase(sets[43])
        near_wall(sets[43],rep)
        far_wall(sets[44],rep)
        skyline(sets[44],rep)
        atmosphere(scene,rep)
        daylight(scene,rep)
        scene[TAG]='Native climb / revised collapse'
        print('TALL WALL',rep,flush=True)
        return rep
    finally:
        R.R.setstate(state)
        scene.frame_set(current,subframe=sub)
        bpy.context.view_layer.update()
