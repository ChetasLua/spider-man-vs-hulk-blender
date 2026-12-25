"""Bound / exterior wall restraint for Lattice, Blender 4.5.9.
Apply after movement, anatomy_hulk and anatomy_spider. The stunt and
pressure solutions are native keyed FK and closed editable tissue, in
metres. This unit does NOT alter Spider-Man, cameras, lights, the facade or
the tension curves. The parent unit can call facial_landmarks(pose, frame)
from the same pre-evaluation kinematics used to stage the wall contacts.
"""
from math import pi, sin, cos, radians, sqrt
from collections import Counter
import numpy as np
import bpy
from mathutils import Matrix, Quaternion, Vector
import movement as m
import anatomy_hulk as A
import roar as r

V,X,Y,Z,O=m.V,m.X,m.Y,m.Z,m.O
R,unit,ease,beat,suf=m.R,m.unit,m.ease,m.beat,m.suf
sat,g,gate,xyz=A.sat,A.g,A.gate,A.xyz
spline=r.spline
STONE=-.103
STAMP='B4 / pressed into limestone'
SQUINT='B4   /   stone-side orbit'
RAGE='B4   /   pressure and resolve'
SHOW=((1661,1718),(1791,1844),(1874,1894))


def _active(f):
    return any(a<=f<=b for a,b in SHOW)


# Mouth aperture, stress, nasal recoil, lid closure, brow, acquisition,
# wall-side lid fraction and final asymmetrical cheek/mental effort.
# The breath hitches before the neck is dragged back. Teeth are held in
# near-contact at 1714; the lower arch comes down on the second cry.
FACIAL=[
    (1601,.058,.26,.21,.221,.55,.164,.14,.26),
    (1661,.049,.35,.31,.172,.62,.19,.21,.24),
    (1671,.041,.38,.19,.19,.73,.34,.27,.31),
    (1684,.059,.506,.29,.337,.811,.467,.28,.43),
    (1689,.08,.538,.368,.181,.891,.386,.22,.55),
    (1695,.042,.554,.421,.216,.88,.443,.17,.56),
    (1696,.043,.561,.452,.209,.877,.456,.17,.58),
    (1698,.059,.621,.494,.269,.918,.631,.21,.62),
    (1700,.112,.773,.726,.53,.932,.72,.29,.72),
    (1702,.167,.862,.844,.418,.945,.88,.367,.775),
    (1704,.119,.827,.766,.173,.981,.71,.24,.793),
    (1706,.052,.769,.58,.33,.981,.596,.445,.823),
    (1708,.009,.924,.648,.511,.99,.516,.84,.976),
    (1710,.031,.881,.753,.324,.974,.794,.736,.941),
    (1712,.013,.839,.701,.236,.978,.883,.721,.927),
    (1714,.007,.934,.678,.193,.992,.967,.624,.981),
    (1716,.024,.87,.638,.224,.971,.823,.539,.961),
    (1718,.048,.842,.624,.221,.919,.773,.518,.886),
    (1791,.042,.666,.484,.227,.863,.64,.408,.681),
    (1796,.123,.894,.631,.284,.952,.39,.376,.837),
    (1802,.059,.806,.689,.174,.941,.54,.334,.79),
    (1806,.028,.831,.601,.312,.941,.616,.386,.77),
    (1811,.071,.834,.656,.274,.961,.457,.414,.823),
    (1816,.111,.874,.617,.317,.982,.49,.481,.857),
    (1817,.138,.881,.629,.361,.985,.52,.534,.881),
    (1819,.083,.911,.643,.443,.996,.784,.72,.972),
    (1821,.021,.923,.724,.348,1.,.918,.817,.973),
    (1824,.014,.891,.651,.233,.991,.967,.797,.934),
    (1827,.054,.823,.731,.164,.983,.882,.736,.894),
    (1830,.187,.781,.893,.129,.985,.934,.683,.904),
    (1832,.351,.843,.984,.084,.981,.992,.661,.967),
    (1835,.606,.933,.987,.069,.961,.95,.596,.992),
    (1838,.727,.982,.924,.052,.955,.965,.612,.944),
    (1840,.687,.928,.936,.114,.977,.921,.68,.981),
    (1842,.564,.818,.903,.16,.979,.882,.69,.959),
    (1844,.456,.819,.801,.186,.955,.834,.667,.916),
    (1874,.138,.724,.624,.235,.886,.637,.483,.731),
    (1881,.067,.799,.671,.237,.949,.511,.291,.857),
    (1887,.206,.896,.747,.238,.968,.627,.314,.969),
    (1894,.181,.831,.642,.224,.911,.543,.342,.841)
]


def facial_landmarks(pose,f):
    """Current, world-space native face and hand markers for post-pass optics.
    'head' is centre of cranium, not the base of the head bone. 'contact'
    estimates the compressed +Y malar pad. eye.R is nearest a +X lens.
    """
    jaw,tension,flay,blink,brow,gaze,one,anger=spline(f,FACIAL)
    def on_head(x,y,z):
        return r._point(pose,'Head',V(x,y,z))
    near=on_head(-.0685-.0036-.00425*gaze,-.2678,2.5915+.00025*gaze)
    far=on_head(.0685-.0036-.00425*gaze,-.2678,2.5915+.00025*gaze)
    p=on_head(.122,-.249,2.54)
    p.y=min(p.y,STONE)
    out={
        'head':on_head(0.,-.086,2.622),
        'cap':on_head(.002,-.212,2.753),
        'eye.R':near,'eye.L':far,'eyes':near.lerp(far,.5),
        'ear.R':on_head(-.169,-.087,2.567),
        'nose':on_head(-.002,-.325,2.548+.001*flay),
        'mouth':on_head(-.0028,-.287+.008*jaw,2.459-.031*jaw),
        'chin':on_head(-.002,-.254+.026*jaw,2.383-.076*jaw),
        'contact':p,
        'chest':r._point(pose,'Chest',V(.0,-.245,2.024)),
        'palm.R':pose.at('Hand.R').lerp(pose.end('Hand.R'),.66),
        'palm.L':pose.at('Hand.L').lerp(pose.end('Hand.L'),.66)}
    return out


# X of the pelvis, height, pelvis yaw, rib yaw/pitch/lean, neck pitch,
# head yaw/pitch/roll, then the distance from the uncompressed facial
# envelope to the limestone. Minus values are soft-tissue compression.
# Facing +Y is 180 degrees around Z. The camera is on the +X side.
BODY=[
    (1661,1.251,.546,187.,168.,8.,-6.,17.,148.,-3.,-6.,.159),
    (1672,1.282,.607,186.,163.,6.,-5.,15.,143.,-7.,-4.,.23),
    (1682,1.319,.631,181.,166., 4.,-7.,11.,152.,-5.,-5.,.289),
    (1689,1.348,.608,179.,166., 2.,-7., 7.,155.,-6.,-3.,.347),
    (1695,1.328,.564,181.,161., 1.,-8., 5.,148.,-3.,-4.,.409),
    (1696,1.324,.568,181.,159., 0.,-8., 4.,147.,-4.,-5.,.411),
    (1698,1.317,.583,181.,157.,-2.,-7., 1.,149.,-7.,-3.,.448),
    (1700,1.295,.559,179.,157.,-6.,-7.,-7.,146.,-20.,1.,.514),
    (1702,1.278,.571,178.,155.,-9.,-9.,-15.,134.,-37.,7.,.589),
    (1704,1.287,.556,177.,157.,-4.,-9.,-3.,128.,-24.,4.,.404),
    (1706,1.307,.547,178.,162.,9.,-8.,19.,122.,-6.,-2.,.138),
    (1708,1.337,.552,179.,168.,19.,-6.,36.,116.,4.,-7.,-.0178),
    (1710,1.346,.526,181.,171.,15.,-4.,29.,119.,7.,-5.,-.0052),
    (1714,1.329,.542,182.,169.,17.,-6.,33.,116.,4.,-5.,-.0131),
    (1718,1.316,.536,183.,167.,16.,-7.,32.,115.,3.,-6.,-.0113),
    (1791,1.333,.584,181.,177.,15.,-4.,24.,157.,12.,-4.,.042),
    (1794,1.337,.624,182.,178.,14.,-6.,22.,163.,14.,-6.,.028),
    (1798,1.352,.663,183.,181.,13.,-5.,21.,168.,16.,-6.,.041),
    (1802,1.364,.601,182.,181.,14.,-3.,26.,167.,11.,-3.,.018),
    (1806,1.358,.577,180.,179.,15., 1.,26.,173.,14.,-1.,.023),
    (1811,1.336,.573,183.,181.,16., 3.,23.,164.,13.,1.,.041),
    (1816,1.312,.591,186.,170.,11., 1.,18.,137.,9.,-3.,.118),
    (1817,1.308,.583,185.,165.,10.,-1.,17.,127.,8.,-5.,.127),
    (1819,1.323,.561,184.,167.,13.,-4.,23.,118.,6.,-6.,.043),
    (1821,1.348,.535,182.,170.,19.,-4.,35.,114.,3.,-7.,-.019),
    (1824,1.332,.541,180.,169.,16.,-4.,31.,116.,5.,-6.,-.009),
    (1827,1.326,.549,180.,168.,17.,-4.,32.,117.,2.,-4.,-.011),
    (1830,1.321,.552,179.,169.,17.,-4.,32.,116.,-.7,-3.,-.013),
    (1834,1.314,.566,178.,169.,18.,-5.,35.,114.,-5.,-2.,-.016),
    (1838,1.316,.581,176.,167.,18.,-5.,34.,113.,-8.,-3.,-.0164),
    (1841,1.322,.567,178.,168.,18.,-7.,35.,114.,-6.,-3.,-.0168),
    (1844,1.327,.55,179.,169.,17.,-6.,34.,115.,-4.,-4.,-.015),
    (1874,1.29,.584,183.,180.,14.,-4.,26.,168.,7.,1.,.02),
    (1879,1.294,.656,184.,182.,15.,-6.,24.,174.,4.,-3.,.021),
    (1882,1.312,.703,184.,180.,14.,-6.,23.,168.,7.,-5.,.016),
    (1887,1.339,.758,182.,179.,15.,-3.,27.,161.,8.,-4.,.029),
    (1891,1.319,.803,179.,177.,16., 1.,27.,169.,6.,-1.,.025),
    (1894,1.306,.81,179.,180.,15., 2.,29.,171.,10.,2.,.034)
]


class Pier:
    """Read the geometry of the two adjoining native limestone columns.
    Each tile is a separate extrusion in one batch; no texture or UV reads."""
    def __init__(self,scene,report):
        self.grid=np.full((9,2),STONE,dtype='f')
        found=[]
        for o in bpy.data.objects:
            name=A._normalize(o.name)
            if o.type!='MESH' or 'central limestone panels' not in name:
                continue
            v=A._basis(o.data)
            M=np.asarray(o.matrix_world,dtype='f')
            p=np.einsum('ij,nj->ni',M[:3,:3],v)+M[:3,3]
            x,y,z=p.T
            for k in range(-4,5):
                for j,cx in enumerate((.988,1.728)):
                    choose=(abs(x-cx)<.371)&(abs(z-(k+.5)*.88)<.4401)&(y<-.064)&(y>-.14)
                    if np.any(choose):
                        self.grid[k+4,j]=float(np.min(y[choose]))
                        found.append((k,j))
            self.object=o.name
            break
        report['pier']={'surface':getattr(self,'object','nominal fallback'),
              'tile_samples':int(len(found)),'depths':np.round(self.grid,5).tolist()}
    def y(self,x,z):
        if np.isscalar(x) and np.isscalar(z):
            k=max(0,min(8,int(float(z)//.88)+4))
            return float(self.grid[k,int(x>=1.358)])
        a,b=np.broadcast_arrays(x,z)
        k=np.clip(np.floor(b/.88).astype('i')+4,0,8)
        return self.grid[k,(a>=1.358).astype('i')]


def _basis_part(p,bone):
    # Fast, fully analytic mapping from an arbitrary skin rest point to the
    # named segment. The object scale is constant and isotropic on this cast.
    scale=float(p.world.to_scale().x)
    M=np.asarray(p.rot(bone).to_matrix(),dtype='f')*scale
    rest=np.asarray(p.r.rest[bone].translation,dtype='f')
    anchor=np.asarray(p.at(bone),dtype='f')
    return M,anchor-M@rest


def _world(v,M,origin):
    return np.einsum('ni,ji->nj',v,M)+origin


def _existing(kb,k,f,bank):
    if kb is None:
        return 0.
    tr=bank(kb)
    key=(k.path_from_id('value'),0)
    if f in tr.writes.get(key,{}):
        return float(tr.writes[key][f])
    return float(tr.read(key[0],f,(k.value,))[0])


class Shell:
    """A working view of the artist's mesh, including all the live relative
    controls. Support sampling never requires scene.frame_set per frame."""
    def __init__(self,o,bank,limit=False):
        self.o=o
        self.kb=o.data.shape_keys
        self.bank=bank
        self.base=A._basis(o.data)
        self.parts=[]
        if self.kb:
            if not self.kb.use_relative:
                raise ValueError('expected relative rest surface: '+o.name)
            for k in list(self.kb.key_blocks)[1:]:
                if k.mute:
                    continue
                delta=np.empty(self.base.size,'f')
                k.data.foreach_get('co',delta)
                delta=delta.reshape(-1,3)-self.base
                self.parts.append((k,delta))
        self.index=None
        if limit:
            x,y,z=self.base.T
            # Front, forehead, temple and left ear. Includes the cartilage
            # of the nose when he faces the wall during the reverse wides.
            mask=(x>-.06)&(z>2.392)&(z<2.766)&(y<-.018)
            idx=np.flatnonzero(mask)
            self.index=idx[::max(1,len(idx)//5700)]
            self.partial=[(k,d[self.index]) for k,d in self.parts]
    def sample(self,f,brief=False):
        short=brief and self.index is not None
        v=self.base[self.index].copy() if short else self.base.copy()
        for k,delta in (self.partial if short else self.parts):
            value=_existing(self.kb,k,f,self.bank)
            if abs(value)>.00005:
                v+=value*delta
        return v


class Chest:
    """Protect the pectoral and deltoid volumes as the head drives forward."""
    def __init__(self,o):
        v=A._basis(o.data)
        x,y,z=v.T
        x=abs(x)
        self.regions=[]
        for bone,lo,hi,width in [('Pelvis',1.155,1.464,.314),('Spine',1.464,1.783,.327),
                           ('Chest',1.783,2.28,.471),('Neck',2.28,2.436,.147)]:
            mask=(x<width)&(z>lo)&(z<=hi)&(y<-.115)
            self.regions.append((bone,v[mask][::9]))
    def residual(self,pose,pier):
        worst=-100.
        for b,v in self.regions:
            if not len(v):
                continue
            M,o=_basis_part(pose,b)
            x,y,z=_world(v,M,o).T
            worst=max(worst,float(np.max(y-pier.y(x,z))))
        return worst


def _torso(p,f,shell,chest,pier):
    xx,height,pel,ribs,bend,side,neck,yaw,pitch,roll,gap=spline(f,BODY)
    # The ribcage carries the impact, rather than translating the head
    # independently. Compensation is shared between thorax and neck.
    head=shell.sample(f,True)
    push=0.
    worst=0.
    for iteration in range(4):
        chestTilt=bend+push
        pelvis=R(pel,2.4+chestTilt*.413,-.366*side)
        thorax=R(ribs,chestTilt,side)
        facing=R(yaw,pitch,roll)
        p.body(V(xx,-.612,height),pelvis,thorax,facing)
        p.rotate('Neck',R(.586*ribs+.414*yaw,neck+push*.896,side*.668+roll*.332))
        p.rotate('Head',facing)
        # Drive against the actual nearest tile, including the shallow lip
        # of the neighbouring block. The head bone is never detached.
        M,o=_basis_part(p,'Head')
        x,y,z=_world(head,M,o).T
        reach=float(np.max(y-pier.y(x,z)))
        p.move(V(0.,-reach-gap,0.))
        worst=chest.residual(p,pier)
        if worst<-.004 or push>=18.:
            break
        push=min(18.,push+min(9.,max(1.,(worst+.011)*126.)))
    if worst>-.002:
        p.move(V(0.,-worst-.002,0.))
    return float(push),float(worst)



class PalmSkin:
    """A sparse linear-blend proxy from the actual hand's painted weights.
    The production armature retains its own dual-quaternion skinning. This
    proxy only adjusts the IK contact point, never bakes the hand vertices."""
    def __init__(self,mesh):
        self.parts=[]
        if mesh is None:
            self.count=0
            return
        v=A._basis(mesh.data)
        step=max(1,len(v)//3600)
        pick=np.arange(0,len(v),step,dtype='i')
        self.count=len(pick)
        groups={k.index:[k.name,[],[],[]] for k in mesh.vertex_groups}
        for i,idx in enumerate(pick):
            vtx=mesh.data.vertices[int(idx)]
            for weight in vtx.groups:
                if weight.weight<=.00001:
                    continue
                key,ids,pts,weights=groups[weight.group]
                ids.append(i)
                pts.append(v[idx])
                weights.append(weight.weight)
        for k,ids,pts,weights in groups.values():
            if ids:
                self.parts.append((k,np.asarray(ids,'i'),np.asarray(pts,'f'),np.asarray(weights,'f')[:,None]))
    def residual(self,p,pier):
        if not self.count:
            return 0.
        out=np.zeros((self.count,3),'f')
        for k,ids,pts,w in self.parts:
            M,b=_basis_part(p,k)
            out[ids]+=_world(pts,M,b)*w
        x,y,z=out.T
        live=(x>.62)&(x<2.098)&(abs(y)<1.8)&(y<.031)
        if not np.any(live):
            return 0.
        return float(np.max(y[live]-pier.y(x[live],z[live])))


def _seat_digits(p,sd,pressure,pier,f):
    """Solve the distal pads against the stone, including thumb opposition.
    Each row has a different fan, flexion and maximum closing angle. Evaluate
    the chain in its own hand basis so there is no hand-specific rig rebuild.
    """
    a=suf(sd)
    hand='Hand'+a
    bone=p.r.ob.data.bones[hand]
    wrist_q=p.rot(hand)
    distal=unit(bone.tail_local-bone.head_local)
    dorsal=unit((-Y).cross(distal))*sd
    basis=Matrix((dorsal,sd*distal.cross(dorsal),distal)).transposed()
    B=basis
    iB=B.transposed()
    scale=p.world.to_scale().x
    spacing=8.79+.9*sin(.331*f+sd)+1.18*(1.-pressure)
    residuals=[]
    for j,name in enumerate(('Index','Middle','Ring','Little','Thumb')):
        marks=[name+'.0'+str(i+1)+a for i in range(3)]
        bones=[p.r.ob.data.bones[k] for k in marks]
        vectors=[(v.tail_local-v.head_local)*scale for v in bones]
        base=p.at(hand)+wrist_q @ ((bones[0].head_local-bone.head_local)*scale)
        radius=(.024,.0248,.0236,.0204,.0317)[j]*1.115*scale
        press=min(1.,max(0.,pressure+.082*sin(f*.281+1.64*j+sd)))
        if j==4:
            flex=(-4.,3.,18.)
            spread=-(3.8+4.2*press)
        else:
            flex=(-6.*press,(5.+2.31*j)*press,(21.+2.16*j)*press)
            spread=-(1.5-j)*spacing
        def trial(deg):
            pos=base.copy()
            maxpad=-1.
            aim=[]
            for i,(bone_id,delta) in enumerate(zip(marks,vectors)):
                rotation=Quaternion(Y,-radians(deg+flex[i])) @ Quaternion(X,radians(spread))
                q=wrist_q @ (B @ rotation.to_matrix() @ iB).to_quaternion()
                pos+=q @ delta
                aim.append(q)
                # Two knuckles and the fingertip pad reach successively.
                reach=radius*(1.061 if i<2 else .859)
                maxpad=max(maxpad,pos.y+reach-pier.y(pos.x,pos.z))
            return maxpad,aim
        # Monotone through the useful arc; the distal tips rest against
        # the wall under tension and peel off with different phase delays.
        lo,hi=(-64.,56.) if j==4 else (-34.,52.)
        gap=.001+(1.-press)**2*(.006+.004*j)
        for step in range(8):
            trial_angle=.5*(lo+hi)
            dist,_=trial(trial_angle)
            if dist>-gap:
                hi=trial_angle
            else:
                lo=trial_angle
        dist,rots=trial(.5*(lo+hi))
        for key,rot in zip(marks,rots):
            p.rotate(key,rot)
        residuals.append(dist)
    return residuals


# Fixed contacts, only sliding over a tile when a hand loses purchase.
# f, right wrist X Z, left wrist X Z, stress and peel.
HANDS=[
    (1661,1.814,1.262,.911,1.592,.562,.058),
    (1672,1.873,1.234,.869,1.608,.763,.029),
    (1681,1.921,1.191,.848,1.631,.889,.008),
    (1689,1.918,1.189,.847,1.628,.874,.0),
    (1695,1.913,1.185,.846,1.626,.846,.0),
    (1697,1.907,1.181,.844,1.623,.827,.0),
    (1702,1.898,1.161,.844,1.621,.984,.014),
    (1706,1.891,1.14,.844,1.619,.912,.006),
    (1709,1.873,1.101,.83,1.601,.866,.0),
    (1714,1.864,1.092,.828,1.59,.958,.0),
    (1718,1.859,1.084,.824,1.583,.976,.0),
    (1791,1.884,1.12,.837,1.511,.87,.0),
    (1794,1.887,1.119,.834,1.508,.924,.0),
    (1800,1.884,1.114,.834,1.504,.908,.0),
    (1806,1.874,1.106,.83,1.504,.977,.0),
    (1814,1.871,1.102,.83,1.502,.913,.0),
    (1821,1.861,1.071,.834,1.491,.97,.0),
    (1828,1.848,1.043,.844,1.47,.913,.0),
    (1838,1.84,1.024,.841,1.469,.963,.0),
    (1844,1.838,1.019,.843,1.469,.964,.0),
    (1874,1.839,1.12,.91,1.559,.778,.0),
    (1878,1.847,1.158,.91,1.556,.692,.036),
    (1882,1.851,1.236,.908,1.554,.431,.077),
    (1887,1.86,1.374,.903,1.554,.856,.014),
    (1891,1.868,1.378,.893,1.556,.916,.0),
    (1894,1.87,1.376,.878,1.56,.925,.0)
]


def _brace(p,f,sd,pier,palm):
    xR,zR,xL,zL,pressure,peel=spline(f,HANDS)
    near=sd<0
    x,z=(xR,zR) if near else (xL,zL)
    if not near:
        peel=.0
    s=suf(sd)
    anchor=V(x,pier.y(x,z)-.103-peel,z)
    q=p.rot('Chest') @ R(-sd*(4.5+1.95*pressure),.0,sd*(1.53 if near else -4.2))
    p.rotate('Clavicle'+s,q)
    reach=p.at('UpperArm'+s)
    # Hold the elbows on the skyline instead of letting the arm fold back
    # through the wall. The high left forearm supports the first recoil.
    abduction=.443+.055*sin(f*.211+sd)
    pole=reach+V(-sd*abduction,-.551-.121*pressure,-.223 if near else -.317)
    twist=.132*sin(f*.344+sd)
    if near:
        distal=V(-.151+.18*ease(f,1800,1814)+twist,.032,.926)
    else:
        distal=V(.244+.134*sin(f*.133),.017,.857)
    dorsal=V(-.044*sd,-1.,.021)
    def fingers():
        p.wrist(sd,distal,dorsal)
        return _seat_digits(p,sd,pressure,pier,f)
    # A second short solve lets the broad thenar eminence settle, too.
    p.ik(sd,False,anchor,pole,rebuild=True)
    res=fingers()
    residual=palm.residual(p,pier)
    fixed=(p.at('Hand'+s)-anchor).length<.035
    if fixed and residual>-.009 and residual<.052 and abs(residual+.002)>.0012:
        anchor.y-=residual+.002
        p.ik(sd,False,anchor,pole,rebuild=True)
        res=fingers()
        residual=palm.residual(p,pier)
    return float(residual),float(max(res)),float((p.at('Hand'+s)-anchor).length)


# A lower planted left foot and a right knee hiking beneath the pelvis.
# The shoe is bare: seat the five toe volumes, not the ankle origin.
FEET=[
    # f / left x z / right x z / peel right / left tilt / right tilt
    (1661,.913,-.427,1.788,-.24,.093,31.,49.),
    (1671,.901,-.46,1.789,-.198,.188,26.,51.),
    (1683,.876,-.502,1.74,-.247,.294,25.,57.),
    (1689,.861,-.522,1.73,-.295,.283,23.,54.),
    (1698,.853,-.548,1.721,-.314,.272,23.,55.),
    (1703,.857,-.554,1.736,-.378,.336,27.,61.),
    (1709,.845,-.573,1.739,-.286,.258,19.,49.),
    (1718,.842,-.588,1.707,-.241,.211,18.,49.),
    (1791,.875,-.544,1.619,-.136,.188,18.,51.),
    (1794,.867,-.538,1.629,-.087,.222,19.,55.),
    (1799,.851,-.544,1.658,-.121,.179,17.,53.),
    (1806,.836,-.554,1.734,-.227,.278,17.,59.),
    (1816,.834,-.566,1.738,-.269,.229,19.,51.),
    (1822,.827,-.574,1.752,-.259,.248,21.,54.),
    (1838,.821,-.581,1.767,-.28,.211,23.,58.),
    (1844,.82,-.587,1.769,-.278,.197,23.,59.),
    (1874,.925,-.43,1.682,-.279,.103,28.,46.),
    (1878,.948,-.371,1.675,-.262,.067,33.,38.),
    (1882,1.014,-.321,1.697,-.243,.051,36.,39.),
    (1887,1.028,-.277,1.709,-.237,.026,34.,34.),
    (1891,1.059,-.218,1.713,-.223,.0,28.,32.),
    (1894,1.071,-.194,1.716,-.222,.0,27.,31.)
]


def _toe_extent(q,sd):
    row=q.to_matrix()[1]
    extent=-1.
    for j in range(5):
        u=V(sd*(-.084+.045*j),-.307+.012*j,-.093)
        r=V(.0275-.0022*j,.075-.006*j,.044-.003*j)
        norm=1.69
        shell=sum(abs(x*y)**norm for x,y in zip(r,row))**(1./norm)
        extent=max(extent,row.dot(u)+shell)
    return max(extent,.108)


def _legs(p,f,sd,pier):
    xL,zL,xR,zR,peel,tiltL,tiltR=spline(f,FEET)
    x,z,tilt=(xL,zL,tiltL) if sd>0 else (xR,zR,tiltR)
    peel=peel if sd<0 else .0
    yaw=180.+sd*(14.9+3.46*sin(f*.15+sd))
    rot=R(yaw,tilt,-4.21*sd)
    y=pier.y(x,z)-_toe_extent(rot,sd)*p.world.to_scale().x-.0022-peel
    target=V(x,y,z)
    # Knee traces the edge of the panel; it doesn't pass through the slab
    # when the arms reel the pelvis forward. Keep the torso root unchanged.
    key='Foot'+suf(sd)
    root=p.at('Thigh'+suf(sd))
    pole=root+V(-sd*(.62 if sd>0 else .556),.071 if sd>0 else .014,-.137)
    p.ik(sd,True,target,pole,rebuild=True)
    knee=p.at('Shin'+suf(sd))
    if knee.y>pier.y(knee.x,knee.z)-.188:
        pole.y-=.329
        p.ik(sd,True,target,pole,rebuild=True)
    p.rotate(key,rot)
    return float((p.at(key)-target).length)




def _asymmetry(v,name):
    """Unilateral blink, infraorbital lift, malar roll and mental strain."""
    x,y,z=v.T
    front=gate(y,-.141,-.221)
    a=abs(x)
    lidz=2.592+(a-.068)*.151
    under=g(z-lidz+.026,.013)*g(a-.075,.037)
    orbit=g(z-lidz,.026)*g(a-.067,.046)
    far=front*gate(x,.011,.046)
    near=front*gate(x,-.011,-.046)
    pinch=far*orbit
    zmove=pinch*.398*(lidz-z)
    if name in ('lower_lid','white','iris','pupil','lash','limbus'):
        # The globe is not dragged up through the compressed upper lid.
        zmove=(lidz-z)*.407*far
        return xyz(-.00072*far,.00153*far,zmove),xyz(
            -.00073*near,-.00031*near,.00062*near)
    if name in ('teeth','cavity','soft'):
        return None,None
    squeeze=xyz(-.00208*pinch,.00084*pinch-.0029*under*far,
                zmove+.00262*under*far)
    cheek=near*g(x+.100,.049)*g(z-2.537,.045)
    nose=front*g(x+.032,.032)*g(z-2.525,.029)
    wing=near*g(x+.068,.020)*g(z-2.459,.023)
    chin=front*g(x+.008,.087)*g(z-2.398,.047)
    fillet=near*g(z-2.483,.014)*g(x+.029,.036)
    brow=near*g(z-2.626,.027)*g(x+.081,.046)
    canal=near*g(z-2.497-.63*(x+.063),.0053)*g(x+.065,.034)
    belt=near*g(z-lidz+.026+.016*np.sin(23.*a),.0053)*g(x+.09,.036)
    crease=near*g(z-lidz-.001+.53*(x+.116),.0021)*g(x+.123,.019)
    drag=xyz(-.0028*wing-.00174*cheek-.00314*chin-.0011*nose+.0027*brow,
             -.00345*cheek+.0021*canal-.00197*wing-.00142*fillet-.00138*brow
             +.00168*belt+.00119*crease-.00187*nose,
             .0041*cheek+.00226*fillet+.0025*nose-.00123*wing+.00384*under*near-.00208*brow)
    return squeeze,drag


def _mantle(v):
    x,y,z=v.T
    a=abs(x)
    upper=gate(y,.037,.156)*gate(z,1.52,1.77)*gate(z,2.45,2.31)*gate(a,.526,.411)
    roll=g(a-.123-.41*(z-2.08),.058)*g(z-2.081,.203)
    scap=g(a-.256,.103)*g(z-2.017+.21*a,.137)
    edge=g(z-1.903-.421*(a-.23),.027)*g(a-.251,.103)
    fan=g(z-2.119+.36*(a-.28),.091)*g(a-.329,.122)
    ridge=g(a-.042,.027)*g(z-1.922,.317)
    bulk=(.014*roll+.012*scap-.0051*edge+.0096*fan+.0051*ridge
          -.00314*g(a,.019)*g(z-2.036,.226))*(1.+.111*np.sign(x))
    return xyz(np.sign(x)*upper*(.0046*scap-.0057*roll),upper*bulk,
               upper*(.0069*fan+.0084*roll-.0029*edge))


def _weather(o,name,v):
    """Subtle capillaries and slate dust at the rubbed side. Pigment comes
    from scalar fields in rest metres; no image or projection is involved."""
    a=o.data.attributes.get(A.COLOUR)
    if a is None or len(a.data)!=len(v) or a.data_type!='FLOAT_COLOR':
        return
    data=np.empty(len(v)*4,'f')
    a.data.foreach_get('color',data)
    c=data.reshape(-1,4)[:,:3].copy()
    x,y,z=v.T
    field=A._field(x,z,y,.0122,412)
    pepper=A._field(x,y,z,.0036,832)
    if name=='head':
        front=gate(y,-.101,-.23)
        scuff=gate(x,.047,.139)*front*(.41+.44*field+.26*pepper)
        beard=g(z-2.424,.077)*front*gate(abs(x),.025,.075)
        cheek=g(z-2.532,.038)*g(abs(x)-.098,.041)*front
        shade=g(z-2.584,.024)*g(abs(x)-.068,.056)*front
        c*=np.array([.978,.894,.903],'f')
        c=A.mul(c,1.+.094*field+.073*pepper-.12*beard-.094*shade)
        c=A.mix(c,(.164,.111,.056),.146*cheek*(1.+.372*field))
        c=A.mix(c,(.301,.316,.244),.192*sat(scuff))
    elif name in ('body','hand'):
        c*=np.array([.998,.914,.941],'f')
        c=A.mul(c,1.+.063*field+.038*pepper)
        if name=='body':
            c=A.mul(c,1.-.11*gate(y,.075,.183)*g(x,.044)*g(z-1.91,.362))
    elif name in ('beard','grey','curl','scalp','wisp'):
        ash=g(abs(x)-.138,.045)*g(z-2.639,.081)*gate(y,.06,-.116)
        c=A.mul(c,1.+.098*pepper+.12*field)
        c=A.mix(c,(.073,.071,.058),.195*ash*(1.+.53*field))
    r._point_tint(o,A.COLOUR,c)


def _show(o):
    for prop in ('hide_render','hide_viewport'):
        for f,hide in [(1601,True),(1661,False),(1719,True),(1791,False),
                       (1845,True),(1874,False),(1895,True)]:
            setattr(o,prop,hide)
            o.keyframe_insert(data_path=prop,frame=f,group='B4 • contiguous visible takes')
    for fc in o.animation_data.action.fcurves:
        if fc.data_path in {'hide_render','hide_viewport'}:
            for k in fc.keyframe_points:
                k.interpolation='CONSTANT'


def _perform(items,bank,first,last,report):
    rows=[(f,*spline(f,FACIAL)) for f in range(first,last+1)]
    squint=[(k[0],k[7]) for k in rows]
    effort=[(k[0],k[8]) for k in rows]
    controls={r.JAW:1,r.STRESS:2,r.NOSE:3,SQUINT:7,RAGE:8}
    old={'Jaw':1,'Lids':4,'Brow':5,'Gaze':6}
    facial={'head','beard','fold','lip','brow','lower_lid','white','iris','pupil','lash','limbus'}
    weather={'head','body','hand','beard','grey','curl','scalp','wisp'}
    for name,o in items:
        if name=='soft':
            _show(o)
        if name in facial or name in weather or name=='vasculature':
            v=A._basis(o.data)
            if name in weather:
                _weather(o,name,v)
            if name in facial:
                blink,drag=_asymmetry(v,name)
                r._path_key(o,SQUINT,blink,bank,squint,report,.026)
                r._path_key(o,RAGE,drag,bank,effort,report,.028)
            if name in ('body','vasculature'):
                r._path_key(o,RAGE,_mantle(v),bank,effort,report,.055)
        kb=o.data.shape_keys
        if not kb:
            continue
        for k in kb.key_blocks:
            col=controls.get(k.name,old.get(k.name.split(' ')[0]))
            if col is None:
                continue
            ch=bank(kb)
            path=k.path_from_id('value')
            for row in rows:
                value=max(k.slider_min,min(k.slider_max,row[col]))
                ch.push(path,row[0],(float(value),),(k.value,))


# Compact additive contact bases. End guards keep the beat after the cut
# independent of the previous angle. Pressure peaks are measured from the
# physical skin after all individual jaw, gaze and lid controls are posed.
CONTACTS=((1706,1708,1710,1714,1718,1719),
          (1819,1821,1824,1830,1834,1838,1844,1845))


def _crush(items,poses,pier,bank,first,last,report):
    impacts=[]
    for group in CONTACTS:
        for a,f,b in zip(group,group[1:],group[2:]):
            if f not in poses:
                continue
            blend=[(i,0. if i<=a or i>=b else ((i-a)/(f-a) if i<=f else (b-i)/(b-f)))
                   for i in range(first,last+1)]
            impacts.append((f,blend))
    samples={}
    for name,o in items:
        if name not in {'head','fold','beard','lip','scalp','curl','grey','wisp','brow',
                        'lower_lid','white','iris','limbus','pupil','lash','teeth','cavity','soft'}:
            continue
        shell=Shell(o,bank)
        amounts={}
        for f,blend in impacts:
            p=poses[f]
            M,t=_basis_part(p,'Head')
            x,y,z=_world(shell.sample(f),M,t).T
            into=y-pier.y(x,z)+.00128
            if float(np.max(into))<-.0031:
                continue
            # Soft-plus contact with a low tangent bulge spreading outside
            # the face of the masonry. Displacements remain in bind metres.
            crush=.5*(into+np.sqrt(into*into+.00242**2))*gate(into,-.0082,-.0022)
            crush=np.minimum(crush,.067)
            if float(np.max(crush))<.000225:
                continue
            center=facial_landmarks(p,f)['contact']
            spread=.00181*gate(into,-.023,-.004)*gate(into,.037,.004)
            dx=spread*np.tanh((x-center.x)*24.)
            dz=spread*np.tanh((z-center.z)*23.)
            d=np.einsum('ni,ij->nj',xyz(dx,-crush,dz),M)/(p.world.to_scale().x**2)
            key='B4   /   limestone response • '+str(f)
            r._path_key(o,key,d,bank,blend,report,.087)
            amounts[str(f)]=round(float(np.max(crush))*1000.,3)
        if amounts:
            samples[o.name]=amounts
    report['peak_contact_mm_by_object']=samples


def _place(cast,items,pier,first,last,bank,report):
    source=dict(items)
    shell=Shell(source['head'],bank,True)
    chest=Chest(source['body'])
    hands={(-1 if 'hand r' in A._normalize(o.name) else 1):o for name,o in items if name=='hand'}
    palms={sd:PalmSkin(hands.get(sd)) for sd in (-1,1)}
    report['palm_samples']={suf(k):p.count for k,p in palms.items()}
    poses={}
    for f in range(first,last+1):
        if not _active(f):
            continue
        p=cast.pose(f)
        lift,rib=_torso(p,f,shell,chest,pier)
        reaches={}
        for sd in (-1,1):
            h,d,w=_brace(p,f,sd,pier,palms[sd])
            foot=_legs(p,f,sd,pier)
            reaches[suf(sd)]=[round(e*1000.,3) for e in (h,d,w,foot)]
        p.write()
        poses[f]=p
        if f in (1661,1689,1697,1702,1708,1714,1718,1794,1806,1817,1821,1830,1838,1844,1882,1894):
            marks=facial_landmarks(p,f)
            report['marks'][str(f)]={
                'world_m':{k:[round(float(i),5) for i in q] for k,q in marks.items()},
                'pitch_compensation_deg':round(lift,2),'rib_raw_mm':round(rib*1000.,2),
                'palm_pad_wrist_ankle_mm':reaches,
                'opening':round(spline(f,FACIAL)[0],4)}
    report['pose_frames']=len(poses)
    _crush(items,poses,pier,bank,first,last,report)
    shell=Shell(source['head'],bank,True)
    for f,p in poses.items():
        item=report['marks'].get(str(f))
        if item is None:
            continue
        M,t=_basis_part(p,'Head')
        x,y,z=_world(shell.sample(f,True),M,t).T
        item['estimated_facial_clearance_mm']=round(-1000.*float(np.max(y-pier.y(x,z))),3)


def apply(scene,ctx):
    """Only Hulk in Lattice. Run after movement + H2, before the camera pass."""
    report=dict(module='bound',take=str(ctx['take']),actors=[],preserved=[],
                shape_counts=Counter(),largest_delta_mm=0.,oral_meshes=[],marks={},keys=0)
    if report['take']!='Lattice' or scene.get(STAMP):
        report['preserved'].append('unrelated shot or already staged')
        return report
    first=max(int(ctx['start']),int(scene.frame_start),1661)
    last=min(int(ctx['end']),int(scene.frame_end),1894)
    if first>last:
        report['preserved'].append('empty range')
        return report
    cuts={int(i.frame) for i in scene.timeline_markers if i.camera}
    banks={}
    def bank(o):
        if o not in banks:
            banks[o]=m.Tracks(o,first,last,cuts)
        return banks[o]
    cast=m.find_cast(scene,bank,report)
    if 1 not in cast:
        report['preserved'].append('no native giant')
        return report
    actor=cast[1]
    items=[]
    for o in scene.objects:
        if o.type!='MESH' or o.parent!=actor.ob or o.library or o.data.library:
            continue
        tag=A._inspect(o,False,False)
        if tag and tag[0]=='live':
            items.append((tag[1],o))
    if not {'head','body','cavity','lip','teeth'}.issubset(dict(items)):
        report['preserved'].append('missing live facial asset')
        return report
    current=int(scene.frame_current)
    sub=float(scene.frame_subframe)
    pier=Pier(scene,report)
    r._expression(scene,actor.ob,bank,first,last,report)
    if not report['oral_meshes']:
        return report
    for name,_,_ in report['oral_meshes']:
        items.append(('soft',bpy.data.objects[name]))
    _perform(items,bank,first,last,report)
    print('BOUND | posed facial controls',len(items),'surfaces',flush=True)
    _place(actor,items,pier,first,last,bank,report)
    print('BOUND | wall contacts',report['pose_frames'],report['palm_samples'],flush=True)
    for track in banks.values():
        report['keys']+=track.commit()
    report['shape_counts']=dict(report['shape_counts'])
    scene[STAMP]=True
    scene.frame_set(current,subframe=sub)
    bpy.context.view_layer.update()
    print('BOUND | committed',report['keys'],'samples',flush=True)
    return report
