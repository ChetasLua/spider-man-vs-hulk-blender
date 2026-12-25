"""Torque unit / physical recoil, rib-cage pressure and practical light.
Run last in each physical build, after the actor and stage passes.
Only baked armature keys, local corrective blends and real lamps/meshes.
No media, footage, frame sources, texture planes, or camera projectors.
"""
from math import atan2,sin,cos,radians,pi
from random import Random
import bpy
from mathutils import Quaternion,Euler,Vector
import numpy as np
from movement import (V,X,Y,Z,R,rail,ease,beat,unit,suf,Tracks,Camera,
                      find_cast,limit)
from air import focus
from anatomy_hulk import _basis,gate,g
import atrium as A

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
    ob=A.lamp(col,A.ALL,'Torque   /   '+name,p,t,power,colr,size,kind,spread)
    if ob.data.type=='AREA':ob.data.spread=radians(spread)
    if ab:span(ob,*ab)
    if dim:ramp(ob.data,'energy',[(f,x*power) for f,x in dim])
    return ob
def retune(sc,table,rep):
    for o in sc.objects:
        if o.type!='LIGHT' or o.data.library:continue
        for name,amount in table.items():
            if name not in o.name:continue
            d=o.data;ad=d.animation_data
            fc=ad.action.fcurves.find('energy') if ad and ad.action else None
            if fc:
                for p in fc.keyframe_points:
                    p.co[1]*=amount;p.handle_left[1]*=amount;p.handle_right[1]*=amount
                fc.update()
            else:d.energy*=amount
            rep['practicals'][o.name]=amount
            break
def aperture(s,cues):
    s.render.use_motion_blur=True
    for f,v in cues:
        s.render.motion_blur_shutter=v
        s.keyframe_insert('render.motion_blur_shutter',frame=f)
    linear(s,'render.motion_blur_shutter')
def radial(c,phi):
    return Quaternion(c.q @ Z,radians(phi))
def staged(c,u,v,d):
    return c.p+c.q@V((u-480+960*c.sx)*d*c.width/(c.l*960),
                       (200.5-v+960*c.sy)*d*c.width/(c.l*960),-d)
def sample(c,v):
    pt=c.uv(v)
    return [round(a,3) for a in pt] if pt is not None else []
def sphere(p,sd,leg,goal,pole,w,orient=None):
    b=('Foot' if leg else 'Hand')+suf(sd)
    tip=orient if orient is not None else p.rot(b)
    p.ik(sd,leg,goal,pole,w,keep_tip=True)
    if orient is not None:p.rotate(b,tip,w)
    return (p.at(b)-goal).length

def fascia(sc,ctx,rec):
    # Smooth the embossed rectus tiles into one mass with a shallow asymmetric
    # sheath. Add serratus/tendon planes which contract during the antic.
    drive=([(132,.04),(199,.11),(239,.51),(269,.76),(284,.38),(286,.84),
            (292,.98),(303,.44),(309,.91),(324,1.),(339,.54),(363,.31),
            (376,.88),(389,.62),(406,.94),(422,.34),(455,.21)]
            if ctx['take']=='FirstStrike' else
           [(520,.52),(526,.94),(534,.68),(547,.39),(554,.66),(560,1.),
            (562,.87),(567,.34),(574,.97),(582,.43),(590,.86),(596,.92),
            (601,.45),(612,.74),(622,.19)])
    for o in list(sc.objects):
        if o.type!='MESH' or o.library:continue
        me=o.data
        typ=me.get('H2_organic_12','')
        if typ not in ('live:body','live:vasculature') or not me.shape_keys:continue
        v=_basis(me);x,y,z=v.T
        a=np.abs(x);s=np.sign(x)
        anterior=gate(y,-.084,-.195)
        posterior=gate(y,.05,.207)
        waist=gate(z,1.415,1.552)*gate(z,1.985,1.868)*gate(a,.368,.19)*anterior
        longitudinal=z+.047*x+.0051*np.sin(x*27.)
        band=sum(g(longitudinal-c,.036) for c in (1.505,1.608,1.711,1.826,1.937))
        # Smooth only along depth. No change to the outline, topology, UVs
        # or armature weights. Preserve local vein paths and elbow flexion.
        damp=np.zeros_like(y)
        if typ=='live:body':
            edges=np.empty(2*len(me.edges),dtype=np.int32)
            me.edges.foreach_get('vertices',edges);edges=edges.reshape(-1,2)
            ids=np.r_[edges[:,0],edges[:,1]];adj=np.r_[edges[:,1],edges[:,0]]
            denom=np.maximum(np.bincount(ids,minlength=len(y)),1)
            soft=y.astype(float).copy()
            for _ in range(9):
                avg=np.bincount(ids,weights=soft[adj],minlength=len(y))/denom
                soft+=(avg-soft)*.65*waist
            damp=np.clip(soft-y,-.0094,.0094)
        wall=.0063*band+.0094*g(a,.048)+.0038*g(a-.159,.103)
        dy=damp-wall*waist
        cap=g(a-.21,.212)*g(z-2.049-.127*(a-.236),.127)*anterior
        cubital=g(a-.528,.158)*g(z-2.125,.174)
        out=g(a-.294,.103)*g(z-1.849+.53*(a-.241),.162)
        seam=g(a-.352,.083)*g(z-1.98+.379*(a-.36),.024)*anterior
        groove=.0014*np.sin(85.*z+8.*x)*cap
        base=np.stack((s*(.0147*out+.0124*cubital),dy-.0138*cap+.0037*seam+groove,
                       (.0065*cap+.0093*cubital)*s),axis=-1)
        fan=g(a-.292,.105)*g(z-2.199+.58*(a-.332),.11)
        muscle=g(a-.632,.151)*g(z-2.072,.159)
        press=np.stack((s*(.0123*out+.0237*cubital+.0104*muscle),
             .0136*posterior*fan-.0103*cap-.0177*anterior*muscle+
             x*.036*waist,.0212*fan+.0133*cubital+.0126*s*waist),axis=-1)
        for tag,delta,k in [('Paired obliques',base,False),('Scapular lift',press,True)]:
            sk=o.shape_key_add(name='TQ   /   '+tag,from_mix=False)
            points=np.ascontiguousarray(v+delta,dtype='f')
            assert np.isfinite(points).all()
            sk.data.foreach_set('co',points.ravel())
            if k:
                for f,w in drive:
                    sk.value=w;sk.keyframe_insert('value',frame=f)
            else:sk.value=1.
        attr=me.attributes.get('H2 / dermis')
        if attr and attr.domain=='POINT':
            col=np.empty((len(v),4),dtype='f')
            attr.data.foreach_get('color',col.ravel())
            tint=np.array((.814,.833,.819) if ctx['take']=='Burst' else (.963,.956,.955))
            mottled=(.071*np.sin(26*x+4.47*np.sin(13.*z))*np.cos(13*z+1.28*y)
                   +.046*np.cos(41*x-7.23*y)*np.sin(21*z)+.038*np.sin(52*y+33*x+z*63.))
            col[:,:3]*=tint[None,:]*(1.+mottled+.074*band*waist)[:,None]
            attr.data.foreach_set('color',col.ravel())
        me.update()
        rec['sculpts'].append([o.name,typ,len(v),round(float(np.max(np.abs(damp)))*1000,3)])
    return rec

def dolly(f,c,s,h,rec):
    # The carrier runs through the partition. The hips and planted feet
    # retain the gait; opposing rib cage and scapula lead the direction.
    roll,turn,heave=rail(f,[
        (520,0.,0.,0.),(525,1.7,-3.4,.18),(531,-3.4,-5.8,.38),
        (537,2.1,2.3,.2),(546,0.,0.,0.),(552,-.7,4.1,.11),
        (557,1.5,-6.8,.427),(561,2.3,-8.4,.789),
        (564,1.6,-6.4,.498),(567,-1.,-3.,.307),(570,0.,0.,0.)])
    if f<=570:
        hold=s.at('Hand.L').copy();finger=s.rot('Hand.L')
        pelvis=s.at('Pelvis').copy();catch=s.at('Hand.R').copy()
        oldch=h.at('Chest').copy();oldq=h.rot('Chest');face=h.rot('Head')
        rpoint=h.at('Hand.R').copy();rpole=h.at('Forearm.R').copy()
        lpoint=h.at('Hand.L').copy();lpole=h.at('Forearm.L').copy()
        # Load on the near deltoid, then the chin counter-steers into the aperture.
        if f>=551:
            h.rotate('Spine',radial(c,roll*.584)@h.rot('Spine')@R(turn*.35,-heave*3.33,0.))
            h.rotate('Chest',radial(c,roll)@oldq@R(turn,-heave*5.3,-2.88*heave))
            h.rotate('Head',face@R(-2.1*heave,6.1*heave,4.*heave))
            w=beat(f,552,557,565,570)
            if w>0:
                x,y,d,ex,ey=rail(f,[
                  (553,698,176,3.243,635,193),(557,783,238,2.927,647,208),
                  (559,718,289,2.745,602,239),(561,624,347,2.672,541,244),
                  (563,545,372,2.832,512,251),(565,564,343,2.88,515,258),
                  (568,666,249,3.038,590,213)])
                goal=staged(c,x,y,d)
                pole=staged(c,ex,ey,d+.28)+c.q@V(-.061,.047,.191)
                h.ik(-1,False,goal,pole,w*.89)
                h.ik(1,False,lpoint,lpole,w*.842,keep_tip=True)
            else:
                h.ik(-1,False,rpoint,rpole,.41)
            # Correspondence is attached in carrier space: the hand rides the
            # moving shoulder, the lower leg remains hooked around the torso.
            dq=h.rot('Chest')@oldq.inverted()
            grip=h.at('Chest')+dq@(hold-oldch)
            drift=(h.at('Chest')+dq@(pelvis-oldch)-pelvis)
            # Only a partial counter-shear of the pelvis: the rider hangs back.
            s.move(limit(drift,.137)*.28)
            oldface=s.rot('Head');spine=s.rot('Spine');upper=s.rot('Chest')
            s.rotate('Spine',radial(c,6.71*heave)@spine@R(8.6*heave,1.8*heave,-1.7*heave))
            s.rotate('Chest',radial(c,7.4*heave)@upper@R(15.31*heave,-7.46*heave,-3.41*heave))
            s.rotate('Head',radial(c,4.8*heave)@oldface@R(10.3*heave,7.8*heave,-3.*heave))
            sh=s.at('UpperArm.L')
            a=s.at('Forearm.L').lerp(sh+c.q@V(.33,.081,-.192),.671*heave)
            residual=sphere(s,1,False,grip,a,1.,dq@finger)
            if residual>.001:
                # Any remaining slip is removed by load transfer from the hip.
                s.move(grip-s.at('Hand.L'))
            rec['ride_contact_mm']=max(rec['ride_contact_mm'],1000.*(grip-s.at('Hand.L')).length)
            arm=s.at('UpperArm.R')
            t=beat(f,555,559,563,568)
            if t>0:
                dst=catch+c.q@V(-.008,.017,-.032)
                s.ik(-1,False,dst,arm+c.q@V(-.379,-.173,.186),t*.93)
                s.wrist(-1,c.q@V(-.345,-.778,.166),s.rot('Chest')@(-Y),t*.82)
                s.fingers(-1,(.072,.233,.32,.417,.389),14.,t)
                hip=s.at('Pelvis')
                s.ik(-1,True,hip+c.q@V(.216,.077,-.411),
                     hip+c.q@V(.197,.577,.082),.872*t)
        # Follow focus and momentum; maintain existing lens and contact plane.
        focus(c,max(.525,(s.at('Chest')-c.p).length),4.58)
    else:
        load=beat(f,577,583,590,597)
        if load>0:
            face=h.rot('Head')
            h.rotate('Spine',radial(c,-4.*load)@h.rot('Spine')@R(-3.1*load,1.2*load,-2.4*load))
            h.rotate('Chest',radial(c,-7.4*load)@h.rot('Chest')@R(-6.8*load,5.4*load,0.))
            h.rotate('Head',face@R(5.414*load,11.3*load,-6.1*load))
        # Preserve the final hip pass and its calibrated near plane.
        if f<=603:target=h.at('Head').lerp(s.at('Chest'),ease(f,596,603))
        else:target=s.at('Chest')
        focus(c,max(.428,(target-c.p).length),6.2)

def glass(c,actors,col):
    # A spray of grazing, thin real glass plates follows the impact with the
    # partition at Y=5.28 m. No per-frame object parenting or baked light cards.
    A.mat('Foil edge','bcdee5',.189,.814,em=.437)
    A.mat('Smoked safety glass','405663',.118,.619,em=.062)
    A.mat('Ceramic glint','d9e3e1',.198,.717,em=1.36)
    A.mat('Dark cut','1d3643',.218,.695)
    rnd=Random(518);u=rnd.uniform
    for index in range(24):
        ob=A.Batch(col,'Lab / flint %02d'%index)
        for i in range(rnd.randint(2,6)):
            # Fused slivers with a second material on the edge.
            p=V(u(-.17,.16),u(-.11,.12),u(-.166,.153))
            w=u(.006,.039);d=u(.014,.071)
            R0=Euler((u(-pi,pi),u(-pi,pi),u(-pi,pi))).to_matrix()
            face=rnd.choice(['Dark cut','Smoked safety glass','Foil edge','Smoked safety glass'])
            xy=[(-.38*w,-.5*d),(.49*w,-.45*d),(.37*w,.32*d),(-.21*w,.59*d)]
            start=ob.push(p+R0@V(x,y,z) for z in (-.0013,.0013) for x,y in xy)
            ob.poly([start+j for j in (3,2,1,0)],face)
            ob.poly([start+j for j in (4,5,6,7)],face)
            for j in range(4):
                k=(j+1)%4
                ob.poly([start+x for x in (j,k,k+4,j+4)],'Ceramic glint' if j==1 else 'Foil edge')
        mesh=ob.finish()
        span(mesh,551,570)
        desired=actors[561][0]
        p=desired+V(u(.16,.62),u(-.069,.237),u(-.196,.354))
        origin=V(p.x+u(-.58,.47),5.251+u(-.064,.117),p.z+u(-.326,.441))
        gravity=V(0.,0.,-9.77)
        at=(10.*1001/24000)
        speed=(p-origin-gravity*.5*at*at)/at
        spin=V(u(-10.,10.),u(-10.,10.),u(-10.,10.))
        for f in range(550,573,2):
            t=(f-551)*1001./24000
            mesh.location=origin+speed*t+.5*gravity*t*t
            mesh.rotation_euler=tuple(t*x for x in spin)
            mesh.keyframe_insert('location',frame=f);mesh.keyframe_insert('rotation_euler',frame=f)
        linear(mesh)

def dust(col,key,origin,radii,hue,density,brightness,ab):
    # A radial distance envelope in a finite atmospheric volume, broken by
    # procedural turbulence instead of a flat additive overlay.
    A.volume(key,hue,brightness,density,fall=1.424)
    m=A.MAT[key]
    tree=m.node_tree
    noise=A.node(tree,'TexNoise','Torn leading edge',-415,651)
    tc=A.node(tree,'TexCoord','Dust in local metres',-654,697)
    A.wire(tree,tc,'Generated',noise,'Vector')
    noise.inputs['Scale'].default_value=5.634;noise.inputs['Detail'].default_value=3.7
    noise.inputs['Roughness'].default_value=.624
    strength=A.node(tree,'MapRange','Pockets',-103,665)
    for j,w in enumerate((.323,.699,.021,2.317)):strength.inputs[j+1].default_value=w
    strength.clamp=True
    A.wire(tree,noise,'Fac',strength,0)
    product=A.node(tree,'Math','Wet chalk',364,648);product.operation='MULTIPLY'
    A.wire(tree,strength,0,product,0)
    A.wire(tree,tree.nodes['Photometric rolloff'],0,product,1)
    for link in ('Density · local','Emission Strength · local'):
        A.wire(tree,product,0,tree.nodes[link],0)
    mist=A.mist(col,A.ALL,key,origin,radii)
    span(mist,*ab)
    return mist

def chase(sc,col,actors,rep):
    retune(sc,{'Lab • high edge':.523,'Lab • trailing edge':.436,
      'Lab • working ceiling':.459,'Lab • passing underlight':.277,
      'Lab • slatted return':.742,'Lab • north wrap':.508,
      'Lab • shoulder accent':.712,'Lab • metallic horizon':.873,
      'Service • reveal bounce':.764,'Breach • slit light':.814},rep)
    aperture(sc,[(520,.423),(525,.574),(531,.692),(539,.556),(547,.653),(553,.467),
                 (557,.626),(561,.619),(565,.692),(568,.53),(570,.485),
                 (571,.427),(579,.598),(585,.549),(589,.489),(594,.537),(600,.637),
                 (606,.491),(615,.533),(622,.415)])
    t=[(549,0.),(553,.072),(557,.615),(560,.964),(562,1.),(566,.32),(570,0.)]
    # Cross the shoulder with a narrow insect-green overhead bounce. The
    # cheek, underside of the arms and the stomach stay in the flag.
    lamp(col,'Shoulder feather',(-.913,2.529,3.371),(-.361,2.88,2.025),
                  14.3,(.751,.955,.773),(1.336,.184),(549,570),77.,t)
    lamp(col,'Hair incision',(-1.234,2.417,3.052),(-.707,2.948,2.478),
                  4.55,(.782,.963,1.),(.736,.091),(549,570),56.,t)
    lamp(col,'Rider eyelight',(.43,2.761,3.368),(-.421,2.206,2.411),
                  2.41,(.964,.781,.671),(.28,.246),(549,570),66.,t)
    lamp(col,'Back rail',(-1.39,3.758,2.071),(-2.901,3.863,1.497),
                  7.42,(.686,.84,.887),(.188,.973),(549,570),78.)
    veil=dust(col,'Lab • displaced air',(-1.451,2.685,2.1),(1.376,3.37,2.23),
              '8bb69d',.082,.033,(544,570))
    lamp(col,'Breach • return',(.787,.894,2.99),(-.38,-.8,1.442),67.,
         (1.,.817,.673),(.544,.263),(571,622),115.,
         [(571,.083),(574,.621),(578,.757),(584,.833),(589,1.),(597,.64),(604,.02)])
    lamp(col,'Breach • rear edge',(.692,.178,2.801),(-.31,-.407,2.164),18.,
         (1.,.95,.798),(.318,.153),(571,604),85.,
         [(571,.16),(575,.92),(584,.82),(589,1.),(595,.51),(604,.071)])
    for j,(p,shape,colr,d,glow) in enumerate([
        ((-.865,-1.098,1.63),(1.262,1.451,1.591),'668685',.54,.0312),
        ((.809,.183,1.614),(.975,1.142,1.794),'ddbda4',.347,.253),
        ((-.633,-.274,2.744),(1.423,.879,.571),'768b8c',.372,.056)]):
        ho=dust(col,'Breach • dust %d'%j,p,shape,colr,d,glow,(571,613))
        ramp(ho,'scale',[(571,(.06,.06,.102)),(577,(.73,.61,.761)),
                          (589,(1.,1.,1.)),(603,(.86,1.021,.57)),(613,(.061,.064,.12))])
        ramp(ho,'location',[(571,(p[0],.026,p[2])),(589,p),
                            (613,(p[0]-.04,p[1]-1.473,p[2]-.281))])
    glass(sc,actors,col)

def arc(f,c,s,h,rec):
    # The human arc is an inertial continuation of the forearm, with a
    # right-ankle clamp. First give the thorax a real lead over the pelvis.
    q=c.q.copy()
    if 286<=f<=315:
        roll,twist,pitch,chin=rail(f,[
         (286,-6.5,19.3,-4.1,27.1),(289,-7.51,16.2,-6.1,28.1),
         (295,-4.2,9.37,-5.8,11.),(299,.48,-3.5,-1.3,-3.6),
         (305,4.95,-10.8,7.94,-7.4),(309,5.41,-9.2,5.3,-13.6),
         (312,2.77,-4.9,-1.37,-4.),(315,0.,0.,0.,0.)])
        strength=1.-ease(f,307,315)
        arm=h.at('Hand.R').copy();hand=h.rot('Hand.R')
        opposite=h.at('Hand.L').copy();wrist=h.rot('Hand.L')
        near=h.at('Forearm.R').copy();far=h.at('Forearm.L').copy()
        neck=h.rot('Head');chest=h.rot('Chest')
        h.rotate('Spine',radial(c,roll*.63)@h.rot('Spine')@R(twist*.338,pitch*.512,0.))
        h.rotate('Chest',radial(c,roll)@chest@R(twist,pitch,0.))
        h.rotate('Head',radial(c,roll*.443)@neck@R(chin,pitch*.32,-2.21*strength))
        start=1.-ease(f,286,294);close=beat(f,298,304,308,314)
        arm+=q@V(.104*start-.144*close,-.105*start+.006*close,.114*start+.10*close)
        near+=q@V(-.082*start-.224*close,-.065*start,.138*start+.116*close)
        sphere(h,-1,False,arm,near,strength,hand)
        opposite+=q@V(.126*start+.148*close,.065*start-.157*close,.19*start+.31*close)
        far+=q@V(.231*start+.116*close,.155*start-.095*close,.179*start+.257*close)
        sphere(h,1,False,opposite,far,strength,wrist)
        # Contact itself, not a projected silhouette: move the entire hanging
        # rig by the discrepancy between the gripping fist and clamped ankle.
        s.move(h.end('Hand.R')-s.at('Foot.R'))
        if start>0.:
            # Tuck, then trail. The loose boot and left elbow carry speed.
            p=s.at('Pelvis')
            s.ik(1,True,p+q@V(.347,-.331,-.028),p+q@V(.48,-.104,.294),start*.831)
            upper=s.at('UpperArm.R')
            s.ik(-1,False,upper+q@V(-.176,-.291,.34),
                 upper+q@V(-.208,-.277,-.111),.577*start)
        rec['ankle_max_mm']=max(rec['ankle_max_mm'],(s.at('Foot.R')-h.end('Hand.R')).length*1000.)
    if 325<=f<=357:
        # The supporting fist loads on the forearm; the eyes lag a beat.
        w=beat(f,325,335,344,357)
        eye=h.rot('Head')
        contacts=[(sd,h.at('Hand'+suf(sd)),h.at('Forearm'+suf(sd)),
                  h.rot('Hand'+suf(sd))) for sd in (-1,1)]
        h.rotate('Spine',radial(c,3.87*w)@h.rot('Spine')@R(-3.61*w,2.1*w,0.))
        h.rotate('Chest',radial(c,6.97*w)@h.rot('Chest')@R(-7.72*w,4.1*w,0.))
        h.rotate('Head',eye@R(-2.1*w,10.51*w,0.))
        for sd,dst,pole,rot in contacts:
            v=V(-.168,.031,-.083) if sd<0 else V(.0,0.,0.)
            sphere(h,sd,False,dst+q@(w*v),pole,w,rot)
    if 286<=f<=410:
        # A slight dolly around the actor opens up the window behind the
        # shoulder. Differential parallax is real; the set remains static.
        off,bank,tilt=rail(f,[
           (286,.338,-1.47,.026),(293,.31,-.92,.014),(302,.352,.21,.1),
           (306,.396,1.25,.079),(312,.339,.465,.007),(319,.081,-.721,-.021),
           (326,.021,.483,.026),(339,.062,.008,.044),(359,.112,.442,.014),
           (378,.332,.173,.016),(398,.288,-.217,-.018),(410,.234,-.153,-.027)])
        eye=c.p+q@V(off,tilt,.033)
        newq=q@Quaternion(Y,atan2(off,3.82))@Quaternion(X,-atan2(tilt,3.82))
        newq=newq@Quaternion(Z,radians(bank))
        c.write(eye,newq)
        focus(c,max(.61,(h.at('Chest')-eye).length),7.17)
    elif 195<=f<=269:
        focus(c,(h.at('Chest')-c.p).length,7.41)
    elif 132<=f<=194:
        focus(c,(s.at('Head')-c.p).length,5.46)

def room(col,rec):
    # Add window bars on the inside of the linen. Individual rods and
    # glazing clips, never transparent image patches.
    A.mat('Patina','687673',.476,.48,em=.312)
    A.mat('Silver wire','878987',.366,.691)
    A.mat('Brass foot','634832',.593,.461)
    A.mat('Lamp fabric','ffb776',.51,.03,em=1.221)
    A.mat('Lamp cavity','ffc69b',.47,.024,em=.913)
    A.mat('Ice diodes','89eff6',.22,.193,em=.943)
    A.mat('Aquamarine','296572',.28,.38,em=.416)
    A.mat('Data green','314e48',.264,.44,em=.237)
    A.mat('Status','efb148',.51,.307,em=.681)
    b=A.Batch(col,'North  /  interior glazing clips')
    for x0,x1,z0,z1 in [(-1.557,-.276,.866,3.648),(.097,1.637,.85,3.879),(2.412,4.152,.894,4.132)]:
        w=x1-x0;h=z1-z0
        for j in range(1,5):
            x=x0+w*j/5.
            b.box((x,4.119,(z0+z1)*.5),(.016,.029,h-.059),'Patina')
        for j in range(1,6):
            z=z0+h*j/6.
            b.box(((x0+x1)*.5,4.113,z),(w,.028,.015),'Patina')
            for k in range(1,5):b.box((x0+w*k/5.,4.094,z),(.024,.014,.03),'Silver wire')
    span(b.finish(),195,410)
    # A practical lying sideways on the sideboard.
    b=A.Batch(col,'North / overturned silk drum')
    p=V(.154,2.697,1.117);u=unit(V(-.407,-.912,.088))
    b.rod(p-u*.21,p+u*.218,.253,'Lamp fabric',42,.29,False)
    b.rod(p+u*.205,p+u*.215,.277,'Lamp cavity',42)
    b.rod(p-u*.213,p-u*.203,.248,'Lamp cavity',42)
    b.rod(p-u*.558,p-u*.211,.018,'Brass foot',16)
    for j in range(33):
        a=unit(u.cross(Z));v=unit(a.cross(u))
        bend=a*cos(2*pi*j/33)+v*sin(2*pi*j/33)
        b.rod(p-u*.211+.254*bend,p+u*.218+.29*bend,.0014,'Brass foot',4)
    span(b.finish(),286,410)
    # The console is built out of back-lit glass filaments with real depth.
    # Light bends around the equipment case when the lens passes it.
    rr=Random(287)
    b=A.Batch(col,'East / segmented status bus')
    for k in range(3):
        p=V(4.984-.252*k,3.223+.249*k,2.018-.043*k)
        u=unit(V(.372,-1.,0.) if k==0 else V(-.82,.606,0.))
        for n in range(3):
            for sd in (-1,1):
                hue='Ice diodes' if n==0 else 'Aquamarine'
                a=p+sd*Z*(.623+.056*n)
                b.rod(a-.389*u,a+.389*u,.0051 if n==0 else .0031,hue,5)
                a=p+sd*u*(.379+.019*n)
                b.rod(a-.647*Z,a+.647*Z,.0038,hue,5)
        for i in range(48):
            a=p+u*rr.uniform(-.348,.333)+Z*rr.uniform(-.571,.531)
            b.bar(a,a+Z*rr.uniform(.033,.229),rr.uniform(.004,.017),.011,
                  rr.choice(['Aquamarine','Status','Data green','Data green']))
    span(b.finish(),286,410)

def cove(sc,col,rec):
    retune(sc,{'Cove • broad daylight':.832,'Cove • blue strip':.841,
               'Slam • overhead fill':.77,'Near shade • tungsten':.852,
               'North • low return':.711,'West • warm bounce':.557},rec)
    aperture(sc,[(132,.37),(185,.405),(195,.379),(241,.372),(267,.44),
          (270,.578),(277,.539),(285,.489),(286,.607),(290,.641),
          (299,.542),(306,.702),(314,.611),(321,.686),(330,.417),
          (340,.412),(361,.583),(387,.551),(404,.676),(410,.606),
          (411,.391),(429,.447),(446,.521),(455,.402)])
    room(col,rec)
    # Physical louver strips: finite-width area lights with a narrow, soft
    # spread, aligned with the side window. No shader or extra screen layer.
    B=R(-70.2011)
    def P(x,y,z):return V(0.,.17,0.)+B@V(x,y,z)
    phase=[(286,.95),(289,1.),(295,.589),(304,.742),(309,.92),
           (316,.149),(322,.004),(353,.002),(370,.051),(386,.23),(401,.441),(410,.37)]
    for i,(z,w,width) in enumerate([(1.861,.834,.028),(1.944,.311,.012),
                                (2.046,.868,.036),(2.137,.459,.016)]):
        a=P(-.913,-1.751,z+.17)
        b=P(.028,-.172,z)
        o=lamp(col,'Slatted sun %d'%i,a,b,w*2.62,(.845,1.,.739),(1.899,width),(286,410),1.62,phase)
        o.rotation_euler=((b-a).to_track_quat('-Z','Y')@Quaternion(Z,radians(7.71))).to_euler()
    # A broad cool pool, then a thin highlight on shoulder and nose. The
    # falloff from the window to the unlit side of the body remains steep.
    key=[(286,1.),(301,1.),(310,.81),(318,.42),(339,.211),(356,.31),
         (372,.46),(390,.614),(402,.561),(410,.613)]
    lamp(col,'Book bounce',(-2.11,.24,2.84),(.173,.134,2.01),39.,
          (.88,.94,1.),(1.363,.467),(286,410),97.,key)
    lamp(col,'Face chisel',(-.891,-.12,3.184),(.032,.223,2.419),13.,
          (.833,.931,.947),(.614,.328),(195,269),67.)
    lamp(col,'High glass',(-1.11,2.214,3.482),(-.068,.226,1.702),169.,
          (.773,.892,.943),(1.82,.361),(286,410),84.,key)
    lamp(col,'Shoulder rake',(-1.398,1.721,2.718),(.12,.129,1.836),49.,
          (.913,.973,.794),(.227,.828),(286,410),73.,key)
    lamp(col,'Giant edge',(1.61,.941,3.446),(.317,.039,1.923),91.,
          (.623,.783,.842),(.973,.437),(286,410),92.,
          [(286,.227),(309,.19),(328,.67),(342,.758),(357,.56),(374,.883),(399,.464),(410,.58)])
    lamp(col,'Console fluorescence',(4.61,3.663,2.796),(4.29,3.1,2.1),9.37,
          (.174,.737,.83),(.447,.725),(286,410),87.)
    lamp(col,'Floor shade',(.001,2.541,1.122),None,7.8,
          (1.,.582,.316),.169,(286,410),kind='POINT')
    dust(col,'Window-side diffusion',(-.04,2.6,2.58),(5.311,2.938,3.03),
         '9fbfcb',.037,.0168,(195,410))
    # Subtle bright rim for the reverse and for the high end of the ride.
    lamp(col,'Mask grazing edge',(.164,-.791,1.821),(-.674,-.737,1.586),1.19,
          (.91,.52,.34),(.116,.438),(132,194),86.)
    lamp(col,'Hanging shoulder',(.402,-.101,3.688),(-.421,-.382,2.381),4.2,
          (.846,.947,1.),(.226,.873),(411,443),83.)

def apply(scene,ctx):
    name=ctx['take']
    if name not in ('Burst','FirstStrike'):return {}
    a=int(ctx['start']);b=int(ctx['end'])
    rec={'actors':[],'preserved':[],'sculpts':[],'practicals':{},'marks':{},
         'ride_contact_mm':0.,'ankle_max_mm':0.,'stance_delta_mm':0.}
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda x:x[0])
    cuts={k for k,o in marks};banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,a,b,cuts)
        return banks[o]
    cast=find_cast(scene,bank,rec)
    if len(cast)!=2:raise ValueError(('Two direct actors required',rec))
    col=A.make_collection(scene,'08  /  Torque • '+name)
    actors={}
    for f in range(a,b+1):
        cam=next((o for k,o in reversed(marks) if k<=f),scene.camera)
        c=Camera(cam,bank(cam),bank(cam.data),f)
        if not c.usable:
            if f<195 and name=='FirstStrike':continue
            raise ValueError(('Camera not direct',cam.name))
        s=cast[0].pose(f);h=cast[1].pose(f)
        supports=[h.at(x).copy() for x in ('Foot.R','Foot.L')]
        if name=='Burst':dolly(f,c,s,h,rec)
        else:arc(f,c,s,h,rec)
        for n,pt in zip(('Foot.R','Foot.L'),supports):
            rec['stance_delta_mm']=max(rec['stance_delta_mm'],(h.at(n)-pt).length*1000)
        for who in (s,h):
            if who.dirty:who.write()
        actors[f]=(s.at('Chest'),h.at('Chest'))
        if f in (156,239,286,288,306,312,340,409,530,557,561,565,589,605):
            rec['marks'][str(f)]={k:[sample(c,wh.at(j)) for j in
                ('Head','Chest','Pelvis','UpperArm.R','UpperArm.L','Hand.R','Hand.L')]
                        for k,wh in [('spider',s),('hulk',h)]}
    assert max(rec['stance_delta_mm'],rec['ankle_max_mm'],rec['ride_contact_mm'])<.52,rec
    rec['keys']=sum(t.commit() for t in banks.values())
    fascia(scene,ctx,rec)
    if name=='Burst':chase(scene,col,actors,rec)
    else:cove(scene,col,rec)
    rec['added']=len(col.objects)
    scene.frame_set(a)
    print('TORQUE',name,rec['added'],'objects',rec['sculpts'],'contacts mm',
          rec['ankle_max_mm'],rec['ride_contact_mm'],rec['stance_delta_mm'],flush=True)
    return rec
