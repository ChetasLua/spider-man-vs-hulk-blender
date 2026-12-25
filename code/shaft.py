"""FIRST LIGHT / the turn — shot 001 only.
Native edit pass on the dressed and metered R3 Window set, Blender 4.5.
The blocking table is a sparse list of hand marks in 480-wide rehearsal
units. The mark adjusts IK targets; it is not used by the shader or light.
No footage, textures, projector mapping, mattes or runtime hooks are needed.
"""
from math import radians, sin, cos, pi
from random import Random
import bpy
import numpy as np
from mathutils import Vector, Euler, Matrix, Quaternion
import anatomy_hulk as H
from anatomy_hulk import gate, g, ellipse, xyz, _field, mix, mul, sat
from cues import alter
import daybreak as D
from movement import Camera, Tracks, find_cast, R, V, unit, align, X, Y, Z, ease, beat, suf, limit, planar
from lightbook import Build, material, opower
from keyring import scale, curves
TAG='S01  /  First light  1.3'
# Leading (right) hand, lagging hand, inclination of the spine, resisting
# turn of the clavicles, pitch and counter-yaw of the skull. Screen marks
# use hand centres, not wrist axes; preserve their distance to the camera.
MARKS=[
    (1,405,134,288,106,  3.6,-8., 3.,-6.),
    (6,405,124,292,109,  4.,-8.,3.,-7.5),
    (12,386,104,296,130, 3.,-4.,2.,-9.5),
    (18,377,96,315,127,  1.,-1.,1.,-13.),
    (24,352,111,346,127,-1., 3.3,3.,-14.),
    (30,339,113,376,127, .3,3.,2.,-8.),
    (36,328,136,378,143, .6,3.,1.,-6.),
    (44,322,144,365,150, .3,4.,-.5,-1.),
    (52,322,137,378,153,-.4,-3.,-1.,-3.),
    (56,321,134,380,152,-.4,-5.,2.,-3.),
    (60,319,137,385,154,-1.,-6.,4.,-4.),
    (65,305,139,392,160,-1.,-9.,4.,-3.),
    (70,286,139,390,164,-1.,-12.,3.,-4.),
    (75,279,133,387,163,-1.,-14.,3.,-6.),
    (80,276,127,386,159,-1.,-14.,2.,-6.),
    (85,275,124,392,158,-1.,-14.,2.5,-7.),
    (89,279,117,392,152, .5,-11.,2.5,-7.),
    (93,277,112,394,143,1.8,-10.,2.5,-7.),
    (99,255,118,378,140,3.2,-8., 1.,-5.),
    (105,232,132,355,131,4.,-12.,-1.,-5.),
    (111,225,133,339,118,5.,-13.,-1.,-4.),
    (116,228,125,326,116,5.7,-13.,1.,-5.),
    (119,232,123,321,117,5.,-13.,2.,-4.),
    (122,232,127,315,118,3.1,-12.,2.,-4.),
    (126,227,127,302,131,0.,-10.,4.,-3.),
    (131,218,137,281,151,-1.7,-11.,3.,-5.)]

def palm(p,label):
    return .72*p.at(label)+.28*p.end(label)

def wrist_mark(p,c,sd,x,y,w,hand,elbow,q,swivel):
    suffix=suf(sd)
    tip='Hand'+suffix
    root=p.at('UpperArm'+suffix)
    old=palm(p,tip)
    focus=c.uv(old)
    if focus is None:return
    dd=c.back(2.*x-focus.x,2.*y-focus.y,focus.z)
    # Reposition the elbow from the original free motion. Bend in a
    # transported plane rather than lerping local X/Y/Z joint angles.
    split=beat(p.f,17,26,34,43)
    delta=limit(dd,.354+.258*split)*max(w,.919*split)
    # Keep the palm on the advancing side in front of the lower ribs.
    dest=p.at(tip)+delta
    if split and sd<0:
        dest+=c.q@V(-.043*split,0,.139*split)
    old_dir=unit(p.at(tip)-root)
    u=unit(dest-root)
    rel=planar(p.at('Forearm'+suffix)-root,old_dir)
    side=align(old_dir,u) @ rel
    guide=root+side*.31+V(sd*.009,.01,0)
    p.ik(sd,False,dest,guide)
    d=p.at(tip)-p.at('Forearm'+suffix)
    q1=align(hand-elbow,d)@q
    roll=Quaternion(unit(d),radians(swivel))
    p.rotate(tip,roll @ q.slerp(q1,.46))

def play(scene,ctx,out):
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,1,131,{1})
        return banks[o]
    cast=find_cast(scene,bank,out)
    assert set(cast)=={0,1},out['preserved']
    cam=scene.camera
    hips={};bend={-1:[],1:[]};audit={};watch=[];track=[]
    for f in range(1,132):
        c=Camera(cam,bank(cam),bank(cam.data),f)
        p=cast[1].pose(f);s=cast[0].pose(f)
        # Preserve existing story, timing, stride and turn of gaze. The
        # draft's extra arm marks, dropped fabric and staggered finger release
        # are integrated here without its older substitute sculpt or lighting.
        feet=[(a,k,a.at(k),a.end(k)) for a in (p,s) for k in ('Foot.R','Foot.L')]
        D.small(s,f);D.giant(p,f)
        rx,ry,lx,ly,b,u,n,y=D.cue(f,MARKS)
        # The raised right shoulder turns toward us; the opposite
        # shoulder falls behind, exposing the costal arch to the sun.
        u+=5.*(1.-ease(f,3,15))+18.9*beat(f,12,25,55,75)+17.2*ease(f,55,75)+8.6*ease(f,115,127)
        y+=23.*beat(f,13,26,34,44)-8.*beat(f,50,55,63,74)
        n+=1.2*beat(f,13,26,37,48)+7.3*ease(f,113,127)
        rx-=13.17*beat(f,18,27,35,44)+3.68*beat(f,55,65,82,96)
        ry+=3.51*(1.-ease(f,4,13))-10.17*beat(f,19,27,33,41)-2.54*beat(f,73,79,85,96)
        ly-=5.9*(1.-ease(f,2,13))+16.36*beat(f,19,26,33,39)+3.3*beat(f,102,114,125,132)
        lx+=7.8*beat(f,20,27,47,60)+5.3*ease(f,115,126)
        b+=3.9*beat(f,21,34,54,76)-3.5*ease(f,100,116)
        load=beat(f,60,79,86,106)
        retreat=beat(f,92,109,118,130)
        recoil=beat(f,11,21,27,40)
        lean=beat(f,25,43,50,62)
        q={k:p.rot(k) for k in ('Spine','Chest','Neck','Head')}
        arms={sd:(p.at('Hand'+suf(sd)),p.at('Forearm'+suf(sd)),p.rot('Hand'+suf(sd))) for sd in (-1,1)}
        p.rotate('Spine',R(u*.348,1.89*recoil-2.1*lean-1.22*retreat,b)@q['Spine'])
        p.rotate('Chest',R(u,1.7*recoil-2.3*retreat,b*.763)@q['Chest'])
        p.rotate('Neck',R(y*.38,n*.26,b*.43)@q['Neck'])
        p.rotate('Head',R(y,0,b*.27)@q['Head']@R(0,n,0))
        for sd in (-1,1):
            left=sd>0
            # Let go in two stages. The upper body's rotation must not
            # carry the open hand along with it as if it were on a swivel.
            x,y1=(lx,ly) if left else (rx,ry)
            weight=(.43+.284*ease(f,22,33)) if left else .744
            if left:weight*=1.-.14*ease(f,122,131)
            swivel=(5.1*load-5.4*retreat) if left else (-8.7*load+9.1*retreat)
            wrist_mark(p,c,sd,x,y1,weight,*arms[sd],swivel)
            if left:
                p.fingers(sd,(.14,.27,.421,.482,.332),6.8,.44*load)
            else:
                p.fingers(sd,(.661,.806,.924,.928,.629),2.8,.41*load)
            suffix=suf(sd);k=p.at('Forearm'+suffix)
            flex=unit(p.at('UpperArm'+suffix)-k).dot(unit(p.at('Hand'+suffix)-k))
            bend[sd].append((f,.138+.858*ease(flex,-.93,.08)))
        motive(f,p)
        tendon(p)
        track.append(pose_error(f,c,p,(rx,ry,lx,ly)))
        # Match the glancing posture with the modest roll to the camera-left knee.
        # Rotate strictly around the loaded thigh–ankle axis and retain the heel.
        thigh=p.at('Thigh.R');mid=p.at('Shin.R');ankle=p.at('Foot.R')
        axis=unit(ankle-thigh)
        w=beat(f,50,74,86,101)
        if w and (mid-thigh).cross(axis).length>.024:
            qk=Quaternion(axis,radians(-15.8*w))
            saved=p.rot('Foot.R')
            p.rotate('Thigh.R',qk@p.rot('Thigh.R'))
            p.rotate('Foot.R',saved)
        for a,k,point,end in feet:
            watch.append(max((a.at(k)-point).length,(a.end(k)-end).length))
        hips[f]=(p.at('Pelvis'),p.rot('Pelvis'))
        if f in [1,12,26,44,55,64,85,98,110,120,129]:
            audit[f]=[[round(k/2,2) for k in c.uv(v)[:2]] for v in [p.skull(),palm(p,'Hand.R'),palm(p,'Hand.L'),s.skull()]]
        # Preserve the foot contacts on the smaller actor. His fist closes
        # only a fraction as he realises the reach is coming.
        s.fingers(-1,(.26,.337,.387,.427,.24),5.8,.42*beat(f,83,101,113,126))
        p.write();s.write()
    out['ankle_drift_mm']=max(watch)*1000.
    assert out['ankle_drift_mm']<.15,out['ankle_drift_mm']
    out['fk_channels']=sum(x.commit() for x in banks.values())
    out['marks']=audit
    out['joints']=joint_audit(track)
    return hips,bend



def breathe(o):
    # The breathing key expands the upper ribs out and forwards while the
    # costal arch rotates into the obliques. The abdomen yields in the opposite
    # direction. Same offset on the superficial cephalic vein mesh and the skin.
    b=H._basis(o.data)
    x,y,z=b.T
    a=np.abs(x);s=np.sign(x)
    def E(cx,cz,w,h,k=0.):return ellipse(a,z,cx,cz,w,h,k)
    f=gate(y,-.071,-.208)
    rear=gate(y,.063,.196)
    ribs=E(.223,2.06,.194,.186,.069)
    root=gate(z,1.535,1.628)*gate(z,2.467,2.361)*gate(a,.591,.361)
    ob=E(.294,1.836,.083,.132,1.36)
    low=E(.092,1.717,.185,.173)
    fork=E(.184,2.281,.145,.079,-.42)
    blade=E(.276,2.053,.15,.18,.301)
    bias=1.-.092*s
    excursion=.001*xyz(s*root*(7.7*ribs+8.1*ob+4.7*blade*rear),
                       root*(-f*bias*(15.*ribs-4.1*low+4.4*fork)+7.4*rear*blade),
                       root*bias*(9.*ribs+7.4*fork+3.8*ob))
    D.corrective(o,b,excursion,'Upper ribs / two intakes against effort',
                 [(1,.66),(6,.77),(13,.54),(21,.17),(25,.22),(34,.74),(40,1.),
                  (45,.86),(55,.24),(60,.19),(72,.51),(81,.91),(86,.94),(94,.52),
                  (102,.18),(107,.036),(115,.32),(119,.37),(124,.246),(131,.11)],.0161)
    # Small subcutaneous branches atop the pectoral fan. The root sits near
    # the deltopectoral furrow. Only one side has a branch over the sternum.
    facet=_field(x,y,z,.039,119)
    dry=_field(x,y,z,.015,701)
    p=z-2.137-.23*(a-.219)-.096*(a-.39)-.009*np.sin(53.*a+2.3*s)-.0056*facet
    w=g(a-.221,.154)*gate(a,.042,.132)
    u=a-.271-.36*(z-2.076)+.015*np.sin(24.*z-1.55*s)+.0056*facet
    p2=z-2.041-.23*(a-.253)+.0094*np.cos(39.*a+2.8*s)-.0069*facet
    lines=(g(p,.0087)*w+.816*g(u,.0083)*g(z-2.126,.06)
           +.716*g(p2,.0081)*g(a-.204,.089)*gate(x,.089,-.078))
    edge=g(p+.0092,.0068)*w+.61*g(u-.0099,.0066)*g(z-2.123,.055)
    shelf=E(.288,1.973,.127,.039,.11)
    lowcut=E(.24,1.936,.151,.02,.098)
    tip=E(.315,1.986,.014,.012,.28)
    pad=E(.315,1.986,.023,.022,.28)
    sternum=g(x-.008*np.cos(21.*z),.016)*g(z-2.018,.1)
    navel=E(.002,1.636,.021,.012)
    flank=E(.267,1.695,.056,.118,.788)
    lower=gate(z,1.553,1.633)*gate(z,1.966,1.829)
    pinch=(.7*E(.104,1.827,.125,.036,.041)+E(.114,1.717,.131,.037,-.034)
           +.85*E(.137,1.618,.166,.029,-.087))
    body=gate(a,.442,.319)*f*root
    tension=gate(z,1.524,1.699)*gate(z,2.412,2.35)*gate(a,.49,.357)
    skin=1.53*facet+.44*dry
    shape=3.42*lines-1.28*edge-2.63*sternum+4.81*shelf-2.74*lowcut+2.35*tip
    shape+=4.11*flank+4.7*pinch-3.89*navel+skin
    delta=.001*xyz(s*root*(3.36*ob+1.21*blade-2.84*flank),
                  -body*shape+rear*tension*(1.23*skin+2.5*blade),
                  body*(1.1*skin+3.91*ribs+s*(3.92*low+1.8*flank)-.77*lines))
    D.corrective(o,b,delta,'Surface tension / thoracic dome and displaced vessels',cap=.011)
    # A dark capillary line below the ridge and subtle amber flushing under
    # the cheek of each muscle. Do not lay a glossy second coat over it.
    coloured=body*(.093*lines-.206*edge-.106*lowcut-.17*navel-.342*pad)
    gain=1.+coloured+tension*(.038*facet+.009*dry)
    gain*=1.-.16*gate(z,1.477,1.23)
    red=1.+body*(.048*shelf+.079*flank-.098*lines)
    D.tint(o.data,mul(xyz(.987*red,1.,.974+.035*lines),gain),
           body*(.067*lines+.039*shelf-.044*low)+.017*dry,
           .034*root-.037*lines)

def fold(o):
    # Compression folds stop short of the belt and the already simulated
    # ripped edge. Pull the cloth over the hip crease, not a repeated noise
    # ripple over the full length of the leg.
    b=H._basis(o.data);x,y,z=b.T;a=np.abs(x);s=np.sign(x)
    front=gate(y,-.038,-.134)
    mask=gate(z,.756,.935)*gate(z,1.501,1.422)*gate(a,.421,.321)
    ripple=_field(x,y,z,.041,634)
    tuck=0.*x
    for i,(h,k,d,w) in enumerate(((1.392,.24,.216,.024),(1.323,.28,.188,.022),
                                   (1.251,.4,.144,.025),(1.139,-.21,.201,.037),
                                   (.908,.38,.193,.032))):
        line=z-h-k*(a-.18)-.006*ripple+.013*s*np.cos(a*13.+i)
        env=g(a-d,.128)*(.89+.19*s*(-1)**i)
        tuck+=(g(line,w)-.43*g(line-.032,w))*env
    bend=gate(a,.126,.261)*g(z-1.163,.212)
    crease=g(a-.317+.127*(z-1.047)-.012*np.sin(14.*z),.026)*bend
    drawn=mask*(front*(.0069*tuck+.00161*ripple)+.0061*crease+.00143*ripple)
    d=xyz(s*(.004*mask*crease+.3*drawn),-drawn,.0027*mask*tuck)
    D.corrective(o,b,d,'Stretch folds / upper seat and thigh',cap=.0121)
    q=xyz(.0019*s*mask*crease,-drawn*.71,.0042*front*tuck*mask)*gate(x,.04,-.17)[:,None]
    D.corrective(o,b,q,'Weighted fold as the forward leg settles',
                 [(1,.681),(11,.713),(24,.042),(32,.28),(43,.21),(59,.48),
                  (73,.94),(89,.947),(107,.157),(119,.213),(131,.519)],.009)

def anatomy(scene,bend,out):
    touched=[]
    for o in list(scene.objects):
        if o.type!='MESH' or o.library or o.data.library:continue
        label=o.get(H.STAMP) or o.data.get(H.STAMP) or ''
        if label in ('live:body','live:vasculature'):
            D.shoulders(o,bend)
            for key in o.data.shape_keys.key_blocks:
                if 'Deltoid / triceps' in key.name:key.value=.627
            breathe(o)
        elif label in ('live:head','live:fold','live:brow','live:beard','live:teeth',
                       'live:lip','live:cavity','live:lower_lid'):
            D.features(o,label[5:])
        elif 'Torn corduroy' in o.name:
            fold(o)
        else:continue
        touched.append(o.name)
    out['anatomy']=touched


def framing(scene,out):
    # The optical shift in the earlier opening put the clocks, shoulder and
    # ceiling joint about 4 percent of an aperture below the rehearsal marks.
    c=scene.camera.data
    old=float(c.dof.aperture_fstop)
    scale(c,'dof.aperture_fstop',3.34/max(.1,old))
    x={};y={}
    for f in range(1,132):
        x[f]=.0025+.0013*(1.-ease(f,4,34))-.001*ease(f,102,126)
        y[f]=-.043*(1.-ease(f,4,30))-.0051*beat(f,18,30,45,60)+.0051*ease(f,58,81)+.003*ease(f,117,130)
    out['gate']=[alter(c,'shift_x',x,False),alter(c,'shift_y',y,False)]

def daylight(scene,col,out):
    # Existing cast light remains in the room. As the giant changes heading
    # the shadow side must not suddenly become a second beauty light.
    lamps={o.name.split(' • ',1)[-1]:o for o in scene.objects
                        if o.type=='LIGHT' and not o.library and not o.data.library}
    report={}
    def fall(l,k):
        if isinstance(k,(float,int)):scale(l,'energy',k);return
        fs,powers=zip(*k)
        row=np.interp(np.arange(1,132),fs,powers)
        alter(l,'energy',{i+1:float(v) for i,v in enumerate(row)},True)
    def aim(o,loc,at,wh,deg):
        if loc is not None:o.location=loc
        if at is not None:
            q=(Vector(at)-o.location).to_track_quat('-Z','Y')
            if o.rotation_mode=='QUATERNION':o.rotation_quaternion=q
            else:o.rotation_euler=q.to_euler()
        if wh and o.data.type=='AREA':
            o.data.shape='RECTANGLE'
            o.data.size,o.data.size_y=wh
            o.data.spread=radians(deg)
    def adjust(name,k,rgb=None,at=None,loc=None,wh=None,deg=121.):
        o=lamps.get(name)
        if o is None:return
        d=o.data
        if name=='Key • east window':k=[(f,v*(.233+.173*(1.-ease(f,8,24))+.398*ease(f,100,124))) for f,v in k]
        elif name=='Window across ribcage':k=[(f,v*.498) for f,v in k]
        elif name=='Cloud over aperture • high frontal':k=[(f,v*.734) for f,v in k]
        fall(d,k)
        if rgb:
            for fc in curves(d,'color'):
                axis=fc.array_index
                for k0 in fc.keyframe_points:
                    k0.co.y=rgb[axis];k0.handle_left.y=rgb[axis];k0.handle_right.y=rgb[axis]
                fc.update()
            d.color=rgb
        aim(o,loc,at,wh,deg)
        report[name]=k
    # Rooflight and room return. The warm source on the face is motivated by
    # sun from the east bay, not the projection apparatus in the deep room.
    adjust('Key • east window',[(1,.217),(11,.331),(26,.388),(46,.507),(65,.528),
            (84,.539),(92,.548),(103,.376),(112,.224),(121,.157),(127,.091),(131,.061)],
            (.824,.931,1.),(1.097,-.025,2.003),(2.439,-.336,2.548),(.593,1.54),113.)
    adjust('Window across ribcage',[(1,.644),(18,.927),(32,1.36),(60,1.457),
            (88,1.57),(110,1.106),(125,.512),(131,.479)],(.876,.915,1.))
    adjust('Window • back light',1.281,(.698,.823,1.),wh=(1.42,1.703))
    adjust('Low frontal return',.261,(.444,.663,.845))
    adjust('Cool wrap • high',.102,(.561,.742,.882),
           (.927,.016,2.128),(1.913,1.13,3.355),(.661,.963),115.)
    adjust('Cloud over aperture • high frontal',
           [(1,.239),(11,.347),(25,.513),(45,.632),(69,.51),(93,.489),(109,.218),(127,.039),(131,.031)],
           (.884,.922,1.),(1.115,-.03,2.45),(1.96,-1.65,3.183),(.579,.708),86.)
    adjust('Floor bounce • warm',.372,(.91,.718,.526))
    adjust('Monitor return',.849,(.253,.55,1.))
    adjust('Monitor • fracture',1.813)
    adjust('Reflected screen • west wall',4.837,(.851,.674,.561))
    adjust('Proscenium • cyan edge',[(1,.36),(18,.53),(35,.832),(77,.751),(115,.718),(131,.741)],(.217,.657,.926),
           (.934,-.073,2.104),(-.192,2.943,2.691),(.317,.742),57.)
    adjust('Specular pool • battens',3.573,(.573,.806,.943),wh=(.812,.701))
    adjust('Desk practical • 2400K',.952)
    adjust('Tipped lamp • gold',1.527)
    adjust('Cool cut on suit',.601)
    adjust('Gallery rain',.276)
    adjust('Projector • cool spill',.571)
    adjust('Projector • lens spot',.612)
    adjust('F01 • filament',.78);adjust('F02 • filament',1.26)
    # Two pieces of daylight seen past the torn vertical blinds. These are
    # world-space emitters, not surfaces in front of the photographed set.
    def strip(name,loc,at,wh,deg,tint,keys,receivers=False):
        label='S01 / '+name
        l=bpy.data.lights.new(label,'AREA')
        o=bpy.data.objects.new(label,l);col.objects.link(o)
        aim(o,loc,at,wh,deg)
        l.energy=1.;l.color=tint;l.use_shadow=True
        keys=[(f,w*(.49 if 'Hair' in name else .163+1.469*ease(f,100,123))) for f,w in keys]
        fall(l,keys)
        if receivers and hasattr(o,'light_linking'):
            recv=bpy.data.collections.new(label+' • receivers')
            for obj in scene.objects:
                if obj.type not in {'MESH','CURVES','CURVE'}:continue
                if obj.name.startswith(('H  /','H2 ','Titan ','R3   /   Carpal')):
                    recv.objects.link(obj)
            if recv.objects:o.light_linking.receiver_collection=recv
        report[name]=keys
    strip('Hair as he turns',(2.22,-.008,2.939),(.993,-.181,2.505),(.198,.461),61.,
             (.857,.925,1.),[(1,4.7),(14,6.6),(28,7.67),(54,8.7),(72,9.88),(93,9.32),
                              (108,6.1),(119,2.71),(124,1.05),(131,.541)],True)
    strip('Glancing break at waist',(2.36,-.671,1.514),(1.22,-.016,1.56),(.467,.842),65.,
          (.971,.897,.749),[(1,1.26),(20,2.88),(33,6.8),(44,7.414),(67,8.874),(89,9.624),
                            (109,6.761),(121,6.047),(131,3.798)],True)
    out['photometry']=report

def dye(scene,out):
    mats={s.material for o in scene.objects for s in o.material_slots
                 if s.material and not s.material.library and s.material.use_nodes}
    for m in mats:
        nt=m.node_tree;nm=m.name
        bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        role=m.get(H.STAMP)
        if bs and role in ('face','skin','vein'):
            face=role=='face'
            # In a wide, the salt-and-pepper albedo modulation is resolved
            # before the pores. Suppress its contrast; save texture for
            # skin relief and the interruption of the principal specular lobe.
            for n in list(nt.nodes):
                if n.label.startswith('Small pigment'):
                    n.inputs[1].default_value=.396
                    n.inputs[2].default_value=.804
                if n.label.startswith('Blood supply'):
                    D.setv(n,'Scale',25.6 if face else 21.4)
                if n.label.startswith('Oil breaks'):
                    D.setv(n,'Scale',117.7 if face else 85.6)
                    D.setv(n,'Roughness',.625)
                if n.label.startswith('Sebum distribution'):
                    n.inputs[1].default_value=-.206;n.inputs[2].default_value=.539
                if n.type=='BUMP' and n.label.startswith('Epidermis'):
                    D.setv(n,'Distance',.000916 if face else .00104)
                if n.type=='MIX_RGB' and n.label in ('Translucent islands','Dry skin',
                       'Surface colour breakup','Follicular variation','Translucent chroma breakup'):
                    if not n.inputs[0].is_linked:n.inputs[0].default_value*=.81
            D.setv(bs,'Specular IOR Level',.278 if face else .243)
            D.setv(bs,'Coat Roughness',.322)
            D.setv(bs,'Subsurface Weight',.079 if face else .053)
        elif bs and role in ('root','lock','ash'):
            D.setv(bs,'Specular IOR Level',.198)
            D.setv(bs,'Sheen Weight',.037)
            D.setv(bs,'Sheen Tint',(.273,.316,.34,1.))
        elif bs and 'Torn umber' in nm:D.umber(nt,bs)
        elif bs and nm.startswith('H  /  ') and ('Welt' in nm or 'Unraveled' in nm):
            D.setv(bs,'Specular IOR Level',.153)
        elif bs and nm.startswith('R2 · S / '):
            if 'ey' not in nm and any(t in nm for t in ('Cowl','Structural knit','Glove')):
                D.multiply(nt,bs.inputs['Base Color'],(.882,1.093,1.294),
                           'S01 / daylight and fabric dye',-391,-1330)
                D.setv(bs,'Specular IOR Level',.189)
            if 'Optical grille' in nm:opower(m,.754)
        if not nm.startswith('P03'):continue
        nm=nm.split('•')[-1].strip()
        targets={'LCD blue':.168,'Panel blue':.221,'Strip blue':.162,'Warm glass':2.72,
                 'Shade seam':2.04,'Cold horizon':6.34,'Cloud facade':3.42,'Pearl facade':4.72}
        if nm in targets:
            n=next((n for n in nt.nodes if n.type=='EMISSION'),None)
            if n:D.setv(n,'Strength',targets[nm])
        if nm.startswith('Linen '):
            n=nt.nodes.get('Luminous weft')
            if n:n.inputs[1].default_value=1.278 if nm!='Linen 3' else .976
        elif bs and nm=='Window bars':D.setv(bs,'Emission Strength',.689)
        elif bs and nm=='Crystal fracture':D.setv(bs,'Emission Strength',.097)
        elif bs and nm=='Burnished chair':
            D.setv(bs,'Specular IOR Level',.094);D.setv(bs,'Coat Weight',.017)
        elif bs and nm=='Walnut ribs':
            D.setv(bs,'Roughness',.464);D.setv(bs,'Coat Weight',.132)
        elif bs and nm=='Tipped lamp fabric':
            core=nt.nodes.get('Lamp core')
            if core:core.inputs[3].default_value=2.483;core.inputs[4].default_value=1.187
        fields={'Light field':(.591,2.413,(.248,.591,.796,1.)),
                'Lens aureole':(8.593,3.117,(.778,1.,.906,1.)),
                'Cool haze':(.0227,1.799,(.179,.517,.673,1.)),
                'Trace fog':(.0097,1.673,(.192,.414,.593,1.)),
                'Frost':(.149,2.367,(.31,.671,1.,1.)),
                'Corona':(.148,1.79,(.535,.783,.857,1.)),
                'Shaft':(1.741,1.383,(.852,1.,.798,1.))}
        if nm in fields:
            w,slope,tint=fields[nm]
            glow=nt.nodes.get('Radiance')
            exp=nt.nodes.get('Photometric shoulder')
            pv=nt.nodes.get('Light through suspended dust')
            if exp:exp.inputs[1].default_value=slope
            if pv:D.setv(pv,'Emission Color',tint)
            if glow:
                glow.inputs[1].default_value=w
                if nm=='Frost':
                    for f,lux in [(1,.083),(17,.152),(41,.138),(82,.146),
                                  (97,.215),(105,.453),(115,.694),(120,.659),
                                  (123,.267),(126,.046),(131,.033)]:
                        glow.inputs[1].default_value=1.53*lux
                        glow.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    out['surfaces']=len(mats)

def motive(f,p):
    # Turn the knuckle plane rather than simply sliding the hand through
    # the move. An opening thumb, the downturned long fingers at the catch
    # and the retracted trailing hand use the existing hand's rest frame.
    lean=1.-ease(f,7,19)
    turn=beat(f,11,26,32,44)
    grab=beat(f,42,52,65,80)
    flare=beat(f,23,29,35,42)
    check=beat(f,60,75,89,102)
    draw=beat(f,105,117,126,137)
    p.wrist(-1,V(.797,-.379,.077),V(-.021,-.493,.826),.176*lean)
    p.wrist(-1,V(.545,-.856,-.128),V(-.763,-.475,.157),.581*turn)
    p.wrist(1,V(.716,-.561,-.226),V(.022,.164,-.992),.29*flare)
    p.fingers(-1,(.397,.428,.517,.549,.212),5.8,.781*turn)
    p.fingers(1,(.168,.189,.247,.356,.104),7.1,.61*turn)
    p.wrist(-1,V(.213,-.944,-.219),V(-.72,-.123,.717),.49*grab)
    p.fingers(-1,(.919,.989,.964,.972,.817),2.42,.938*grab)
    p.fingers(1,(.583,.667,.78,.819,.427),2.8,.54*grab)
    p.wrist(-1,V(.44,-.858,-.071),V(-.93,-.4,.09),.491*check)
    p.fingers(-1,(.642,.738,.801,.846,.544),4.2,.811*check)
    p.fingers(1,(.362,.416,.531,.589,.309),6.7,.628*check)
    p.fingers(1,(.975,.984,.991,.976,.831),1.84,.947*draw)


def loose_ends(col,out):
    # Continue two torn tags from the downstage side of the waist remnant.
    # At every cloth sample their roots land on the SAME row of the parent
    # mesh. They inherit its late hand-off to the floor, including the slide.
    entry=out.get('fabric',{})
    if 'object' not in entry:return
    cloth=col.objects.get(entry['object'])
    if not cloth or not cloth.data.shape_keys:return
    blocks=cloth.data.shape_keys.key_blocks
    if len(cloth.data.vertices)<1615 or len(blocks)<3:return
    mat=cloth.data.materials[0];count=95
    knots=[1]+[int(b.name.split('•')[-1]) for b in list(blocks)[1:]]
    for strand,first,width,length in ((0,1,11,.518),(1,75,8,.238)):
        rows=29
        samples=[(i/(width-1.),j/(rows-1.)) for j in range(rows) for i in range(width)]
        faces=[]
        for j in range(rows-1):
            for i in range(width-1):
                k=j*width+i;faces.append((k,k+width,k+width+1,k+1))
        rng=Random(7522+strand)
        for i in (1,3,4,width-2):
            k=(rows-1)*width+i
            samples.append(((i+rng.uniform(.21,.9))/(width-1),rng.uniform(1.018,1.161)))
            faces.append((k,len(samples)-1,k+1))
        u,t=np.asarray(samples,dtype='f').T
        def cut(frame,key):
            anchor=np.array([tuple(key.data[16*count+first+j].co) for j in range(width)],'f')
            root=anchor[np.minimum(width-1,np.int32(np.rint((width-1)*u)))]
            yoke=(.081+.887*beat(frame,9,27,48,64))*length
            free=ease(frame,30,57)
            slack=t*(1.-.171*t)
            air=.83*slack*(1.-t)
            phase=t*7.4+u*2.2-.169*frame
            flap=.023*t*np.sin(phase)+.029*air*np.sin(8.2*u+1.7*t)
            side=2.*strand-1.
            dx=flap-.043*t*np.cos(t*8.66-.127*frame)+side*.128*air
            dy=-.132*t*free-.097*t-.061*air*np.sin(5.699*t-.083*frame)
            dz=-yoke*t*(1.-.134*np.cos(5.46*u+.3))+.013*flap
            if strand:dz+=.127*t**5*beat(frame,17,27,48,63)
            p=root+xyz(dx,dy,dz)
            p[:,2]=np.maximum(.005,p[:,2])
            return p
        before=cut(1,blocks[0])
        obj=D.published(col,'Torn return • %d'%(strand+1),before.tolist(),faces,[mat],smooth=True)
        chart=obj.data.attributes.new('01 / fabric metres','FLOAT_VECTOR','POINT')
        chart.data.foreach_set('vector',xyz(u*.149,t*length,0.*u).ravel())
        obj.shape_key_add(name='Hem • held',from_mix=False)
        for j in range(1,len(knots)):
            f=knots[j]
            k=obj.shape_key_add(name='Tag • %03d'%f,from_mix=False)
            k.data.foreach_set('co',np.ascontiguousarray(cut(f,blocks[j]),'f').ravel())
            for t0,gain in [(knots[j-1],0.),(f,1.)]+([(knots[j+1],0.)] if j+1<len(knots) else []):
                k.value=gain;k.keyframe_insert(data_path='value',frame=t0)
        for c in obj.data.shape_keys.animation_data.action.fcurves:
            for key in c.keyframe_points:key.interpolation='LINEAR'
            c.update()
        mod=obj.modifiers.new('Light catching torn edge','SOLIDIFY')
        mod.thickness=.00286;mod.offset=0.


def fixtures(scene,col,out):
    # An overhead linear fixture sits in a recess in the ceiling. Its
    # choke cuts out while the camera tilts up. Physical baffles cast the
    # light onto the plaster; the diffuser is a narrow fluted solid.
    box=material('S01 / dusty enamel',(.098,.105,.104),.416,.18,0.,96.)
    dark=material('S01 / recessed rail',(.007,.013,.016),.28,.68,0.,247.)
    frost=material('S01 / opal fluorescent',(.385,.574,.491),.436,.021,1.741,102.)
    b=Build(scene,col,1,'Parabolic louvres • earth return')
    mid=V(-3.993,2.557,3.586)
    b.box(mid,(.264,1.168,.069),box)
    b.box(mid-V(0,0,.039),(.238,1.129,.016),dark)
    for sd in (-1,1):
        b.box(mid+V(.101*sd,0,-.054),(.012,1.123,.029),box)
        b.box(mid+V(.042*sd,0,-.054),(.037,1.064,.021),frost)
        b.box(mid+V(0,.553*sd,-.051),(.218,.064,.029),dark)
    for j in range(13):
        b.box(mid+V(0,.077*(j-6),-.061),(.204,.0014,.033),box)
    b.done(.00087)
    lit=next(n for n in frost.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for frame,gain in ((1,1.38),(19,3.93),(38,4.86),(65,4.77),
                       (68,.32),(69,.92),(72,.246),(73,.083),(75,.015),(99,.015),(104,4.93),(113,3.81),(116,.082),(131,.015)):
        q=lit.inputs['Emission Strength'];q.default_value=gain
        q.keyframe_insert(data_path='default_value',frame=frame)
    # Scratched diagonal shards trapped against two shelves of the cracked
    # display. A small number of foil edges pick up the orange sconce.
    b=Build(scene,col,1,'Ruptured display • retained safety glass')
    shard=material('S01 / cracked smoke',(.024,.072,.101),.166,.781,.097,130.)
    silver=material('S01 / chip',(.254,.361,.389),.223,.891,.149,171.)
    warm=material('S01 / copper filing',(.511,.253,.073),.273,.741,.131)
    bright=material('S01 / sky in shard',(.077,.27,.412),.178,.81,.171)
    rng=Random(66172)
    for i in range(151):
        t=rng.random();upper=i%4!=0
        x=-4.317+.493*t
        z=(1.556 if upper else 1.08)-.403*t+rng.gauss(0.,.053)
        mid=V(x,2.974+rng.uniform(-.021,.023),z)
        r=Euler((rng.uniform(-.382,.345),.716+rng.uniform(-.88,.267),rng.uniform(-.631,.66))).to_matrix()
        w=rng.uniform(.011,.064);h=rng.uniform(.012,.059)
        m=shard if i%13 else bright
        b.shard(mid,w,.0039,h,m,r)
        if i%4==0:
            b.rod(mid+r@V(-.385*w,-.004,h),mid+r@V(.521*w,-.004,h),
                       .0021 if i%16 else .0035,silver if i%3 else warm)
    b.done(.00038)


def dressing(scene,col,out):
    D.dress(scene,col,out)
    def pick(name):return next((o for o in scene.objects if o.name.startswith(name) and not o.library),None)
    cone=pick('F06 ')
    if cone:
        cone.scale=V(2.284,1.44,1.)
        cone.rotation_euler=V(.352,-4.869,.198).to_track_quat('Z','Y').to_euler()
    halo=pick('F05 ')
    if halo:halo.scale=V(.886,.971,1.211)
    lobe=pick('F04 ')
    if lobe:lobe.scale=V(.96,.93,.92)
    slat=pick('B11 ')
    if slat:
        rest=H._basis(slat.data)
        xf=np.asarray(slat.matrix_world,dtype='f')
        pos=rest@xf[:3,:3].T + xf[:3,3]
        floor=.554+(1.31-pos[:,1])*.136
        extra=np.maximum(0.,floor-pos[:,2])
        delta=xyz(-.08*extra,.36*extra,extra)@np.linalg.inv(xf[:3,:3]).T
        D.corrective(slat,rest,delta,'Heel of the slats on the glass',cap=.391)
    # Lift the blocked end of the dropped span. Move only the transform of
    # its parent to preserve the innermost fan of loose blades and glass.
    root=pick('P03   /   Collapsed section')
    if root:
        root.delta_location.z+=.061
        root.delta_rotation_euler.y-=.0451
    # Wall lights: thick dark strap, screws and warm strip at the lower edge
    # of each hand-poured diffuser. Centre catch-light faces into the room.
    brass=material('S01 / satin champagne',(.49,.207,.057),.283,.86,0.,164.)
    zinc=material('S01 / ebonised rim',(.041,.027,.018),.299,.66,0.,122.)
    inset=material('S01 / lit resin',(.928,.424,.069),.353,.034,2.076,171.)
    spec=material('S01 / slit',(.956,.718,.322),.369,.021,4.374)
    b=Build(scene,col,1,'Sconce • glazing bars and brass returns')
    for x in (-1.337,1.612):
        b.box((x,4.916,1.629),(.201,.027,.037),zinc)
        b.box((x+.003,4.897,1.639),(.186,.01,.004),brass)
        for s in (-1,1):
            z=1.629+s*.128
            b.box((x,4.929,z),(.204,.033,.017),zinc)
            b.box((x,4.903,z-.006*s),(.178,.013,.004),brass)
            b.box((x+s*.098,4.935,1.629),(.009,.026,.26),zinc)
            b.box((x+s*.077,4.898,1.628),(.007,.009,.007),brass)
            b.box((x+.021*s,4.939,1.629+s*.069),(.016,.01,.084),inset)
            b.box((x+.029*s,4.937,1.63+s*.067),(.0046,.008,.066),spec)
    b.done(.0013)
    # Real tilted strips of linen moving about two anchor stitches. Use the
    # same three existing woven materials as the main bank of verticals.
    mats=[bpy.data.materials.get('P03   •   Linen '+str(i)) for i in (2,3,1)]
    if all(mats):
        for j,(y,leap,bias,w) in enumerate([(-.344,.137,-.303,.079),(.387,.154,.323,.077),(.688,.204,-.193,.082)]):
            marks=[(i/5.-.5,k/54.) for k in range(55) for i in range(6)]
            u,t=np.asarray(marks,dtype='f').T
            sag=np.sin(t*pi)
            twist=(.154+.541*t+.323*np.sin(5.69*t+2.91*j)+.068*u)
            dx=2.473-t*(.021+leap*sag)+np.sin(twist)*w*u+.0031*np.cos(17.*u+6.1*t)
            dy=y+t*bias+.068*sag*np.sin(5.16*t+2.1*j)+np.cos(twist)*w*u
            dz=3.509-(2.681+.105*y)*t+.034*t**7*(j+.14*np.cos(u*5.+2.9*j))
            base=xyz(dx,dy,dz)
            faces=[(ii,ii+6,ii+7,ii+1) for ii in range(len(marks)-6) if ii%6!=5]
            o=D.published(col,'Loose slat / %02d'%(j+1),base.tolist(),faces,[mats[j]],smooth=True)
            wind=t*(.29+.622*sag)*np.sin(7.841*t+j)
            d=xyz(-.117*wind,.064*wind-.019*t,-.007*wind)
            D.corrective(o,base,d,'Lift and twist • slat '+str(j+1),
                        [(f,.494+.424*sin(.104*f+j*1.557)*(.38+.62*beat(f,1,9,24,75)))
                          for f in range(1,132,4)],.126)
            mod=o.modifiers.new('Hem / two-ply','SOLIDIFY');mod.thickness=.0014;mod.offset=0.
    out['additions']=[o.name for o in col.objects]


def tendon(p):
    # The forearm carries pronation. If the IK transport plus the last
    # hand cue would turn the carpus through itself, rein in the final
    # swing progressively from 49 degrees. Finger curls travel with it.
    for sd in (-1,1):
        wrist='Hand'+suf(sd);joint=p.at(wrist)
        fore=unit(joint-p.at('Forearm'+suf(sd)))
        hand=unit(p.end(wrist)-joint)
        angle=fore.angle(hand,0.)
        limit0=radians(49.8)
        if angle>limit0:
            spare=angle-limit0
            cap=radians(15.2)
            change=spare-cap*float(np.tanh(spare/cap))
            correction=Quaternion().slerp(align(hand,fore),change/angle)
            p.rotate(wrist,correction@p.rot(wrist))

def pose_error(f,c,p,hands):
    item={}
    for sd in (-1,1):
        suffix=suf(sd);tip='Hand'+suffix;a=p.at('UpperArm'+suffix)
        b=p.at('Forearm'+suffix);q=p.at(tip)
        dot=max(-1.,min(1.,unit(b-a).dot(unit(q-b))))
        v=palm(p,tip)
        pt=c.uv(v)
        neutral=unit(q-b).dot(unit(p.end(tip)-q))
        i=2 if sd>0 else 0
        err=((pt.x*.5-hands[i])**2+(pt.y*.5-hands[i+1])**2)**.5
        item[suffix]=[round(float(x),4) for x in (v.x,v.y,v.z,dot,neutral,err)]
    return item

def joint_audit(rows):
    report={}
    for tag in ('.R','.L'):
        p=np.array([r[tag] for r in rows],dtype='f')
        speed=np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1)*24.
        report[tag]={
             'fastest_f':int(2+np.argmax(speed)),'speed_ms':round(float(np.max(speed)),3),
             'max_wrist_deflection_deg':round(float(np.degrees(np.arccos(np.clip(np.min(p[:,4]),-1.,1.)))),2),
             'most_deflected_f':int(1+np.argmin(p[:,4])),
             'median_hand_mark_error':round(float(np.median(p[30:95,5])),2),
             'max_flex_deg':round(float(np.degrees(np.arccos(np.min(p[:,3])))),2)}
    return report


def salt(scene,out):
    # Distinct silver tips in the near rim. Root spacing, Head binding,
    # per-strand taper and prior motion remain untouched. Work in the
    # cuticle attribute on the native nine-knot Cycles strands; loose
    # tips splay outward over the last 3/5 of their existing length.
    for o in scene.objects:
        if o.type!='CURVES' or not o.name.startswith('Titan  /  combed'):continue
        data=o.data
        if o.library or data.library:continue
        attr=data.attributes.get
        P,C,Rd=attr('position'),attr('Titan / cuticle'),attr('radius')
        if any(a is None for a in (P,C,Rd)):continue
        N=len(P.data)//9
        if N==0 or N*9!=len(P.data) or len(C.data)!=9*N or len(Rd.data)!=9*N:continue
        p=np.empty((N,9,3),'f');c=np.empty((N,9,4),'f');r=np.empty((N,9),'f')
        P.data.foreach_get('vector',p.ravel());C.data.foreach_get('color',c.ravel())
        Rd.data.foreach_get('value',r.ravel())
        t=np.linspace(0.,1.,9,dtype='f')[None,:]
        x,y,z=np.moveaxis(p[:,0:1,:],-1,0)
        crown=gate(z,2.615,2.719)
        temple=gate(abs(x),.086,.154)*gate(z,2.765,2.609)
        rng=np.random.default_rng(417)
        def ran():return rng.random((N,1)).astype('f')
        flare=gate(t,.235,.954)
        glint=gate(ran(),.741,.959)*(.371*crown+.712*temple)
        root=ran()*6.28
        wave=root+t*(4.84+2.35*ran())
        lateral=.0037*flare*(.63+1.27*ran())
        offset=.0057*flare*(crown+.73*temple)*(ran()+.13*np.cos(2.*wave))
        p+=xyz(lateral*np.cos(wave)+np.sign(x)*offset,
               .948*lateral*np.sin(wave)-.71*offset,
               .39*lateral*np.cos(wave)+offset*(.44+.41*ran()))
        c[:,:,:3]=mix(c[:,:,:3],[.128,.149,.167],glint*flare)
        r*=1.+glint*flare*.308
        P.data.foreach_set('vector',p.ravel());C.data.foreach_set('color',c.ravel())
        Rd.data.foreach_set('value',r.ravel());data.update_tag()
        for mat in data.materials:
            if not mat or not mat.use_nodes:continue
            for n in mat.node_tree.nodes:
                if n.label=='Cortex and cuticle':
                    D.setv(n,'Roughness',.419);D.setv(n,'Radial Roughness',.534)
        out['combed_strands']=N


def apply(scene,ctx):
    if ctx.get('take')!='Window' or scene.get(TAG):
        return {'take':ctx.get('take'),'applied':False}
    saved,sub=scene.frame_current,scene.frame_subframe
    out={'take':'Window','pass':TAG,'actors':[],'preserved':[],'applied':True}
    col=bpy.data.collections.new('41 / S01 • First light through the blinds')
    scene.collection.children.link(col)
    framing(scene,out)
    hips,bend=play(scene,ctx,out)
    anatomy(scene,bend,out)
    salt(scene,out)
    dye(scene,out)
    daylight(scene,col,out)
    D.falling_hem(col,hips,out)
    loose_ends(col,out)
    fixtures(scene,col,out)
    dressing(scene,col,out)
    scene[TAG]=True
    scene.frame_set(saved,subframe=sub)
    print('SHAFT',len(out['anatomy']),'surfaces',out['fk_channels'],'channels',
          round(out['ankle_drift_mm'],4),'mm ankle drift',len(out['additions']),'props',flush=True)
    return out
