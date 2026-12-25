"""A continuous flight through a live switchgear gallery; no image planes."""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector,Matrix
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE.parent/'Unit'))
from atelier import Batch,cable,solid,glow,substance,obj,U,I,C,R,seed,pi,cos,sin
def col(name,parent):
    a=bpy.data.collections.new(name);parent.children.link(a);return a
def lamp(loc,to,power,color,w,h,channel=None,tag='Light pool'):
    d=bpy.data.lights.new(tag,'AREA');o=obj(tag,d,L,loc)
    d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=color;d.energy=power
    o.rotation_euler=(Vector(to)-o.location).to_track_quat('-Z','Y').to_euler()
    if channel is not None:
        for f,q in channel:
            d.energy=power*q;d.keyframe_insert('energy',frame=f)
    o.hide_set(True)
    return o
class Kit:
    def __init__(k):
        k.floor=substance('Stone • blue basalt',(.084,.109,.117),.44,.10,.884,.004,.27)
        k.inset=solid('Mineral • grout',(.041,.047,.051),.69,.05)
        k.border=solid('Inset • walkway',(.255,.269,.244),.58,.014)
        k.wall=substance('Concrete • smoke',(.162,.177,.173),.76,.012,.52,.007,.29)
        k.steel=solid('Switchgear • stainless',(.256,.288,.283),.321,.79)
        k.locker=substance('Electrical enamel',(.156,.182,.187),.394,.248,1.137,.0011,.18)
        k.dark=solid('Switchgear • gunmetal',(.061,.076,.081),.409,.617)
        k.black=solid('Housing • Bakelite',(.012,.017,.019),.364,.151)
        k.hose=solid('Wiring • neoprene',(.014,.017,.018),.694,.086)
        k.chrome=solid('Clamps • polished',(.613,.635,.621),.252,.921)
        k.red=solid('Caution • vermilion',(.521,.021,.017),.36,.17)
        k.ivory=solid('Warning • aged vinyl',(.668,.657,.572),.539,.055)
        k.yellow=solid('Cable • yellow ferrule',(.514,.312,.042),.43,.46)
        k.brass=solid('Ground • oxidised copper',(.291,.152,.047),.39,.73)
        k.fl=glow('Lamp • fluorescent tube',(.667,.864,.931),3.66)
        k.blue=glow('Live • led',(.106,.683,.811),.891)
        k.amber=glow('Test • led',(1.,.444,.131),.911)
def shell():
    b=Batch('Shell • cast concrete',rooms,.004)
    b.box((0.,-18.321,-.089),(4.88,34.68,.125),k.inset)
    b.box((0,-18.26,3.791),(4.822,34.813,.218),k.dark)
    for j in range(27):
        y=-1.624-1.288*j
        for x,w in [(-1.716,1.313),(0.,2.106),(1.716,1.313)]:
            b.box((x,y,-.03),(w,1.281,.06),k.floor)
        for x in [-.821,.821]:b.box((x,y,.002),(.056,1.283,.002),k.border)
    for s in [-1,1]:
        x=s*2.329
        b.box((x,-18.272,1.802),(.153,34.894,3.693),k.wall)
        b.box((2.157*s,-18.321,.243),(.176,34.882,.493),k.dark)
        b.box((2.168*s,-18.314,3.184),(.156,34.892,.388),k.wall)
        for j in range(15):
            y=-1.934-j*2.241
            b.box((s*2.131,y,1.734),(.182,.074,3.459),k.dark)
    b.box((0.,-34.696,1.721),(4.687,.159,3.794),k.wall)
    b.box((0.,-34.55,1.201),(1.374,.123,2.433),k.locker)
    for x in [-.681,.681]:b.box((x,-34.44,1.202),(.061,.086,2.428),k.steel)
    b.box((0,-34.47,2.439),(1.416,.093,.067),k.dark)
    b.box((.48,-34.457,1.243),(.029,.043,.242),k.chrome)
    for s in [-1,1]:
        for i in range(6):
            for j in range(4):b.box((s*(.866+.279*j),-34.521,.752+i*.286),(.175,.079,.193),k.black)
    b.finish()
    b=Batch('Exposed tray • overhead ducting',rooms,.002)
    for x in [-1.781,-1.351,-.909,-.59,-.21,.289,.632,.913,1.376,1.828]:
        b.pole((x,-1.192,3.46),(x,-34.598,3.46),.047,.047,k.steel,10)
    for x in [-1.39,1.39]:
        b.box((x,-17.782,3.563),(.578,33.361,.221),k.locker)
        for z in [3.148,3.21,3.279]:
            b.pole((x*.72,-1.192,z),(x*.72,-34.598,z),.019,.021,k.steel,8)
    for i in range(37):
        y=-1.828-i*.885
        b.box((0,y,3.361),(4.612,.061,.109),k.dark)
        for x in [-1.725,-.755,.753,1.741]:
            b.box((x,y,3.319),(.021,.042,.462),k.steel)
        if i%4==0:b.box((0,y,3.117),(4.114,.061,.092),k.steel)
    b.finish()
    for j in range(17):
        y=U(-28,-4.21);x=C([1.871,-1.871])
        cable('Loop • overhead feeder',[(x,y,3.346),(x*.898,y-.57,3.131),(x*.754,y-.821,2.816),(x*.761,y-1.227,3.037),(x*.794,y-1.71,3.363)],.012,k.hose,rooms)
def locker(face,y,width,side,rank):
    sign=side;X=lambda depth:(face-depth)*sign
    b=Batch('Stack %02d • carcass'%rank,panels,.005)
    b.box((X(-.112),y,1.746),(.187,width-.015,2.594),k.locker)
    for a in [-1,1]:b.box((X(.027),y+a*(width*.5-.032),1.769),(.089,.036,2.567),k.steel)
    b.box((X(.023),y,1.773),(.025,width-.156,2.422),k.dark)
    for z in [.556,1.331,2.117,2.951]:
        b.box((X(.061),y,z),(.103,width-.118,.061),k.black)
    b.finish()
    if face<1.98:return
    b=Batch('Stack %02d • covers, shunts and ferrules'%rank,panels)
    high=side>0 and y>-22.6
    for j in range(8):
        z=.724+j*.286
        b.box((X(.04),y,z),(.048,width-.174,.199),k.locker)
        n=6 if high else 4
        for i in range(n):
            q=(i-(n-1)*.5)*((width-.33)/n)+y
            if R()<.032:continue
            b.box((X(.114),q,z),(.129,.153,.147),k.black)
            b.pole((X(.173),q,z),(X(.224),q,z),.048,.047,k.dark if j%3 else k.steel,10)
            b.pole((X(.224),q,z),(X(.231),q,z),.042,.043,k.black,8)
            if high:
                b.box((X(.244),q,z),(.031,.079,.017),k.hose,(U(-1.,1.),0.,0.))
                b.box((X(.084),q,z-.091),(.024,.107,.022),k.ivory if R()<.27 else k.dark)
                b.pole((X(.176),q+.059,z+.047),(X(.182),q+.059,z+.047),.006,.007,C([k.chrome,k.chrome,k.brass,k.amber]),6)
        if high and j%2==0:
            b.pole((X(.181),y-.836,z-.101),(X(.181),y+.836,z-.101),.013,.013,k.brass,8)
    for j in range(5):
        q=y-.844+.362*j
        for z in [.53,2.986]:b.box((X(.067),q,z),(.096,.184,.051),k.yellow if j%2==0 else k.steel)
    b.finish()
    if high:
        for j in range(4):
            z=1.239+.368*j
            q=y-.931
            cable('Side feeder • bonded copper',[(X(.084),q,2.873),(X(.281),q+.016*j,2.748),(X(.30),q+.019*j,z+.097),(X(.073),q+.17,z)],.011,k.hose,panels)
def notice(b,x,y,z,scale=1.):
    a=scale
    b.box((x,y,z),(.009,.452*a,.251*a),k.ivory)
    b.box((x-.006,y,z+.053*a),(.005,.428*a,.114*a),k.red)
    for j in range(6):
        u=y-.136*a+j*.053*a
        b.box((x-.012,u,z+.059*a),(.002,.021*a,.055*a),k.ivory)
        b.box((x-.012,u,z-.05*a),(.002,.032*a,.043*a),k.black)
    for j in range(4):
        b.box((x-.012,y-.021*a,z-.119*a-j*.012*a),(.002,.36*a,.005*a),k.dark)
def door(y):
    b=Batch('Interlock • rated door',panels,.0023)
    b.box((2.13,y,1.341),(.16,1.749,2.713),k.black)
    b.box((2.035,y,1.309),(.083,1.593,2.572),k.locker)
    for s in [-1,1]:
        b.box((1.947,y+.809*s,1.343),(.217,.078,2.694),k.steel)
        b.box((1.878,y+.894*s,1.393),(.347,.116,2.786),k.border)
    for z in [.239,1.586]:
        for i in range(13):b.box((1.982,y,z+.023*i),(.032,.596,.013),k.dark,(-.051,.042,0.))
    b.box((1.962,y-.623,1.124),(.061,.107,.319),k.steel)
    b.box((1.902,y-.623,1.124),(.063,.041,.253),k.black)
    b.box((1.878,y-.891,1.407),(.092,.116,.186),k.dark)
    b.box((1.817,y-.891,1.407),(.017,.076,.109),k.black)
    b.box((1.799,y-.893,1.45),(.009,.044,.011),k.blue)
    for y0 in [-.611,.611]:
        b.box((1.967,y+y0,.075),(.04,.376,.159),k.steel)
    notice(b,1.986,y,2.056,.86)
    b.box((1.968,y,2.702),(.463,1.871,.16),k.dark)
    b.box((1.74,y,2.725),(.257,.585,.061),k.black)
    b.box((1.683,y,2.691),(.127,.491,.031),k.fl)
    b.finish()
def inventory(y,x,scale=1.):
    b=Batch('Cases • pipe-end kits',panels,.0031)
    for level in [0,1]:
        for j in range(4-level):
            for u in range(3):
                px=x-.179*j+.032*level;py=y-.174*u-.023*level;z=.171+.346*level
                b.box((px,py,z),(.161,.162,.335),k.steel)
                b.box((px,py,z+.162),(.164,.167,.044),k.border)
                b.box((px,py,z-.118),(.168,.164,.031),k.dark)
                b.pole((px+.048,py,z+.175),(px+.048,py,z+.211),.031,.031,k.chrome)
                b.box((px-.084,py,z+.041),(.003,.075,.087),k.locker)
    b.finish()
def banks():
    for s in [-1,1]:
        for j in range(14):
            y=-3.239-j*2.29
            if j in [4,5,6,10] and s>0:continue
            locker(2.077,y,2.261,s,j+1+(14 if s<0 else 0))
    door(-13.79);door(-26.1)
    for y,width in [(-11.721,2.12),(-15.942,2.313)]:
        locker(2.063,y,width,1,52+round(y))
    # First-entrance service panel and read-through sign.
    b=Batch('Service shutter • front plane',panels,.0012)
    b.box((1.758,-6.624,1.53),(.079,2.061,2.919),k.dark)
    for i in range(82):b.box((1.713,-6.624,.311+.03*i),(.033,1.948,.013),k.locker)
    notice(b,1.687,-6.873,1.987,1.)
    b.finish()
    inventory(-14.69,1.696);inventory(-18.835,1.633);inventory(-23.362,1.661)
def light():
    b=Batch('Fluorescent banks • louvres',rooms,.0023)
    for j,y in enumerate([-3.041,-10.923,-14.371,-20.126,-25.833,-30.121,-33.021]):
        b.box((0,y,3.229),(1.327,.291,.104),k.black)
        for x in [-.567,.567]:b.box((x,y,3.296),(.047,.163,.249),k.steel)
        for s in [-1,1]:
            b.pole((-.613,y+.078*s,3.16),(.613,y+.078*s,3.16),.021,.021,k.fl,14)
        power=[21,17,67,7.3,44,5.2,32][j]
        lamp((0,y,3.142),(0,y-.165,.269),power,(.633,.827,.855),1.362,.238)
    b.finish()
    lamp((1.533,-13.83,2.533),(1.034,-14.866,.29),66,(.784,.912,.893),.959,.41)
    lamp((1.659,-12.314,2.793),(.023,-11.999,1.208),64,(.841,.948,.926),.672,1.026)
    lamp((1.342,-3.84,2.196),(-.16,-4.172,1.255),55.,(.995,.923,.854),.41,1.077,tag='Mask left shoulder')
    lamp((.667,-2.238,2.648),(-.016,-3.632,1.357),8.,(.427,.719,.919),.746,.669,tag='Chromatic return')
    lamp((-1.032,-9.451,2.551),(.073,-7.953,1.41),6.7,(.39,.711,.878),1.131,.223,tag='Reverse eyelight')
    lamp((-.43,-11.526,2.98),(.233,-10.985,1.636),42,(.716,.903,.937),.676,.4,tag='Upper edge')
    lamp((-1.136,-20.975,3.188),(.352,-22.681,.046),16,(.351,.593,.701),.484,.797)
    lamp((-.746,-11.98,2.52),(.261,-11.345,1.393),26.6,(.996,.926,.896),.416,.522,[(840,.02),(858,.031),(866,.191),(870,.739),(874,1.)],tag='Final shoulder key')
    lamp((.747,-11.915,2.132),(1.951,-13.41,1.731),43.2,(.798,.924,.867),1.33,1.16,tag='Door return')
    lamp((1.65,-26.098,2.644),(.923,-26.412,.214),37,(.794,.88,.914),.912,.268)
    lamp((.27,-28.231,2.998),(-.7,-33.927,1.178),21.,(.324,.632,.721),2.78,.584)
def grade(sc):
    sc.use_nodes=True
    t=sc.node_tree;t.nodes.clear()
    a=t.nodes.new('CompositorNodeRLayers');a.location=(-391,0)
    b=t.nodes.new('CompositorNodeMixRGB');b.blend_type='MULTIPLY';b.location=(-142,0);b.inputs[0].default_value=1.
    b.inputs[2].default_value=(.699,.861,.94,1.)
    c=t.nodes.new('CompositorNodeMixRGB');c.blend_type='ADD';c.location=(83,0);c.inputs[0].default_value=1.
    for f,v in [(840,(.0051,.0112,.0145)),(846,(.0023,.0046,.0058)),(851,(.0011,.0019,.0028)),(856,(.0012,.0018,.0029)),(864,(.0027,.0044,.0067)),(874,(.0022,.0038,.0047))]:
        c.inputs[2].default_value=(*v,1.)
        c.inputs[2].keyframe_insert('default_value',frame=f)
    output=t.nodes.new('CompositorNodeComposite');output.location=(342,0)
    t.links.new(a.outputs['Image'],b.inputs[1]);t.links.new(b.outputs[0],c.inputs[1]);t.links.new(c.outputs[0],output.inputs['Image'])
def build(sc,parent,cam):
    global k,rooms,panels,L
    rooms=col('A   /   Service spine',parent)
    panels=col('B   /   Switchboards',parent)
    L=col('C   /   Working fixtures',parent)
    seed.seed(114073);k=Kit();shell();banks();light()
    sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.118
    sc.view_settings.exposure=-.33
    sc.cycles.max_bounces=3;sc.cycles.samples=32;sc.cycles.adaptive_threshold=.028
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.352
    g=bpy.data.materials['S  /  Eye • pearl ceramic'].node_tree.nodes.get('Principled BSDF')
    if not g:g=next(n for n in bpy.data.materials['S  /  Eye • pearl ceramic'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    g.inputs['Emission Strength'].default_value=.018
    g=bpy.data.materials.get('S  /  Vermilion • back crest')
    if g:
        p=next(n for n in g.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value=(.043,.013,.013,1.)
    cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=14.
    for f,d in [(840,1.078),(846,1.143),(850,1.083),(853,.946),(859,.954),(865,.994),(874,1.021)]:
        cam.data.dof.focus_distance=d;cam.data.dof.keyframe_insert('focus_distance',frame=f)
    grade(sc)

