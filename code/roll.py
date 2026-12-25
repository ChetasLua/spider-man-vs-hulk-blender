"""Native stunt unit / 07 to 18.

Sample the frozen R2 actions. Adjust only the free chains, aim the glass around
real subject contacts, and re-seat the physical silk on the revised wrist
sockets. Distances metres; measurements on the 480 x 200.5 action gate.
No footage, trackers, image data, render handlers or postprocessing.
"""
from math import radians, atan2, sin, cos, sqrt, pi
import bpy
from mathutils import Vector, Quaternion
from movement import (V,X,Y,Z,R,unit,align,planar,suf,chain,ease,beat,sat,limit,
                      Camera,Tracks,find_cast,rigpath)
from ballistic import spline, basis, leg, gate
from standoff import glove, fingers

TAKES={'Recovery':(456,519),'Burst':(520,622),'Corridor':(623,839),
       'Glance':(840,874),'Clap':(875,924),'Regency':(925,1034)}
STARTS=(456,472,481,520,571,623,711,765,840,875,925,976)
HERO={460,469,474,477,478,479,480,481,490,493,496,498,505,509,513,516,
      530,539,552,557,561,565,577,584,589,595,605,612,627,633,637,641,644,
      647,651,653,655,658,661,664,667,670,673,676,679,681,683,685,688,
      693,697,705,710,717,726,730,736,740,746,750,753,756,760,764,771,
      783,789,798,817,829,840,843,847,850,853,856,860,865,868,871,874,
      877,883,885,887,889,895,899,902,904,907,910,913,915,917,924,
      929,932,934,935,936,938,941,944,946,948,951,954,956,959,963,972,
      976,980,984,987,990,993,997,1002,1010,1024,1034}
SIDES=(-1,1)


def point(c,x,y,d,mm=None):
    k=c.width*d/(480.*(mm or c.l))
    return c.q@V((x-240.+480.*c.sx)*k,(100.25-y+480.*c.sy)*k,-d)


def rigged(scene,c):
    # The dolly and pan on 07/15 can be parented, constrained or in Euler
    # mode. Evaluate the dolly, leave all its channels and modifiers intact.
    if c.usable and c.ob.rotation_mode=='QUATERNION':return False
    scene.frame_set(c.f)
    ref=c.ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    c.p=ref.matrix_world.translation.copy()
    c.q=ref.matrix_world.to_quaternion()
    c.glass_only=True
    return True


def sensor(c,x,y,z):
    # Optical shift preserves the authored nodal point and lens rig.
    x=max(-29.,min(29.,x))
    y=max(-21.,min(21.,y))
    c.sx-=x/480.
    c.sy+=y/480.
    c.l*=z
    c.d.push('shift_x',c.f,(c.sx,),(c.ob.data.shift_x,))
    c.d.push('shift_y',c.f,(c.sy,),(c.ob.data.shift_y,))
    c.d.push('lens',c.f,(c.l,),(c.ob.data.lens,))


def orbit(c,o,x=0.,y=0.,roll=0.,pitch=0.,yaw=0.,zoom=1.,direct=False):
    v=c.uv(o)
    if v is None or v.z<.15:return
    if not direct:x+=v.x*.5;y+=v.y*.5
    l=c.l*zoom
    q=c.q@Quaternion(Y,radians(yaw))@Quaternion(X,radians(pitch))@Quaternion(Z,radians(roll))
    k=c.width*v.z/(480.*l)
    c.write(o-q@V((x-240.+480.*c.sx)*k,(100.25-y+480.*c.sy)*k,-v.z),q,l)


def steer(a,key,axis,to,w,cap):
    src=a.rot(key)@axis
    q=align(src,to)
    if q.angle>.00001:a.rotate(key,q@a.rot(key),min(1.,radians(cap)/q.angle)*w)


def rocker(a,side,to,w,cap=60.):
    """Move a bent elbow on its true circular locus. Both ends fixed, hand
    orientation fixed; fingers, prop and gauntlet contact are not IK estimates."""
    if w<.00001:return
    u,v,z=chain(side,False)
    shoulder=a.at(u)
    axis=unit(a.at(z)-shoulder)
    r=planar(a.at(v)-shoulder,axis)
    other=planar(to-shoulder,axis)
    angle=atan2(axis.dot(r.cross(other)),r.dot(other))
    turn=Quaternion(axis,w*max(-radians(cap),min(radians(cap),angle)))
    q1,q2,gl=(a.rot(k) for k in (u,v,z))
    a.rotate(u,turn@q1)
    a.rotate(v,turn@q2)
    a.rotate(z,gl)


def reach(a,c,side,goal,pole,curl,w,tip=None,dorsal=None):
    if w<=.00001:return
    k=suf(side)
    shoulder=a.at('UpperArm'+k)
    a.ik(side,False,shoulder+c.q@V(*goal),shoulder+c.q@V(*pole),w,rebuild=True)
    shaft=unit(a.at('Hand'+k)-a.at('Forearm'+k))
    d=c.q@V(*tip) if tip else shaft
    normal=c.q@V(*(dorsal or (side*.77,-.07,.53)))
    glove(a,side,d,normal,curl,w)


def recovery(f,c,s,h,switch,bank):
    if f<472:
        # Let the filament lead the amber core as it lifts from the slab.
        dx,dy,z=spline(f,[(456,6.,0.,1.),(460,9.4,1.,1.019),
                          (464,5.,.8,1.013),(467,1.,.5,1.),(471,0.,0.,1.)])
        if getattr(c,'glass_only',False):
            sensor(c,dx,dy,z)
            return
        if switch:
            p=Vector(bank(switch).read('location',f,switch.location))
            v=c.uv(p)
            if v is not None and v.z>.2 and -500.<v.x<1500.:
                gate(c,p,dx,dy,-.56,z)
                return
        c.d.push('shift_x',f,(c.sx-dx/480.,),(c.ob.data.shift_x,))
        c.d.push('shift_y',f,(c.sy+dy/480.,),(c.ob.data.shift_y,))
    elif f<481:
        # Elbow up and out. A snap of the two inside fingers, then close
        # around the case on 479. Both palm sockets remain in their binds.
        load=beat(f,471,475,478,480)
        s.rotate('Neck',s.rot('Neck')@R(-7.*load,2.*load,5.*load))
        s.rotate('Head',s.rot('Head')@R(-9.*load,4.*load,2.*load))
        rocker(s,-1,s.at('UpperArm.R')+c.q@V(-.236,.121,-.297),load,45.)
        rocker(s,1,s.at('UpperArm.L')+c.q@V(.38,-.214,-.131),.82*load,48.)
        if f<=478:s.fingers(-1,(.046,.835,.817,.057,.117),15.,load)
        dx,dy,roll,pitch,yaw=spline(f,[
            (472,1.,1.,-1.,-2.,1.),(476,-3.,4.,-2.,-3.,2.4),
            (478,-3.,5.,-1.2,-1.45,1.35),(480,-1.,.6,-.5,-1.,.44)])
        orbit(c,s.skull(),dx,dy,roll,pitch,yaw,.996)
    else:
        # Keep the index at die centre on all three presses. The arc of the
        # near elbow obscures the cartridge, not the fingertips or the amber.
        w=beat(f,488,495,507,514)
        click=beat(f,494,496,497,499)+.63*beat(f,502,504,505,507)+.89*beat(f,507,508,509,511)
        hand=s.at('Hand.R')
        rocker(s,-1,hand+c.q@V(-.338,-.18-.04*click,.026),w,29.)
        rocker(s,1,s.at('Hand.L')+c.q@V(-.34,.075,-.12),w,17.)
        if w:
            # Restore all fingertip positions by leaving their local pose alone.
            # The optical axis banks about the contacting digit itself.
            orbit(c,s.end('Index.03.R'),-1.5*w,3.1*w,-3.9*w,1.96*w,
                  -2.05*w,1.+.034*w+.004*click)


def burst(f,c,s,h):
    if f<571:
        pulse=beat(f,522,528,531,538)
        bank=beat(f,550,557,563,570)
        spill=beat(f,554,559,562,566)
        # The hooked legs and the left-hand grip are the actual R2 constraints.
        # A little life in the mask without sliding any of those contacts.
        face=s.rot('Head')
        s.rotate('Neck',s.rot('Neck')@R(2.*pulse-5.*spill,-4.*spill,2.7*bank))
        s.rotate('Head',face@R(5.*pulse-11.*spill,-7.8*spill,3.4*bank))
        rocker(s,1,s.at('UpperArm.L')+c.q@V(.34,-.021,-.195),spill,41.)
        reach(s,c,-1,(-.157,-.346,.292),(-.399,-.274,-.061),.234,
              spill,(-.16,-.963,.227),(-.83,.129,.378))
        steer(h,'Head',-Y,c.p-h.skull(),.32*pulse,31.)
        steer(h,'Head',-Y,h.skull()-c.p,.68*bank,36.)
        # Pull the giant's fist underneath his elbow instead of leading
        # with a foreshortened wrist almost as large as the head.
        reach(h,c,-1,(.46,-.863,.342),(.136,-.284,.65),.75,
              .784*spill,(.43,-.77,.184),(-.21,-.29,.91))
        dx,dy,roll,zoom=spline(f,[
            (520,.1,.2,-.1,1.),(529,3.,-1.,.4,1.012),(545,0.,0.,0.,1.),
            (554,1.,-.5,.6,1.012),(559,6.,-5.,1.5,1.033),
            (561,9.,-8.,1.7,1.052),(564,2.,-3.,.3,1.023),(570,0.,0.,0.,1.)])
        orbit(c,h.skull(),dx,dy,roll,.2*bank,-.91*bank,zoom)
    elif f<601:
        w=beat(f,573,584,590,599)
        hit=beat(f,580,588,590,597)
        spine,thorax,neck,face=(h.rot(k) for k in ('Spine','Chest','Neck','Head'))
        h.rotate('Spine',spine@R(-3.6*w,1.5*w,-3.3*hit))
        h.rotate('Chest',thorax@R(-5.8*w,5.3*w,-6.*hit))
        h.rotate('Neck',neck@R(3.*w,3.*hit,1.7*w))
        h.rotate('Head',face@R(1.*w,2.1*hit,4.9*w))
        reach(h,c,1,(.238,-.732,.52),(.657,-.515,.163),.332,.889*hit,
              (-.308,-.83,.234),(.92,.2,.372))
        reach(h,c,-1,(-.386,-.592,.656),(-.63,-.333,.139),.491,.58*w)
        orbit(c,h.skull(),-1.*hit,-6.6*w,.74*hit,.5*hit,-.5*hit,1.+.046*hit)
    elif f<618:
        # During the lens wipe the legs, waist and camera trajectory are
        # indivisible. Let the fingers lag that trajectory by two frames.
        fingers(s,1,.114,beat(f,601,606,610,616),11.)
        fingers(s,-1,.289,beat(f,604,609,612,617),7.)


# World-space guide section. The roll follows the car and the camera follows
# the line of action; the iris of the pursuing giant is a second aim target.
# Frame, near belt, far eye, range, focal length and unwrapped camera roll.
ROLL=[
 (632,224.,90.,201.,126.,1.88,23.81,-217.),
 (636,242.,99.,214.,95.,2.09,24.,-207.),
 (641,261.,144.,244.,69.,2.46,24.23,-196.),
 (645,246.,146.,266.,54.,2.71,24.36,-181.),
 (649,236.,141.,273.,62.,2.97,24.77,-166.),
 (653,234.,141.,285.,73.,3.04,24.89,-153.),
 (656,243.,123.,278.,82.,3.05,24.65,-143.),
 (659,253.,109.,251.,89.,3.02,24.01,-132.),
 (664,263.,101.,221.,87.,2.99,22.67,-107.),
 (668,269., 79.,221.,87.,2.59,22.9,-95.),
 (671,269., 74.,221.,79.,2.62,22.71,-84.),
 (675,279., 84.,214.,55.,2.79,22.58,-68.),
 (681,256.,100.,245.,39.,2.53,23.31,-43.),
 (685,245.,145.,233.,31.,2.59,23.66,-31.),
 (690,242.,137.,217.,44.,2.78,23.94,-20.),
 (696,240.,151.,209.,47.,2.89,24.31,-11.)]

# Pelvic, thoracic and neck offsets splined independently of the camera roll.
# Up/back vectors in the moving dolly basis, hip wind, spine bend, chin and
# gaze. Walk the long way round rather than allowing the hip to flip in place.
WHEEL=[
 (634,-.44,.57,.615, .28,-.35,.79, -15.,17.,-7.,  8.),
 (637, .22,.71,.413, .09,-.18,.96, -13.,24.,-5., -8.),
 (641, .627,.694,.231, .26,-.52,.87, -8.,18.,-9.,  8.),
 (645, .79,.48,.451, .11,-.59,.81,  7.,16.,-6., 14.),
 (649, .59,-.16,.77, .47,-.77,-.11,18.,25., 4., 17.),
 (653, .384,.046,.934, .52,-.753,-.47,17.,17., 9., -8.),
 (656, .423,.218,.827, .29,-.901,.173,15.,26.,-5.,-11.),
 (659, .164,.774,.568, .48,-.55,.751,  2.,19.,-9., -7.),
 (662,-.198,.908,.165, .31,-.061,.926,-11.,16.,-5., 7.),
 (664,-.366,.833,-.137, .263,.107,.851,-13.,17.,-7.,10.),
 (667,-.693,.724,-.127, .18,.035,.981,-19.,16.,-9.,15.),
 (670,-.959,-.154,-.251,-.091,.671,.546,-14.,22.,-6.,5.),
 (672,-.942,-.286,-.265, .01,.62,-.69,-9., 24.,-1.,-5.)]

# The wrist and ankle arcs are RELATIVE to the moving pelvis in metres. Every
# solve uses the unscaled rest lengths. The varying depth is what lets the
# nearer limbs overtake the belt and the far wrist wind back under a cable.
HANDS=[
 (634,-.31,.09,.513, .319,.421,.287, -.42,.226,.11, .51,.18,.29),
 (637,-.413,.316,.041, .485,.587,.441, -.45,.51,.18, .59,.389,.37),
 (641,-.468,.213,.01, .625,.677,.159, -.249,.484,.246, .661,.521,.072),
 (645,-.448,.014,.079, .691,.367,.303, -.32,.259,.271, .818,.174,.33),
 (649, .143,-.386,.497, .217,.025,.166, .36,-.46,.45, .091,.31,.47),
 (653, .351,-.416,.659, .015,-.026,.267, .464,-.243,.49, -.192,.257,.319),
 (655, .371,-.31,.64, -.043,.021,.235, .31,-.018,.78, -.237,.337,.211),
 (658,-.025,.503,.326, -.165,.236,.421, -.317,.319,.588, .311,.431,.787),
 (661,-.405,.855,.132, -.004,.728,.461, -.62,.467,.179, .363,.659,.299),
 (664,-.473,.778,-.084, .046,.979,.154, -.713,.496,.051, .193,.666,.042),
 (667,-.647,.55,.103, .19,.55,-.021, -.71,.233,.217, .163,.68,-.181),
 (670,-.649,.041,.493, -.239,-.365,.142, -.474,-.267,.065, -.22,-.39,-.18),
 (672,-.437,.181,.462, -.27,-.649,.47, -.22,.321,.234, -.416,-.387,.14)]
BOOTS=[
 (634,.142,-.49,-.295, .346,-.615,-.074, -.12,-.36,.48, .31,-.431,.38),
 (638,-.029,-.611,.085, .32,-.491,-.213, -.174,-.383,.49, .552,-.231,.41),
 (641,-.028,-.709,.101, .369,-.693,-.047, -.04,-.329,.34, .541,-.013,.371),
 (645,-.446,-.496,.012, .112,-.46,-.321, -.367,-.278,.472, .399,-.097,.435),
 (649,-.361,-.224,.04, -.366,-.416,-.323, .082,-.38,.301, -.521,-.148,.069),
 (653,-.164,-.329,.101, -.448,-.214,-.153, .071,-.508,.32, -.519,-.023,.073),
 (656,-.102,-.498,.014, -.446,-.481,-.159, .225,-.281,.263, -.415,-.16,.121),
 (660,-.364,-.652,.066, .278,-.681,-.21, -.56,-.21,.217, .456,-.294,.273),
 (664,-.169,-.546,.073, .486,-.529,-.112, -.065,-.261,.471, .237,-.209,.419),
 (667,.045,-.243,.048, .471,-.436,-.173, .23,-.479,.224, .681,-.129,.236),
 (670,.461,.375,.411, .589,-.043,-.012, .399,.048,.372, .51,.286,.062),
 (672,.388,.559,.254, .617,.078,.021, .391,.285,.397, .49,.319,.074)]
LAUNCHES=((627,1),(634,-1),(645,-1),(652,1),(660,-1),
          (669,1),(679,-1),(686,1),(697,-1),(704,1))


def cables(bank):
    # These are the PRISM polycurves already in the shot, not new geometry.
    rows=[]
    for ob in bpy.data.objects:
        if ob.type!='CURVE' or ob.parent or ob.library or ob.data.library:continue
        tag=next((n for n in (ob.name,ob.data.name) if n.startswith('Cast ') and 'filament' in n),None)
        if not tag or not ob.data.splines:continue
        n=tag.split()[1]
        if not n.isdecimal() or int(n)>=len(LAUNCHES):continue
        sp=ob.data.splines[0]
        if sp.type!='POLY' or len(sp.points)!=8 or ob.data.users!=1:continue
        tr=bank(ob.data)
        if not tr.ok or not tr.action:continue
        start,sd=LAUNCHES[int(n)]
        rows.append((start,sd,tr,ob.matrix_world.copy(),
                     [(k.path_from_id('co'),k.co.copy()) for k in sp.points]))
    return rows if len(rows)==30 and all(sum(1 for row in rows if row[0]==f)==3
                                         for f,_ in LAUNCHES) else ()


def cordwork(f,s,rows,out,verify=False):
    for start,sd,tr,m,pts in rows:
        if not start<=f<=min(start+12,710):continue
        hand=s.at('Hand'+suf(sd))
        org=m.inverted()@hand
        if verify:
            path,b=pts[0]
            error=1000.*(m@Vector(tr.read(path,f,b)[:3])-hand).length
            out['max_cord_mm']=max(out['max_cord_mm'],error)
            if error>.55:raise ValueError(('Roll / web readback mm',f,tr.ob.name,error))
            continue
        old=[Vector(tr.read(path,f,b)[:3]) for path,b in pts]
        arrive=ease(f,start-.25,start+3.)
        # Preserve the breaker anchor and arc shape. Correct the launch tip
        # during its three-frame outbound interval, then leave it untouched.
        nose=old[-1]+(org-old[0])*(1.-arrive)
        for i,(path,b) in enumerate(pts):
            u=i/7.
            p=org.lerp(nose,u)+(old[i]-old[0].lerp(old[-1],u))
            tr.push(path,f,(*p,b[3]),b)
        out['cord_samples']+=1


def safe(v,r=.14):
    return V(max(-1.754+r,min(1.754-r,v.x)),v.y,max(r,min(3.268-r,v.z)))


def brace(a,sd,goal,pole,orient,w):
    if w<=.00001:return
    k=suf(sd)
    a.ik(sd,True,goal,pole,w,rebuild=True)
    a.rotate('Foot'+k,orient,w)


def wheel(f,c,s,out):
    w=beat(f,634,640,666,672)
    if w<.0001:return
    ux,uy,uz,fx,fy,fz,twist,bend,chin,look=spline(f,WHEEL)
    B=basis(c.q@V(ux,uy,uz),c.q@V(fx,fy,fz))
    # Distribute the back bend so the chest drives first and the chin
    # continues past it. The hip velocity is inherited from the full chase.
    for n,a,b,d in [('Pelvis',twist,-.66*bend,-.29*twist),
                    ('Spine',twist*.47,-.241*bend,-.12*twist),
                    ('Chest',-.1*twist,.24*bend,.088*twist),
                    ('Neck',.37*look,.29*bend+.43*chin,.15*look),
                    ('Head',look,.24*bend+chin,-.19*look)]:
        s.rotate(n,B@R(a,b,d),w)
    p=s.at('Pelvis')
    arms=spline(f,HANDS)
    shoes=spline(f,BOOTS)
    for j,sd in enumerate(SIDES):
        k=suf(sd)
        def local(values,ix):
            i=3*j+ix
            return p+c.q@V(*values[i:i+3])
        goal=safe(local(arms,0),.137)
        pole=local(arms,6)
        cast=max(beat(f,t-2,t,t+1,t+4) for t,side in LAUNCHES if side==sd)
        s.ik(sd,False,goal,pole,w,rebuild=True)
        wrist=s.at('Hand'+k)
        shaft=unit(wrist-s.at('Forearm'+k))
        wall=unit(V(1.72*sd,p.y+.933,2.91)-wrist)
        dr=shaft.lerp(wall,.641*cast)
        glove(s,sd,dr,B@V(sd*.51,-.17,.239),.175,w,9.)
        s.fingers(sd,(.047,.844,.811,.067,.294),9.7,cast*w)
        goal=safe(local(shoes,0),.116)
        knee=local(shoes,6)
        t=s.rot('Pelvis')
        orient=t@R(11.*sd,12.,8.*sd)
        # The inboard instep lands on the bottom bar of rung 12. During
        # loading the sole point is stationary in WORLD space, not in gate.
        land=beat(f,647,652,654,658) if sd>0 else 0.
        if land:
            q=basis(-Z,V(.874,.488,0.))
            sole=V(0.,-.138,-.0817)
            lock=V(.115,-1.828-.885*12,3.071)-q@sole
            goal=goal.lerp(lock,land)
            orient=orient.slerp(q,land)
        wall=beat(f,659,663,665,668) if sd>0 else 0.
        if wall:
            q=basis(X,V(0.,-.867,-.27))
            lock=V(-1.766,-15.11,1.542)-q@V(0.,-.149,-.0817)
            goal=goal.lerp(lock,wall)
            orient=orient.slerp(q,wall)
        brace(s,sd,goal,knee,orient,w)
        if max(wall,land)>=.9999:
            out['relay_mm'][str(f)]=round((s.at('Foot'+k)-lock).length*1000.,4)


def aisle(f,c,s,h,lines,out):
    from roar import _eyes, _camera_pair
    effort=beat(f,632,642,655,668)
    if effort:
        # Counter-steer into the spill while the bearing ankle stays planted.
        old=h.rot('Head')
        h.rotate('Chest',h.rot('Chest')@R(-8.*effort,-4.8*effort,-3.6*effort))
        h.rotate('Head',old@R(-8.7*effort,-7.8*effort,-4.5*effort))
        steer(h,'Head',-Y,s.at('Chest')-h.skull(),effort*.73,21.)
    weight=beat(f,632,639,666,673)+beat(f,680,684,686,694)
    if weight>.00001 and lines:
        x,y,u,v,d,mm,phi=spline(f,ROLL)
        q=Y.to_track_quat('-Z','Y')@Quaternion(Z,radians(phi))
        _camera_pair(c,s.at('Pelvis'),_eyes(h),2.*x,2.*y,2.*u,2.*v,d,mm,q,weight)
    swing=beat(f,639,647,654,663)
    if swing:
        reach(h,c,-1,(-.552,-.743,.459),(.641,-.529,.191),
              .205,swing,(-.85,-.206,.38),(.08,-.455,.839))
        reach(h,c,1,(-.477,-.161,.571),(-.776,.037,.12),.773,.92*swing)
    if lines:
        wheel(f,c,s,out)
        cross=beat(f,680,684,686,690)
        if cross:
            # Leg scissor clears the cabinet on the one-handed second cast.
            spine={n:s.rot(n) for n in ('Pelvis','Spine','Chest','Neck','Head')}
            for n,degrees in zip(spine,(13.,20.,24.,27.,28.)):
                s.rotate(n,Quaternion(c.q@Z,radians(degrees*cross))@spine[n])
            leg(s,c,-1,(-.639,-.072,.075),(-.294,.477,.411),cross,24.)
            leg(s,c,1,(-.743,-.196,-.236),(-.423,.117,-.186),cross*.89,34.)
            reach(s,c,1,(-.061,.407,.128),(.051,.421,-.29),.118,cross,
                  (-.123,.946,.141),(.4,.017,.805))
            s.fingers(1,(.054,.741,.826,.091,.208),11.,cross)
            reach(s,c,-1,(-.327,-.43,.117),(.173,-.542,.316),.13,.96*cross)
            steer(s,'Head',-Y,c.p-s.skull(),cross,36.)
        cordwork(f,s,lines,out)


def foot_depth(a,sd,angle):
    scale=a.world.to_scale().x
    # The sagittal extremum transfers from calcaneus to metatarsals.
    theta=radians(angle)
    drop=max(.127*cos(theta)-.077*sin(theta),
             .128*cos(theta)+.35*sin(theta))
    return a.at('Foot'+suf(sd)).z-drop*scale


def brakes(f,c,h):
    # Brake on the actual plantar contact. Preserve ankle and knee positions
    # exactly (drag-line anchors). Adjust only the terminal foot rotation.
    for sd in SIDES:
        w=ease(f,741,747) if sd<0 else ease(f,754,758)
        if not w:continue
        start,end=0.,52.
        for _ in range(16):
            mid=.5*(start+end)
            if foot_depth(h,sd,mid)>0.:start=mid
            else:end=mid
        h.rotate('Foot'+suf(sd),R(-11.7 if sd<0 else 4.86,start),w)
    x,y,roll,rise,turn,z=spline(f,[
        (711, -9., 0.,-.24,.7,.1,1.),
        (717,-21.,-3.,-.92,.81,.84,1.035),
        (725,-36.,-6.,-.64,1.63,1.27,1.059),
        (730,-15.,-4.,1.05,1.16,.77,1.031),
        (736,  7., 1.,1.78,.54,-.52,1.016),
        (743,  1.,-4.,1.14,1.26,.65,1.011),
        (749,-17.,-9.,2.16,2.57,1.52,1.035),
        (753,-42.,-13.,3.14,3.82,2.87,1.048),
        (756,-54.,-16.,2.66,3.22,3.51,1.027),
        (761,-58.,-16.,2.74,3.23,3.58,1.026),
        (764,-57.,-15.,2.49,3.17,3.5,1.021)])
    orbit(c,h.end('Foot.R'),x,y,roll,rise,turn,z)


def snap(f,c,h):
    from roar import _eyes
    # Lower the dolly with the inhale. The shoulder webbing stays seated,
    # and the far room drops behind the back instead of splitting the head.
    w=beat(f,767,780,791,807)
    release=beat(f,812,820,826,839)
    orbit(c,_eyes(h),-2.9*w,-4.8*w+1.2*release,4.08*w-1.03*release,
          8.57*w+1.5*release,-.69*w,1.+.032*w+.012*release)


def glance(f,c,s):
    # The leading shoulder rises a frame before the look and drops the
    # instant the runner commits to accelerating away.
    look=beat(f,848,853,857,864)
    step=sin((f-841.)*pi/6.)
    back=beat(f,862,866,869,874)
    chest,neck,face=(s.rot(k) for k in ('Chest','Neck','Head'))
    s.rotate('Chest',chest@R(-6.7*look+4.3*back,-1.3*step,-4.7*step+3.1*look))
    s.rotate('Neck',neck@R(-5.7*look,2.2*back,-1.8*step))
    s.rotate('Head',face@R(-4.2*look,1.8*look,-1.2*step))
    steer(s,'Head',-Y,c.p-s.skull(),.724*look,22.)
    x,y,roll,z=spline(f,[
       (840,170.,89.,-.3,1.018),(841,174.,86.,-.48,1.015),
       (843,182.,97.,-.98,1.009),(845,181.,107.,-.6,1.),
       (848,174.,79.,.42,.996),(850,181.,73.,.71,1.002),
       (852,146.,44.,.38,1.01),(853,139.,46.,.08,1.016),
       (855,155.,71.,-.49,1.029),(857,183.,92.,-.16,1.034),
       (859,200.,76.,.37,1.028),(862,172.,55.,.02,1.019),
       (864,152.,59.,-.35,1.008),(867,130.,47.,-.41,1.),
       (870,164.,104.,.36,1.004),(872,209.,87.,.18,1.009),
       (874,243.,79.,-.21,1.012)])
    if getattr(c,'glass_only',False):
        p=c.uv(s.skull())
        if p is not None:
            sensor(c,x-.5*p.x,y-.5*p.y,z)
        return
    orbit(c,s.skull(),x,y,roll,.42*step,.13*step,z,True)


def stride(f,s,sd,anchor,weight,out):
    if weight<.00001:return
    k=suf(sd)
    p=s.at('Thigh'+k)
    q=R(6.3*sd)
    reach=(s.at('Shin'+k)-p).length+(s.at('Foot'+k)-s.at('Shin'+k)).length-.003
    flat=Vector((p.x-anchor.x,p.y-anchor.y,0.))
    if flat.length<reach:
        dz=min(0.,sqrt(reach*reach-flat.length_squared)+anchor.z-p.z)
        s.move(Z*max(-.096,dz)*weight)
    brace(s,sd,anchor,p+V(sd*.19,-.69,-.186),q,weight)
    if weight>.999:
        out['plant_mm'][str(f)]=round(1000.*(s.at('Foot'+k)-anchor).length,4)


def blast(f,c,s,h,out):
    if f<896:
        # Leave every fingertip in its authored palm-to-palm impact.
        inhale=beat(f,875,881,883,885)
        clap=beat(f,883,885,886,891)
        h.rotate('Head',h.rot('Head')@R(1.8*inhale,-6.*inhale+5.3*clap,-3.*clap))
        p=(h.at('Hand.R')+h.at('Hand.L'))*.5
        x,y,a,z=spline(f,[(875,2.,1.,-.3,1.),(883,5.,-2.,.1,1.009),
                           (885,7.,-5.,1.3,1.017),(886,-4.,2.,-.71,1.046),
                           (887,5.,6.,1.4,1.022),(889,3.,3.,-.51,1.02),
                           (895,0.,0.,0.,1.)])
        orbit(c,p,x,y,a,.15*clap,0.,z)
        return
    if f>918:
        gate(c,h.skull(),-4.*ease(f,918,924),3.*ease(f,918,924),-.86,1.003)
        return
    running=beat(f,896,899,906,910)
    shock=beat(f,905,909,913,917)
    # The blast catches him between two footfalls. Suppress the former
    # crossed-arm silhouette; the arms leave the run on separate frames.
    q=s.rot('Chest')
    g=s.rot('Head')
    stride(f,s,-1,V(s.r.pose(901).at('Pelvis').x-.119,-11.711,.0817),
           beat(f,898,901,902,904),out)
    stride(f,s,1,V(s.r.pose(907).at('Pelvis').x+.114,-13.621,.0817),
           beat(f,903,906,907,909),out)
    drive=sin((f-901.42)*pi/5.4)
    s.rotate('Chest',q@R(-13.4*drive*running,-4.6*running,-2.4*drive*running))
    s.rotate('Head',g@R(-4.*drive*running,2.8*shock,2.7*drive*running))
    for sd in SIDES:
        thrust=.5-.5*drive*sd
        w=running*(1.-.5*shock)
        reach(s,c,sd,(sd*(.101-.05*thrust),-.398+.22*thrust,
                      -.271+.782*thrust),
              (sd*.178,-.364,-.43+.511*thrust),.65,w,
              (-.018*sd,-.418+.822*thrust,.537),(.917*sd,-.04,.087))
    reach(s,c,-1,(-.542,.164,.08),(-.386,-.184,-.059),.193,shock*.82)
    reach(s,c,1,(.468,-.327,-.083),(.342,-.103,-.261),.237,shock*.74)
    if f<=914:
        x,y,roll,rise,turn,z=spline(f,[
             (896,0.,0.,0.,0.,0.,1.),(899,-3.,6.,.62,.23,.47,.976),
             (902,-9.,12.,-.4,.39,1.2,.968),(904,-12.,14.,-.29,.63,1.83,.973),
             (906,-7.,12.,-.67,.48,.75,.984),(909,1.,6.,.37,.41,.22,.993),
             (913,2.,2.,.5,.2,.1,.997),(914,0.,0.,0.,0.,0.,1.)])
        orbit(c,s.skull(),x,y,roll,rise,turn,z)


def thorax(s):
    return min(s.skull().z-.111,s.at('Chest').z-.125,s.at('Pelvis').z-.119,
               *(s.at('UpperArm'+suf(sd)).z-.079 for sd in SIDES))


def incident(s,sd,foot,goal,pole,z,w=1.):
    """Place knee/elbow on its reach circle, intersecting that circle with
    the half-space above the actual floor. Avoid a one-frame pole flip by
    retaining the signed side of the original bend. No length animation."""
    if w<.00001:return
    a,b,t=chain(sd,foot)
    p=s.at(a)
    l=(s.at(b)-p).length
    m=(s.at(t)-s.at(b)).length
    axis=unit(goal-p)
    d=max(abs(l-m)+.008,min(l+m-.001,(goal-p).length))
    u=(l*l-m*m+d*d)/(2.*d)
    r=sqrt(max(.000001,l*l-u*u))
    mid=p+axis*u
    v=planar(pole-p,axis)
    if (mid+r*v).z<z:
        above=planar(Z,axis)
        tangent=above.cross(axis)
        sign=-1. if v.dot(tangent)<0. else 1.
        k=max(-1.,min(1.,(z-mid.z)/max(1.e-6,r*above.z)))
        v=above*k+sign*tangent*sqrt(max(0.,1.-k*k))
    s.ik(sd,foot,p+axis*d,p+v,w,keep_tip=True)


def shoe(a,sd,toward,normal,w):
    a.rotate('Foot'+suf(sd),basis(normal,toward),w)


def deck(s):
    # The soft deck deformer is a last millimetre of pad compression only.
    # Correct penetrations with real IK instead of levelling the entire stunt.
    for sd in SIDES:
        end=suf(sd)
        for foot in (False,True):
            a,b,t=chain(sd,foot)
            goal=s.at(t).copy()
            low=.078 if foot else .037
            joint=.071 if foot else .055
            if goal.z<low or s.at(b).z<joint:
                goal.z=max(low,goal.z)
                incident(s,sd,foot,goal,s.at(b),joint)
            # A curled finger or pointed toe can continue below the wrist.
            # Pivot around the socket, never translate the painted mesh.
            if foot:targets=[s.end(t)]
            else:targets=[s.end(n+'.03'+end) for n in ('Index','Middle','Ring','Little','Thumb')]
            p=s.at(t)
            tmin=min(targets,key=lambda v:v.z)
            clearance=.021 if foot else .009
            if tmin.z<clearance and p.z>clearance:
                v=tmin-p
                z=max(-.999,min(.999,(clearance-p.z)/max(.001,v.length)))
                d=unit(V(v.x,v.y,0.),-Y)*sqrt(1.-z*z)+Z*z
                a0=align(v,d)
                s.rotate(t,a0@s.rot(t),min(1.,radians(35.)/max(.00001,a0.angle)))


def breach(f,c,s):
    early=beat(f,928,934,935,941)
    if early:
        # Shoulder blades clear the jamb several frames before the boots.
        # Delay the head-over-heels acceleration until both arms have spread.
        pitch,bank,yaw,lift=spline(f,[
          (928,23.,-14.,-17.,0.),(932,46.,-13.,-11.,.054),
          (934,72.,-15.,-6.,.084),(935,88.,-14.,-1.,.084),
          (936,109.,-12.,2.,.069),(938,152.,-8.,6.,.047),
          (941,198.,13.,29.,0.)])
        s.move(Z*lift*early)
        q=R(yaw,pitch,3.)@R(bank)
        for n,b in [('Pelvis',0.),('Spine',9.),('Chest',16.),('Neck',19.),('Head',22.)]:
            s.rotate(n,q@R(0.,b,1.),early)
        p=s.at('Pelvis')
        # Arms have different reach and different arrival times. The elbow
        # continues above the line from shoulder to glove during the dive.
        m=spline(f,[
          (928,-.402,-.34,.13, .374,-.34,.45, .16,-.16),
          (932,-.616,-.58,.142, .645,-.509,.256,.29,.18),
          (934,-.592,-.681,-.054, .539,-.718,-.127,.113,.051),
          (935,-.541,-.721,-.14, .476,-.677,-.246,.012,-.086),
          (936,-.471,-.554,-.255, .496,-.497,-.39,-.16,-.23),
          (938,-.39,-.361,-.642, .316,-.138,-.725,-.374,-.46),
          (941,-.23,.035,-.649, .195,.087,-.643,-.475,-.53)])
        for i,sd in enumerate(SIDES):
            t=p+V(*m[3*i:3*i+3])
            incident(s,sd,False,t,p+V(sd*.601,-.617,m[6+i]),.058,early)
            glove(s,sd,V(sd*.367,-.26,-.741),V(sd*.47,.073,.824),.252,early)
        drag=beat(f,931,934,935,939)
        brace(s,1,p+V(.229,.692,.422),p+V(.096,.29,-.165),
              R(6.,-103.,1.),drag)
        brace(s,-1,p+V(.075,.815,.232),p+V(.018,.384,-.024),
              R(-4.,-75.,-4.),drag*.93)
    if f>=940:
        roll=beat(f,951,954,956,961)
        if roll:
            # Settle on the back behind the chair; neither hand covers the eye.
            old=s.rot('Head')
            s.rotate('Spine',Quaternion(Y,radians(-11.9*roll))@s.rot('Spine'))
            s.rotate('Head',Quaternion(Y,radians(-8.1*roll))@old)
            steer(s,'Head',-Y,c.p-s.skull(),roll*.74,31.)
            p=s.at('Pelvis')
            incident(s,-1,True,p+V(.431,-.086,.644),p+V(.029,-.16,.669),.068,roll)
            shoe(s,-1,V(.061,0.,1.),-X,roll*.86)
            incident(s,-1,False,p+V(-.229,-.266,.346),p+V(-.426,-.381,.059),.059,roll)
            glove(s,-1,V(-.62,-.106,.698),-Y,.186,roll)
        if thorax(s)<0.:s.move(-Z*thorax(s))
        deck(s)
    dx,dy,tilt,zoom=spline(f,[
       (925,0.,0.,0.,1.),(931,1.,-1.6,.16,1.008),
       (935,-4.,3.2,.35,1.007),(939,1.,.2,.1,1.015),
       (942,0.,0.,0.,1.),(947,1.,-2.,-.38,1.),
       (951,-6.,2.,-.12,1.009),(954,-10.,6.,.49,1.004),
       (956,-11.,9.,.41,1.008),(959,-8.,7.,-.21,1.005),
       (963,-3.,3.,0.,1.),(968,0.,0.,0.,1.),(975,0.,0.,0.,1.)])
    tail=beat(f,950,955,957,964)
    orbit(c,s.at('Pelvis'),dx,dy,tilt,-4.7*tail,-1.29*tail,zoom)


def landing(f,c,s,out):
    # Continue the inertial skid, then plant the near boot. The other leg
    # lands on the outside of the heel; toes release before the hand comes down.
    w=ease(f,978,987)
    back=ease(f,986,993)
    up=beat(f,980,985,987,992)
    if w:
        if thorax(s)<0.:s.move(-Z*thorax(s))
        p=s.at('Pelvis')
        # Motion is absolute after the plant, independent of breathing.
        pad=p+V(-.305,-.191,-.031)
        pad=pad.lerp(V(-.604,-.186,.0817),ease(f,984,990))
        pad.z=max(pad.z,.0817)
        incident(s,1,True,pad,p+V(-.137,-.326,.538),.069,w)
        shoe(s,1,V(-.95,-.203,0.),Z,w)
        op=p+V(-.862,.119,-.036)
        op=op.lerp(V(-1.142,.061,.085),ease(f,985,991))
        op.z=max(op.z,.084)
        incident(s,-1,True,op,p+V(-.419,.241,.082),.077,.95*w)
        shoe(s,-1,V(-.769,-.243,.092),V(.09,.68,.78),.84*w)
        # Palm-down at entry, wrist flick and delayed finger contact.
        t=spline(f,[
            (978,.261,-.427,.021, .485,-.414,.102,-.932,.34),
            (982,.453,-.359,.164, .663,-.348,.037,-.612,.66),
            (985,.851,-.361,.402, .773,-.353,.18,-.217,.997),
            (987,.971,-.328,.353, .859,-.371,.089,-.054,.979),
            (989,.984,-.321,.14, .811,-.357,.01,.842,.373),
            (991,.922,-.341,-.079, .692,-.363,-.08,.944,.081),
            (993,.921,-.349,-.044, .699,-.351,-.071,.917,.214),
            (996,.901,-.345,-.075, .659,-.352,-.074,.983,.076),
            (1034,.901,-.345,-.075, .659,-.352,-.074,.983,.076)])
        dst=p+V(*t[:3])
        dst=dst.lerp(V(.655,-.344,.043),ease(f,995,1000))
        dst.z=max(.043,dst.z)
        incident(s,1,False,dst,p+V(*t[3:6]),.057,w)
        glove(s,1,V(t[6],.036,t[7]),V(.12*up,-.586*up,-.943),
              .173+.119*up+.07*beat(f,990,991,992,994),w,6.1)
        fingers(s,-1,.191+.021*up,.76*w,5.7)
        steer(s,'Head',-Y,c.p-s.skull(),.48*w*(1.-ease(f,1015,1027)),14.)
        deck(s)
        if f>=990:
            out['plant_mm'][str(f)]=round(1000.*(s.at('Foot.L')-pad).length,4)
    x,y,theta,rise,yaw,zoom=spline(f,[
        (976,-.5,0.,.24,.08,.12,1.),(981,-3.,-1.,.63,.4,.45,.993),
        (987,-9.,-4.,.91,.93,1.28,.96),(991,-7.,-3.,.73,1.56,1.42,.957),
        (997,-3.,.5,.24,1.6,1.82,.947),(1010,1.,4.,.01,2.15,1.87,.942),
        (1020,1.,3.,-.26,1.93,1.53,.948),(1034,2.,1.,-.13,1.73,1.48,.961)])
    orbit(c,s.skull(),x,y,theta,rise,yaw,zoom)


def locks(f,s,h,lines):
    out={}
    def bind(a,label,keys,end=True):
        for k in keys:
            out[label+k]=a.at(k)
            if end:out[label+'tail_'+k]=a.end(k)
    hands=('Hand.R','Hand.L')
    shoes=('Foot.R','Foot.L')
    digits=tuple(n+'.03'+side for n in ('Thumb','Index','Middle','Ring','Little')
                 for side in ('.R','.L'))
    if h:bind(h,'g_',shoes,not 711<=f<=764)
    if f<=570 or 840<=f<=874:bind(s,'s_',shoes)
    if f<520:
        bind(s,'s_',hands)
        if not 472<=f<=478:bind(s,'s_',digits)
    if 520<=f<=570:bind(s,'s_',('Hand.L','Index.03.L'))
    if 623<=f<=710 and not lines:bind(s,'s_',hands)
    if 690<=f<=839:
        bind(h,'g_',('Shin.R','Shin.L','UpperArm.R','UpperArm.L',
                     'Forearm.R','Forearm.L','Hand.R','Hand.L'))
    if 875<=f<=924:bind(h,'g_',hands+digits)
    return out


def readback(c,s,h):
    def pix(p):
        v=c.uv(p)
        return [round(.5*v.x,2),round(.5*v.y,2),round(v.z,3)] if v else None
    rec=dict(mask=pix(s.skull()),belt=pix(s.at('Pelvis')),
             R=pix(s.at('Hand.R')),L=pix(s.at('Hand.L')),
             Rb=pix(s.at('Foot.R')),Lb=pix(s.at('Foot.L')),
             Rk=pix(s.at('Shin.R')),Lk=pix(s.at('Shin.L')),
             Re=pix(s.at('Forearm.R')),Le=pix(s.at('Forearm.L')),
             camera=[round(k,4) for k in c.p],mm=round(c.l,3))
    if h:
        rec.update(jaw=pix(h.skull()),H=pix(h.at('Chest')),
                   HR=pix(h.at('Hand.R')),HL=pix(h.at('Hand.L')),
                   HRb=pix(h.end('Foot.R')),HLb=pix(h.end('Foot.L')))
    if 472<=c.f<=519:
        rec.update(press=pix(s.end('Index.03.R')),brace=pix(s.end('Middle.03.L')))
    if c.f>=935:
        rec.update(floor_mm=round(1000.*thorax(s),2),
                   ankle_z=[round(1000.*s.at('Foot'+suf(sd)).z,2) for sd in SIDES])
    return rec


def apply(scene,ctx):
    take=ctx.get('take')
    if take not in TAKES:return {}
    flag='R3 / roll / '+take
    if scene.get(flag):return {'take':take,'preserved':['already baked']}
    lo,hi=TAKES[take]
    first=max(lo,scene.frame_start,int(ctx.get('start',lo)))
    last=min(hi,scene.frame_end,int(ctx.get('end',hi)))
    if first>last:return {}
    original=scene.frame_current
    frac=scene.frame_subframe
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],
                 key=lambda p:p[0])
    cuts=set(STARTS)|{f for f,_ in marks}
    banks={}
    def bank(ob):
        if ob not in banks:banks[ob]=Tracks(ob,scene.frame_start,scene.frame_end,cuts)
        return banks[ob]
    out={'take':take,'range':[first,last],'actors':[],'preserved':[],
         'marks':{},'keys':0,'locked_points':0,'max_bind_mm':0.,
         'cord_samples':0,'max_cord_mm':0.,'relay_mm':{},'plant_mm':{},
         'baked_frames':0,'camera_frames':0,'frames_per_cut':{}}
    cast=find_cast(scene,bank,out)
    if 0 not in cast or (take not in {'Glance','Regency'} and 1 not in cast):
        out['preserved'].append('missing actor')
        return out
    def sample(f):return cast[0].pose(f),cast[1].pose(f) if 1 in cast else None
    lines=cables(bank) if take=='Corridor' and first<=710 else ()
    out['cast_cords']=len(lines)
    if take=='Corridor' and first<=710 and not lines:
        out['preserved'].append('S12 retained original wrists: incomplete curve bank')
    switch=next((o for o in scene.objects if o.type=='EMPTY' and
                 o.name.startswith('BEACON | CONTROL')),None) if take=='Recovery' else None
    rows={};old={};watch={}
    for f in range(first,last+1):
        ob=next((o for t,o in reversed(marks) if t<=f),scene.camera)
        if not ob:continue
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if ((not c.usable or ob.rotation_mode!='QUATERNION') and
            (not (f<472 or 840<=f<=874) or not c.d.ok or ob.data.type!='PERSP')):
            note='camera not direct: '+ob.name
            if note not in out['preserved']:out['preserved'].append(note)
            continue
        if rigged(scene,c):out['optical_frames']=out.get('optical_frames',0)+1
        # 480 was an interpolated in-between aimed at the NEXT macro
        # setup. Hold the actual 479 skeletal performance and its receiver
        # together, continuing the lens drift into the cut. No still image.
        last_return=(take=='Recovery' and f==480 and 479 in rows and
                     not any(a.r.animated for a in rows[479]))
        if last_return:
            s,h=sample(479)
            for a in (s,h):
                for name in a.r.rest:
                    a.local(name)
                    p=rigpath(name,'location')
                    if name!='Pelvis' and any((p,i) in a.r.bank.curves for i in range(3)):
                        a.r.bank.push(p,480,a.d[name],a.r.dl[name])
                a.f=480
                a.dirty.update(a.r.rest)
                a.dirty.add('root')
            c=Camera(ob,bank(ob),bank(ob.data),479)
            c.f=480
            if switch:
                tr=bank(switch)
                for path in ('location','rotation_quaternion','rotation_euler','scale'):
                    if any((path,i) in tr.curves for i in range(3)):
                        base=getattr(switch,path)
                        val=tr.qread(path,479,base) if path=='rotation_quaternion' else tr.read(path,479,base)
                        tr.push(path,480,val,base)
            out['return_guard']={'source':479,'destination':480,'beacon':bool(switch)}
        else:s,h=sample(f)
        old[f]=locks(f,s,h,lines)
        before=c.p.copy(),c.q.copy(),c.l
        if last_return:
            recovery(479,c,s,h,switch,bank)
            gate(c,s.skull(),4.,-2.3,-.18,1.002)
        elif f<520:recovery(f,c,s,h,switch,bank)
        elif f<623:burst(f,c,s,h)
        elif f<=710:aisle(f,c,s,h,lines,out)
        elif f<=764:brakes(f,c,h)
        elif f<840:snap(f,c,h)
        elif f<875:glance(f,c,s)
        elif f<925:blast(f,c,s,h,out)
        elif f<976:breach(f,c,s)
        else:landing(f,c,s,out)
        if f in HERO:watch[f]=ob
        rows[f]=(s,h)
        if s.dirty or (h and h.dirty):out['baked_frames']+=1
        if ((c.p-before[0]).length>.000001 or abs(c.q.dot(before[1]))<.9999999
            or abs(c.l-before[2])>.00001):out['camera_frames']+=1
        st=str(max(t for t in STARTS if t<=f))
        out['frames_per_cut'][st]=out['frames_per_cut'].get(st,0)+1
    def check(f,s,h):
        checkmarks=locks(f,s,h,lines)
        for k,start in old[f].items():
            mm=(start-checkmarks[k]).length*1000.
            out['max_bind_mm']=max(mm,out['max_bind_mm'])
            if mm>.55:raise ValueError(('Roll / socket mm',take,f,k,mm))
    for f,(s,h) in rows.items():
        check(f,s,h)
        out['locked_points']+=len(old[f])
        if s.dirty:s.write()
        if h and h.dirty:h.write()
    out['keys']=sum(b.commit() for b in banks.values())
    for f in rows:
        s,h=sample(f)
        check(f,s,h)
        if lines and f<=710:cordwork(f,s,lines,out,True)
        if f in watch:
            ob=watch[f]
            c=Camera(ob,bank(ob),bank(ob.data),f)
            rigged(scene,c)
            out['marks'][str(f)]=readback(c,s,h)
    for n in ('max_bind_mm','max_cord_mm'):out[n]=round(out[n],6)
    if out['keys']:scene[flag]=True
    scene.frame_set(original,subframe=frac)
    return out

