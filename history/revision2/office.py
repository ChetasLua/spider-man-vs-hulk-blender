"""Lattice's two breakaway rooms.  Measurements in metres, 24p.
One long corner pan, one locked-off reverse, no projection or source media.
The existing edit gates the two independent room instances.
"""
from math import sin, cos, pi, radians, sqrt
from random import Random
import bpy
from mathutils import Matrix, Quaternion, Vector
from movement import V, X, Y, Z, R, ease, beat, unit, suf
from air import axis_frame, focus
from loom import race as original
import atrium as A


_grips = {}


def _sweep(f, rows):
    """Non-uniform monotonic cubic. Keep velocity through the middle of the whip."""
    if f <= rows[0][0]:
        return rows[0][1:]
    if f >= rows[-1][0]:
        return rows[-1][1:]
    i = next(j for j in range(len(rows)-1) if f <= rows[j+1][0])
    a, b = rows[i:i+2]
    d = b[0]-a[0]
    t = (f-a[0])/d
    def slope(j,k):
        def sec(n):
            u,v = rows[n:n+2]
            return (v[k]-u[k])/(v[0]-u[0])
        if j == 0: return sec(0)
        if j == len(rows)-1: return sec(j-1)
        l,r = sec(j-1),sec(j)
        return 2*l*r/(l+r) if l*r > 0 else 0.
    return tuple(a[k]+(b[k]-a[k])*t*t*(3.-2.*t)
                 +d*t*(1.-t)*((1.-t)*slope(i,k)-t*slope(i+1,k))
                 for k in range(1,len(a)))


def _lens(c, p, yaw, pitch, roll, focal):
    az = radians(yaw)
    q = V(sin(az),-cos(az),pitch).to_track_quat('-Z','Y') @ Quaternion(Z,radians(roll))
    c.write(p,q,focal*c.width/480.)
    return q


def _perform(s,c,flight,hands,boots,look):
    u,v,d,a,twist,lean,fold = flight
    q = c.q
    root = c.p+q @ V((u-240.+480.*c.sx)*d*c.width/(480.*c.l),
                    (100.5-v+480.*c.sy)*d*c.width/(480.*c.l),-d)
    long = V(cos(radians(a)),sin(radians(a)),lean)
    frame = q @ axis_frame(long,Z) @ Quaternion(Z,radians(twist))
    chest = frame @ R(-6.,fold*.37,1.4)
    s.body(root,frame @ R(10.,-fold,-8.),chest,chest @ R(*look))
    # Offsets are metres relative to the moving shoulder, not absolute palm
    # tracks. Keep the elbow and thumb on the same side of the wrist device.
    for j,sd in enumerate((-1,1)):
        sh = s.at('UpperArm'+suf(sd))
        vec = q @ V(*hands[3*j:3*j+3])
        elbow = q @ V(.08*sd,-.36,.39*sd)
        s.ik(sd,False,sh+vec,sh+elbow,rebuild=True)
        fingertip = unit(vec+q @ V(-.036 if sd<0 else .063,.048,.025))
        s.wrist(sd,fingertip,q @ V(.11,.76,.51*sd))
        curls = (.07,.87,.82,.093,.24) if sd<0 else (.15,.21,.136,.098,.22)
        s.fingers(sd,curls,11.6)
    for n,sd in enumerate((-1,1)):
        side = suf(sd)
        goal = q @ V(*boots[3*n:3*n+3])
        bend = q @ V(*boots[6+3*n:9+3*n])
        s.ik(sd,True,root+goal,root+bend,rebuild=True)
        # Point the foot past its own calf, not relative to a static world floor.
        foot = 'Foot'+side
        shin = unit(s.at(foot)-s.at('Shin'+side))
        toe = unit(shin*.72+unit(goal)*.28+q @ V(.013,-.095,.068*sd))
        neutral = s.rot('Shin'+side)
        rest = s.r.ob.data.bones[foot]
        v0 = neutral @ unit(rest.tail_local-rest.head_local)
        s.rotate(foot,v0.rotation_difference(toe) @ neutral)
    _grips[s.f]=s.end('Hand.R').copy()
    s.write()


def race(s,c,f,k,h):
    if k == 30:
        # Fixed nodal point, operator rises slightly with the entrance and
        # drops to catch the exit.  Hold the office until the incoming hit.
        az,z,tilt,roll,F = _sweep(f,[
            (1617,0.,2.18,.000,0.,412.),(1622,.25,2.18,.000,0.,412.),
            (1629,1.01,2.18,.000,.03,412.),(1635,2.25,2.18,.000,.02,412.),
            (1638,7.48,2.16,.012,.32,411.),(1640,20.72,2.09,.014,.18,410.),
            (1642,36.66,1.979,.020,.58,408.),(1644,57.71,1.906,.039,1.67,409.),
            (1646,73.14,1.982,.023,1.15,410.),(1649,81.39,1.925,.003,.36,411.),
            (1652,82.63,1.716,-.012,.14,412.),(1656,82.96,1.515,-.020,.02,412.),
            (1660,82.38,1.414,-.024,.02,412.)])
        _lens(c,V(0.,10.9,z),az,tilt,roll,F)
        # Right casement, arc round the downstage pier, through the far
        # three-light bank. Depth is measured forward from the taking lens.
        flight = _sweep(f,[
            (1617,273,175,16.06,113,31,.58,20),(1622,276,144,12.16,118,25,.53,24),
            (1624,275,126,10.84,115,18,.49,18),(1629,269,93,8.23,117,13,.31,16),
            (1632,261,88,6.19,122,12,.21,10),(1634,246,94,5.05,134,18,.14,9),
            (1635,229,98,4.39,147,27,.07,11),(1638,166,111,2.846,168,58,-.048,17),
            (1639,105,122,2.386,152,91,-.19,23),(1640,28,134,2.256,117,123,-.29,31),
            (1641,-13,144,2.447,78,148,-.41,22),(1642,-5,152,2.95,45,155,-.45,12),
            (1644,65,147,4.786,39,171,-.425,8),(1646,147,141,6.456,47,180,-.51,12),
            (1649,193,135,11.06,51,183,-.592,17),(1652,204,117,15.9,58,186,-.62,17),
            (1655,211,98,21.97,49,193,-.584,20),(1660,214,71,32.2,47,201,-.46,16)])
        hands = _sweep(f,[
            (1617,-.36,.329,.23, .35,-.174,-.218),
            (1625,-.48,.318,.143, .287,.218,-.191),
            (1629,-.512,.208,.171, .446,.129,-.173),
            (1632,-.423,.313,-.051, .504,-.054,-.198),
            (1635,-.251,.325,-.256, .469,.018,-.257),
            (1638,-.067,.321,.344, .39,.267,-.103),
            (1640,.282,.254,.25, .379,.394,-.168),
            (1642,.331,.239,-.232, .302,.148,-.247),
            (1645,.168,.257,-.431, .135,.076,-.417),
            (1650,.248,.372,-.331, .149,.184,-.219),
            (1660,.213,.323,-.241, -.023,.184,.24)])
        boots = _sweep(f,[
            (1617,.121,-.672,-.17, .358,-.535,-.11, .21,-.35,.37, .47,-.23,.16),
            (1629,.167,-.712,-.19, .49,-.425,-.23, .24,-.31,.26, .46,-.05,.25),
            (1632,.439,-.592,-.16, .708,-.067,-.099, .41,-.29,.21, .422,.144,.134),
            (1635,.549,-.479,-.187, .756,.139,-.069, .325,-.34,.103, .463,.219,.113),
            (1638,.642,-.368,-.178, .736,.065,.11, .32,-.39,.16, .493,-.03,.259),
            (1640,.818,-.171,.044, .199,.764,-.231, .412,-.21,.24, .061,.464,-.12),
            (1642,-.535,-.476,-.279, -.434,.449,.164, -.426,-.291,.042, -.44,.058,.256),
            (1644,-.659,-.465,.119, -.445,.094,-.322, -.424,-.142,.18, -.365,-.16,-.137),
            (1646,-.568,-.446,.328, -.573,-.039,-.012, -.291,-.239,.301, -.317,-.189,-.16),
            (1651,-.46,-.606,.367, -.591,-.229,.138, -.311,-.222,.325, -.302,-.225,-.11),
            (1660,-.564,-.471,.36, -.337,-.504,.285, -.34,-.17,.325, -.195,-.345,.126)])
        focus(c,min(11.5,flight[2]),8.8)
        return _perform(s,c,flight,hands,boots,(12.-29.*ease(f,1633,1643),-11.,-7.))
    if k == 36:
        # Lock the lens to the masonry: only the runner and live silk move.
        _lens(c,V(0.,8.35,1.84),0.,.017,0.,554.)
        flight = _sweep(f,[
            (1845,1699,44,5.87,155,14,.27,16),(1854,835,62,3.74,153,18,.212,12),
            (1857,569,78,3.42,155,19,.144,8),(1859,355,92,3.21,151,28,.109,9),
            (1860,251,104,3.014,149,31,.068,9),(1861,145,112,2.84,154,41,.031,13),
            (1862,23,116,2.716,161,49,.01,18),(1864,-237,124,2.56,167,57,-.15,21),
            (1873,-1368,161,5.46,191,89,-.36,27)])
        hands = _sweep(f,[
            (1845,-.48,-.10,.153, .292,.286,-.236),
            (1857,-.511,.061,.132, .477,.022,-.216),
            (1860,-.563,-.035,.149, .487,-.036,-.243),
            (1862,-.532,.063,.193, .492,.129,-.12),
            (1873,-.454,.23,.212, .273,.28,-.117)])
        boots = _sweep(f,[
            (1845,.56,-.422,-.199, .423,.127,-.147, .36,-.353,.084, .377,-.171,-.1),
            (1857,.644,-.337,-.314, .581,.031,-.242, .33,-.329,-.11, .42,-.179,-.096),
            (1859,.686,-.315,-.294, .606,.067,-.203, .342,-.316,.028, .408,-.139,-.166),
            (1860,.698,-.202,-.226, .625,.023,-.188, .396,-.212,.125, .422,-.23,-.087),
            (1862,.737,-.082,-.139, .809,.171,-.072, .391,-.164,.121, .455,-.084,-.042),
            (1865,.779,.158,-.135, .674,.326,.016, .448,-.054,.212, .449,.064,-.043),
            (1873,.468,-.25,-.26, .519,.265,-.221, .435,-.28,.16, .408,.054,-.217)])
        focus(c,7.83-4.12*beat(f,1855,1859,1861,1865),11.8)
        return _perform(s,c,flight,hands,boots,(8.+8.*ease(f,1856,1864),-14.,-8.))
    return original(s,c,f,k,h)


def _materials():
    # A little reflected cool sky remains on the shadow sides of the mouldings.
    for name,col,r,m,e in [
        ('Ink','0b121b',.47,.16,.0),('Iron','273441',.37,.42,.029),
        ('Brass','8a7052',.28,.73,.015),('Pewter','71808a',.28,.71,.037),
        ('Reveal','36444e',.53,.22,.078),('Seal','131d24',.40,.23,.033),
        ('Ovolo','73716a',.52,.12,.071),('Slate','4d5357',.68,.0,.044),
        ('Bluewash','446276',.63,.041,.107),('Console','111920',.35,.14,.028),
        ('Coffer','343d45',.624,.035,.062),('Tungsten','ffa351',.52,.09,.97),
        ('Gilt','d49041',.32,.28,1.116),('Rail','485a66',.45,.38,.056),
        ('Pier shadow','182431',.653,.09,.094),('Return','273b4d',.639,.028,.084),
        ('Gallery lime','4b6778',.544,.087,.104),('Reed','2d4050',.587,.062,.078),
        ('Base','121d28',.756,.043,.053),('Vellum','cbe2e7',.59,.025,.242),
        ('Ice','95b7c2',.116,.70,.19),('Glint','e9f6fb',.09,.42,1.57),
        ('Shade','222930',.68,.0,.04),('Velvet','19191c',.85,.04,.0),
        ('Paper','a89e88',.64,.0,.03),('Chart','356184',.42,.085,.125),
        ('LCD','29546f',.61,.048,.389),('Tube','ffc781',.47,.0,3.7),
        ('Cove','ffefcf',.56,.0,1.78),('Leaf','233c23',.78,.0,.048),
        ('Bay','426135',.79,.0,.043),('Trunk','3a2e21',.67,.0,.009),
        ('Satin','88a4b5',.32,.39,.31)]:
        A.mat('Or '+name,col,r,m,em=e)
    for name,col,dark,grain,r,m,e in [
        ('Wall','777875','52595d',(4.,8.,4.),.58,.03,.076),
        ('Timber','49342d','211a1a',(22.,17.,1.5),.44,.07,.022),
        ('Marble','878d91','58646c',(2.6,2.1,.87),.31,.08,.011),
        ('Chair','293b48','13202c',(59.,62.,63.),.66,.08,.029),
        ('Mural','c9d9dd','719cb5',(1.46,.721,4.39),.52,.056,.618),
        ('Sky','fff6de','e5f5fa',(.036,.036,.062),.99,0.,4.59),
        ('Haze','fff9f0','bbd2dc',(.521,.415,.14),.77,.07,3.42),
        ('Pier','b3cfda','a4bfcd',(.57,.29,.234),.71,.05,2.82)]:
        A.mat('Or '+name,col,r,m,dark,grain,em=e)


class _Wall:
    """The local x-axis is the face of the wall. Local +y points into the room."""
    def __init__(self,b,origin,az):
        self.b=b
        self.origin=Vector(origin)
        self.az=radians(az)
        self.r=Quaternion(Z,self.az).to_matrix()

    def p(self,x,y,z):
        return self.origin+self.r @ V(x,y,z)

    def box(self,x,y,z,w,t,h,m):
        self.b.box(self.p(x,y,z),(w,t,h),'Or '+m,self.r)

    def lamp(self,title,x,y,z,X1,Y1,Z1,power,size,color):
        return A.lamp(self.b.col,A.ALL,'Office   /   '+title,self.p(x,y,z),
                      self.p(X1,Y1,Z1),power,color,size)

    def pilaster(self,x,y,w,d,hi,light=False):
        self.box(x,y,hi*.5,w,d,hi,'Slate')
        self.box(x,y+d*.5,hi*.5,w,.067,hi,'Wall')
        num=max(5,int(w/.059))
        for i in range(num):
            a=x+w*((i+.5)/num-.5)
            self.box(a,y+d*.5+.045,hi*.5,.034,.039,hi,'Ovolo')
            if i in (0,num-1):
                self.box(a,y+d*.5+.071,hi*.5,.027,.029,hi,'Pewter')
        for z,t,c in ((.14,.28,'Seal'),(.302,.039,'Pewter'),
                      (hi-.116,.237,'Reveal'),(hi-.231,.032,'Pewter')):
            self.box(x,y,z,w+.086,d+.154,t,c)
        if light:self.sconce(x,y+d*.5+.084,2.76)

    def sconce(self,x,y,z,dim=False):
        self.box(x,y,z,.167,.062,.468,'Iron')
        self.box(x,y+.069,z,.098,.103,.353,'Tungsten' if dim else 'Tube')
        for k in (-.196,0.,.196):
            self.box(x,y+.094,z+k,.194,.178,.057,'Brass')
        for j in (-1,1):
            self.box(x+.054*j,y+.142,z,.014,.024,.369,'Brass')
        self.lamp('Brass cup',x,y+.249,z,x,y,z,1.9 if dim else 7.4,
                  (.142,.467),(1.,.391,.117))

    def bank(self,lo,hi,spans,sill,top,ceiling,narrow=False):
        # Deep openings, divided upper lights and physical stops. Leave the
        # breakaway muntins in separate batches to give way on impact.
        blocks=[]
        left=lo
        for x,w,hit in sorted(spans):
            a,b=x-w*.5,x+w*.5
            if a>left:blocks.append((left,a))
            left=b
            self.box(x,-.089,sill*.5,w+.028,.35,sill,'Timber')
            self.box(x,-.089,(ceiling+top)*.5,w+.038,.35,ceiling-top,'Wall')
            self.box(x,.067,sill-.048,w+.245,.43,.087,'Iron')
            self.box(x,.11,sill-.01,w+.298,.449,.031,'Pewter')
            self.box(x,.106,top+.083,w+.228,.221,.152,'Seal')
            self.box(x,.166,top+.156,w+.279,.183,.031,'Reveal')
            self.box(x,.053,top-.007,w+.126,.244,.046,'Iron')
            for sd in (-1,1):
                edge=x+sd*w*.5
                self.box(edge+.062*sd,.078,(sill+top)*.5,.146,.237,top-sill+.231,'Seal')
                self.box(edge+.129*sd,.179,(sill+top)*.5,.037,.089,top-sill+.213,'Iron')
                self.box(edge+.024*sd,.148,(sill+top)*.5,.035,.074,top-sill+.073,'Reveal')
                self.box(edge+.019*sd,.198,(sill+top)*.5,.012,.021,top-sill+.084,'Pewter')
            for j in range(1,7):
                z=sill+(top-sill)*j/7.
                if hit and j in (2,3,4,5):
                    for sd in (-1,1):
                        stub=.043+.016*((j+sd)%3)
                        self.box(x+sd*(w-stub)*.5,.042,z,stub,.06,.046,'Iron')
                    continue
                t=.021 if narrow else (.034 if j%2==0 else .068)
                self.box(x,.053,z,w+.06,.058,t,'Iron')
                self.box(x,.081,z+.5*t,w+.06,.014,.009,'Pewter')
            for sd in (-1,1):
                for begin,end in ([(0.,2.),(5.,7.)] if hit else [(0.,7.)]):
                    length=(top-sill)*(end-begin)/7.
                    self.box(x+sd*w*.34,.018,sill+begin*(top-sill)/7.+length*.5,
                             .018,.031,length,'Iron')
            if hit:_break(self,x,w,sill,top,hit)
        if hi>left:blocks.append((left,hi))
        for a,b in blocks:
            x=(a+b)*.5
            self.box(x,-.083,ceiling*.5,b-a+.005,.332,ceiling,'Wall')
            self.box(x,.101,.559,b-a+.008,.069,1.119,'Slate')
            self.box(x,.16,1.111,b-a+.008,.127,.084,'Iron')
            self.box(x,.171,1.156,b-a+.008,.096,.019,'Pewter')
            self.box(x,.157,.124,b-a+.014,.189,.25,'Seal')
        self.box(.5*(lo+hi),.084,ceiling-.073,hi-lo,.322,.147,'Iron')
        self.box(.5*(lo+hi),.113,ceiling-.173,hi-lo,.191,.064,'Reveal')


def _visible(o,first,last):
    for f,hidden in ((first-1,True),(first,False),(last,False),(last+1,True)):
        o.hide_render=o.hide_viewport=hidden
        for p in ('hide_render','hide_viewport'):o.keyframe_insert(p,frame=f)
    A.constant(o)


def _break(w,x,width,sill,top,hit):
    """Toughened sash kicks toward the travel direction, splinters fall under g."""
    col=w.b.col
    window=A.Batch(col,'Office   /   Breakaway sash   '+str(hit))
    pane=_Wall(window,w.origin,w.az*180/pi)
    unit_h=(top-sill)/7.
    for j in range(2,6):
        pane.box(x,.043,sill+unit_h*j,width-.075,.062,.051 if j%2 else .034,'Iron')
    for sd in (-1,1):
        pane.box(x+sd*width*.34,.018,(top+sill)*.5,.019,.032,3.*unit_h,'Iron')
    _visible(window.finish(),1617,hit-1)
    rng=Random(hit)
    U=rng.uniform
    if hit==1623:
        milk=A.Batch(col,'Office   /   Incoming frosted light')
        _Wall(milk,w.origin,w.az*180/pi).box(x,-.014,(sill+top)*.5,width,.006,top-sill,'Sky')
        _visible(milk.finish(),1617,1621)
    # Keep the intact sash independent from the cut edges, which remain after impact.
    shards=A.Batch(col,'Office   /   Splintered stops   '+str(hit))
    for j in range(27):
        sd=rng.choice((-1.,1.))
        dz=U(2.03,4.91)*unit_h+sill
        a=w.p(x+sd*width*.491,.047,dz)
        b=w.p(x+sd*(width*.5-U(.029,.123)),U(.013,.078),dz+U(-.057,.111))
        c=w.p(x+sd*width*.499,.046,dz+U(.035,.126))
        i=shards.push((a,b,c))
        shards.poly((i,i+1,i+2),rng.choice(('Or Glint','Or Ice','Or Iron')))
    _visible(shards.finish(),hit,1660)
    for j in range(54):
        b=A.Batch(col,'Sash %d   /   chip %02d'%(hit,j))
        for sub in range(3):
            L=U(.034,.144)*(1.54 if j<7 else .78)
            dx,dy,dz=U(-.144,.144),U(-.044,.044),U(-.19,.183)
            verts=[(dx,dy,dz),(dx+L*.56,dy+.084*L,dz+.35*L),
                   (dx+L*.17,dy+.229*L,dz+L*1.45)]
            i=b.push(verts+[(a,c+.004,d) for a,c,d in verts])
            mat=rng.choice(('Or Pewter','Or Glint','Or Ice','Or Ice','Or Haze'))
            for face in ((0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)):
                b.poly(tuple(i+k for k in face),mat)
        chip=b.finish()
        start=hit+rng.choice((0,0,0,1,2))
        _visible(chip,start,1660)
        src=w.p(x+U(-.49,.49),.049,(sill+top)*.5+U(-.53,.54))
        direction=1. if hit==1623 else -1.
        vel=w.r @ V(U(-2.65,2.65),direction*U(-1.1,7.92),U(-2.64,4.79))
        angular=V(U(-15.,17.),U(-11.,18.),U(-14.,12.))
        for n in range(0,1661-start,2):
            t=n/23.976
            chip.location=src+vel*t-Z*(4.905*t*t)
            chip.rotation_euler=Vector((.0,.0,w.az))+angular*t
            chip.keyframe_insert('location',frame=start+n)
            chip.keyframe_insert('rotation_euler',frame=start+n)


def _horizon(col,k):
    # Overexposed exterior. Real skyline masses at 42–72 m retain parallax
    # through the different reveals. No flat backing, image or UVs.
    sky=A.Batch(col,'Office   /   Daylight vault')
    sky.round((0.,0.,0.),(88.,89.,100.),'Or Sky',56,28)
    sky=sky.finish()
    sky.visible_shadow=False
    sky.visible_diffuse=False
    b=A.Batch(col,'Office   /   Distant setback towers')
    rng=Random(944+k)
    U=rng.uniform
    for j in range(103):
        angle=U(-.79,1.95 if k==30 else .81)
        d=U(42.,71.)
        x,y=sin(angle)*d,-cos(angle)*d
        h=U(-9.,-3.8) if k==36 else U(-12.,-6.7)
        w,t=U(.88,3.85),U(1.38,4.36)
        dye=rng.choice(('Or Pier','Or Haze','Or Haze'))
        b.box((x,y,h-9.),(w,t,18.),dye)
        b.box((x+.12,y,h+.296),(w*.711,t*.61,.593),dye)
        if j%3:
            b.box((x,y,h+.78),(w*.49,t*.371,.549),'Or Haze')
            b.rod((x,y,h+.837),(x,y,h+U(1.126,1.987)),.028,dye,5)
        for i in range(5):
            b.box((x,y,h-.289-.612*i),(w+.037,t+.039,.172),'Or Haze')
    o=b.finish()
    o.visible_shadow=False


def _chair(b,x,y,az):
    a=Quaternion(Z,radians(az)).to_matrix()
    def pt(u,v,z):return V(x,y,z)+a @ V(u,v,0.)
    # Bent back rail and wheeled five-spoke base.
    b.rod(pt(0.,0.,.104),pt(0.,0.,.472),.034,'Or Pewter',10)
    b.box(pt(0.,0.,.439),(.463,.438,.078),'Or Chair',a)
    b.box(pt(0.,-.21,.592),(.073,.058,.349),'Or Pewter',a)
    for j in range(-3,4):
        u=j*.063
        b.box(pt(u,-.252+.92*u*u,.759-.85*u*u),(.066,.077,.301),
              'Or Chair',a @ Quaternion(Z,1.67*u).to_matrix())
    for j in range(5):
        r=2.*pi*j/5.+.32
        p=pt(.265*cos(r),.265*sin(r),.055)
        b.rod(pt(0.,0.,.171),p,.014,'Or Pewter',7)
        b.round(p-Z*.019,(.029,.024,.034),'Or Ink',7,4)


def _desk(col):
    b=A.Batch(col,'Office   /   Watch desk and signal lamps',bevel=.003)
    # The near desk sits under the right edge of the action, not in the
    # shoulder path. Very low-luminance instruments, not luminous blocks.
    x=-2.294
    y=3.346
    b.box((x,y,.741),(3.416,1.231,.083),'Or Console')
    b.box((x,y+.486,.349),(3.28,.141,.697),'Or Ink')
    for dx in (-1.58,1.58):
        b.box((x+dx,y,.344),(.097,1.184,.711),'Or Iron')
    for xx in (-1.78,-2.505):
        b.box((xx,y+.061,.811),(.388,.23,.057),'Or Ink')
        b.box((xx,y+.006,1.021),(.051,.055,.465),'Or Iron')
        b.box((xx,y,1.358),(.709,.063,.424),'Or Ink')
        b.box((xx,y+.034,1.359),(.678,.009,.388),'Or LCD')
        for i in range(3):
            r=.071+.026*i
            path=[(xx+r*cos(j*.19635),y+.041,1.361+r*sin(j*.19635)) for j in range(33)]
            b.line(path,.0025,'Or Chart',5)
        for i in range(7):
            b.box((xx+.239,y+.043,1.423-.021*i),(.086-.008*(i%4),.005,.004),'Or Chart')
        b.box((xx+.28,y+.036,1.156),(.018,.006,.006),'Or Satin')
    b.box((-1.064,y-.046,1.044),(.573,.391,.519),'Or Ink')
    for i in range(7):
        b.box((-1.132,y+.152,1.176-.038*i),(.288,.012,.014),'Or Iron')
    p=V(-.729,y-.231,.796)
    b.rod(p,p+Z*.032,.147,'Or Pewter',16)
    q=p+V(.137,0.,.396)
    tip=q+V(-.155,0.,.203)
    b.rod(p,q,.015,'Or Pewter',9)
    b.rod(q,tip,.013,'Or Pewter',9)
    b.rod(tip,tip+V(-.099,0.,-.116),.041,'Or Iron',14,.113)
    for j in range(5):
        b.box((-.851,y+.183,.789+j*.013),(.256,.321,.013),'Or Paper',(0.,0.,.098*j))
    b.finish()
    b=A.Batch(col,'Office   /   Radiators and ducts')
    for xx in (1.073,-.609):
        for i in range(22):
            b.box((xx-.351+i*.033,.288,.278),(.019,.224,.391),'Or Seal')
        for z in (.118,.398,.463):
            b.box((xx,.347,z),(.859,.212,.046),'Or Pewter')
        for sd in (-1,1):
            b.rod((xx+sd*.394,.371,.0),(xx+sd*.394,.371,.411),.03,'Or Pewter',8)
    for i in range(3):
        b.box((2.278,1.114,.297+.194*i),(.632,.829,.188),'Or Iron')
    b.box((2.278,1.114,.823),(.626,.747,.048),'Or Ink',(.24,0.,0.))
    b.finish()


def _decor(col):
    # The return wall is seen only after the pan. Reading table, shaded
    # standard, leather visitor chairs, fluted panelling and framed oil.
    b=A.Batch(col,'Office   /   Club seating')
    for x in (5.473,6.183):
        for i,y in enumerate((3.371,4.105,4.938,5.684,6.463,7.264,8.052,8.763)):
            _chair(b,x,y,80.+13.*sin(1.73*i+2.25*x))
    b.box((5.328,6.761,.493),(.658,2.024,.045),'Or Timber')
    for sd in (-1,1):
        b.rod((5.329,6.761+sd*.714,.03),(5.329,6.761+sd*.714,.481),.028,'Or Pewter',10)
    b.finish()
    b=A.Batch(col,'Office   /   Walnut panelling')
    b.box((.28,11.936,2.135),(13.326,.201,4.27),'Or Slate')
    for i in range(80):
        b.box((i*.083+.066,11.832,2.074),(.024,.029,4.148),'Or Coffer')
    for z in (.118,1.019,2.761,4.028):
        b.box((3.445,11.801,z),(6.66,.071,.044),'Or Rail')
    # Lamp projects just outside the first window, leaving the gap clear.
    b.box((4.137,11.408,.689),(3.13,.803,.067),'Or Timber')
    for dx in (-1.44,1.44):
        b.box((4.137+dx,11.432,.348),(.081,.664,.672),'Or Ink')
    x,y=4.462,11.407
    b.rod((x,y,.731),(x,y,.764),.186,'Or Ink',24)
    b.rod((x,y,.742),(x,y,1.581),.029,'Or Brass',10)
    b.rod((x,y,1.243),(x,y,1.658),.29,'Or Shade',32,.265)
    for z in (1.241,1.658):
        b.rod((x,y,z),(x,y,z+.012),.294 if z==1.241 else .268,'Or Ink',31)
    for i in range(7):
        b.box((3.78+.024*sin(i),11.286,.734+.014*i),(.415,.294,.012),
              'Or Paper' if i%3 else 'Or Ink',(0.,0.,.06-.039*i))
    # Cross wall closes the end of the visitor gallery. Its perspective
    # runs against the side windows as the nodal head sweeps through 58°.
    wall=_Wall(b,(0.,5.445,0.),0.)
    wall.box(4.738,.019,2.056,3.822,.153,4.112,'Timber')
    for j in range(10):
        wall.box(2.863+.414*j,.126,2.056,.053,.067,4.11,'Iron')
    wall.box(4.731,.194,2.029,3.017,.093,1.775,'Ink')
    wall.box(4.731,.249,2.029,2.906,.049,1.677,'Brass')
    wall.box(4.731,.282,2.029,2.854,.032,1.626,'Mural')
    for x in (3.028,6.424):
        wall.sconce(x,.181,2.156)
        wall.box(x,.355,2.154,.153,.031,.057,'Gilt')
    for z in (.174,1.033,3.815,4.034):
        wall.box(4.737,.172,z,3.804,.096,.054,'Seal')
    b.finish()


def _plant(col):
    # A narrow laurel on the downstage left return. Leaves are curved
    # face strips in the plant's own branch frame.
    b=A.Batch(col,'Office   /   Bay laurel')
    rng=Random(28)
    U=rng.uniform
    x,y=2.553,5.678
    b.rod((x,y,.009),(x,y,.897),.167,'Or Timber',18,.246)
    b.rod((x,y,.883),(x,y,.946),.262,'Or Brass',22)
    b.rod((x,y,.943),(x,y,.959),.237,'Or Ink',16)
    for j in range(18):
        base=V(x+U(-.081,.081),y+U(-.081,.081),.948)
        tip=V(x+U(-.241,.252),y+U(-.194,.22),U(1.73,2.901))
        b.rod(base,tip,.015,'Or Trunk',6,.006)
        for i in range(31):
            stem=base.lerp(tip,U(.52,1.))
            a=U(0.,2.*pi)
            axis=V(cos(a),sin(a),U(-.61,1.1))
            side=V(-sin(a),cos(a),U(-.95,.95))
            p=stem+axis*U(.06,.255)
            b.rod(stem,p,.0029,'Or Trunk',4)
            rows=[]
            for n in range(5):
                t=n*.25
                center=p+axis*t*.116+Z*(.065*t-.102*t*t)
                wide=sin(pi*t)*.039
                rows.append([center-side*wide,center+Z*wide*.36,center+side*wide])
            b.grid(rows,'Or Bay' if rng.random()<.45 else 'Or Leaf')
    b.finish()


def _corner(col):
    _horizon(col,30)
    b=A.Batch(col,'Office   /   North and west casement banks',bevel=.0022)
    front=_Wall(b,(0.,0.,0.),0.)
    front.bank(-7.38,6.79,[(-5.886,1.16,0),(-3.357,1.17,0),
                (-.629,1.142,1623),(1.049,1.142,0)],.628,3.372,4.135)
    front.pilaster(-2.01,.191,.483,.392,4.138)
    front.pilaster(1.984,.207,.293,.324,4.126)
    front.sconce(2.628,.146,2.78)
    side=_Wall(b,(6.64,0.,0.),90.)
    side.bank(-.19,11.934,[(6.972,1.133,0),(8.69,1.133,0),(10.427,1.165,1646)],
              .628,3.372,4.135)
    side.pilaster(11.576,.193,.295,.341,4.135)
    side.pilaster(6.065,.18,.307,.358,4.135)
    b.box((-7.413,5.381,2.09),(.24,14.23,4.18),'Or Slate')
    b.box((0.,5.827,-.108),(15.232,12.368,.215),'Or Marble')
    for x in (-2.114,1.986):
        b.box((x,5.274,.001),(.122,10.771,.005),'Or Iron')
    for i in range(10):
        b.box((0.,.36+i*1.21,.001),(14.448,.007,.003),'Or Reveal')
    b.box((0.,5.843,4.252),(15.46,12.59,.242),'Or Coffer')
    for x in (-3.16,-1.636,.0,1.646,3.168,5.71):
        b.box((x,5.86,4.077),(.126,11.724,.134),'Or Iron')
        b.box((x,5.86,4.014),(.094,11.724,.028),'Or Coffer')
    for y in (.369,2.39,4.626,6.913,9.327,11.512):
        b.box((0.,y,4.074),(13.422,.148,.139),'Or Seal')
        b.box((0.,y,4.011),(13.43,.084,.023),'Or Coffer')
    for x in (-.747,.537):
        for y in (1.652,3.206,4.919):
            b.box((x,y,4.081),(.998,1.331,.127),'Or Coffer')
            b.box((x,y,4.004),(.629,.904,.062),'Or Seal')
            b.box((x,y,3.964),(.452,.621,.034),'Or Cove')
            for i in range(3):
                b.box((x+(i-1)*.119,y,3.945),(.009,.713,.006),'Or Pewter')
    # Paired pilasters flank the lens, beyond the stunt run.
    for x in (2.159,3.534,-2.681):
        front.pilaster(x,3.875,.389,.511,4.154)
    front.box(2.842,3.919,2.069,1.075,.331,4.138,'Timber')
    for j in range(18):
        front.box(2.389+.053*j,4.096,2.061,.024,.038,4.122,'Seal')
    front.sconce(2.946,4.112,2.874,dim=True)
    front.box(2.501,4.175,2.097,.317,.136,.24,'Ink')
    for j in range(35):
        b.box((-3.072,4.591,2.307+.053*j),(1.511,.061,.014),'Or Iron',
              (.201,0.,-.243))
    for y in (2.69,3.686,4.576):
        b.box((-2.814,y,2.033),(.061,.091,4.066),'Or Seal')
    b.finish()
    _desk(col)
    _decor(col)
    _plant(col)
    # North book lights and the fluted returns are entirely inside the
    # room's instance; none of these lights leak into exterior plates.
    front.lamp('North casement',.051,.253,2.425,-.463,4.641,1.31,193.,
               (2.719,2.289),(.468,.745,1.))
    front.lamp('Floor reflection',.046,1.159,2.193,.154,2.03,.0,39.,
               (1.969,1.407),(.787,.89,.975))
    front.lamp('Pilaster reflection',1.056,5.544,2.889,2.224,4.159,2.309,19.,
               (1.466,1.314),(.641,.821,.971))
    front.lamp('Office return',-2.581,7.762,2.724,.174,7.129,1.991,12.,
               (2.204,1.371),(.347,.627,.894))
    side.lamp('Three lights',8.094,.284,2.16,8.238,3.201,1.47,151.,
              (4.778,2.393),(.666,.816,1.))
    side.lamp('Shade bounce',9.767,2.927,3.071,11.309,2.116,1.506,45.,
              (1.168,1.874),(.724,.793,.89))


def _streak(col):
    _horizon(col,36)
    # Forty-five degree facade crossing: the line of four sills recedes to
    # the right. The nearest pilaster stands a metre proud of the glass.
    b=A.Batch(col,'Office   /   Fluted long gallery',bevel=.0017)
    t=7.23/sqrt(2.)
    w=_Wall(b,(t,8.35-t,0.),45.)
    w.bank(-23.36,1.974,[(-15.699,2.684,0),(-10.47,2.328,0),
           (-6.529,1.367,0),(-4.491,1.42,0)],.123,3.252,4.235,True)
    for x,y,width,depth in [
        (-2.942,.337,.728,.552),(-6.674,.244,.653,.417),
        (-7.481,.337,.623,.599),(-8.671,.442,1.115,.761),
        (-9.451,.205,.386,.266),(-12.753,.214,.465,.263),
        (-13.617,.37,.905,.574),(-17.644,.431,1.733,.754)]:
        w.pilaster(x,y,width,depth,4.215)
    # Bridging panels read as a single structural pier in front of the gap.
    w.box(-8.141,.263,2.11,2.41,.411,4.227,'Seal')
    for x in (-6.801,-7.005,-7.82,-8.161,-9.273):
        w.box(x,.806,2.101,.038,.046,4.202,'Pewter')
        for z in (.436,1.831,2.769):
            w.box(x,.821,z,.056,.065,.035,'Brass')
    w.box(-11.241,6.709,-.457,30.343,14.447,.159,'Base')
    w.box(-11.241,.018,-.227,30.343,.473,.483,'Base')
    w.box(-11.241,6.709,4.368,30.343,14.447,.331,'Slate')
    for x in (-4.22,-6.165,-10.491,-15.827):
        w.box(x,6.53,4.055,.177,13.049,.282,'Iron')
    w.box(-11.62,.372,3.794,26.231,.718,.172,'Seal')
    w.box(-11.62,.343,3.681,26.231,.486,.044,'Pewter')
    w.box(-11.62,.387,3.634,26.231,.417,.062,'Reveal')
    gallery=b.finish()
    # Aged blue-grey paint on the gallery side, dark matte reveals instead
    # of the polished, high-reflectance trim used in the other room.
    paints={'Wall':'Gallery lime','Ovolo':'Reed','Slate':'Return',
            'Seal':'Pier shadow','Pewter':'Rail','Reveal':'Return','Iron':'Pier shadow'}
    for i,name in enumerate(b.mx):
        key=name[3:]
        if key in paints:
            gallery.data.materials[i]=A.MAT['Or '+paints[key]]
    for i,(x,p) in enumerate([(-4.392,112.),(-6.481,42.),(-10.403,101.),(-15.802,77.)]):
        w.lamp('Gallery bay '+str(i),x,.164,2.097,x+.623,4.87,1.186,
               p,(1.064,2.841),(.498,.767,1.))
    w.lamp('West rake',-3.473,3.83,2.739,-7.576,.681,1.821,21.,
           (2.429,2.37),(.431,.758,.97))
    w.lamp('Long blue return',-2.533,7.61,2.878,-2.541,4.741,1.67,27.7,
           (2.31,1.41),(.672,.836,.98))
    # Old diagonal braces above and below the runner, offset in depth so
    # that glancing rays catch the individual fibres rather than a white band.
    b=A.Batch(col,'Office   /   Corner stays')
    for i,(p,q) in enumerate([
        ((3.92,2.68,.551),(-4.226,.049,1.429)),
        ((3.8,2.306,.518),(-4.317,.077,1.384)),
        ((3.761,2.45,.434),(-4.14,-.041,1.307)),
        ((3.419,2.193,.421),(-4.561,-.09,1.096)),
        ((3.19,1.91,2.537),(-4.391,.047,1.354)),
        ((3.167,1.713,2.601),(-4.47,.163,1.491)),
        ((3.611,1.531,4.189),(-4.26,-.166,2.625)),
        ((3.413,1.385,4.267),(-4.494,-.121,2.704))]):
        start,end=V(*p),V(*q)
        pts=[start.lerp(end,j/8.)-Z*(sin(j*pi/8.)*(.015+.006*(i%3))) for j in range(9)]
        b.line(pts,.0034 if i%3 else .0052,'Or Satin',6)
    b.finish()


def _tether(col,k):
    lo,hi=(1626,1660) if k==30 else (1857,1873)
    if any(f not in _grips for f in range(lo,hi+1)):
        return
    data=bpy.data.curves.new('Office   /   Loaded sling   '+str(k),'CURVE')
    data.dimensions='3D'
    data.bevel_depth=.00405 if k==30 else .00374
    data.bevel_resolution=1
    data.materials.append(A.MAT['Or Satin'])
    ob=bpy.data.objects.new(data.name,data)
    col.objects.link(ob)
    _visible(ob,lo,hi)
    line=data.splines.new('POLY')
    line.points.add(16)
    for f in range(lo,hi+1):
        p=_grips[f]
        if k==30:
            q=V(3.179,4.161,3.426)
            # The line seats on the broken jamb after the wrist clears it.
            m=p.lerp(q,.425).lerp(V(6.614,9.86,2.306),ease(f,1645,1648))
        else:
            # The loose line drifts down after the glove leaves the frame.
            q=V(-4.316,.919,2.487-.791*ease(f,1860,1873))
            p=p.lerp(V(3.774,2.763,2.737),ease(f,1861,1865))
            m=p.lerp(q,.44)-Z*.008
        for j,pt in enumerate(line.points):
            t=j/16.
            v=(p.lerp(m,j/8.) if j<=8 else m.lerp(q,(j-8)/8.))
            v-=Z*(.016*sin(2.*pi*t)**2)
            pt.co=(*v,1.)
            data.keyframe_insert(data_path=pt.path_from_id('co'),frame=f)
    for fc in data.animation_data.action.fcurves:
        for x in fc.keyframe_points:
            x.interpolation='LINEAR'


def _shutter(scene):
    path='render.motion_blur_shutter'
    ad=scene.animation_data
    fc=ad.action.fcurves.find(path) if ad and ad.action else None
    base=scene.render.motion_blur_shutter
    # Preserve a pre-existing keyed shutter on both sides of both cuts.
    restore={f:fc.evaluate(f) if fc else base for f in (1616,1661,1844,1874)}
    keys={1617:.308,1621:.371,1629:.439,1635:.629,1639:.605,
          1644:.593,1649:.363,1655:.305,1660:.305,1845:.319,
          1855:.346,1857:.548,1860:.665,1863:.618,1866:.325,1873:.319}
    keys.update(restore)
    for f,value in sorted(keys.items()):
        scene.render.motion_blur_shutter=value
        scene.keyframe_insert(data_path=path,frame=f)
    fc=scene.animation_data.action.fcurves.find(path)
    for point in fc.keyframe_points:
        if point.co.x in keys:
            point.interpolation='CONSTANT' if point.co.x in (1616,1660,1844,1873) else 'LINEAR'
    scene.render.motion_blur_shutter=base


def interior(scene,r):
    _materials()
    _shutter(scene)
    # Replace just the two instance payloads: the keyed visibility, the
    # countdown POV, the exterior rig and the rest of the edit stay untouched.
    record={}
    for k,build in ((30,_corner),(36,_streak)):
        inst=next((o for o in scene.objects if o.instance_collection and
                   o.name.strip().startswith('Interior ') and
                   o.name.strip().endswith(str(k))),None)
        if inst is None:
            continue
        col=bpy.data.collections.new('Office   /   North gallery   '+str(k))
        build(col)
        _tether(col,k)
        inst.instance_collection=col
        r.setdefault('offices',[]).append(k)
        record[str(k)]={'objects':len(col.objects),
                        'lights':sum(o.type=='LIGHT' for o in col.objects),
                        'vertices':sum(len(o.data.vertices) for o in col.objects if o.type=='MESH')}
    # The original eight pairs are keyed by loom.net. Adjust the overall
    # spacing only; their individual action channels and flutter are retained.
    for o in scene.objects:
        if o.type=='CURVE' and 'Whip through glass' in o.name:
            o.scale.z=.49
            o.location.z=1.069
    r['north_gallery']=record
    return record

