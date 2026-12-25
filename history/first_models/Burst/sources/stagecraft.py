"""The private office and service spine: physical shell, practicals, live
projectors, breakaway glass, paper-thin plaster skins and airborne dust.
No plates, world images or linked set library. All dimensions are metres."""
from pathlib import Path
import math,sys,bpy
import numpy as np
from mathutils import Vector,Euler
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';TMP=BASE/'scratch'
sys.path.insert(0,str(BASE.parent/'Unit'))
from atelier import Batch,cable,solid,glow,substance,seed,U,I,R,C,node,op,tex,ntmat,obj,pi,sin,cos
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def col(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def key(o,field,at):
    for f,v in at:
        setattr(o,field,v);o.keyframe_insert(field,frame=f)
def ease(o):
    if not getattr(o,'animation_data',None):return
    for fc in o.animation_data.action.fcurves:
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
def lamp(title,where,to,power,color,size=.56,height=None,kind='AREA',angle=55,fade=None):
    d=bpy.data.lights.new(title,kind)
    o=obj(title,d,lights,where);d.energy=power;d.color=color
    if kind=='AREA':
        d.shape='RECTANGLE' if height else 'DISK';d.size=size
        if height:d.size_y=height
    else:
        d.shadow_soft_size=size
        if kind=='SPOT':d.spot_size=math.radians(angle);d.spot_blend=.5
    if to:o.rotation_euler=(Vector(to)-o.location).to_track_quat('-Z','Y').to_euler()
    if fade:key(d,'energy',[(f,v*power) for f,v in fade])
    return o
def transparent(name,col,alpha,rough=.20):
    m,t,out=ntmat(name);m.diffuse_color=(*col,.45)
    gloss=node(t,'BsdfPrincipled',-180,110,{'Base Color':(*col,1),'Metallic':.71,'Roughness':rough})
    clear=node(t,'BsdfTransparent',-190,-170)
    mix=node(t,'MixShader',250,100,{0:alpha,1:clear.outputs[0],2:gloss.outputs[0]})
    t.links.new(mix.outputs[0],out.inputs[0]);return m
class Kit:
    def __init__(k):
        k.black=solid('Anodised case • black',(.015,.021,.024),.31,.72)
        k.screen=solid('Monitor • cold glass',(.014,.023,.032),.15,.65)
        k.steel=solid('Cable tray • nickel',(.165,.188,.19),.34,.83)
        k.chrome=solid('Latch • polished',(.45,.52,.5),.19,.92)
        k.cable=solid('Rubber • graphite',(.014,.017,.018),.51,.06)
        k.timber=substance('Stained walnut • battens',(.048,.028,.018),.39,.04,.64,.002,.57)
        k.lining=substance('Steel • satin liner',(.054,.069,.076),.47,.54,.9,.001,.38)
        k.brass=solid('Pale brass • brushed',(.239,.126,.045),.37,.81)
        k.umber=solid('Cutaway • amber enamel',(.40,.154,.028),.37,.42)
        k.clay=substance('Plaster • chalk white',(.48,.486,.455),.82,0,.82,.004,.29)
        k.paint=substance('Wash • service wall',(.251,.302,.298),.68,.0,.7,.003,.26)
        k.bunker=substance('Duct • oxide',(.074,.091,.096),.5,.26,.7,.002,.41)
        k.blackfloor=substance('Basalt • office pavers',(.052,.063,.07),.35,.17,.87,.003,.45)
        k.tile=substance('Basalt • dusted tile',(.137,.158,.159),.49,.04,.71,.003,.5)
        k.whisk=substance('Aggregate • broken core',(.214,.194,.163),.87,.0,1.25,.026,.86)
        k.fleck=substance('Spall • washed edges',(.375,.387,.366),.72,.0,1.71,.009,.78)
        k.rust=substance('Rebar • patina',(.125,.078,.055),.77,.24,1.52,.011,.66)
        k.red=solid('Safety enamel • red',(.491,.021,.012),.3,.23)
        k.paper=solid('Stationery • warm white',(.56,.51,.42),.68,.0)
        k.cold=glow('Monitor • tiny pale bars',(.31,.66,.92),.674)
        k.blue=glow('Monitor • cyan',(.013,.21,.457),.65)
        k.dark=glow('LCD • empty',(.015,.039,.076),.52)
        k.gold=glow('Incandescent • 2400K',(1.,.337,.093),4.85)
        k.north=glow('North sky • diffuser',(.69,.844,1.),2.28)
        k.tube=glow('Battery • phosphor',(.41,.71,.89),2.41)
        k.offwhite=glow('Warning • ivory',(.91,.85,.71),1.22)
        k.pane=transparent('Clear reinforced glass',(.226,.367,.388),.139,.14)
        k.shard=transparent('Fracture • edge reflection',(.429,.582,.598),.53,.116)
def sconce(b,y):
    z=2.57
    b.box((-3.09,y,z),(.077,.179,.253),k.brass)
    b.box((-3.034,y,z),(.095,.114,.224),k.gold)
    for dz in [-.128,0.,.128]:
        b.box((-3.02,y,z+dz),(.135,.169,.023),k.brass)
    for dy in [-.077,.077]:b.box((-2.952,y+dy,z),(.012,.009,.239),k.black)
    lamp('Office • tungsten pool',(-2.86,y,z),None,5.48,(1.,.327,.107),.075,kind='POINT')
    for s in [-1,1]:
        lamp('Office • grazing backwash',(-2.93,y,z+s*.12),(-3.15,y,z+s*.488),4.7,(1.,.32,.091),.076,kind='SPOT',angle=59)
def top():
    b=Batch('Office • north bay',office,.006)
    b.box((.3,7.07,-.095),(7.64,14.3,.19),k.blackfloor)
    b.box((.3,7.06,3.526),(7.64,14.53,.214),k.bunker)
    b.box((-3.238,7.05,1.65),(.179,14.52,3.78),k.bunker)
    b.box((3.662,7.047,1.7),(.188,14.76,3.55),k.bunker)
    b.box((-3.137,12.376,1.75),(.045,3.704,3.47),k.timber)
    for i in range(63):
        b.box((-3.09,10.727+i*.0545,1.63),(.053,.035,3.27),k.timber)
    for y in [10.452,10.723,13.992]:
        b.box((-2.927,y,1.68),(.434,.235,3.38),k.paint)
        for n in range(-2,3):b.box((-2.707,y+n*.044,1.68),(.028,.027,3.38),k.lining)
        b.box((-2.93,y,3.289),(.544,.323,.148),k.lining)
        b.box((.0,y,3.337),(6.78,.215,.155),k.lining)
    b.box((-2.955,12.346,3.265),(.244,3.398,.225),k.black)
    for y in [11.372,13.525]:sconce(b,y)
    # The narrow beam is a real projector and a light cone in atmospheric air.
    b.box((-2.78,12.45,3.221),(.28,.37,.117),k.black)
    b.pole((-2.699,12.413,3.206),(-2.632,12.377,3.172),.033,.036,k.chrome,24)
    b.pole((-2.632,12.377,3.172),(-2.616,12.371,3.165),.027,.028,k.tube,22)
    # Direct, low-spread light on the ribbed reveal.
    lamp('Office • board return',(-2.861,12.173,3.019),(-3.094,12.263,2.688),5.4,(.213,.52,.641),.479,.113)
    lamp('Office • fill',(1.465,11.671,2.661),(-1.097,11.571,2.13),15.1,(.29,.549,.803),1.454,1.178)
    lamp('Office • projector',(-2.561,12.321,3.137),(-.23,11.371,1.27),25,(.25,.69,1.),.032,kind='SPOT',angle=21.)
    lamp('Office • halo',(-2.62,12.395,3.129),None,3.18,(.21,.53,.92),.127,kind='POINT')
    # Actual parallel slats and reveal profiles across the end window.
    b.box((0.,14.379,1.723),(6.7,.051,3.45),k.north)
    for x in [-3.07,-1.92,-.79,.342,1.482,2.629,3.38]:
        b.box((x,14.178,1.68),(.032,.126,3.4),k.lining)
        b.box((x-.05,14.137,1.68),(.013,.017,3.35),k.steel)
    for j in range(12):b.box((.22,14.194,.098+j*.293),(6.68,.074,.013),k.steel)
    for j in range(86):b.box((.22,14.082,.04+j*.0398),(6.68,.038,.0021),k.paint,(-.097,0.,0.))
    for y in [9.762,7.289,5.244,4.14,2.151,.843]:
        b.box((.14,y,3.37),(6.821,.113,.081),k.steel)
    b.finish()
    lamp('Office • cold through blinds',(-.39,14.024,2.63),(-.544,11.284,1.61),135,(.752,.87,1.),2.91,2.23)
    lamp('Office • window lip',(2.812,13.83,2.938),(-.084,12.369,2.18),51,(.51,.724,.991),1.72,.69)
    lamp('Office • soft ceiling',(.758,10.87,3.337),(-1.21,11.641,1.48),21,(.371,.69,1.),1.86,2.14)
    lamp('Office • bounce',(-2.65,12.004,1.19),(-.64,11.374,2.45),4.,(.321,.56,.83),1.5,2.51)
def monitor(b,x,y,z,wide=.462,h=.68):
    b.box((x,y,z),(.061,wide,h),k.black)
    b.box((x+.034,y,z),(.013,wide-.027,h-.061),k.dark)
    b.box((x,y,z-h*.643),(.053,.041,.286),k.steel)
    b.box((x+.049,y,z-h*.798),(.245,.238,.035),k.black)
    # Fine vector readouts and hairline traces, actual geometry.
    b.box((x+.043,y,z+h*.383),(.007,wide*.804,.011),k.cold)
    b.box((x+.043,y-wide*.282,z-h*.021),(.007,wide*.17,h*.71),k.blue)
    for row in range(16):
        y0=y-wide*.163;w=U(.024,wide*.508)
        b.box((x+.048,y0+w*.5,z+h*(.294-.036*row)),(.006,w,U(.003,.008)),C([k.blue,k.blue,k.cold]))
    for j in range(13):
        w=.013*U(.5,4.91)
        b.box((x+.048,y-.096+j*.018,z-h*.391+w*.5),(.006,.009,w),k.blue if j!=8 else k.gold)
    b.pole((x+.035,y+.124,z-h*.475),(x+.042,y+.124,z-h*.475),.005,.005,k.cold)
def console():
    b=Batch('Control bank • displays and recesses',office,.0032)
    b.box((-2.709,8.614,1.108),(.795,3.503,.121),k.black)
    for j in range(12):
        y=6.905+j*.276
        b.box((-2.811,y,.573),(.628,.254,1.058),k.lining)
        b.box((-2.486,y,.817),(.076,.132,.039),k.chrome)
        b.box((-3.071,y,2.158),(.143,.269,1.97),k.bunker if j%3 else k.lining)
    for j in range(6):
        y=7.2+j*.559
        monitor(b,-2.733+U(-.17,.046),y,1.945+U(-.088,.132),.438,U(.615,.764))
        for a in range(3):b.box((-2.468,y-.082+a*.062,1.198),(.096,.038,.041),k.cable)
        if j%2:lamp('Control • blue wash',(-2.428,y,1.87),(-.844,y+.574,2.44),3.38,(.151,.426,.917),.483,.59)
    # Unplugged panels pass close to the lens while the bodies remain three-dimensional.
    for i,(x,y,w,h) in enumerate([(1.221,10.634,.607,.718),(1.125,8.989,.636,.842),(1.143,6.924,.684,.629),(1.017,1.71,.57,.54)]):
        b.box((x,y,1.112),(.633,w+.178,.111),k.black)
        b.box((x,y,.527),(.335,.472,1.054),k.lining)
        monitor(b,x-.031,y,1.608,w,h)
    for y in [10.548,6.289,5.273,1.631]:
        for x in [-2.364,1.957]:
            b.box((x,y,1.673),(.092,.122,3.35),k.lining)
            b.box((x+.039,y-.07,1.671),(.021,.029,3.344),k.brass)
    for j in range(7):
        z=2.0+.075*j
        b.box((-3.052,8.373,z),(.086,3.682,.018),k.black)
    b.finish()
    b=Batch('Office • triangulated camera support',office,.001)
    x,y=-2.662,11.291
    for i in range(3):
        a=i*2*pi/3
        b.pole((x,y,1.414),(x+.387*cos(a),y+.387*sin(a),.021),.022,.017,k.black)
    b.box((x,y,1.484),(.203,.186,.172),k.black)
    b.pole((x+.066,y,1.512),(x+.215,y,1.512),.066,.081,k.steel,20)
    b.pole((x+.218,y,1.512),(x+.227,y,1.512),.071,.07,k.screen,20)
    b.finish()
def lab():
    b=Batch('Lab • ribbed returns',office,.005)
    for j in range(8):
        y=.343+j*.674
        b.box((-2.899,y,.556),(.48,.662,1.085),k.lining)
        b.box((-2.645,y,1.119),(.728,.675,.062),k.black)
        b.box((-2.594,y,.679),(.082,.215,.025),k.steel)
        b.box((-3.038,y,2.209),(.181,.662,2.102),k.bunker)
        for z in (1.34,1.945,2.563,3.146):
            b.box((-2.902,y,z),(.432,.653,.051),k.lining)
            if z>1.5 and j%3:
                b.box((-2.929,y,z-.04),(.041,.584,.022),k.cold)
        for h in range(4):
            yy=y-.237+.154*h
            a=U(.11,.296)
            b.pole((-2.851,yy,1.352),(-2.851,yy,1.35+a),.051,.046,C([k.steel,k.screen,k.bunker]),14)
            b.pole((-2.851,yy,1.35+a),(-2.851,yy,1.37+a),.049,.049,k.black,14)
        if j%2:
            b.box((-2.827,y,2.209),(.159,.406,.352),k.black)
            for i in range(4):b.box((-2.734,y,2.08+.078*i),(.023,.338,.017),k.steel)
    for z in [1.232,1.591,2.221]:
        b.box((-2.591,2.827,z),(.094,5.386,.027),k.brass)
    for y in [.18,1.552,2.986,4.321,5.262]:
        b.box((-2.56,y,1.659),(.113,.068,3.277),k.lining)
        if y>.18:b.box((-2.496,y,1.709),(.033,.036,3.254),k.chrome)
    # Amber folding ladder and cage across the black pull.
    for y in [1.486,2.071]:
        b.rail((-2.298,y,.038),(-2.584,y,2.817),.04,.063,k.umber)
    for i in range(10):
        b.pole((-2.326-i*.027,1.486,.264+i*.243),(-2.326-i*.027,2.071,.264+i*.243),.021,.022,k.umber)
    b.finish()
    lamp('Lab • metallic horizon',(-2.406,3.853,2.657),(-.827,2.212,1.697),22,(.66,.907,.947),1.747,.221)
    lamp('Lab • high edge',(-1.371,3.318,3.368),(-.674,2.046,1.362),72,(.707,1.,.993),2.311,.649)
    lamp('Lab • trailing edge',(1.211,1.729,3.312),(-.897,2.102,1.332),31,(.502,.742,.873),1.639,.824)
    lamp('Lab • relay',(-2.53,1.393,1.461),None,4.31,(1.,.523,.176),.213,kind='POINT')
    lamp('Lab • passing underlight',(.933,1.871,.395),(-1.309,2.871,2.996),5.3,(.371,.578,.81),1.061,1.874)

def corridor():
    b=Batch('Service hall • stone, plaster and cutout',hall,.0041)
    b.box((0,-6.346,-.112),(3.37,12.839,.19),k.bunker)
    b.box((0,-6.371,3.284),(3.51,12.962,.198),k.bunker)
    for r in range(17):
        for j in range(4):b.box((-1.155+j*.77,-.374-r*.75,-.026),(.766,.747,.052),k.tile)
    b.box((-1.641,-6.25,1.598),(.205,12.54,3.204),k.paint)
    b.box((-1.512,-6.279,.163),(.060,12.578,.326),k.bunker)
    b.box((1.653,-4.266,1.597),(.234,8.544,3.198),k.paint)
    b.box((1.512,-4.262,.155),(.057,8.557,.31),k.bunker)
    b.box((1.342,-9.241,1.603),(.203,1.548,3.214),k.bunker)
    b.box((1.319,-8.533,1.603),(.635,.221,3.214),k.bunker)
    b.box((1.346,-10.012,1.603),(.671,.134,3.214),k.paint)
    b.box((1.643,-11.431,1.596),(.239,2.801,3.197),k.paint)
    b.box((1.505,-11.431,.155),(.059,2.801,.31),k.bunker)
    for s in [-1,1]:
        x=1.531*s
        b.box((x,-4.132,2.936),(.041,8.233,.058),k.paint)
        for y in [-.79,-3.571,-6.188]:
            b.box((x-.009*s,y,1.487),(.019,.027,2.341),k.bunker)
    for z in [1.112,1.733]:
        b.box((-1.522,-10.405,z),(.041,.295,.284),k.steel)
        b.box((-1.493,-10.405,z),(.026,.171,.212),k.black)
        for r in range(4):
            for j in range(3):
                b.box((-1.477,-10.45+j*.047,z-.062+.042*r),(.01,.033,.024),k.paper if r else k.steel)
    for y in [-.522,-8.89,-11.332]:
        if y==-.522:
            x=-1.512
        elif y==-8.89:x=.991
        else:x=1.508
        b.box((x,y,1.781),(.029,.364,.554),k.lining)
        sign=x+(.017 if x<0 else -.017)
        b.box((sign,y,1.777),(.009,.329,.537),k.paper)
        sign+=.008 if x<0 else -.008
        b.box((sign,y,1.966),(.006,.294,.058),k.blue)
        for j in range(13):
            b.box((sign,y+U(-.016,.017),1.897-.024*j),(.006,U(.174,.294),.005),k.cable)
    for x in [-1.329,-1.207,.809,.951]:
        b.box((x,-6.107,3.058),(.051,12.284,.097),k.steel)
    for j in range(29):
        b.box((0,-.348-.423*j,3.126),(3.154,.031,.112),k.black)
        if j%3==1:b.box((.083,-.319-.423*j,3.033),(1.989,.052,.088),k.lining)
    for j in range(9):
        x=-1.104+j*.217
        b.pole((x,-11.955,3.073),(x,.023,3.073),.027,.028,k.cable if j%3 else k.steel)
    for y in [-2.233,-5.362,-7.617,-10.814]:
        b.box((0,y,2.982),(.739,.211,.067),k.black)
        for s in [-1,1]:b.box((0,y+.044*s,2.938),(.674,.026,.029),k.cold if y< -9. or y>-3. else k.steel)
    for y in [-1.188,-6.477,-8.527,-11.74]:
        b.box((-.521,y,.006),(.097,.832,.008),k.lining)
        for j in range(15):b.box((-.521,y+.051*j-.371,.013),(.079,.019,.009),k.black)
    b.finish()
    b=Batch('Service • sliding door and keyed latch',hall,.0021)
    b.box((.981,-9.272,1.197),(.071,1.48,2.461),k.black)
    b.box((.937,-9.256,1.138),(.029,1.383,2.307),k.lining)
    for y in [-9.911,-8.626]:
        b.box((.9,y,1.190),(.086,.068,2.408),k.steel)
        for z in (.289,.519,1.108,1.872,2.234):
            b.pole((.846,y,z),(.867,y,z),.009,.012,k.chrome)
    for y in [-9.583,-8.91]:
        b.box((.922,y,1.133),(.023,.633,2.264),k.bunker)
    b.box((.892,-9.257,1.161),(.055,.033,2.286),k.black)
    b.box((.914,-9.255,2.357),(.058,1.384,.046),k.steel)
    b.box((.886,-9.851,1.176),(.017,.084,.191),k.black)
    b.box((.877,-9.851,1.244),(.008,.055,.028),k.red)
    for z in [.817,1.554]:
        b.pole((.837,-8.959,z),(.837,-8.795,z),.022,.022,k.chrome)
    b.finish().location.x=.227
    # Bottle, ferrule, two squeeze levers and free hose are individual solids.
    b=Batch('Safety equipment • dry powder 6 kg',hall,.0013)
    x,y=-1.394,-1.816
    for (a,r),(z,R_) in zip([( .055,.087),(.075,.114),(.132,.117),(.529,.118),(.616,.079),(.643,.038)],[(.075,.114),(.132,.117),(.529,.118),(.616,.079),(.643,.038),(.673,.038)]):
        b.pole((x,y,a),(x,y,z),r,R_,k.red,32)
    for z in (.096,.32):
        b.pole((x,y,z),(x,y,z+.032),.12,.12,k.black,36)
    b.pole((x,y,.665),(x,y,.741),.047,.036,k.chrome,24)
    b.rail((x-.021,y,.723),(x+.142,y,.828),.016,.027,k.red)
    b.rail((x-.036,y,.722),(x+.143,y,.759),.014,.026,k.black)
    b.pole((x,y-.014,.713),(x,y-.091,.713),.039,.036,k.brass,24)
    b.pole((x,y-.092,.713),(x,y-.097,.713),.031,.033,k.paper,24)
    b.box((x,y-.119,.451),(.103,.004,.091),k.paper)
    b.finish().location.z=.153
    cable('Powder hose • moulded',[(x-.021,y,.711),(x-.088,y-.066,.68),(x-.094,y-.127,.434),(x-.09,y-.123,.206)],.013,k.cable,hall).location.z=.153
    for j in range(8):
        y=U(-9.68,-.2)
        pts=[]
        x=C([-1.491,1.46])
        for i in range(12):
            pts.append((x*(1.-.011*i)-.041*i,y+.15*i+.21*sin(i*.89),.028+.012*cos(i*.64)))
        cable('Loose bundle • floor run',pts,.009,k.cable,hall)
    for i in range(9):
        y=U(-10.414,-1.427)
        x=U(-1.39,1.246)
        extent=U(.443,1.114)
        cable('Cable tray • service loop',[(x,y,3.073),(x-.072,y+.257,3.011),(x+.134,y+.525,3.12-extent*.424),(x+.385,y+.73,3.04)],.009,k.cable,hall)
    # Carefully separated rear slit and frontal bounce retain the shadow silhouette.
    lamp('Breach • slit light',(.95,1.083,2.54),(-.315,-2.828,1.231),85,(.691,.843,.899),.945,1.238,fade=[(520,.22),(565,.22),(573,.99),(595,1.),(617,.86)])
    lamp('Breach • emergency back edge',(-.972,1.485,2.56),(-.514,-.548,1.021),38,(.991,.626,.402),.464,.831,fade=[(520,.02),(570,.06),(576,1.),(587,.38),(601,.21)])
    lamp('Service • reveal bounce',(-1.376,-2.537,2.824),(.53,-.41,1.191),10,(.173,.471,.609),.962,.722)
    lamp('Service • low wrap',(1.381,-3.356,.714),(-.224,-2.289,1.506),5,(.159,.51,.611),.604,1.874)
    lamp('Service • ceiling 02',(.151,-5.746,2.901),(.042,-5.665,1.128),7.6,(.21,.503,.679),1.781,.52)
    lamp('Service • ceiling 03',(.174,-8.743,2.92),(.304,-8.638,1.064),6.1,(.314,.597,.763),1.621,.551)
    lamp('Elevator • frame 01',(1.441,-10.701,2.277),(.464,-10.408,1.321),17.4,(.306,.741,1.),.458,1.071)
    lamp('Elevator • white panel',(1.181,-12.242,1.913),(.499,-10.422,1.326),37,(.612,.831,.96),1.071,1.617)
    lamp('Elevator • outfall',(-1.411,-11.884,1.552),(.289,-10.731,1.338),3.83,(.152,.38,.49),.997,1.941)
def additional():
    # A physical dark sandwich ahead of the camera records the wipe at 570.
    b=Batch('Shoulder dolly • reveal',office,.003)
    b.box((2.548,.119,1.711),(.284,.739,3.428),k.black)
    b.box((2.354,.291,1.716),(.111,.444,3.44),k.bunker)
    b.finish()
    lamp('Wipe • reflected linear',(2.962,.337,2.471),(2.642,.256,2.03),.073,(.151,.42,.55),.133,.368)
    lamp('Lab • shoulder accent',(-.231,2.487,3.229),(-1.234,1.849,2.671),23.2,(.921,.793,.715),.751,.226,fade=[(520,.10),(554,.28),(559,1.),(563,.93),(568,.13),(571,.08)])
    b=Batch('Service • jamb and torn liner',hall,.003)
    b.box((1.348,-3.171,1.531),(.483,.322,3.061),k.cable)
    b.box((1.151,-3.496,1.541),(.104,.602,3.163),k.lining)
    for j in range(17):
        b.chip((1.086,-3.217,.083+j*.177),(.107,.284,.23),k.black,(.17,.13,.19),5,.26)
    b.box((-1.396,-.456,1.48),(.096,.527,1.121),k.paper)
    b.box((-1.332,-.453,1.482),(.051,.204,.586),k.lining)
    b.finish()
    lamp('Lab • slatted return',(-2.367,1.946,2.187),(-.516,2.945,2.144),9.8,(.471,.78,.766),1.86,.469)
    lamp('Lab • working ceiling',(.541,4.217,3.331),(-.792,3.734,2.146),21.,(.371,.713,.824),2.885,1.337)
    lamp('Lab • north wrap',(-1.939,3.846,2.411),(.148,3.021,2.316),13.2,(.513,.736,.673),1.973,1.237)
    lamp('Threshold • flash',(-1.271,-.316,2.783),(-.113,-1.613,1.746),27.5,(.371,.676,.773),1.007,.387,fade=[(520,0.),(568,0.),(571,1.),(575,.27),(584,.52),(602,.13)])
    lamp('Threshold • grazing cyan',(.854,-.162,2.68),(-.6,-1.024,1.33),21,(.647,.792,.846),.873,.216,fade=[(520,.0),(570,0.),(573,.42),(585,1.),(610,.37)])
    lamp('Service • torso rake',(-1.06,-7.481,2.541),(.455,-7.025,1.231),9.8,(.244,.551,.897),1.617,.427)
    lamp('Service • edge',(-.988,-.249,2.871),(-.329,-.143,1.36),17.2,(.454,.768,.865),.852,.274,fade=[(520,0.),(574,0.),(580,.36),(588,1.),(598,.83),(607,.33)])
    lamp('Elevator • wipe glint',(.92,-11.783,1.979),(.321,-10.959,1.381),7.41,(.539,.876,1.),.726,.245,fade=[(520,.0),(611,.01),(616,.31),(619,.671),(622,1.)])
    lamp('Service • marker light',(-1.364,-1.898,2.573),(-1.344,-1.801,.284),3.33,(.724,.783,.83),.153,.276)
    lamp('Service • side below',(-1.394,-6.824,2.756),(.312,-5.321,1.578),14.,(.269,.684,.902),1.97,.926)
    lamp('Service • wipe edge',(.391,-8.633,2.788),(.486,-6.582,.762),18.4,(.223,.637,.859),1.78,.63)
def shell():
    b=Batch('Breakaway • reveals and fixed ribs',hall,.004)
    for s in [-1,1]:
        b.box((s*2.393,.004,1.637),(2.26,.228,3.44),k.paint)
        b.box((s*1.27,.016,1.632),(.172,.248,3.298),k.whisk)
        for j in range(20):
            h=U(.091,.32)
            b.chip((s*U(1.13,1.399),U(-.052,.079),.068+j*.152),(U(.131,.289),U(.246,.388),h),C([k.whisk,k.fleck,k.paint]),(U(-.3,.3),U(-.32,.33),U(-.31,.27)),6,.42)
        b.box((s*1.401,-.121,1.52),(.071,.066,3.182),k.steel)
        for j in range(13):
            p=(s*1.263,.003,.12+j*.213)
            q=(s*U(.914,1.121),U(-.279,-.05),p[2]+U(-.116,.081))
            b.pole(p,q,.009,.006,C([k.rust,k.steel]),8)
    b.box((0,.005,3.211),(3.085,.217,.281),k.bunker)
    for j in range(20):
        b.chip((-1.224+.128*j,-.045,U(2.995,3.091)),(U(.143,.242),.245,U(.099,.25)),C([k.paint,k.fleck,k.whisk]),(U(-.31,.31),U(-.2,.26),0.),5,.36)
    b.finish()
    for x in [-.988,-.849,.609,.914]:
        cable('Severed • armoured wire',[(x,0,3.074),(x-.023,-.096,2.964),(x+.082,-.202,U(2.61,2.94)),(x+.158,-.263,U(2.319,2.807))],.007,k.cable,hall)
    # Small server rack over the access lintel, visible through the dust.
    b=Batch('Breach • LED header',office,.0022)
    b.box((.913,1.68,2.916),(.941,.041,.081),k.lining)
    b.box((.913,1.653,2.911),(.823,.014,.019),k.cold)
    b.finish()

def shutter(o,start,end,visible=True):
    # Avoid visibility interpolation between edits; the chunks retain solid cross sections.
    key(o,'hide_render',[(start-1,not visible),(start,visible),(end,visible),(end+1,not visible)])
def fly(o,f,p,v,g,*spin,dt=1.):
    origin=Vector(p);vel=Vector(v)
    dist=41
    hit=(-vel.z-math.sqrt(max(0.,vel.z*vel.z+2*g*max(.01,origin.z-.039))))/(-g)
    hit=min(37.,max(1.02,hit))
    t1=min(52.,hit+max(2.,hit*.43))
    t2=t1+3.
    w=Vector(spin)
    phase=[0.,.8,hit*.24,hit*.49,hit*.76,hit,hit+.24*(t1-hit),hit+.53*(t1-hit),t1,t2]
    for t in sorted(phase):
        q=origin+vel*min(t,hit)
        q.z-=.5*g*min(t,hit)**2
        if t>hit:
            sub=t-hit
            q+=Vector((vel.x,vel.y,0.))*min(sub,t1-hit)*.38
            q.z=max(.022,.044+.074*hit*min(t1-t,sub)*.097)
        if t>=t2:q.z=.032
        q.x=max(-1.424 if origin.y<1. else -3.14,min(1.433 if origin.y<1. else 2.924,q.x))
        o.location=q;o.rotation_euler=tuple(w*(min(t,hit)+max(0.,min(t,t2)-hit)*.28))
        o.keyframe_insert('location',frame=f+t);o.keyframe_insert('rotation_euler',frame=f+t)
    ease(o)
def crack():
    # Y=5.28 tempered control partition: retained rails, translucent broken edge
    # and 99 independent shards. The large aperture opens ahead of the rider.
    b=Batch('Glass • compression rails',fx,.003)
    for x in [-2.755,1.753]:
        b.box((x,5.264,1.633),(.067,.097,3.265),k.lining)
        b.box((x+.031,5.275,1.63),(.014,.124,3.26),k.chrome)
    for z in [.056,3.218]:b.box((-.49,5.264,z),(4.603,.098,.084),k.steel)
    b.finish()
    for row in range(8):
        for j in range(13):
            x=-2.563+.341*j;z=.224+.398*row;y=5.266
            if x< -2.37 or x>1.313 or z<.24:
                b=Batch('Glass • retained edge',fx);b.box((x,y,z),(.336,.009,.395),k.pane);b.finish();continue
            m=Batch('Glass • impact core',fx)
            m.chip((0,0,0),(.298,.392,.007),k.shard,(pi*.5,0,0),5,.22)
            ob=m.finish()
            delay=.51*abs(z-2.14)+.49*abs(x+.958)
            f=550.65+delay
            v=(.123*(x+.988)+U(-.093,.088),U(-.26,-.112),.068*(z-1.14)+U(-.066,.082))
            fly(ob,f,(x,y,z),v,.0126,U(-.427,.426),U(-.414,.425),U(-.37,.42))
            key(ob,'scale',[(f,(1.,1.,1.)),(f+1.612,(.51,.59,.491)),(f+4.2,(.34,.384,.373))])
    for j in range(102):
        x=U(-2.48,.904);z=U(1.133,3.029)
        m=Batch('Glass • glints',fx)
        for n in range(I(1,5)):
            m.chip((U(-.123,.142),U(-.215,.097),U(-.143,.098)),(U(.012,.043),U(.027,.105),.003),C([k.shard,k.shard,k.chrome]),(U(-2,2),U(-2,2),U(-2,2)),4)
        ob=m.finish()
        f=551+U(-1.,1.661)
        fly(ob,f,(x,5.233,z),(U(-.19,.292),U(-.365,-.074),U(-.013,.226)),.016,U(-.532,.527),U(-.59,.54),U(-.239,.445))
        key(ob,'hide_render',[(f-1.,True),(f,False)])
def fracture():
    # One shared opening. The freestanding shapes tile the closure in XZ
    # and become full-depth debris under the moving pressure wave.
    nx,nz=9,10
    grid={}
    for j in range(nz+1):
        for i in range(nx+1):
            x=-1.217+2.434*i/nx+(U(-.073,.073) if 0<i<nx else 0.)
            z=3.058*j/nz+(U(-.098,.098) if 0<j<nz else 0.)
            grid[i,j]=(x,z)
    for i in range(nx):
        for j in range(nz):
            vs=[grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]]
            x=.25*sum(q[0] for q in vs);z=.25*sum(q[1] for q in vs)
            b=Batch('Closure • gypsum and aggregate',fx,.0015)
            pairs=[(v-x,w-z) for v,w in vs]
            front=[(v,-.114,w) for v,w in pairs]
            rear=[(.97*v+U(-.028,.028),.091+U(-.02,.035),w*.981+U(-.022,.022)) for v,w in pairs]
            b.mesh(front+rear,[(0,1,2,3),(7,6,5,4)]+[(n,n+4,(n+1)%4+4,(n+1)%4) for n in range(4)],C([k.whisk,k.whisk,k.fleck]))
            b.mesh([(v,-.115,w) for v,w in pairs],[(0,1,2,3)],k.paint)
            ob=b.finish()
            dx=x+.34;dz=z-1.982
            r=math.sqrt(dx*dx+dz*dz)
            f=569.21+.887*r+U(-.149,.137)
            xdir=U(.047,.167)*dx+U(-.073,.082);zdir=U(.031,.094)*dz+U(-.049,.077)
            ydir=U(-.483,-.183)*max(.49,1.-.221*r)
            fly(ob,f,(x,0,z),(xdir,ydir,zdir),.017,U(-.264,.274),U(-.221,.222),U(-.282,.305))
            # Large slabs fragment into smaller ballistic spall after impact.
            h=U(.34,.73)
            key(ob,'scale',[(f,(1.,)*3),(f+2.394,(.88,)*3),(f+8.64,(h,)*3),(f+24.,(.89*h,.74*h,.52*h))])
    for j in range(193):
        x=U(-1.25,1.25);z=U(.31,3.12)
        q=U(.013,.117)
        b=Batch('Spall • chips',fx)
        for n in range(I(1,4)):
            b.chip((U(-.096,.096),U(-.071,.13),U(-.117,.117)),(q*U(.55,1.341),q*U(.31,1.25),q*U(.17,1.13)),C([k.fleck,k.whisk,k.paint,k.bunker]),(U(-1.,1.),U(-1.,1.),U(-1.,1.)),I(4,7))
        ob=b.finish();f=570.22+U(-.313,2.681)
        v=(U(-.19,.19)+.047*x,U(-.55,-.08),U(-.082,.132))
        fly(ob,f,(x,-.085,z),v,.01586,U(-.367,.433),U(-.463,.497),U(-.612,.581))
        key(ob,'hide_render',[(f-1,True),(f,False)])
    b=Batch('Service • old grit',hall)
    for j in range(680):
        x=U(-1.469,1.469);y=U(-11.31,-1.03)
        q=U(.005,.028)*(.61 if abs(x)<1. else 1.14)
        b.chip((x,y,.004),(q,q*U(.55,1.453),q*.41),C([k.fleck,k.bunker,k.whisk]),(0.,U(-.3,.4),U(-3.,3.)),4)
    b.finish()
def smoke(name,where,dims,seedv,keys,anchors,chroma,constant=False):
    m,t,out=ntmat(name+' • aerosol')
    m.cycles.volume_sampling='MULTIPLE_IMPORTANCE'
    coord=node(t,'TexCoord',-1230,60).outputs['Generated']
    sub=node(t,'VectorMath',-1050,-110,{0:coord,1:(.5,.5,.5)});sub.operation='SUBTRACT'
    radius=node(t,'VectorMath',-846,-123,{0:sub.outputs[0]});radius.operation='LENGTH'
    noise=tex(t,-806,199,coord,seedv,3,.636)
    a=op(t,'SUBTRACT',-614,161,noise,.412)
    b=op(t,'MULTIPLY',-460,140,a,8.04)
    c=op(t,'SUBTRACT',-637,-137,.517,radius.outputs[1])
    d=op(t,'MULTIPLY',-477,-112,c,4.657)
    e=op(t,'MULTIPLY',-257,37,b,d)
    limit=op(t,'MAXIMUM',-115,103,e,0.)
    density=node(t,'Math',36,41,{0:limit});density.operation='MULTIPLY'
    if constant:density.inputs[1].default_value=keys
    else:key(density.inputs[1],'default_value',keys)
    volume=node(t,'VolumeScatter',260,70,{'Color':(*chroma,1.),'Anisotropy':.19,'Density':density.outputs[0]})
    t.links.new(volume.outputs['Volume'],out.inputs['Volume'])
    b=Batch(name,atmos);b.box((0.,0.,0.),dims,m);ob=b.finish();ob.display_type='WIRE'
    if constant:ob.location=where
    else:
        key(ob,'location',anchors)
        key(ob,'hide_render',[(568,True),(569,False)])
        key(ob,'scale',[(569,(.19,.099,.219)),(572,(.63,.38,.465)),(578,(.99,.81,.893)),(589,(1.,1.,1.)),(613,(1.214,1.42,1.216))])
    return ob
def atmosphere():
    # Participating media. Each puff expands through the aperture at a
    # different speed and fades with age; there is no camera-facing proxy.
    smoke('Chalk • forward burst',None,(3.44,2.948,3.945),6.81,
          [(569,.013),(573,.834),(577,.781),(582,.454),(589,.174),(596,.067),(607,.031),(622,.007)],
          [(569,(-.31,.053,1.644)),(576,(-.403,-1.037,1.901)),(588,(-.561,-2.188,1.97)),(614,(-.81,-3.376,1.985))],(.471,.748,.835))
    smoke('Chalk • illuminated threshold',None,(2.654,2.567,3.835),8.021,
          [(569,.0),(575,.691),(582,.752),(589,.536),(596,.41),(611,.231),(622,.122)],
          [(569,(.211,-.01,1.546)),(576,(.49,-.218,1.577)),(589,(.634,-.411,1.657)),(611,(.717,-.818,1.857))],(.738,.878,.913))
    smoke('Low • rebound',None,(3.518,4.731,2.39),6.012,
          [(569,.0),(576,.836),(587,.778),(595,.561),(602,.322),(611,.132),(622,.084)],
          [(569,(-.32,.101,.344)),(576,(-.34,-.954,.567)),(591,(-.41,-2.422,.711)),(615,(-.59,-4.693,.522))],(.47,.683,.741))
def grade(sc):
    sc.use_nodes=True;t=sc.node_tree;t.nodes.clear()
    a=t.nodes.new('CompositorNodeRLayers');a.location=(-350,80)
    b=t.nodes.new('CompositorNodeGlare');b.location=(-58,107);b.glare_type='FOG_GLOW';b.quality='HIGH'
    if b.inputs.get('Threshold'):b.inputs['Threshold'].default_value=1.27
    else:b.threshold=1.27
    if b.inputs.get('Strength'):b.inputs['Strength'].default_value=.196
    else:b.mix=-.81
    if b.inputs.get('Size'):b.inputs['Size'].default_value=.241
    else:b.size=7
    out=t.nodes.new('CompositorNodeComposite');out.location=(225,80)
    t.links.new(a.outputs['Image'],b.inputs['Image'])
    rgb=t.nodes.new('CompositorNodeMixRGB');rgb.location=(189,112);rgb.blend_type='MULTIPLY';rgb.inputs[0].default_value=1.
    c=rgb.inputs[2]
    for f,v in [(520,(.818,.939,1.)),(536,(.879,.972,.984)),(557,(.787,1.,.93)),(570,(.743,.93,.913)),(571,(.473,.743,.773)),(595,(.413,.742,.821)),(615,(.516,.892,.967))]:
        c.default_value=(*v,1.);c.keyframe_insert('default_value',frame=f)
    t.links.new(b.outputs['Image'],rgb.inputs[1])
    add=t.nodes.new('CompositorNodeMixRGB');add.location=(421,100);add.blend_type='ADD';add.inputs[0].default_value=1.
    c=add.inputs[2]
    for f,v in [(520,(.0012,.0026,.0035)),(533,(.0011,.0017,.0021)),(546,(.0012,.0017,.0019)),(555,(.0053,.0108,.0106)),(562,(.0072,.0143,.0146)),(568,(.0012,.0031,.0034)),(570,(.0023,.0041,.0044)),(571,(.0013,.0035,.0042)),(596,(.0011,.003,.0037)),(610,(.0008,.0011,.0016))]:
        c.default_value=(*v,1.);c.keyframe_insert('default_value',frame=f)
    t.links.new(rgb.outputs[0],add.inputs[1]);out.location=(652,90);t.links.new(add.outputs[0],out.inputs['Image'])
def publish():
    global k,lights,office,hall,fx,atmos
    seed.seed(31950011);sc=bpy.context.scene
    bpy.context.preferences.filepaths.save_version=0
    parent=bpy.data.collections['02   /   Breakaway volume']
    office=col('A   /   East office',parent);hall=col('B   /   Service spine',parent)
    fx=col('C   /   Impact geometry',parent);atmos=col('D   /   Dust',parent);lights=col('E   /   Practical lighting',parent)
    k=Kit();top();console();lab();corridor();additional();shell();crack();fracture()
    if '--clear' not in args:atmosphere()
    sc.cycles.volume_bounces=0;sc.cycles.volume_step_rate=1.72;sc.cycles.volume_max_steps=128
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.334
    sc.cycles.adaptive_threshold=.031;sc.cycles.samples=32;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=7
    sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.126
    sc.view_settings.exposure=-.26
    grade(sc);sc.frame_set(561);bpy.context.view_layer.update()
    for o in sc.objects:
        if o.type in ('LIGHT','CAMERA','ARMATURE','EMPTY'):o.hide_set(True)
    destination=BASE/'Burst.blend' if '--final' in args else TMP/'check.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
    print('BURST',destination,len(sc.objects),'scene objects',len(fx.objects),'animated impact pieces',destination.stat().st_size,flush=True)
if __name__=='__main__':publish()

