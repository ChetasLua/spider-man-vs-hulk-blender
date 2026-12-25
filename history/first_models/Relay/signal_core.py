"""The palm-size pressure beacon. Fabrication coordinates in mm; assembled in metres.
The local XY plane rests on the receiving surface. +Y is the T, +Z the display face.
"""
from pathlib import Path
import sys,math,bpy
sys.dont_write_bytecode=True
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent/'Gauntlet'))
import forge as g
from forge import V,X,Y,Z,Forge
NAME='BEACON   /   Contact module'
HANDLE='BEACON | CONTROL'
def metals():
    m=g.material
    return {
      'alloy':m('Beacon | dark brushed molybdenum',(.088,.105,.126),.833,.254,.84,.000004,11371.,.124),
      'iron':m('Beacon | smoky titanium',(.196,.217,.242),.95,.192,.61,.0000031,12413.,.177),
      'bright':m('Beacon | turned nickel',(.476,.548,.594),.949,.213,.42,.0000026,15933.,.157),
      'rubber':m('Beacon | gasket',(.0047,.0067,.0073),.069,.612,.511,.0000086,8193.),
      'recess':m('Beacon | dry carbon',(.0081,.0121,.0164),.4,.381,.38,.0000046,10153.),
      'lug':m('Beacon | anodized black',(.026,.032,.047),.817,.262,.764,.0000052,11368.,.167),
      'gold':m('Beacon | edge contact',(.56,.266,.06),.846,.221,.441,.0000032,11948.),
      'wire':m('Beacon | flex conduit',(.0091,.0141,.0171),.218,.257,.316,.0000031,12134.),
      'board':m('Beacon | ceramic substrate',(.015,.031,.029),.227,.396,.47,.000011,11081.,.068),
      'glass':m('Beacon | ferrite cap',(.011,.016,.025),.606,.136,.244,.0000021,14719.,.489)}
def shell(c,ctrl,m):
    g1=Forge();g2=Forge()
    def profile(q,coords,z,h,ma):
        q.profile([(x,y,z) for x,y in coords],Z,h,m[ma])
    pad=[(-8.4,-14.2),(-5.1,-17.7),(-1.7,-18.5),(1.7,-18.5),(5.1,-17.7),(8.4,-14.2),
         (9.8,-10.7),(9.8,10.91),(7.6,15.21),(4.7,17.38),(-4.7,17.38),(-7.6,15.21),(-9.8,10.91),(-9.8,-10.7)]
    profile(g1,pad,.503,.987,'rubber')
    profile(g1,[(x*1.01,y*1.033) for x,y in pad],1.177,.641,'iron')
    profile(g1,[(x*1.026,y*1.03) for x,y in pad],1.727,.381,'recess')
    profile(g1,pad,2.107,.387,'lug')
    # Chamfered side hoops have an open gallery between the outer rail and the contact bus.
    for s in [-1,1]:
        coords=[(6.61,-15.76),(8.81,-14.14),(13.27,-11.39),(13.63,-9.92),(13.63,8.52),
           (13.17,9.65),(9.17,14.19),(7.131,14.19),(8.74,10.751),(11.99,8.061),
           (11.99,-9.82),(8.93,-12.1),(6.27,-12.83)]
        profile(g2,[(x*s,y) for x,y in coords],2.414,1.538,'alloy')
        g2.box((s*13.39,-.957,3.159),(.267,15.01,.141),m['iron'])
        g2.box((s*12.11,-.911,3.141),(.203,14.721,.128),m['bright'])
        g2.box((s*8.461,1.691,2.91),(1.763,14.97,1.617),m['recess'])
        g2.pin((s*7.971,-6.39,3.719),(s*7.971,10.12,3.719),.673,m['gold'] if s==1 else m['lug'],24)
        for y in (-4.946,3.842,9.317):
            g2.disk((s*7.971,y,3.721),Y,1.176,.848,m['iron'],20)
        for y in (-9.286,7.617):
            p=(s*12.786,y,3.168)
            g2.disk(p,Z,.092,.758,m['lug'],24)
            g2.bolt((s*12.786,y,3.19),Z,.571,.206,m['iron'],m['recess'])
    g1.bake('01 | Contact shoe • graphite stack',c,ctrl,.173,3)
    g2.bake('02 | Side galleries • sliding rails',c,ctrl,.081,3)
    # Independent real retention tongues under the pad.
    for s in [-1,1]:
        unit=Forge()
        unit.box((8.887*s,-1.729,1.026),(1.51,8.142,.789),m['iron'])
        for y in (-4.54,-2.59,-.62,1.34):
            unit.box((9.658*s,y,.915),(.953,.873,.517),m['bright'])
        t=unit.bake('03 | Retracting lug '+('L' if s<0 else 'R'),c,ctrl,.087,3)
        g.drive(t,'location',0,ctrl,'%.6f * press'%(.001299*s),['press'])
def electronics(c,ctrl,m):
    q=Forge()
    q.box((0,-1.77,2.467),(14.193,20.817,.476),m['board'])
    q.box((0,-10.17,2.981),(7.216,5.458,.736),m['recess'])
    q.box((0,-10.17,3.402),(4.767,4.409,.23),m['glass'])
    q.box((0,-10.17,3.541),(3.311,3.112,.103),m['lug'])
    for s in [-1,1]:
        for y in [-11.9,-11.28,-10.66,-10.04,-9.42,-8.8,-8.18]:
            q.box((s*3.63,y,3.314),(.957,.167,.151),m['gold'] if y==-10.04 else m['iron'])
        for y in [-10.81,-9.177]:
            q.box((s*5.23,y,3.001),(1.378,1.131,.507),m['iron'])
            q.box((s*5.23,y,3.239),(.973,1.158,.198),m['lug'])
        for i in range(7):
            q.box((s*5.392,-6.2+i*1.384,2.897),(1.192,.867,.311),m['lug'])
            q.box((s*5.892,-6.2+i*1.384,3.027),(.263,.719,.204),m['gold'])
        q.box((s*5.711,-2.09,3.187),(.331,7.432,.187),m['wire'])
    q.bake('04 | Exposed die and bus traces',c,ctrl,.049,2)
    loom=Forge()
    for j in range(9):
        x=(j-4)*.577
        points=[]
        for k in range(14):
            t=k/13.
            points.append((x*(.751+.413*t),-7.181+10.23*t,3.421+1.711*math.sin(2.012*t)+.029*j))
        for a,b in zip(points,points[1:]):loom.pin(a,b,.247,m['wire'] if j%5 else m['lug'],9)
    loom.bake('05 | Nine insulated feeders',c,ctrl,0.,recalc=False)
def keeper(c,ctrl,m):
    q=Forge()
    # Split lower retaining ring. An angular outline transitions into a machined circular eye.
    N=69;rows=[]
    for i in range(N):
        a=math.radians(108.+324.*i/(N-1))
        rx,ry=math.cos(a),math.sin(a)
        lo=6.19
        hi=min(10.58,9.62/(.93*abs(rx)+.07),9.292/(.87*abs(ry)+.13),12.6/(abs(rx)+abs(ry)+.003))
        if ry>.327:hi-=1.489*ry
        if i<6 or i>=N-6:hi-=.857*(1-min(i,N-i-1)/6.)
        rows.extend([(rx*lo,-9.677+ry*lo,2.39),(rx*hi,-9.677+ry*hi,2.39),(rx*hi,-9.677+ry*hi,4.728),(rx*lo,-9.677+ry*lo,4.728)])
    faces=[]
    for i in range(N-1):
        for k in range(4):faces.append((4*i+k,4*(i+1)+k,4*(i+1)+(k+1)%4,4*i+(k+1)%4))
    faces.extend([(3,2,1,0),tuple(range(4*(N-1),4*N))])
    q.put(rows,faces,m['bright'],set(4*i+k for i in range(N-1) for k in (1,3)))
    q.bake('06 | Split ferrule • open collar',c,ctrl,.287,4)
    h=Forge()
    for s in [-1,1]:
        for x,y in [(7.981,-11.609),(4.137,-16.48)]:
            p=(s*x,y,4.743)
            h.disk(p,Z,.119,1.483,m['recess'],32)
            h.loop((s*x,y,4.849),Z,.193,.926,1.394,m['iron'],34)
            h.bolt((s*x,y,4.766),Z,.979,.349,m['alloy'],m['recess'])
            h.loop((s*x,y,5.094),Z,.071,.771,.912,m['bright'],24)
        p=(s*8.496,11.964,3.826)
        h.pin((s*8.496,11.964,2.103),(s*8.496,11.964,5.263),1.777,m['iron'],32,r2=1.53)
        h.loop((s*8.496,11.964,5.326),Z,.205,.927,1.463,m['bright'],33)
        h.bolt((s*8.496,11.964,5.233),Z,.98,.352,m['alloy'],m['recess'])
    h.bake('07 | Six stop bolts • countersunk',c,ctrl,.041,3)

def display(c,ctrl,m):
    base=Forge()
    cap=[(-8.21,8.611),(-8.81,11.217),(-6.188,16.53),(-4.71,17.87),(-1.711,18.731),(1.833,18.731),
      (4.28,18.013),(6.693,16.381),(8.671,11.215),(8.19,8.611)]
    base.profile([(x,y,3.34) for x,y in cap],Z,1.827,m['iron'])
    base.box((0,9.417,4.639),(9.517,14.2,2.848),m['recess'])
    for i in range(17):
        for s in [-1,1]:base.box((s*4.647,2.857+i*.462,4.527),(.697,.167,2.173),m['lug'])
    base.bake('08 | Live cell • spring cradle',c,ctrl,.156,3)
    push=g.empty('Switch | Travel',c,ctrl,size=2.37)
    g.drive(push,'location',2,ctrl,'-0.000851*press',['press'])
    outer=[(-4.9,1.623),(4.9,1.623),(4.9,8.811),(6.652,8.811),(6.652,15.541),
        (4.282,16.482),(1.617,16.771),(-1.617,16.771),(-4.284,16.482),(-6.651,15.541),(-6.651,8.811),(-4.9,8.811)]
    def T(pad):
        return [(-3.191-pad,2.764-pad),(3.191+pad,2.764-pad),(3.191+pad,10.16-pad),(5.406+pad,10.16-pad),
           (5.406+pad,13.471+pad),(-5.406-pad,13.471+pad),(-5.406-pad,10.16-pad),(-3.191-pad,10.16-pad)]
    q=Forge()
    q.profile([(x,y,6.26) for x,y in outer],Z,1.189,m['alloy'])
    q.profile([(x,y,6.897) for x,y in T(.583)],Z,.198,m['bright'])
    q.profile([(x,y,7.021) for x,y in T(.321)],Z,.172,m['recess'])
    for s in [-1,1]:
        for x,y in [(3.992,2.596),(4.504,14.93)]:
            q.disk((s*x,y,6.911),Z,.21,.731,m['recess'],21)
            q.bolt((s*x,y,7.012),Z,.527,.131,m['iron'],m['recess'])
        for j in range(7):
            q.box((s*4.176,5.71+j*.462,6.89),(.873,.159,.121),m['bright'])
    q.bake('09 | T bezel • knurl and microbolts',c,push,.065,3)
    def LED(name,brightness):
        lamp=g.material('Beacon | '+name,(.149,.067,.01),.137,.225,coating=.57,glow=((1.,.383,.023),1.))
        bs=lamp.node_tree.nodes.get('Principled BSDF')
        # Amber to alert red, with a small red-biased bleed in the idle glass.
        g.drive(bs.inputs['Emission Color'],'default_value',1,ctrl,'.352-.3485*failure',['failure'])
        g.drive(bs.inputs['Emission Color'],'default_value',2,ctrl,'.013+.0031*failure',['failure'])
        g.emit_driver(lamp,ctrl,'%.3f * level * (1.0-0.519*failure)'%brightness,['level','failure'])
        if hasattr(lamp.cycles,'emission_sampling'):lamp.cycles.emission_sampling='NONE'
        return lamp
    cover=LED('ruby guide',2.71)
    strip=LED('hot cathode',8.991)
    active=Forge()
    active.profile([(x,y,7.221) for x,y in T(.0)],Z,.337,cover)
    for j in range(36):
        y=2.966+j*.291
        w=10.277 if y>10.261 else 5.816
        active.box((0,y,7.408),(w,.18,.056),strip)
    active.bake('10 | Backlit T • 36 channels',c,push,.025,2)
    o=g.point('Signal | Local spill',c,(0.,.0087,.0096),.001,.00313,(1.,.257,.021),push)
    g.drive(o.data,'energy',None,ctrl,'0.001163*level',['level'])
    g.drive(o.data,'color',1,ctrl,'.257-.252*failure',['failure'])
def build(sc):
    c=g.col(NAME,sc.collection)
    ctrl=g.empty(HANDLE,c,size=17.6,display='ARROWS')
    ctrl['Mount']='+Y to illuminated tip; +Z display normal. Bottom at local z=0.'
    for key,value,desc in [('level',1.,'Signal luminance'),('failure',0.,'Amber to warning red'),('press',0.,'Switch travel with latch extension')]:
        g.prop(ctrl,key,value,0.,1.,desc)
    m=metals();shell(c,ctrl,m);electronics(c,ctrl,m);keeper(c,ctrl,m);display(c,ctrl,m)
    return ctrl
def append(sc,source=HOME/'Beacon.blend'):
    with bpy.data.libraries.load(str(source),link=False) as (a,b):
        assert NAME in a.collections;b.collections=[NAME]
    c=b.collections[0];sc.collection.children.link(c)
    return c.all_objects[HANDLE]
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene;sc.name='BEACON   /   Inspection';sc.frame_start=1;sc.frame_end=1;sc.frame_set(1)
    g.setup(sc,(3840,2160),14,False,-.483,False)
    sc.render.threads=2
    ctrl=build(sc)
    c=g.col('Inspection | Photometric bench',sc.collection)
    cam=g.camera('Inspection | Macro',c,(.0134,-.05771,.0997),(0,0,.0034),52.)
    sc.camera=cam;cam.data.clip_start=.002;cam.data.display_size=.009
    g.world(sc,(.072,.093,.113),.467)
    for tag,p,e,w,rgb in [
        ('Key',(-.084,-.047,.077),.28,.066,(.777,.892,1.)),
        ('Edge',(.061,.023,.036),.293,.044,(1.,.674,.41)),
        ('Top',(.012,.131,.027),.57,.067,(.89,.969,1.)),
        ('Return',(-.002,.011,.103),.046,.113,(.65,.798,1.))]:
        g.area('Bench | '+tag,c,p,(0.,0.,.002),e,w,rgb,w*.469)
    sc.render.filepath='//proof/Beacon_'
    sc['Guide']='Append collection '+NAME+'; place '+HANDLE+' at the contact point. T +Y; face +Z. Use level, failure and press.'
    bpy.context.view_layer.objects.active=ctrl;ctrl.select_set(True)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True
            v.region_3d.view_camera_zoom=9.
    bpy.ops.wm.save_as_mainfile(filepath=str(HOME/'Beacon.blend'),compress=True)
