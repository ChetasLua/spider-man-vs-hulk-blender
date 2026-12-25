"""The Wrap / nine linked lens, cast and wire performances. All transformations
are baked onto Blender Actions. The reference is never loaded by this module.
"""
from math import sin,cos,pi,radians,atan2
import bpy
from mathutils import Matrix,Vector,Quaternion
from movement import V,X,Y,Z,R,rail,ease,beat,Tracks,Camera,find_cast,unit,planar
from air import axis_frame,focus
from bound import facial_landmarks
import atrium as A
from lighting import area
from random import Random

def expose(ob,first,last):
    for f,off in ((first-1,True),(first,False),(last,False),(last+1,True)):
        ob.hide_render=ob.hide_viewport=off
        for prop in ('hide_render','hide_viewport'):ob.keyframe_insert(prop,frame=f)
    A.constant(ob)
def subject(s,c,uv,depth,phi,az,front,bend,reach,target=None):
    q=c.q;dest=c.p+q@V((uv[0]-240+480*c.sx)*depth*c.width/(c.l*480),
                          (100.5-uv[1]+480*c.sy)*depth*c.width/(c.l*480),-depth)
    base=q@axis_frame(V(cos(radians(phi)),sin(radians(phi)),front),Z)@Quaternion(Z,radians(az))
    chest=base@R(-13.,bend*.36,4.)
    s.body(dest,base@R(10.,-bend,-9.),chest,chest@R(6.+15*sin(.129*s.f),12.,-8.))
    # The leading hand remains usable for a live wire, with shoulder limited to real reach.
    view=q@V(-1.,.17,.031)
    hand=s.at('UpperArm.R')
    towards=unit(target-hand) if target is not None else unit(view+q@V(.03,.34*reach,.414))
    s.ik(-1,False,hand+towards*(.422+.165*reach),hand+q@V(-.31,-.38,.213),rebuild=True)
    s.wrist(-1,towards,chest@X)
    s.fingers(-1,(.05,.92,.838,.06,.22),11.)
    root=s.at('UpperArm.L')
    drag=q@V(.29+.14*reach,.382*sin(s.f*.167),-.241)
    s.ik(1,False,root+drag,root+q@V(.25,-.41,-.1),rebuild=True)
    s.wrist(1,drag,chest@X);s.fingers(1,(.14,.24,.294,.26,.27),9.)
    for sd in (-1,1):
        knee=V(sd*.293,-.68,-.34+.37*sd*sin(s.f*.104))
        lift=.32*sd*sin(s.f*.104)
        ank=V(sd*.347,-.216+sd*.221,-.576+.81*lift)
        s.ik(sd,True,dest+base@ank,dest+base@knee,rebuild=True)
        s.rotate('Foot'+('.L' if sd>0 else '.R'),base@R(sd*18.,34.-sd*14.,4.))
    return base

def race(s,c,f,k,h):
    if k==29:
        u,v,d,phi=rail(f,[(1601,180,196,2.48,57),(1605,201,154,1.899,62),(1609,412,187,.913,64),(1612,690,132,1.011,34),(1616,732,53,1.46,32)])
        # Tilt down to the southwest skyline. Clear the wall.
        q=V(-.52,-.84,-.211).to_track_quat('-Z','Y')@Quaternion(Z,radians(8.6))
        c.write(V(.026,-9.02,.017),q,26.);focus(c,d,10.9)
        subject(s,c,(u,v),d,phi,17,.381,35.,.07)
        shoulder=s.at('UpperArm.R');s.ik(-1,False,shoulder+q@V(-.432,-.154,.147),shoulder+q@V(-.169,.046,-.19),1.-ease(f,1601,1606),rebuild=True)
    elif k==30:
        # Show the initial undisturbed office before exploding in past the lintel.
        p=V(.0,8.21,1.86)
        arc=ease(f,1631,1653);hs=beat(f,1630,1637,1644,1653)
        q=V(.037+.783*arc,-1.,.017-.093*hs).to_track_quat('-Z','Y')@Quaternion(Z,radians(-1.1-3.4*hs))
        c.write(p,q,23.+6.4*hs)
        u,v,d,ph=rail(f,[(1617,199,104,11.6,114),(1625,202,117,8.94,135),(1630,221,112,6.673,86),(1634,285,93,3.983,145),(1639,538,102,3.855,227),(1643,274,101,6.73,275),(1648,158,117,9.009,49),(1659,115,135,17.11,44),(1660,111,141,19.6,38)])
        focus(c,min(d,8.),8.)
        base=subject(s,c,(u,v),d,ph,151-163*hs,.114,22.,.975)
        rr=s.at('UpperArm.R')
        s.ik(-1,False,rr+q@V(-.449,.391,.031),rr+q@V(.041,.56,-.07),hs,rebuild=True)
        s.ik(1,True,s.at('Pelvis')+q@V(.817,.336,.156),s.at('Pelvis')+q@V(.283,.49,.033),hs,rebuild=True)
        s.ik(-1,True,s.at('Pelvis')+q@V(.518,-.614,-.174),s.at('Pelvis')+q@V(.436,-.278,.183),hs,rebuild=True)
    elif k==31:
        # Whip around a limestone corner. From the far side the giant is outside the frustum.
        t=ease(f,1670,1688)
        u,v,d,ph=rail(f,[(1661,479,108,7.71,110),(1667,317,91,7.204,141),(1674,201,29,5.2,222),(1679,41,-36,4.973,287),(1683,123,1,5.701,370),(1689,175,62,7.818,405),(1695,241,71,7.211,443)])
        a=V(-6.61,-1.18,4.52).lerp(V(7.91,-4.41,1.02),t)
        qa=V(.989,-.167,-.379).to_track_quat('-Z','Y')@Quaternion(Z,radians(4))
        qb=V(-.923,.473,.109).to_track_quat('-Z','Y')@Quaternion(Z,radians(9))
        q=qa.slerp(qb,t)
        if (q@(-Z)).y<0 and .076<t<.94:
            # Avoid the long way round; be sure to see the limestone in the middle of the whip.
            theta=radians(-12.+164*t)
            q=V(cos(theta),sin(theta),-.379+.51*t).to_track_quat('-Z','Y')@Quaternion(Z,radians(4+6*t))
        c.write(a,q,30.3+5*t);focus(c,d,13.)
        subject(s,c,(u,v),d,ph,-66.+213*t,.06,24.,1.,h.at('Chest'))
        cap=ease(f,1674,1681)*(1.-ease(f,1683,1689))
        if s.at('Pelvis').y>-.517:s.move(V(0.,-.517-s.at('Pelvis').y,1.1*cap))
        if f<=1673:
            pt=s.at('UpperArm.L')
            s.ik(1,False,pt+q@V(-.22,.514,-.086),pt+q@V(-.1,.383,.201),rebuild=True)
            root=s.at('Pelvis')
            s.ik(1,True,root+q@V(.764,-.438,.04),root+q@V(.594,-.041,.125),rebuild=True)
    elif k==36:
        t=(f-1845)/28.
        c.write(V(-2.187,8.35,1.63),V(.23,-1.,.046).to_track_quat('-Z','Y')@Quaternion(Z,radians(-3.9)),34.5)
        u,v,d=rail(f,[(1845,1034,91,4.87),(1854,706,74,3.81),(1858,359,97,2.35),(1860,215,97,2.255),(1864,-195,116,2.66),(1873,-951,107,7.25)])
        focus(c,d,11.);q=c.q
        subject(s,c,(u,v),d,164.+18*t,135.,.08,7.,1.)
        root=s.at('Pelvis')
        s.ik(-1,True,root+q@V(.734,-.382,-.094),root+q@V(.361,-.449,-.176),rebuild=True)
        s.ik(1,True,root+q@V(.632,.083,-.27),root+q@V(.465,-.28,.072),rebuild=True)
        rr=s.at('UpperArm.R');s.ik(-1,False,rr+q@V(-.491,-.245,.09),rr+q@V(-.37,-.135,.32),rebuild=True)
    elif k==37:
        t=ease(f,1874,1894)
        u,v,d,ph=rail(f,[(1874,120,194,8.,105),(1878,109,165,6.67,133),(1882,146,139,4.571,72),(1887,109,151,3.441,151),(1894,127,71,2.707,203)])
        aim=h.at('Chest')
        c.aim(aim,V(.128,.96,.326+.116*t),8.94+1.664*t,30.9,563.,143.-44*t,-5.56+3*t);focus(c,d,14.)
        subject(s,c,(u,v),d,ph,164.,.058,49.,1.,aim)
        hand=s.at('UpperArm.R')
        s.ik(-1,False,hand+unit(aim-hand)*.596,hand+c.q@V(.255,-.361,-.255),rebuild=True)
        s.wrist(-1,unit(aim-hand),c.q@Y)
        load=beat(f,1876,1882,1885,1890)
        hip=s.at('Pelvis')
        for side in (-1,1):
            s.ik(side,True,hip+c.q@V(.254+.095*side,-.381+.04*side,-.042+.267*side),hip+c.q@V(.584,.13*side,.251*side),load,rebuild=True)
            s.rotate('Foot'+('.L' if side>0 else '.R'),c.q@axis_frame(V(.43,.91,-.36),V(-.7,-.45,.6)),load)
    s.write()

def against_wall(f,k,c,h,rec):
    pts=facial_landmarks(h,f)
    if k==32:
        w=ease(f,1699,1709)
        target=V(1.467,-.481,1.745).lerp(pts['eye.R'],.39+.465*w)
        c.aim(target,V(-1.,.009,.016),2.11-.37*w,41.8,587+52*w,108.+13*w,1.73-2.5*w)
        focus(c,(c.p-pts['eye.R']).length,12.)
    elif k==34:
        c.aim(h.at('Chest'),V(.031,1.,-.024),9.12,37.9,483.,163.,1.64);focus(c,9.29,12.)
    elif k==35:
        t=ease(f,1818,1831)
        target=V(1.561,-.503,1.81).lerp(pts['eye.R'],.62+.29*t)
        c.aim(target,V(-1.,.032,.013),1.222-.066*t,44.6+13.2*t,546.+18*t,94.-10*t,3.21-4.38*t)
        focus(c,(c.p-pts['eye.R']).length,15.3)
    if f in (1697,1702,1714,1806,1820,1838,1882):
        rec['witness'][str(f)]={nm:([round(x,4) for x in c.uv(v)] if c.uv(v) is not None else None) for nm,v in pts.items() if nm in ('eye.R','mouth','head')}
    return pts
def die(s,camera):
    # Diegetic digital display is actual shallow extruded luminous type
    # with separate registration marks, not a movie or compositor overlay.
    for o in list(s.objects):
        if o.name.startswith('Die    /') and o.parent==camera:bpy.data.objects.remove(o,do_unlink=True)
    glow=A.mat('Amber ink','ff6e17',.51,.08,em=2.41)
    dim=A.mat('Index line','b96b31',.73,.13,em=.411)
    black=A.mat('Filter rim','0e1a26',.468,.31)
    def word(content,pos,size,m,lo,hi):
        d=bpy.data.curves.new('Digital  /  '+content,type='FONT')
        d.body=content;d.align_x='CENTER';d.align_y='CENTER';d.size=size;d.space_character=1.074;d.extrude=.00007
        o=bpy.data.objects.new(d.name,d);d.materials.append(m);s.collection.objects.link(o)
        o.parent=camera;o.location=pos;expose(o,lo,hi)
        o.visible_shadow=o.visible_glossy=o.visible_diffuse=False
    word('DETONATION  /  T',(-.057,.113,-.701),.0122,glow,1719,1790)
    for f in range(1719,1791,3):
        remaining=(1790-f)*100//24
        word('00 : %02d : %02d'%(remaining//100,remaining%100),(0.,.079,-.701),.0355,glow,f,min(1790,f+2))
    for side in (-1,1):
        word('OPTICAL  /  SCAN' if side==1 else 'POWER  04',(.514*side,.217,-.699),.0121,black,1719,1790)
        word('LOCK  /  C10' if side==1 else '0.417',(.534*side,-.199,-.699),.0096,black,1719,1790)
    b=A.Batch(s.collection,'Readout  /  rangefinder')
    for sd in (-1.,1.):
        b.box((sd*.116,.079,-.696),(.0016,.053,.002),'Index line')
        b.box((sd*.111,.058,-.696),(.013,.0016,.002),'Index line')
        for ss in (-1,1):
            for i in range(9):b.box((.531*sd,.19*ss-.006*i*ss,-.696),(.064-.005*(i%3),.0016,.0015),'Filter rim')
            b.box((sd*.58,.205*ss,-.697),(.0018,.061,.001),'Filter rim')
            b.box((sd*.547,.231*ss,-.697),(.068,.0018,.001),'Filter rim')
        for i in range(30):
            y=i*.004-.048;b.box((sd*.598,y,-.697),(.012 if i%6 else .025,.001,.002),'Filter rim')
    d=b.finish();d.parent=camera;expose(d,1719,1790);d.visible_shadow=False
def gloves(s,c,f):
    x,y=rail(f,[(1719,.54,3.18),(1726,.89,3.9),(1733,1.02,4.67),(1741,1.417,5.623),
                (1754,1.23,6.233),(1762,.62,5.78),(1773,.31,4.18),(1790,-.26,.977)])
    phi,yaw,tilt=rail(f,[(1719,-58,-51,13),(1724,61,36,-11),(1737,179,101,23),(1745,237,-67,36),
                          (1753,328,11,-4),(1760,382,61,-13),(1774,500,4,-1),(1790,761,-43,37)])
    q=V(sin(radians(yaw)),-cos(radians(yaw)),sin(radians(tilt))).to_track_quat('-Z','Y')@Quaternion(Z,radians(phi))
    p=V(x,y,2.61+.587*sin(.167*f))
    c.write(p,q,18.4);focus(c,2.,24.)
    # Body rides the sensor and the forearms move through the near volume.
    G=q@axis_frame(Y,-Z)
    s.body(p+q@V(-.083,-.42,.327),G,G,G)
    for side in (-1,1):
        wx,wy,d=rail(f,[(1719,.748,.059,.285),(1723,.316,.228,.187),(1730,.562,-.25,.29),
              (1739,.181,-.118,.198),(1744,.63,-.122,.313),(1753,.42,-.291,.531),
              (1763,.257,-.241,.363),(1776,.105,.038,.156),(1781,.289,-.316,.29),(1790,.6,-.413,.34)])
        if side==1:
            wx,wy,d=-wx-.336,wy+.076*cos(.3*f),d*.73
        tgt=p+q@V(wx,wy,-d)
        s.ik(side,False,tgt,p+q@V(side*-.412,-.568,.041),rebuild=True)
        s.wrist(side,q@V(.36*side,.418,-.782),q@Z)
        s.fingers(side,(.047,.106,.241,.318,.177),14.)
    s.write()

def interior(scene,r):
    # Additional wall thickness, dressed threshold and cross-glazing. The geometry
    # exists only in its own physical set, never camera-parented.
    rr=Random(68);u=rr.uniform
    for tag,col,rough,metal in [('Charcoal','182431',.63,.3),('Steel','556268',.329,.69),('Cornice','56636d',.88,.015),
        ('Floor','3c494f',.33,.04),('Crown','212325',.32,.11),('Case','102031',.41,.21),('Leaf','31483c',.71,.01)]:
        A.mat(tag,col,rough,metal)
    A.mat('Lamp glass','efbd7e',.32,.36,em=4.6)
    A.mat('City glass','d4ecf7',.521,.13,em=1.674)
    A.mat('Display','33678a',.413,.126,em=.38)
    for k,spans in [(30,(1617,1660)),(33,(1719,1790)),(36,(1845,1873))]:
        ob=next((o for o in scene.objects if o.instance_collection and o.name.strip().startswith('Interior ') and o.name.strip().endswith(str(k))),None)
        if ob is None:continue
        col=ob.instance_collection
        b=A.Batch(col,'Deep mullions  /  black line  %s'%k)
        if k==33:
            for i in (-1,0,1):
                b.box((1.63*i,-.26,1.945),(1.556,.14,3.269),'City glass')
                for n in range(6):b.box((1.63*i,.067,.376+n*.571),(1.665,.201,.042),'Charcoal')
        for j in range(-6,7):
            x=j*1.64
            b.box((x,.183,1.958),(.379,.323,4.03),'Cornice')
            for sd in [-1,1]:
                b.box((x+.281*sd,.225,1.958),(.189,.343,4.03),'Crown')
                b.box((x+.214*sd,.418,1.958),(.047,.064,4.03),'Steel')
            b.box((x+.82,.116,3.65),(1.392,.428,.69),'Charcoal')
            b.box((x+.82,.182,.276),(1.424,.365,.364),'Crown')
        for x in [-5.355,-2.628,2.778,5.451]:
            for y in [1.79,4.427]:
                if abs(x)>3 or y>2. or k==36:
                    b.box((x,y,2.047),(.393,.716,4.117),'Crown')
                    for t in range(9):b.box((x-.209+.051*t,y+.377,2.047),(.0285,.096,4.117),'Cornice')
                    b.box((x,y+.426,2.136),(.172,.166,.447),'Lamp glass')
                    b.box((x,y+.423,.19),(.56,.151,.283),'Charcoal')
            b.box((x,2.91,.732),(1.713,1.039,.074),'Crown')
            for side in (-1,1):
                b.box((x+.547*side,2.91,.372),(.059,.824,.721),'Charcoal')
                b.box((x+.396*side,2.776,1.205),(.726,.061,.497),'Case')
                b.box((x+.396*side,2.813,1.205),(.699,.014,.469),'Display')
                b.box((x+.396*side,2.731,1.),(.046,.049,.48),'Steel')
        for i in range(40):
            b.box((4.63,5.134,1.12+i*.066),(2.938,.092,.035),'Charcoal',(.214,0.,0.))
        for j in range(6):
            b.box((0.,j*.92+.7,3.971),(12.,.146,.153),'Cornice')
            b.box((0.,j*.92+.603,3.89),(12.,.075,.059),'Charcoal')
        for x,y in [(3.69,4.4),(-3.78,5.62),(1.93,1.127)]:
            b.rod((x,y,.039),(x,y,.59),.194,'Charcoal',16,.247)
            for h in range(64):
                theta=u(0,2*pi);a=u(.048,.49)
                e=(x+a*cos(theta),y+a*sin(theta),u(1.067,2.319)-a)
                b.rod((x,y,.471),e,.006,'Leaf',5)
                b.round(e,(.087,.054,.112),'Leaf',7,4)
        b.finish()
        r['offices'].append(k)

def filament(scene,bank,key,frames,lo,hi,material,start,end,width,amount=2):
    for i in range(amount):
        cu=bpy.data.curves.new('Lines   /   '+key,'CURVE');cu.dimensions='3D';cu.bevel_depth=width*(1-.213*i)
        cu.bevel_resolution=1;cu.materials.append(material)
        spl=cu.splines.new('POLY');spl.points.add(10)
        for k,point in enumerate(spl.points):
            t=k/10.;phase=i*2.094+t*5.727
            for f in range(lo,hi+1):
                src=frames[f][start] if isinstance(start,str) else start
                dst=frames[f][end] if isinstance(end,str) else end
                wiggle=sin(t*pi)*(.004+.004*sin(f*.541+phase))
                p=src.lerp(dst,t)+V(.011*cos(phase),-.016+.009*sin(phase),-.023+.008*cos(2*phase))*sin(pi*t)
                p.y-=wiggle
                p.z+=.007*sin(phase+f*.114)*i
                if start=='face' and f in range(1696,1719):p.x+=.097*sin(t*pi)
                bank(cu).push(point.path_from_id('co'),f,(*p,1.),tuple(point.co))
        ob=bpy.data.objects.new(cu.name,cu);scene.collection.objects.link(ob)
        expose(ob,lo,hi)
def net(s,bank,frames,r):
    silk=A.mat('Silk  /  return','a7bac1',.321,.21,em=.355)
    count=0
    for a,b in [(1661,1695),(1791,1816),(1874,1894)]:
        for k,attach in enumerate(['cap','palm.R','chest']):
            filament(s,bank,'Braid %d'%k,frames,a,b,silk,'S',attach,.00321+k*.00028,2)
            count+=2
    for a,b in [(1696,1718),(1791,1844),(1874,1894)]:
        for sd in [-1,1]:
            for k,(attach,dest,sz) in enumerate([
                ('face',(1.38+sd*4.02,-.236,2.78),.00221),
                ('palm.R' if sd==1 else 'palm.L',(1.38+sd*5.4,-.224,-.3),.0028),
                ('chest',(1.1+sd*5.764,-.23,2.566),.00282),
                ('back',(1.21+sd*6.732,-.216,.263),.00258),
                ('upper',(1.4+sd*4.71,-.198,1.774),.00244)]):
                filament(s,bank,'Restraint %d'%k,frames,a,b,silk,attach,V(*dest),sz,2)
                count+=2
    # Light-catching arcs on the back run between actual deformed shoulder marks.
    for a,b in [(1696,1718),(1791,1844),(1874,1894)]:
        for src,dst in [('right','left'),('right','back'),('upper','left'),('rear','right')]:
            filament(s,bank,'Stitch',frames,a,b,silk,src,dst,.003,2);count+=2
    for a,b in [(1696,1718),(1817,1844)]:
        filament(s,bank,'Scapula guard',frames,a,b,silk,V(1.233,-1.754,2.141),'back',.0031,2);count+=2
        filament(s,bank,'Temple',frames,a,b,silk,'face',V(1.833,-.899,1.586),.00217,2);count+=2
        filament(s,bank,'Brow snare',frames,a,b,silk,'ear','brow',.00251,3);count+=3
        filament(s,bank,'Brow lead',frames,a,b,silk,'brow',V(1.68,-.072,2.164),.00243,2);count+=2
    for index in range(8):
        j=index%3
        filament(s,bank,'Whip through glass',frames,1845,1873,silk,V(-4.711,2.747,1.004+.185*index),
                 V(4.81,1.088,2.473-.457*j),.00226,2);count+=2
    r['filaments']=count

def apply(scene,ctx):
    if ctx['take']!='Lattice':return {}
    r={'witness':{},'actors':[],'preserved':[],'offices':[]}
    marks=sorted([(int(m.frame),m.camera,int(m.camera.name[:2])) for m in scene.timeline_markers if m.camera],key=lambda a:a[0])
    banks={};frames={}
    def bank(k):
        if k not in banks:banks[k]=Tracks(k,1601,1894,{a[0] for a in marks})
        return banks[k]
    for o in scene.objects:
        if o.type!='EMPTY' or not o.instance_collection:continue
        if o.name.strip().startswith(('Arrest','Lariat','Tension','Climb','Level')):
            o.animation_data_clear();o.hide_render=o.hide_viewport=True
    # Give S34 the start of the red streak, then clear the view of the knot.
    cast=find_cast(scene,bank,r)
    for f in range(1601,1895):
        _,ob,k=next((m for m in reversed(marks) if m[0]<=f),marks[0])
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable:raise RuntimeError(('bad camera',ob.name))
        sp=cast[0].pose(f);h=cast[1].pose(f)
        pts=against_wall(f,k,c,h,r)
        if k in (29,30,31,36,37):race(sp,c,f,k,h)
        elif k==33:gloves(sp,c,f)
        elif k==34:
            launch=ease(f,1790,1796)
            sp.move(V(6.57+4.*launch,-2.56,1.49)-sp.at('Pelvis'));sp.write()
        chest=h.at('Chest');A1=h.at('UpperArm.R');A2=h.at('UpperArm.L')
        pts.update({'face':pts['ear.R'].lerp(pts['cap'],.54)+V(.114,.013,-.028),
             'brow':pts['eye.R']+V(.075,.062,.061),'ear':pts['ear.R']+V(.038,.008,.074),'S':sp.end('Hand.R'),'rear':chest+V(0.,-.374,.291),'right':A1+V(.069,-.217,.05),
             'left':A2+V(-.08,-.212,-.02),'upper':chest+V(.068,-.391,.174),
             'back':chest+V(-.122,-.376,-.153)})
        if k==34 and f>1791:pts['S']=V(-4.781,-.92,3.63)
        frames[f]=pts
    die(scene,next(ob for _,ob,k in marks if k==33))
    net(scene,bank,frames,r)
    interior(scene,r)
    r['keys']=sum(b.commit() for b in banks.values())
    # Widen the cold-side crown and borrow a reflection off the skirting stone.
    area(scene,'Top trim',(.32,-1.21,3.14),(1.22,-.468,1.53),(.327,2.14),23.,(.67,.861,1.),97)
    area(scene,'Mouth return',(2.226,-.69,1.23),(1.42,-.496,1.672),(.294,.49),6.91,(.849,.91,1.),107)
    area(scene,'Enamel return',(2.41,-1.207,2.439),(1.512,-.506,1.723),(.532,.721),19.8,(.94,.93,.829),86)
    area(scene,'Ceiling strip',(0.,4.,3.77),(.4,2.7,1.44),(3.282,.719),89.,(.93,.895,.827))
    for material in bpy.data.materials:
        if not material.node_tree:continue
        for node in material.node_tree.nodes:
            if node.type=='BUMP' and 'Epidermis' in node.label:
                node.inputs['Distance'].default_value*=2.38
            if node.type=='BSDF_PRINCIPLED' and any('Epidermis' in n.label for n in material.node_tree.nodes):
                node.inputs['Specular IOR Level'].default_value=.206
                node.inputs['Coat Roughness'].default_value=.431
                sock=node.inputs['Base Color']
                if sock.is_linked:
                    nt=material.node_tree;old=sock.links[0].from_socket
                    a=nt.nodes.new('ShaderNodeTexCoord');a.location=(-960,1134)
                    noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-735,1134)
                    nt.links.new(a.outputs['Object'],noise.inputs['Vector'])
                    noise.inputs['Scale'].default_value=93.;noise.inputs['Roughness'].default_value=.692;noise.inputs['Detail'].default_value=4.4
                    wash=nt.nodes.new('ShaderNodeValToRGB');wash.location=(-492,1134);wash.label='Dust, wet pores'
                    e=wash.color_ramp.elements;e[0].position=.319;e[0].color=(.194,.215,.265,1.);e[1].position=.698;e[1].color=(1.28,1.26,1.04,1.)
                    nt.links.new(noise.outputs['Fac'],wash.inputs[0])
                    blend=nt.nodes.new('ShaderNodeMixRGB');blend.location=(-138,1014);blend.blend_type='MULTIPLY'
                    blend.inputs[0].default_value=.744
                    nt.links.new(old,blend.inputs[1]);nt.links.new(wash.outputs['Color'],blend.inputs[2]);nt.links.new(blend.outputs[0],sock)
    scene.frame_set(1601)
    return r
