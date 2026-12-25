"""Performance / S66 S68. Non-destructive local-space correction layer for the
H2 portrait. No reference files, image lookups or render-time Python. Keeps
the original face topology, expressions, separate tooth rows, gaze and blink.
"""
import math
from collections import Counter
import numpy as np
import bpy
from mathutils import Vector
import anatomy_hulk as H
from anatomy_hulk import g,gate,ellipse,sat,mul,mix,_volume,_anatomical,_field,_smooth_curve
from numpy import sin,cos

STAMP='Expr / contractions 3.2'

# Eye-to-cheek propagation, levator release, and jaw seal travel independently.
# Each channel is a real, editable key track in Blender. The intervals of
# rapid convergence are split so a travelling shutter sees the intermediate pose.
CUES={
'Snarl':[
#     f  knit   pinch  cheek  hook  hold
(3132, .61, .49, .72, .48, .22),
(3135, .84, .36, .73, .68, .46),
(3138, .72, .23, .94, .78, .83),
(3141, .53, .18, .79, .85, .93),
(3143, .73, .27, .64, .92, .75),
(3147, .91, .39, .78, .76, .42),
(3150, .83, .47, .87, .69, .30),
(3154, .54, .28, .72, .53, .28),
(3158, .42, .21, .45, .41, .53),
(3161, .50, .31, .49, .27, .68),
(3164, .73, .63, .82, .48, .54),
(3167, .96, .94, .94, .64, .41),
(3169, .95, .99, .98, .78, .31),
(3172, .76, .83, .96, .91, .23),
(3175, .69, .64, .73, .94, .35),
(3177, .61, .41, .49, .36, .42),
(3179, .68, .38, .39, .07, .06),
(3182, .77, .42, .51, .03, .03),
(3185, .71, .50, .45, .02, .02),
(3187, .69, .44, .37, .00, .00)],
'Resolve':[
(3269, .89, .39, .79, .93, .71),
(3273, .76, .26, .62, .72, .92),
(3277, .88, .22, .71, .53, .82),
(3281, .82, .18, .83, .46, .74),
(3287, .73, .31, .72, .53, .61),
(3293, .66, .37, .56, .34, .33),
(3295, .59, .32, .53, .27, .21),
(3302, .49, .26, .48, .17, .12),
(3308, .48, .35, .36, .11, .15),
(3312, .64, .58, .45, .21, .25),
(3315, .73, .94, .79, .34, .29),
(3318, .79, .99, .92, .31, .18),
(3321, .71, .98, .78, .24, .05),
(3325, .46, .87, .46, .09, .02),
(3331, .33, .78, .31, .03, .00),
(3336, .26, .61, .24, .02, .00),
(3341, .21, .53, .17, .01, .00),
(3347, .15, .41, .13, .00, .00)]}

def read(p,name):
    a=p.o.data.attributes.get(name)
    if not a:return None
    colour=(a.data_type=='FLOAT_COLOR')
    v=np.empty(p.n*(4 if colour else 1),'f')
    a.data.foreach_get('color' if colour else 'value',v)
    return v.reshape(-1,4)[:,:3].copy() if colour else v

def write(p,name,v):
    a=p.o.data.attributes.get(name)
    if not a:return
    iscol=(a.data_type=='FLOAT_COLOR')
    v=np.clip(v,.000035,.693) if iscol else sat(v)
    if iscol:v=np.column_stack((v,np.ones(p.n,'f')))
    assert np.isfinite(v).all(),name
    a.data.foreach_set('color' if iscol else 'value',np.ascontiguousarray(v,'f').ravel())

def act(p,take):
    x,h,d=_anatomical(p);face=p.label=='portrait'
    front=gate(d,37.,136.)
    def E(u,v,r,k,slope=0.):return ellipse(x,h,u,v,r,k,slope)
    def cast(title,x,y,z,weight,ch=None,cap=.092):
        p.key(title,mul(_volume(x,y,z),weight),ch,cap)
    # Coupled frontalis, supraorbital fat pad and short transverse procerus.
    # The loaded side is lower, more compressed and catches a shorter key.
    big=_field(x,h,d,23.,1012)
    mid=_field(x,h,d,8.32,347)
    rough=_field(x,h,d,3.82,277)
    left=E(565,117,67,27,-.074)
    right=E(401,108,86,30,.21)
    mL=E(544,112,37,29,-.411)
    mR=E(446,106,44,25,.493)
    peakL=E(586,93,46,22,-.396)
    peakR=E(403,77,75,27,.182)
    hood=E(569,136,47,14,.041)+E(422,119,46,12,.274)
    bowl=E(560,92,35,37,-.341)+.753*E(432,84,47,37,.271)
    nosehigh=E(508,154,29,43,-.148)
    face_seal=gate(h,186.,148.)*gate(h,-28.,20.)
    maxilla=E(504,236,48,22,.31)
    # These furrows change width with depth; a knit does not run on evenly
    # spaced rails from hairline to eyelids.
    groove=0.*x;knot=0.*x
    for i,(path,hh,sigma,gain,dy,span) in enumerate([
        ([420,436,448,456,465,460],[-18,28,63,88,110,137],3.84,.72,75.,44.),
        ([443,462,479,486,483,462],[-21,17,58,89,112,140],3.04,1.,76.,57.),
        ([465,485,495,498,491,470],[-19,30,62,95,120,144],3.67,1.36,87.,49.),
        ([534,522,518,517,522,535],[-11,37,64,102,123,141],3.4,1.02,93.,52.),
        ([553,544,537,533,536,549],[-11,18,53,89,113,136],3.04,.65,70.,39.),
        ([577,561,554,555,565,586],[-17,16,57,86,103,136],2.77,.47,52.,41.)]):
        q=x-_smooth_curve(h,hh,path)+.76*mid+1.16*big+.91*sin(h*.107+i)
        t=g(h-dy,span)*gain
        groove+=t*g(q,sigma)
        knot+=t*g(q+(6.77 if i<3 else -6.49),sigma*2.34)
    bridge=0.*x
    for i in range(3):
        z=h-148.+i*8.-.0048*(x-495.)**2+1.46*sin(x*.113+i)+.52*mid
        bridge+=g(z,2.54-i*.225)*g(x-499.,35.-3.*i)
    # Protect the globe contact while pulling the pad forward.
    guard=np.ones_like(x);ring=0.*x;trough=0.*x;crow=0.*x;lower=0.*x
    for i,(u,v,a,sg) in enumerate([(388.,143.6,51.,-1.),(581.3,161.4,46.,1.)]):
        dx=x-u
        dy=h-v-.074*dx
        guard*=1.-sat(gate(abs(dx),a+9.,a-6.)*gate(abs(dy),21.-.0015*dx*dx,9.8-.0015*dx*dx))
        follow=h-v-.066*dx+.0027*dx*dx+1.21*sin(.095*dx+i)+.866*mid
        band=g(dx,a*.88)
        ring+=band*(g(follow-13.,7.9)+.634*g(follow-26.,7.3))
        lower+=band*g(follow-7.7,2.97)
        trough+=band*(g(follow-20.4,2.33)+.736*g(follow-33.1,3.02)+.65*g(follow-10.,1.44))
        out=sg*dx-a+7.
        for j,m in enumerate([-.19,.074,.371,.517]):
            v0=dy-4.72-j*3.24-m*out+.87*mid+1.01*sin(.114*out+j)
            crow+=g(v0,1.4+.13*j)*g(out-15.,31.-1.72*j)
    upper=front*guard*face_seal
    pressure=front*guard
    cast('70   brow shelf and superciliary break',
         .047*(502.-x)*(mL+.79*mR), 4.84*left+5.33*right+3.32*hood-2.17*peakL,
         7.93*left+6.86*right+5.02*hood+1.65*knot-2.74*groove+6.58*peakL+2.11*peakR-1.86*bridge+3.68*nosehigh+
         (1.61*mid+.736*rough)*bowl,upper)
    cast('71   draw the glabella in and down',
         .065*(498.-x)*(mL+mR)+.017*(508.-x)*hood,
         4.67*mL+2.76*mR+1.34*left+1.17*right,
         4.37*mL+3.39*mR+2.47*knot-3.27*groove-1.69*bridge,
         upper,'knit')
    roll=E(617,218,54,48,.51)+.87*E(333,201,64,57,-.39)
    outer=E(643,169,49,32,.067)+.77*E(327,152,58,28,-.124)
    cast('72   orbicularis / compressed pouches',-.014*(x-495.)*outer,
         -3.14*ring-1.13*trough-2.85*roll,6.19*ring-3.54*trough-2.06*crow+
         3.64*roll+2.52*outer+.82*mid*outer,pressure,'pinch')
    # One side of the mouth leads. Use a shared commissure field above and
    # below the lip to preserve the naturally sealed interval at the cut.
    along=[337,351,362,376,394,414,434,454,469,485,495,514,533,548,562,574,582,596,606]
    top=_smooth_curve(x,along,[364,365,365,363,360,358,358.5,360,362.4,364.1,364.7,364.4,363.6,363.2,362.9,362.7,363.3,366.7,371])
    bottom=_smooth_curve(x,along,[364,365,368,373.3,380,383.5,387,390.5,393,393.1,391.6,388.6,384.4,379.5,373,366.8,363.9,366.7,371])
    span=gate(x,339.,377.)*gate(x,611.,565.)
    topvol=g(h-top+10.,15.)*span
    botvol=g(h-bottom-10.,17.)*span
    upperline=g(h-top+3.,5.)*span;lowerline=g(h-bottom-4.,6.)*span
    inside=gate(h,top-1.,top+2.6)*gate(h,bottom+1.,bottom-3.)*span
    cornerR=E(361,365,42,38,.27);cornerL=E(575,364,33,35,-.174)
    corners=cornerR+cornerL
    mouth=E(477,351,126,68)
    around=E(484,302,105,66,-.134)
    lift=E(547,343,35,43,-.289)
    pull=E(398,352,51,47,.216)
    wingR=E(449,226,24,24,.286)
    wingL=E(549,226,17,19,-.38)
    tip=E(494,226,34,25,-.092)
    cheekL=E(609,235,47,48,.384)
    cheekR=E(355,221,68,55,-.299)
    cheek=cheekL+.83*cheekR
    adductor=E(306,334,54,77,-.517)+.81*E(617,326,41,73,.419)
    tendon=E(581,260,13,58,1.667)+.84*E(364,249,21,68,-.986)
    fulcrum=E(523,319,47,39,.216)+.73*E(405,318,54,40,-.284)
    wrinkle=0.*h;edge=0.*h
    for sx,cols,side in [(-1.,[447,419,392,355,318,306],1.),(1.,[538,559,577,597,614,623],.79)]:
        path=_smooth_curve(h,[171,202,231,269,307,361],cols)
        dist=(x-path)*sx+2.11*big+.97*mid+.564*rough
        t=g(h-249.,62.73)*side
        wrinkle+=t*(g(dist,4.3)+.69*g(dist-19.,3.29)*g(h-216.,40.))
        edge+=t*g(dist-9.,13.45)
    amp=front*(1.-.731*inside)
    # Lift the turn of the nose; release the old smile angle by bringing
    # the corners down. Let the upper lip ride over the lateral teeth.
    cast('73   muzzle / weight and tip',
         3.26*wingR-2.08*wingL-2.15*tip+6.71*cornerR-3.78*cornerL,
         4.46*tip+3.37*wingR+3.06*wingL+8.17*cornerR+5.38*cornerL+
         3.72*around+2.51*topvol+.87*botvol,
         4.14*tip-.94*wingR-.42*wingL+3.44*cheek+2.87*roll-.87*edge+
         3.17*wrinkle+2.74*tendon+2.49*around+5.12*botvol+2.64*topvol-
         3.28*corners+1.58*ring-1.11*trough-1.34*crow,
         amp*guard)
    cast('74   masseter and levator under load',
         .029*(x-473.)*adductor+2.01*cheekL-2.26*cheekR+1.31*wingR,
         -7.21*cheekL-4.17*cheekR-4.88*edge-3.01*wingL-2.39*maxilla-.97*adductor,
         4.3*cheek+2.17*edge-2.71*wrinkle+3.94*adductor+2.18*wingL+2.31*wingR+
         1.35*fulcrum+1.17*mid*cheek,pressure,'cheek')
    cast('75   unilateral lip hook',
         5.16*pull+2.84*lift+3.77*cornerR+1.91*wingL,
         -4.32*lift+4.86*pull-1.78*cornerL+2.91*cornerR-
         1.67*topvol*g(x-524.,27.)+1.92*botvol*g(x-443.,36.),
         -1.87*cornerL-.96*cornerR+2.26*fulcrum+.87*mid*around+1.42*lift,
         amp,'hook')
    cast('76   incisor guard / lower lip',
         2.91*botvol+1.86*lowerline, -2.41*botvol-.82*lowerline+
         1.41*topvol*g(x-461.,37.)+.71*upperline,
         4.73*botvol+1.67*lowerline+1.13*topvol,amp,'hold')
    if not face:return
    # Attribute paint is intrinsic to the editable mesh and moves with it.
    # Separate wet glints from the saturated diffuse layers. More variation
    # on compressed skin; nothing screen-space, no material switching.
    c=read(p,H.COLOUR);oil=read(p,H.SHEEN);detail=read(p,H.RELIEF)
    lip=sat(topvol+botvol+.67*topvol+.32*lowerline)
    eyes=E(388,143,62,26,.064)+E(581,161,54,24,.054)
    brow=sat(.93*left+1.01*right+.71*mL+.59*mR+.68*hood)
    hue=E(517,201,57,43,.21)
    vestibule=E(455,233,17,5.8,.31)+E(541,238,11,5.88,-.321)
    c=mix(c,(.069,.09,.049),front*(.368*cheek+.246*roll+.224*tip+.118*nosehigh))
    c=mix(c,(.049,.061,.052),front*sat(.571*lowerline+.621*topvol+.491*botvol+.432*around))
    c=mix(c,(.029,.04,.038),front*sat(.42*around+.315*ring+.26*cornerR+.38*cornerL))
    c=mix(c,(.015,.021,.016),front*sat(.27*eyes+.158*brow+.49*trough))
    c=mix(c,(.006,.008,.007),front*sat(.14*vestibule+.87*inside+.71*corners))
    c=mul(c,np.clip(1.+front*(.093*big+.168*mid+.156*rough+.167*hue+
        .062*knot-.292*groove-.125*bridge-.243*trough-.142*crow-.111*wrinkle-.044*brow+
        .084*ring+.096*edge-.217*lip-.199*upperline-.428*inside),.17,1.68))
    cold=gate(x,464.,334.)*gate(h,102.,169.)
    bright=gate(x,475.,561.)*gate(h,298.,170.)
    c=mul(c,1.+front*(.371*cold+.192*bright+.39*hue+.274*roll+.127*ring+.229*botvol))
    c*=np.array([1.026,1.084,1.146],'f')
    write(p,H.COLOUR,c)
    oil=oil*.787+front*(.143+.148*mid+.231*rough+.116*big-.17*groove-.119*around-
        .188*topvol-.107*eyes+.417*lowerline+.204*botvol+.112*ring+.087*left+.152*wingL+.109*tip)
    write(p,H.SHEEN,oil)
    write(p,H.RELIEF,detail*1.17+front*(.056*big+.08*mid+.079*rough+.1*brow+.091*around))
    write(p,H.SALT,read(p,H.SALT)*.917+front*(.126+.136*big+.104*rough+.326*lowerline+.157*left))
    write(p,H.WHISKERS,read(p,H.WHISKERS)*1.28+front*(.134*around+.156*adductor+.151*brow))

def arcade(p,take):
    x,h,d=_anatomical(p);cx=float(np.mean(x))
    islow=p.label=='lower'
    edge=(h-h.min())/max(float(np.ptp(h)),1.e-6)
    if islow:edge=1.-edge
    side=(x-cx)/max(float(np.ptp(x)),1.e-6)
    wear=gate(edge,.46,.974)
    tongue=abs(cx-481.)
    peripheral=gate(tongue,36.,103.)
    seat=(1. if islow else -1.)
    # A worn canine and two slightly over-erupted incisors. Recess the rest
    # behind the vermilion rather than leaving two parallel bright rows.
    dent=.46+.817*sin(cx*1.613)+.41*cos(cx*.337)
    short=(.68+1.61*peripheral+.93*dent+1.22*side*sin(cx*.337))*wear
    short+=.929*g(side-.23*cos(.411*cx),.17)*gate(edge,.87,1.)
    p.key('77   clench / elliptical arcade',
           _volume(.63*sin(cx*.672)*wear,seat*short,
                   -2.47*peripheral-1.21*dent*wear+.45*side*wear),cap=.027)
    c=read(p,H.COLOUR)
    sheen=g(x-489.,39.)+.29*g(x-437.,21.)
    if islow:
        strength=.188+.166*wear+1.524*sheen*wear
        if take=='Snarl':strength*=.859
    else:
        strength=.243+1.517*sheen*(.73+.59*wear)+.212*wear
        if take=='Resolve':strength*=.641
    strength*=(1.-.56*peripheral)*(.84+.29*gate(side,-.45,.24))*(1.+.126*sin(.183*cx))
    c=mul(c,strength*(1.-.214*gate(abs(side),.292,.487)))
    c*=np.asarray((.816,1.056,1.317),'f')
    write(p,H.COLOUR,c)

def shoulder(p,web=False):
    x,h,d=_anatomical(p)
    ox=_field(x,h,d,34.,671)
    island=_field(x,h,d,11.86,112)
    groove=_field(x,h,d,4.91,512)
    # Keep the cords above the trapezius while breaking its even highlight
    # into several smaller reflections on the fan of muscle.
    edge=gate(x,635.,785.)*gate(x,1004.,886.)
    mantle=gate(x,615.,765.)*gate(h,143.,226.)*gate(d,-283.,-45.)
    y=h+.491*(x-879.)-.00173*(x-831.)**2+2.27*ox+1.73*island
    truss=g(y-222.,35.)*edge
    layer=g(y-179.,57.)*edge
    rip=sin(.163*y+1.26*ox+1.283*island)
    valley=g(y-273.+7.7*ox,19.)
    crest=gate(x,668.,745.)*gate(x,939.,843.)*g(h-192.-.259*(x-804.),53.)
    z=8.37*layer+5.48*truss-4.18*valley*edge+3.17*crest+mantle*(3.91*ox+1.61*island+1.09*rip)
    rise=-5.81*crest+1.92*truss-2.66*edge*g(h-355.,167.)
    # The support and cord share the same field. A separate, narrow lift
    # lets the thread tops catch the key rather than sinking in the skin.
    if web:
        v=p.v.reshape(-1,5,3)
        drift=(v-v.mean(axis=1,keepdims=True)).reshape(-1,3)
        z+=edge*(3.82+1.94*island)+.46
        p.key('79   silk / lay over the acromion',_volume(0.,rise,z)+mul(drift,.047+.19*island),cap=.082)
        return
    if p.label=='pectoral':
        p.key('78   axial pull on the collar',_volume(0.,rise,z),cap=.083)
    c=read(p,H.COLOUR)
    warm=gate(x,756.,946.)*gate(h,123.,321.)
    c=mix(c,(.122,.122,.049),sat(.616*warm+.167*mantle+.17*island*mantle))
    c=mul(c,np.clip(.93+.18*island+.271*ox+.253*groove+.131*rip*mantle+.324*warm+
                    .286*crest-.161*valley*edge,.183,2.23))
    write(p,H.COLOUR,c)
    write(p,H.SHEEN,.743*read(p,H.SHEEN)+.168*ox+.213*island+.149*groove+.283*crest)
    write(p,H.RELIEF,read(p,H.RELIEF)*1.31+.194*island+.131*groove)

def silk(o):
    # The pre-existing shoulder braid was sharing a black residual diffuse
    # branch. Give only this mesh a clean, view-independent fibre surface.
    m=bpy.data.materials.new('Expression   /   pulled silver thread')
    m.use_nodes=True;nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.166,.201,.228,1.)
    bs.inputs['Roughness'].default_value=.319
    bs.inputs['Specular IOR Level'].default_value=.434
    bs.inputs['Coat Weight'].default_value=.24
    bs.inputs['Coat Roughness'].default_value=.228
    bs.inputs['Sheen Weight'].default_value=.159
    H._assign(o,'strand',m)
    return m

def surface(m,role):
    nt=m.node_tree
    bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    if role=='enamel':
        bs.inputs['Specular IOR Level'].default_value=.341
        bs.inputs['Coat Weight'].default_value=.096
        bs.inputs['Roughness'].default_value=.307
        return
    if role not in ('face','skin'):return
    face=role=='face'
    # No photographic pores. Break the continuous specular response with
    # an irregular network of larger torn patches in undeformed rest metres.
    rest=next(n for n in nt.nodes if n.type=='ATTRIBUTE' and n.attribute_name==H.REST)
    def node(kind,name,x,y):
        t=nt.nodes.new('ShaderNode'+kind)
        t.label=name;t.location=(x,y)
        return t
    for n in list(nt.nodes):
        if n.type=='BUMP':
            if 'Soft skin' in n.label:n.inputs['Distance'].default_value=.00246 if face else .00351
            if 'Folded grain' in n.label:n.inputs['Distance'].default_value=.000684
            if 'Wet meniscus' in n.label:n.inputs['Distance'].default_value=.000842
        if n.type=='MATH' and n.label=='Sweat veil':
            n.inputs[1].default_value=.278 if face else .144
            n.inputs[2].default_value=.016
        if n.type=='MATH' and n.label=='Sweat absorbed':n.inputs[1].default_value=-.227
        if n.type=='MATH' and n.label=='Rough / worn':
            n.inputs[1].default_value=-.343;n.inputs[2].default_value=.692
        if n.type=='MATH' and n.label=='Dust on film':
            n.inputs[1].default_value=-.182;n.inputs[2].default_value=.328
        if n.type=='TEX_VORONOI' and 'Damp flecks' in n.label:
            n.inputs['Scale'].default_value=138. if face else 108.
    bs.inputs['Subsurface Weight'].default_value=.054 if face else .036
    bs.inputs['Specular IOR Level'].default_value=.431 if face else .237
    for i,(hz,amount) in enumerate([(57.6,.74),(187.,.51)]):
        n=node('TexNoise','Bruised capillaries' if not i else 'Oxide scales',-1182+410*i,1825)
        n.inputs['Scale'].default_value=hz if face else hz*.691
        n.inputs['Detail'].default_value=3.65
        n.inputs['Roughness'].default_value=.75
        n.inputs['Distortion'].default_value=.214
        nt.links.new(rest.outputs['Vector'],n.inputs['Vector'])
        q=node('ValToRGB','Cool mineral breaks',-957+421*i,1825)
        q.color_ramp.interpolation='EASE'
        a,b=q.color_ramp.elements
        a.position=.234;a.color=(.186,.242,.261,1.)
        b.position=.714;b.color=(1.91,1.642,1.324,1.)
        c=q.color_ramp.elements.new(.46)
        c.color=(.885,.967,1.03,1.)
        nt.links.new(n.outputs['Fac'],q.inputs['Fac'])
        t=node('MixRGB','Dilute into dermis',60+201*i,1351)
        t.blend_type='MULTIPLY';t.inputs[0].default_value=amount if face else amount*1.16
        slot=bs.inputs['Base Color']
        nt.links.new(slot.links[0].from_socket,t.inputs[1])
        nt.links.new(q.outputs[0],t.inputs[2])
        nt.links.new(t.outputs[0],slot)

def rake(scene,cast,web,take):
    def lamp(label,P,T,wh,W,C,targets):
        data=bpy.data.lights.new('Expression   /   '+label,type='AREA')
        data.shape='RECTANGLE';data.size,data.size_y=wh;data.energy=W;data.color=C
        data.spread=math.radians(94.)
        obj=bpy.data.objects.new(data.name,data);scene.collection.objects.link(obj)
        obj.location=P;obj.rotation_euler=(Vector(T)-Vector(P)).to_track_quat('-Z','Y').to_euler()
        receivers=bpy.data.collections.new('Expression   /   '+label+' • receive')
        for part in targets:receivers.objects.link(part)
        obj.light_linking.receiver_collection=receivers
        return data.name
    for o in scene.objects:
        if o.type!='LIGHT':continue
        name=o.name
        if 'Distant haze' in name:o.data.energy*=.89
        elif 'Shoulder edge' in name:o.data.energy*=.589
        elif 'Through spill' in name:o.data.energy*=2.27
        elif 'Wet edge' in name:o.data.energy*=.73
        elif 'Dental wash' in name:o.data.energy*=.749
        elif 'Iris card' in name:o.data.energy*=.863
        elif 'brow rake' in name:o.data.energy*=1.07
    face=[o for o,k in cast if k in ('portrait','brow','beard','tear','pinna','lashes')]
    teeth=[o for o,k in cast if k in ('lower','upper')]
    lights=[]
    lights.append(lamp('Opposed far return',(-.283,2.94,.08),(-.059,3.314,-.041),
             (.297,.392),.897,(.757,.878,.927),face))
    lights.append(lamp('Orbital thread',(.285,3.211,.178),(.088,3.284,.011),
             (.036,.197),.368,(.832,.953,1.),face))
    lights.append(lamp('Dentine • lateral',(.132,2.993,-.158),(.013,3.302,-.158),
             (.076,.073),.376 if take=='Snarl' else .31,(.562,.836,1.),teeth))
    lights.append(lamp('Skyline kick',(.268,3.434,.123),(.09,3.33,-.021),
             (.039,.214),.671,(.618,.847,1.),[o for o,k in cast if k in ('portrait','brow','main','silvers','veils','forelocks','flyaway','crown','pectoral')]))
    lights.append(lamp('Chin return',(.229,3.032,-.206),(.054,3.274,-.123),
             (.18,.094),.349,(.629,.884,.904),face))
    # Keep the shoulder glints asymmetric. Shift both cameras left by
    # less than one percent of view width before the final meter solve.
    for ob in scene.objects:
        if ob.type=='CAMERA' and ob==scene.camera and take=='Snarl':
            ob.data.shift_x+=.012
    if web:
        lights.append(lamp('Shoulder cyan',(.369,3.21,.189),(.226,3.422,-.09),
             (.096,.258),.139,(.676,.928,1.),web))
    return lights

def apply(scene,ctx):
    name=ctx['take']
    if name not in CUES:return {}
    motion=H.Motion(ctx,None)
    for j,key in enumerate(['knit','pinch','cheek','hook','hold']):
        motion.channels[key]=[(pt[0],pt[1+j]) for pt in CUES[name]]
    report={'module':STAMP,'take':name,'correctives':Counter(),'motion_keys':0,
            'unsupported_keys':[],'actors':Counter(),'mesh_points':0,'lamps':[]}
    cast=[];web=[];seen=set();mats={}
    for ob in list(H._objects(scene)):
        me=ob.data
        if me.as_pointer() in seen or ob.get(STAMP):continue
        seen.add(me.as_pointer())
        if 'silk' in ob.name.lower() and 'shoulder' in ob.name.lower():
            label='filament'
            web.append(ob)
        else:
            tag=ob.get(H.STAMP,'')
            if not tag.startswith('bust:'):continue
            label=tag.split(':',1)[1]
        cast.append((ob,label))
        if label not in {'portrait','beard','brow','tear','lashes','lower','upper','filament','pectoral','neck'}:continue
        if label=='filament':
            if len(me.vertices)%5:continue
            mat=silk(ob)
        else:
            mat=ob.data.materials[0]
        role=mat.get(H.STAMP,'silk')
        mats[mat.name]=(mat,role)
        p=H.Paint(ob,'bust',label,role if role in H.PALETTE else 'ash',H._basis(me))
        p.prime=True
        if label in ('lower','upper'):arcade(p,name)
        elif label in ('pectoral','neck','filament'):shoulder(p,label=='filament')
        else:act(p,name)
        p.sculpt(motion,report)
        report['actors'][label]+=1
        report['mesh_points']+=p.n
        ob[STAMP]=True
    if report['actors']['portrait']!=1:raise RuntimeError('Apply anatomy_hulk before express')
    for mat,role in mats.values():surface(mat,role)
    report['lamps']=rake(scene,cast,web,name)
    for key in ('correctives','actors'):report[key]=dict(report[key])
    print('EXPRESSION',name,report['actors'],report['motion_keys'],flush=True)
    return report
