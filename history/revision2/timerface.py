"""S33 / looking through the mask.  Blender 4.5, metres.
A separate west-facing bay with a breakable sash, the two actual FK arms,
mechanical wrist inserts and the physical, illuminated markings of the visor.
Input is authored movement only. No movies, pictures, mattes or camera maps.
"""
from math import radians, sin, cos, pi, atan2, hypot
from random import Random
import bpy
from mathutils import Matrix, Quaternion, Vector
from movement import V, X, Y, Z, unit, planar, ease, beat, suf, Tracks
from air import axis_frame
import atrium as A

FIRST, LAST = 1719,1790
MM = 20.4
FX = 480.*MM/36.
HIT = V(1.58,0,2.17)
ARM = {}
SIGHT = {}

def _curve(f,knots):
    """Monotone cubic, in frames. The camera carries velocity through a mark."""
    if f<=knots[0][0]:return knots[0][1:]
    if f>=knots[-1][0]:return knots[-1][1:]
    j=next(i for i in range(len(knots)-1) if knots[i+1][0]>=f)
    a,b=knots[j:j+2];step=b[0]-a[0];t=(f-a[0])/step
    def v(i,k):
        p,q=knots[i:i+2]
        return (q[k]-p[k])/(q[0]-p[0])
    def slope(i,k):
        if i==0:return v(0,k)
        if i==len(knots)-1:return v(i-1,k)
        x,y=v(i-1,k),v(i,k)
        return 2*x*y/(x+y) if x*y>0 else 0.
    return tuple((1-t*t*(3.-2.*t))*a[k]+t*t*(3.-2.*t)*b[k]+
                 step*t*(1-t)*((1-t)*slope(j,k)-t*slope(j+1,k))
                 for k in range(1,len(a)))

def _look(yaw,pitch,roll):
    a,b=radians(yaw),radians(pitch)
    return V(sin(a)*cos(b),-cos(a)*cos(b),sin(b)).to_track_quat('-Z','Y') @ Quaternion(Z,radians(roll))

def _bearing(f):
    # The centre of the left-hand light, seen again after the barrel roll.
    # A single physical window.  The inching drift on the hold is intentional.
    def frame(n):
        u,v,d,yaw,pitch,roll=_curve(n,[
            (1749,246,84,9.64,-11,-2.4,-33),
            (1751,213,106,9.16,-9,0,-28.8),
            (1754,203,98,8.81,-8,.9,-26.1),
            (1757,207,96,8.75,-7.7,.8,-26.8),
            (1761,218,97,8.74,-7.2,.3,-27.7),
            (1765,225,91,8.69,-6.9,.6,-27.9),
            (1768,230,59,8.38,-5.5,-4.,-28.4),
            (1770,227,62,6.69,-4.1,-5.4,-28.7),
            (1772,210,71,3.73,-2.6,-4.1,-28.9),
            (1773,213,88,2.09,-1.9,-2.,-29.8),
            (1774,230,96,.41,-3.,1.4,-32.3)])
        q=_look(yaw,pitch,roll)
        return HIT-q@V((u-240)*d/FX,(100.5-v)*d/FX,-d),q
    if f<1749:
        # He first sees the striped marble return, skims the rug, rolls to
        # his hands and finds the bank of three windows a second time.
        x,y,z,yaw,pitch,roll=_curve(f,[
            (1719,-1.21,10.39,2.01,35,-36,-117),
            (1720,-.99,11.01,2.12,28,-25,-88),
            (1722,-.38,11.88,2.25,10,-1,-55),
            (1724,.18,12.08,2.19,2,-6,-46),
            (1726,.85,11.68,2.11,7,-16,-48),
            (1728,1.53,10.94,2.16,-9,-6,-55),
            (1730,1.94,10.26,2.04,-11,-12,-58),
            (1732,2.16,9.98,1.71,-34,-53,-76),
            (1734,2.11,10.11,1.32,-63,-73,-102),
            (1737,1.85,10.23,.97,-90,-76,-138),
            (1740,1.73,10.46,.69,-119,-79,-186),
            (1743,1.83,10.58,.63,-168,-73,-242),
            (1745,1.75,10.43,.78,-97,-56,-153),
            (1747,1.97,10.09,1.02,9.5,-6.1,-42),
            (1749,*frame(1749)[0],-11.,-2.4,-33.)])
        return V(x,y,z),_look(yaw,pitch,roll)
    if f<=1774:return frame(f)
    # At the jamb turn toward the west return. A genuine exterior pass,
    # NOT a cut to a distant room. The long facade enters above the arms.
    x,y,z,yaw,pitch,roll=_curve(f,[
        (1774,*frame(1774)[0],-3.,1.4,-32.3),
        (1775,1.51,-1.08,2.21,-7,5.,-38),
        (1776,1.32,-2.33,2.24,-14,10.3,-43),
        (1778,.65,-4.44,2.26,-30,10.7,-50),
        (1780,-.18,-6.23,2.16,-43,10.4,-55),
        (1783,-1.95,-8.44,1.82,-59,9.4,-60),
        (1785,-3.4,-9.55,1.36,-75,10.5,-63),
        (1787,-5.11,-10.23,.71,-84,14.,-66),
        (1790,-8.17,-10.65,-.48,-88.6,16.1,-76.)])
    return V(x,y,z),_look(yaw,pitch,roll)

# Wrist marks: sensor x,y (480 by 201), distance, direction of the
# metacarpals, inclination into the scene, axial roll, flex, trigger, spread.
# The two wrists are not a mirrored gesture.
R_GLOVE=[
    (1719,368,21,.252,194,.63,56,.93,0,3),
    (1722,396,41,.279,164,.56,43,.85,0,5),
    (1724,395,-2,.282,157,.68,37,.78,0,4),
    (1726,412,-42,.256,169,.91,21,.42,0,7),
    (1728,372,6,.254,163,.92,16,.19,.41,13),
    (1730,307,74,.3,158,1.11,1,.063,.83,16),
    (1732,251,186,.269,148,.79,12,.181,.12,13),
    (1733,240,211,.244,157,.92,24,.26,0,12),
    (1735,245,204,.237,151,.86,7,.18,0,14),
    (1737,344,164,.266,145,.68,-9,.058,0,13),
    (1740,424,181,.217,112,.66,-9,.13,0,12),
    (1742,401,283,.26,112,.62,-13,.14,.13,11),
    (1744,475,296,.235,106,.62,-11,.28,.41,10),
    (1745,432,248,.236,107,.74,-3,.17,.67,12),
    (1747,370,112,.255,136,.93,4,.051,.98,16),
    (1748,347,110,.278,142,1.12,8,.052,1,19),
    (1751,344,150,.337,124,1.56,11,.052,1,21),
    (1753,347,147,.348,119,1.56,1,.043,1,22),
    (1754,350,149,.345,128,1.26,-4,.042,1,23),
    (1756,358,153,.31,139,.74,-12,.06,.86,19),
    (1758,359,139,.302,181,.77,-17,.219,.63,17),
    (1759,334,125,.286,164,.69,-6,.47,.61,12),
    (1761,349,128,.312,138,1.41,5,.57,.44,9),
    (1763,351,206,.284,114,1.43,11,.87,.12,5),
    (1765,103,377,.259,120,1.15,9,.94,0,3),
    (1766,-10,391,.235,131,1.17,7,.94,0,3),
    (1768,108,352,.259,123,1.32,6,.91,0,3),
    (1773,277,365,.233,131,.89,27,.94,0,3),
    (1776,538,315,.24,141,.73,39,.98,0,3),
    (1778,539,51,.273,134,.82,42,.92,0,4),
    (1779,472,5,.287,134,.79,37,.92,0,4),
    (1780,391,49,.268,143,.61,28,.95,0,4),
    (1781,347,117,.277,160,.68,58,.96,0,3),
    (1783,304,199,.293,168,.76,117,.986,0,4),
    (1785,264,194,.301,165,.91,122,.97,0,3),
    (1786,250,183,.303,164,.92,121,.982,0,3),
    (1788,239,155,.309,158,.91,114,.961,0,3),
    (1790,236,120,.302,164,1.13,104,.939,0,4)]
L_GLOVE=[
    (1719,115,-25,.262,60,.73,3,.17,0,11),
    (1722,-49,-24,.264,72,.54,-31,.26,0,8),
    (1726,-134,29,.302,82,.67,-39,.25,0,8),
    (1730,-166,125,.27,55,.63,-47,.24,0,10),
    (1734,-26,144,.245,38,.61,-14,.131,0,12),
    (1737,8,139,.249,22,.87,-6,.08,0,16),
    (1740,-34,69,.258,8,.71,2,.071,0,16),
    (1742,57,46,.27,21,.47,2,.071,0,14),
    (1744,60,266,.244,52,.65,4,.119,0,14),
    (1747,74,337,.303,69,.74,16,.199,0,13),
    (1753,-235,370,.254,59,1.06,7,.255,0,12),
    (1767,-218,338,.227,68,1.14,-7,.332,0,13),
    (1772,-115,358,.244,68,1.03,-13,.37,0,13),
    (1774,41,317,.251,34,1.03,-16,.33,0,13),
    (1775,131,126,.256,24,.95,-14,.24,0,16),
    (1776,144,41,.319,11,1.14,-7,.52,0,11),
    (1778,133,-15,.317,25,1.28,-13,.35,0,13),
    (1780,119,26,.339,31,1.22,-7,.13,0,17),
    (1783,106,71,.331,17,1.22,-13,.12,0,18),
    (1785,119,93,.301,18,.97,-21,.24,0,15),
    (1786,134,93,.317,12,.88,-28,.46,0,9),
    (1788,153,78,.316,2,1.16,-34,.75,0,5),
    (1790,172,58,.337,-12,1.38,-45,.88,0,5)]

def _axis(direction,dorsal):
    a=unit(direction);n=planar(dorsal,a)
    return Matrix((a,n.cross(a),n)).transposed().to_quaternion()

def gloves(s,c,f):
    if f==FIRST:
        ARM.clear();SIGHT.clear()
    p,q=_bearing(f)
    c.ob.data.dof.use_dof=False
    c.ob.data.clip_start=.014
    for prop in ('shift_x','shift_y'):
        c.d.push(prop,f,(0.,),(getattr(c.ob.data,prop),))
    c.sx=c.sy=0.
    c.write(p,q,MM)
    t=f-FIRST
    catch=ease(f,1781,1790)
    body=q@Quaternion(Z,radians(-23.*catch))@axis_frame(Y,-Z)
    s.body(None,body,body,body)
    for sd in (-1,1):s.rotate('Clavicle'+suf(sd),body)
    shoulder=s.at('UpperArm.R').lerp(s.at('UpperArm.L'),.5)
    # Clearance for the mask, with the camera just in front of its lenses.
    s.move(p+q@V(.009*sin(.22*t),-.199+.082*catch,.182)-shoulder)
    SIGHT[f]=(p.copy(),q.copy())
    for sd,knots in [(-1,R_GLOVE),(1,L_GLOVE)]:
        k=suf(sd)
        u,v,d,az,h,twist,curl,web,spread=_curve(f,knots)
        a=radians(az)
        ray=V((u-240.)/FX,(100.5-v)/FX,-1)
        goal=p+q@(d*ray)
        pole_x,pole_y=_curve(f,[
          (1719,.55,.08),(1725,.56,.17),(1731,.54,-.21),(1734,.41,-.34),
          (1740,.55,-.28),(1747,.49,-.38),(1754,.32,-.45),(1758,.51,-.38),
          (1763,.38,-.51),(1775,.52,-.45),(1780,.56,.03),
          (1783,.51,-.168),(1787,.52,-.105),(1790,.54,-.154)])
        if sd>0:
            pole_x,pole_y=_curve(f,[(1719,-.49,-.249),(1734,-.51,-.14),
                 (1745,-.43,-.39),(1774,-.42,-.44),(1776,-.52,-.22),
                 (1780,-.52,-.27),(1783,-.53,-.099),(1786,-.57,.035),(1790,-.58,.114)])
        s.ik(sd,False,goal,p+q@V(pole_x,pole_y,-.011),rebuild=True)
        wrist=s.at('Hand'+k);elbow=s.at('Forearm'+k)
        fore=unit(wrist-elbow)
        direction=unit(q@(V(cos(a),sin(a),0)+h*ray))
        if direction.dot(fore)<.145:
            direction=unit(.145*fore+.989*planar(direction,fore))
        # Curved palm and a little longitudinal roll, not a flat fan of digits.
        normal=Quaternion(direction,radians(twist)) @ planar(p-wrist,direction)*-1.
        s.wrist(sd,direction,normal)
        flex=(curl*.83,curl*.94,curl,min(1.,curl*1.08),.12+.64*curl)
        trigger=(.031,.907,.941,.054,.062)
        s.fingers(sd,tuple(a+(b-a)*web for a,b in zip(flex,trigger)),spread)
        sight=unit(p-wrist)
        base=_axis(fore,sight)
        handframe=_axis(direction,normal)
        ARM[f,sd]=(wrist.copy(),base,handframe,s.end('Hand'+k))
    # The rest of the cast travels too: no left-over tuck breaking into frame.
    root=s.at('Pelvis')
    for sd in (-1,1):
        s.ik(sd,True,root+body@V(.24*sd,.32,-.64+.09*sd*sin(.15*t)),
             root+body@V(sd*.39,-.48,-.29),rebuild=True)
        s.rotate('Foot'+suf(sd),body)
    s.write()

def _expose(o,first=FIRST,last=LAST):
    for f,off in ((first-1,True),(first,False),(last,False),(last+1,True)):
        o.hide_render=o.hide_viewport=off
        for prop in ('hide_render','hide_viewport'):o.keyframe_insert(prop,frame=f)
    A.constant(o)
    return o

def _linear(o):
    if not o.animation_data or not o.animation_data.action:return
    for fc in o.animation_data.action.fcurves:
        if fc.data_path in ('hide_render','hide_viewport'):continue
        for point in fc.keyframe_points:point.interpolation='LINEAR'

def _watches(s,collection):
    # The dormant knuckle train is folded back, NOT discharging in this shot.
    # The existing socket is in hand space (+X distal, +Z dorsal). Bake the
    # forearm-relative correction on its controller, with guards at BOTH cuts.
    ctrl=next((o for o in s.objects if o.name.startswith('GX | CONTROL')),None)
    if ctrl:
        ctrl.rotation_mode='QUATERNION'
        keys=Tracks(ctrl,1601,1894,{FIRST,LAST+1})
        for f in range(FIRST,LAST+1):
            w,base,hand,tip=ARM[f,-1]
            offset=hand.inverted()@base
            turn=offset@Quaternion(X,radians(19.+49*ease(f,1784,1790)))
            keys.push('rotation_quaternion',f,turn,ctrl.rotation_quaternion)
            keys.push('location',f,offset@V(-.166,0.,0.),ctrl.location)
            keys.push('scale',f,(.711,.715,.715),ctrl.scale)
            for attr,level in [('charge',0.),('deploy',0.),('grip',.024),('jaw',.973),
                               ('panel',.018+.656*ease(f,1785,1790))]:
                if attr in ctrl:keys.push('["'+attr+'"]',f,(level,),(float(ctrl[attr]),))
        keys.commit()
    # With the impact plates parked we see their blackened backs, not
    # a bright brass punching surface. Retain all stock relief and gloss.
    for material in bpy.data.materials:
        if not material.node_tree or not material.name.startswith(('GX 01','GX 02','GX 03')):continue
        nt=material.node_tree
        for node in list(nt.nodes):
            if node.type!='BSDF_PRINCIPLED':continue
            color=node.inputs['Base Color']
            n=nt.nodes.new('ShaderNodeMixRGB')
            n.label='S33 / retracted • black oxide';n.blend_type='MULTIPLY'
            n.location=(node.location.x-223,node.location.y+311)
            n.inputs[2].default_value=(.065,.141,.322,1.) if not material.name.startswith('GX 02') else (.162,.211,.359,1.)
            if color.is_linked:nt.links.new(color.links[0].from_socket,n.inputs[1])
            else:n.inputs[1].default_value=color.default_value
            nt.links.new(n.outputs[0],color)
            for f,value in ((1718,0.),(1719,1.),(1790,1.),(1791,0.)):
                n.inputs[0].default_value=value;n.inputs[0].keyframe_insert('default_value',frame=f)
            _linear(nt)
    for label,col,rough,metal in [
        ('F33 Carbon','10131b',.294,.41),('F33 Slot','020810',.42,.25),
        ('F33 Satin','ced8e1',.312,.532),('F33 Lathe','9cabb6',.234,.759),
        ('F33 Clasp','372d28',.286,.698),('F33 Lacquer','ad1f28',.369,.17)]:
        A.mat(label,col,rough,metal,em=.126 if label=='F33 Satin' else .0)
    for sd in (-1,1):
        b=A.Batch(collection,'Wrist / '+('spool bank' if sd>0 else 'dial and cleats'),bevel=.00034)
        def shaft(x0,x1,r,ma,a=0,bias=0,t=None,n=18):
            y=bias*sin(a);z=bias*cos(a)
            b.rod((x0,y,z),(x1,y,z),r,'F33 '+ma,n,t)
        if sd==1:
            # The long polished cartridges on the free arm have a narrow,
            # open red plenum between them. Rings, slots and screw heads.
            for ix in (-.153,-.063,-.026):
                shaft(ix-.004,ix+.006,.055 if ix<-.14 else .049,'Carbon',n=48)
            for side in (-1,1):
                for j in range(3):
                    angle=(.373+j*.553)*side
                    shaft(-.174,-.012,.0136,'Satin',angle,.048,.013)
                    shaft(-.176,-.164,.0141,'Lathe',angle,.048)
                    shaft(-.023,-.011,.0134,'Lathe',angle,.048)
                    shaft(-.012,-.0098,.0106,'Slot',angle,.048)
                    shaft(-.103,-.100,.0139,'Carbon',angle,.048)
                    shaft(-.101,-.098,.0144,'Satin',angle,.048)
                    shaft(-.16,-.149,.0139,'Satin',angle,.048)
                shaft(-.168,.013,.0047,'Lacquer',side*.102,.056)
                shaft(-.162,-.006,.002,'Satin',side*.186,.060,n=8)
            b.box((-.084,0.,.053),(.147,.019,.004),'F33 Carbon')
            b.box((-.032,0.,.058),(.051,.009,.003),'F33 Satin')
        else:
            shaft(-.023,.005,.045,'Carbon',n=60)
            shaft(-.029,-.018,.0484,'Slot',n=60)
            shaft(-.006,-.003,.046,'Clasp',n=60)
            for j in range(24):
                a=j*pi/12.
                shaft(-.02,.002,.0034,'Clasp',a,.046,n=10)
                shaft(-.009,.001,.0029,'Lacquer',a,.047,n=10)
                shaft(-.002,.003,.0028,'Satin',a,.047,n=10)
        ob=_expose(b.finish());ob.rotation_mode='QUATERNION';prev=None
        if sd>0:ob.scale=(.777,.902,.902)
        for f in range(FIRST,LAST+1):
            w,base,hand,tip=ARM[f,sd]
            ob.location=w
            rot=base@Quaternion(X,radians(4.*sin((f-FIRST)*.227)))
            if prev and rot.dot(prev)<0:rot.negate()
            ob.rotation_quaternion=rot;prev=rot
            ob.keyframe_insert(data_path='location',frame=f)
            ob.keyframe_insert(data_path='rotation_quaternion',frame=f)
        _linear(ob)

def _cables(col):
    silk=A.mat('F33 Pearl filament','d8e3ec',.32,.21,em=.419)
    for name,lo,hi,sd in [('Return',1719,1732,-1),('Lunge',1752,1774,-1),('Draw',1775,1780,1)]:
        for braid in range(2 if name!='Draw' else 1):
            cu=bpy.data.curves.new('Tether / '+name,'CURVE')
            cu.dimensions='3D';cu.bevel_resolution=1
            cu.bevel_depth=(.00037 if braid else .000733) if name=='Lunge' else (.00071 if braid else .00135)
            cu.materials.append(silk)
            sp=cu.splines.new('POLY');sp.points.add(23)
            keys=Tracks(cu,FIRST,LAST,{FIRST})
            for j,pt in enumerate(sp.points):
                u=j/23.;pt.radius=1.+u*.71
                for f in range(lo,hi+1):
                    w,base,hand,tip=ARM[f,sd]
                    p,q=SIGHT[f]
                    a=w.lerp(tip,.52)+hand@V(.0,.0,-.031)
                    if name=='Lunge':
                        target=HIT+V(-1.313,.076,-.401)
                        b=a.lerp(target,ease(f,1751,1756))
                        wobble=.071*beat(f,1751,1755,1757,1763)
                    elif name=='Return':
                        b=p+q@V(.3-1.2*ease(f,1722,1729),-1.9+3.37*ease(f,1720,1728),-1.8)
                        wobble=.008
                    else:
                        b=HIT+V(.41,-2.6-.97*(f-1775),-.463)
                        if (b-p).dot(q@(-Z))<.2:b=p+q@V(.21,-.41,-1.)
                        wobble=.083
                    phi=2*pi*u+f*.31
                    r=a.lerp(b,u)+q@V(wobble*cos(phi)+.005*braid,wobble*sin(phi)-.034*u,.019)*sin(pi*u)
                    keys.push(pt.path_from_id('co'),f,(*r,1.),pt.co)
            keys.commit()
            ob=bpy.data.objects.new(cu.name,cu);col.objects.link(ob);_expose(ob,lo,hi)

def _light(col,name,origin,target,energy,rgb,size):
    d=bpy.data.lights.new('S33 / '+name,'AREA')
    d.energy=energy;d.color=rgb;d.shape='RECTANGLE';d.size,d.size_y=size
    ob=bpy.data.objects.new(d.name,d);col.objects.link(ob);ob.location=origin
    ob.rotation_euler=(Vector(target)-Vector(origin)).to_track_quat('-Z','Y').to_euler()
    return ob

def _fill(s,col,camera):
    # Diffuse return off the upper cheek of the mask. The lamp is rigged to
    # the optical head, but the fingers and the palm turn independently.
    for tag,p,t,w,color,size,cues in [
        ('Upper return',(-.088,.157,-.082),(.084,.014,-.35),1.06,(1.,.84,.79),(.18,.126),
         [(1719,.33),(1728,.46),(1734,.093),(1737,.19),(1742,.029),(1745,.038),
          (1747,.92),(1753,1.),(1758,.907),(1764,.46),(1773,.34),(1775,.19),(1780,.41),(1790,.71)]),
        ('Cuff edge',(.259,.042,-.098),(.113,-.054,-.283),.593,(.76,.875,1.),(.103,.291),
         [(1719,.21),(1732,.119),(1737,.26),(1743,.03),(1748,.52),(1754,.916),(1764,.32),
          (1772,.24),(1776,.34),(1784,.89),(1790,.83)]),
        ('Silver cartridges',(-.249,.095,-.104),(-.108,.024,-.267),.72,(.855,.937,1.),(.19,.264),
         [(1719,.01),(1771,.01),(1774,.27),(1776,.48),(1780,.8),(1784,.921),(1790,.92)])]:
        ob=_expose(_light(col,tag,p,t,w,color,size))
        ob.parent=camera
        for f,strength in cues:
            ob.data.energy=w*strength;ob.data.keyframe_insert('energy',frame=f)
        _linear(ob.data)
    # Shorten the sweep on the hold; let the streaks read at the snap-back.
    base=s.render.motion_blur_shutter
    path='render.motion_blur_shutter'
    keys=Tracks(s,1601,1894,{1719,1791})
    for f in range(FIRST,LAST+1):
        shutter=_curve(f,[(1719,.427),(1725,.523),(1734,.459),(1747,.514),(1751,.334),
                           (1754,.367),(1758,.643),(1763,.421),(1768,.389),(1774,.479),
                           (1776,.521),(1783,.586),(1790,.611)])[0]
        keys.push(path,f,(shutter,),(base,))
    keys.commit()

def _deck(s):
    # The other two interiors stay intact. Redress only the old unbroken
    # K33 set instance, keeping its shot-boundary switches on the original.
    inst=next((o for o in s.objects if o.instance_collection and
               o.name.strip().startswith('Interior ') and o.name.strip().endswith('33')),None)
    if not inst:raise RuntimeError('S33 / missing office bay')
    col=bpy.data.collections.new('33 / West return • breakaway bay')
    inst.instance_collection=col
    rng=Random(33247);u=rng.uniform
    for label,tone,rough,metal in (
        ('Linen','696764',.86,.046),('Mould','827b6e',.696,.061),
        ('Cornice','514e49',.84,.053),('Gasket','0c1118',.386,.214),
        ('Trim','1b222a',.362,.391),('Lead','333d49',.414,.633),
        ('Mahogany','241817',.398,.079),('Screen','142231',.293,.214),
        ('Ink','11141e',.746,.104),('Pewter','6b7071',.286,.819),
        ('Stone','aca79a',.636,.083),('Green','143024',.738,.017),
        ('Bud','283827',.677,.017),('Dirt','150e0c',.91,.0),
        ('Louvre','1b2936',.432,.599),('Mullion','454c50',.452,.461)):
        A.mat('S33 '+label,tone,rough,metal)
    A.mat('S33 Opal','ffd6a2',.492,.1,em=5.4)
    A.mat('S33 Morning','fff7e6',.41,.05,em=3.97)
    A.mat('S33 Carpet','382420',.938,.0,'1a100e',(37.,39.,91.))
    A.mat('S33 Facade','858888',.759,.096,'434a50',(1.72,2.46,2.13))
    A.mat('S33 Glaze','3a5261',.259,.672,'192934',(.619,1.43,2.46))
    b=A.Batch(col,'Office / lintels, pilasters and wall returns')
    def box(p,z,k,r=None):b.box(p,z,'S33 '+k,r)
    # 8.5 m wide vestibule. Dark runner on the return side gives way to
    # a striped limestone border, visible briefly during the first spin.
    box((.24,6.3,-.103),(8.51,12.88,.204),'Carpet')
    box((.24,6.3,4.146),(8.63,12.88,.213),'Cornice')
    box((.24,12.64,2.07),(8.61,.21,4.27),'Mahogany')
    for side in (-1,1):
        x=.24+side*4.19
        box((x,6.29,2.06),(.246,12.88,4.26),'Linen' if side>0 else 'Mahogany')
        box((x-.129*side,6.2,.266),(.099,12.94,.536),'Mahogany')
        for z,w,h,m in [(.134,.059,.21,'Trim'),(.542,.083,.081,'Mould'),(3.738,.106,.198,'Cornice'),
                        (3.827,.125,.065,'Mould'),(3.96,.229,.159,'Cornice')]:
            box((x-(.13+w*.5)*side,6.26,z),(w,12.81,h),m)
        for i in range(5):
            y=1.47+i*2.44
            box((x-.185*side,y,2.03),(.271,.431,4.),'Cornice')
            for j in range(7):
                box((x-.329*side,y+(j-3)*.061,2.1),(.026,.035,3.14),'Mould')
            if i%2==0:
                box((x-.377*side,y,1.87),(.117,.263,.491),'Trim')
                box((x-.453*side,y,1.942),(.123,.193,.346),'Opal')
                for z in (1.8,1.98,2.095):box((x-.519*side,y,z),(.041,.204,.038),'Trim')
                _light(col,'Brass sconce',(x-.69*side,y,1.944),(x,y,2.62),18.7,(1.,.548,.254),(.27,.23))
        # Twin bands in the marble skirting.
        x=.24+side*3.563
        box((x,6.34,.004),(.947,12.56,.014),'Stone' if side<0 else 'Mahogany')
        for off in (-.29,-.14):
            box((x+off*side,6.34,.016),(.076,12.56,.012),'Ink')
        for j in range(13):
            box((x,.43+j,.014),(.947,.009,.009),'Cornice')
    for i in range(7):
        y=.74+i*1.79
        box((.24,y,3.982),(8.41,.182,.132),'Mould')
        box((.24,y+.121,4.),(8.41,.064,.081),'Trim')
        for x in (-2.48,.24,2.96):
            for sign in (-1,1):box((x+1.093*sign,y+.879,3.98),(.111,1.71,.123),'Mould')
            box((x,y+.91,3.911),(1.14,.45,.053),'Trim')
            if i>2 and i%2:
                for j in (-1,1):box((x,y+.91+j*.083,3.875),(.931,.114,.042),'Opal')
    # Left wall, radiator, corner and escutcheons.
    box((3.447,.01,2.026),(2.319,.288,4.263),'Linen')
    box((-3.29,.01,2.026),(1.963,.288,4.263),'Linen')
    box((.0,0.,.431),(4.79,.223,.87),'Mahogany')
    box((.0,0.,3.864),(4.79,.297,.784),'Linen')
    box((.0,.17,3.594),(4.95,.264,.179),'Mould')
    for i in range(-2,2):
        x=1.58*i+.79
        box((x,0.,2.013),(.269,.296,4.141),'Linen')
        for sd in (-1,1):
            box((x+sd*.127,.138,2.13),(.052,.078,2.834),'Mould')
            box((x+sd*.168,.094,2.164),(.053,.083,2.683),'Trim')
            box((x+sd*.199,.071,2.164),(.021,.043,2.69),'Gasket')
        box((x,.138,.376),(.317,.161,.75),'Cornice')
        box((x,.175,.79),(.348,.173,.134),'Mould')
    for j in (-1,0,1):
        x=1.58*j
        for z in (.861,3.48):
            box((x,.089,z),(1.345,.198,.118),'Trim')
            box((x,.218,z-.032),(1.413,.113,.053),'Mould')
        for sd in (-1,1):
            box((x+.51*sd,.151,2.17),(.009,.011,2.53),'Pewter')
            box((x+.488*sd,.147,2.17),(.005,.012,2.53),'Mullion')
    for i in range(29):box((2.46+i*.055,.21,.439),(.035,.213,.74),'Mould')
    box((3.224,.21,.844),(1.615,.307,.061),'Stone')
    box((3.224,.199,.075),(1.63,.311,.107),'Trim')
    b.finish()
    for j in (-1,0,1):
        b=A.Batch(col,'Glazing / '+('breakaway' if j==1 else 'fixed light'))
        x=1.58*j
        box((x,-.028,2.17),(1.257,.013,2.58),'Morning')
        for i in range(7):
            z=1.208+.322*i
            box((x,.066,z),(1.278,.062,.039),'Mullion')
            box((x,.072,z+.019),(1.282,.014,.012),'Pewter')
        ob=b.finish()
        if j==1:_expose(ob,1719,1773)
    b=A.Batch(col,'Office / blind partition and walnut work bays')
    # Louvered return, independently slanted fins. Glimpses of the bright
    # perpendicular bank behind them break up the dark edge of frame.
    for i in range(4):
        y=.09+i*1.732
        box((-2.32,y,1.99),(.264,.201,3.998),'Trim')
        box((-2.15,y,2.),(.053,.168,4.02),'Mullion')
        for n in range(34):
            z=.42+n*.095
            box((-2.37,y+.866,z),(.164,1.694,.029),'Louvre',(.0,.29,.0))
        box((-3.06,y+.867,2.34),(.039,1.58,2.22),'Morning')
    for i in range(3):
        x=-1.16;y=1.41+i*2.369
        box((x,y,.782),(2.077,1.117,.088),'Mahogany')
        box((x,y,.734),(2.112,1.17,.064),'Trim')
        for a in (-1,1):
            for d in (-1,1):
                box((x+a*.96,y+d*.444,.343),(.042,.061,.708),'Trim')
            box((x+a*.421,y-.218,1.198),(.764,.064,.498),'Gasket')
            box((x+a*.421,y-.181,1.198),(.719,.012,.461),'Screen')
            box((x+a*.421,y-.218,.891),(.073,.112,.269),'Trim')
            box((x+a*.421,y-.218,.848),(.289,.195,.036),'Lead')
            box((x+a*.421,y+.236,.85),(.481,.172,.029),'Ink')
        box((x,y+.793,.448),(.618,.61,.106),'Trim')
        box((x,y+1.079,.744),(.611,.104,.718),'Gasket',(-.16,0.,0.))
        b.rod((x,y+.793,.047),(x,y+.793,.45),.039,'S33 Pewter',10)
        for k in range(5):
            a=k*2*pi/5.
            b.rod((x,y+.793,.121),(x+.29*sin(a),y+.793+.29*cos(a),.053),.018,'S33 Trim',7)
    for x,y in [(3.417,1.36),(-1.97,7.93)]:
        b.rod((x,y,.001),(x,y,.546),.199,'S33 Trim',24,.293)
        b.rod((x,y,.546),(x,y,.583),.301,'S33 Lead',24)
        b.rod((x,y,.584),(x,y,1.647),.038,'S33 Dirt',9)
        for i in range(108):
            a=u(0.,2*pi);r=u(.024,.51);z=u(1.15,2.28)-r*.34
            top=(x+r*cos(a),y+r*sin(a),z)
            b.rod((x,y,.79+.46*(z-.88)),top,.009,'S33 Dirt',5,.003)
            for leaf in range(7):
                angle=a+2.4*leaf+u(-.39,.39)
                axis=V(cos(angle),sin(angle),u(-.44,1.42))
                cross=V(-sin(angle),cos(angle),0.)*u(.021,.06)
                start=Vector(top)-Z*(leaf*.021)
                end=start+axis*u(.137,.275)
                mid=start.lerp(end,.47)
                idx=b.push([start,mid+cross,end,mid-cross,mid+Z*.024])
                for j in range(4):
                    b.poly((idx+j,idx+(j+1)%4,idx+4),'S33 Bud' if i%5==2 else 'S33 Green',True)
    b.finish()
    _light(col,'Cold windows',(0.,.291,2.21),(.2,6.72,.93),298.,(.61,.816,1.),(4.62,2.37))
    _light(col,'Transom',(-2.061,2.91,2.367),(2.26,3.62,1.07),64.,(.559,.754,1.),(3.64,1.71))
    _light(col,'Ceiling glint',(.24,8.01,3.76),(1.92,6.38,1.32),46.,(1.,.817,.647),(3.14,1.52))
    # The wall comes back into view over the left glove after the escape.
    # Extend it west beyond the central section of the original building.
    b=A.Batch(col,'West facade / deep reveals and coping')
    for floor in range(-5,12):
        z=4.17*floor
        for i in range(-40,5):
            x=i*1.58
            if floor==0 and -2<=i<=2:continue
            box((x,.002,z+.294),(1.576,.462,1.231),'Facade')
            box((x,.079,z+3.691),(1.576,.461,.362),'Facade')
            box((x+.682,.042,z+2.207),(.216,.396,2.61),'Facade')
            box((x-.697,.042,z+2.207),(.188,.396,2.61),'Facade')
            box((x,.116,z+2.198),(1.161,.046,2.68),'Glaze')
            for offset in (-.561,.574):box((x+offset,.038,z+2.19),(.06,.104,2.698),'Trim')
            for m in range(6):box((x,.058,z+1.013+.474*m),(1.21,.053,.042),'Lead')
            box((x,-.133,z+.877),(1.342,.239,.088),'Stone')
    b.finish()
    # Sunlit morning air between the close return and the far towers.
    # Bounded, homogeneous volume: no image inputs or lens-dependent tricks.
    m=A.mat('S33 aerosol','afc8dc')
    tree=m.node_tree;tree.nodes.clear()
    out=tree.nodes.new('ShaderNodeOutputMaterial');out.location=(280,0)
    air=tree.nodes.new('ShaderNodeVolumePrincipled')
    air.inputs['Density'].default_value=.0062
    air.inputs['Color'].default_value=(.449,.512,.599,1.)
    if 'Density Attribute' in air.inputs:air.inputs['Density Attribute'].default_value=''
    air.inputs['Emission Color'].default_value=(.76,.874,.936,1.)
    air.inputs['Emission Strength'].default_value=.00464
    tree.links.new(air.outputs[0],out.inputs['Volume'])
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    b=A.Batch(col,'Air / western horizon')
    b.box((-227.,-150.,-46.),(387.,772.,350.),'S33 aerosol')
    fog=b.finish();fog.display_type='WIRE';_expose(fog,1774,1790)
    _breakthrough(col)

def _breakthrough(col):
    # A star fracture through the real positions of the glazing. Adjacent
    # sectors share a boundary on the intact sash. Airborne pieces have a
    # cold silver edge, a tinted face, brittle angular velocity and gravity.
    A.mat('S33 edge','e5f3ff',.17,.539,em=1.836)
    A.mat('S33 back','8faab8',.163,.717,em=.254)
    frost=A.mat('S33 frost','c3dce2',.174,.522,em=1.861)
    bsf=frost.node_tree.nodes.get('Principled BSDF')
    bsf.inputs['Transmission Weight'].default_value=.317
    for f,power in ((1773,2.6),(1774,1.916),(1775,2.13),(1776,1.319),(1777,.467),(1779,.083)):
        sock=bsf.inputs['Emission Strength']
        sock.default_value=power;sock.keyframe_insert('default_value',frame=f)
    gen=Random(422);u=gen.uniform
    rim=[]
    for a,b,n in [((-.626,-1.24),(.626,-1.24),4),((.626,-1.24),(.626,1.24),7),
                  ((.626,1.24),(-.626,1.24),4),((-.626,1.24),(-.626,-1.24),7)]:
        for i in range(n):
            t=(i+u(.04,.29))/n if i else 0.
            r=V(a[0]+(b[0]-a[0])*t,0.,a[1]+(b[1]-a[1])*t)
            rim.append([r*w for w in (.032,u(.19,.35),u(.39,.598),u(.66,.82),1.)])
    for i,line in enumerate(rim):
        nxt=rim[(i+1)%len(rim)]
        for j in range(4):
            corners=[line[j],line[j+1],nxt[j+1],nxt[j]]
            centre=sum(corners,V(0.,0.,0.))*.25
            b=A.Batch(col,'Sash / shard %02d.%d'%(i,j))
            b.push([a-centre+offset*Y for offset in (-.0032,.0032) for a in corners])
            b.poly((0,1,2,3),'S33 back');b.poly((7,6,5,4),'S33 frost')
            for n in range(4):
                m=(n+1)%4
                b.poly((n,n+4,m+4,m),'S33 edge')
            ob=b.finish();_expose(ob,1774,1790)
            vel=V(centre.x*u(9.,19.)+u(-2.9,2.9),-u(19.,54.)+j*1.19,centre.z*u(4.,9.)+u(-2.,2.))
            spin=V(u(-28.,31.),u(-36.,33.),u(-30.,38.))
            for f in (1773,1774,1775,1776,1777,1779,1782,1785,1787,1790):
                t=(f-1773.86)/24.
                ob.location=HIT+centre+vel*t-4.905*t*t*Z
                ob.rotation_euler=spin*t
                ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
            _linear(ob)
    # A second, faster flight of little triangular chips catches the light
    # after the lens itself is through the frame. All are closed, beveled
    # solids; the direction follows the incoming blow, not the camera roll.
    for idx in range(59):
        b=A.Batch(col,'Sash / splinter %02d'%idx)
        r=u(.033,.163)
        pts=[V(-r,0.,-.28*r),V(.831*r,0.,-.21*r),V(u(-.34,.69)*r,0.,u(.259,1.131)*r)]
        b.push([pt+Y*depth for depth in (-.0027,.0027) for pt in pts])
        b.poly((0,1,2),'S33 back');b.poly((5,4,3),'S33 frost')
        for j in range(3):
            k=(j+1)%3
            b.poly((j,j+3,k+3,k),'S33 edge')
        ob=_expose(b.finish(),1774,1782)
        angle=2*pi*idx/59
        p=HIT+V(.317*cos(angle),-.074,.239*sin(angle))
        velocity=V(-u(5.,12.)+u(6.,14.)*cos(angle),-u(42.,59.),u(4.,11.)*sin(angle)+u(.79,6.39))
        spin=V(u(-39.,46.),u(-46.,39.),u(-57.,54.))
        for f in (1773,1774,1775,1776,1777,1778,1780,1782):
            t=(f-1773.83)/24.
            ob.location=p+velocity*t-Z*4.905*t*t
            ob.rotation_euler=spin*t
            ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
        _linear(ob)
    # The thin rails split into two shorter pieces instead of continuing
    # through the opening when the window lets go.
    for n in range(7):
        for sd in (-1,1):
            b=A.Batch(col,'Sash / shear %d.%d'%(n,sd))
            b.box((0.,0.,0.),(.611,.049,.034),'S33 Mullion')
            b.box((0.,.027,.011),(.595,.009,.011),'S33 Pewter')
            ob=_expose(b.finish(),1774,1790)
            start=V(HIT.x+sd*.312,.021,1.208+.322*n)
            vel=V(sd*u(5.,12.),-u(13.,34.),(n-3)*u(1.3,3.1))
            spin=V(u(-11.,17.),u(-19.,21.),-sd*u(8.,19.))
            for f in (1773,1774,1775,1776,1777,1779,1781,1784,1787,1790):
                t=(f-1773.77)/24.
                ob.location=start+vel*t-4.905*t*t*Z;ob.rotation_euler=spin*t
                ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
            _linear(ob)
    light=_light(col,'Glass scatter',(1.93,-2.17,3.51),(1.43,1.01,1.99),0.,(.838,.949,1.),(1.94,2.53))
    for f,w in ((1772,0.),(1773,412.),(1774,1416.),(1775,692.),(1776,237.),(1777,0.)):
        light.data.energy=w;light.data.keyframe_insert('energy',frame=f)

def _phosphor(name,rgb,power,pass_through=0.):
    """An engraved self-lit marking, not a surface texture."""
    mat=A.mat(name,'14181f',.5,.1)
    nt=mat.node_tree;nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial');out.location=(360,0)
    glow=nt.nodes.new('ShaderNodeEmission');glow.location=(-170,31)
    glow.inputs['Color'].default_value=(*rgb,1.)
    glow.inputs['Strength'].default_value=power
    end=glow.outputs[0]
    if pass_through>0.:
        plain=nt.nodes.new('ShaderNodeBsdfTransparent');plain.location=(-170,-139)
        plain.inputs[0].default_value=(pass_through,)*3+(1.,)
        add=nt.nodes.new('ShaderNodeAddShader');add.location=(85,3)
        nt.links.new(end,add.inputs[0]);nt.links.new(plain.outputs[0],add.inputs[1]);end=add.outputs[0]
    nt.links.new(end,out.inputs['Surface'])
    if hasattr(mat.cycles,'emission_sampling'):mat.cycles.emission_sampling='NONE'
    return mat

def _optic(o,frame,first=FIRST,last=LAST):
    o.parent=frame
    o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_transmission=False
    o.visible_volume_scatter=False
    return _expose(o,first,last)

def _lettering(col,holder,string,x,y,h,w,m,z=.58,start=FIRST,stop=LAST):
    # Built-in Blender outline font, only for the small embossed legends.
    d=bpy.data.curves.new('Visor / '+string,'FONT')
    d.body=string;d.size=h/.707;d.extrude=.014;d.align_x='LEFT';d.align_y='TOP_BASELINE'
    d.resolution_u=3;d.space_character=.992;d.materials.append(A.MAT[m])
    o=bpy.data.objects.new(d.name,d);col.objects.link(o)
    o.scale.x=w/(len(string)*d.size*.621)
    o.location=(x,-y-h,z)
    return _optic(o,holder,start,stop)

def _housing(col,camera):
    # The markings are modelled in a unit grid at a physical eye relief of
    # 76 mm, in front of the actor, and travel as one with the optical body.
    support=bpy.data.objects.new('33 / Mask optical axis',None)
    col.objects.link(support);support.parent=camera;support.empty_display_size=.014
    pitch=.076/FX
    support.location=(-240.*pitch,100.5*pitch,-.076);support.scale=(pitch,)*3
    _phosphor('T33 graphite',(.011,.015,.019),.74,.21)
    _phosphor('T33 etch',(.397,.529,.576),.426,.34)
    _phosphor('T33 guide',(.272,.398,.482),.219,.44)
    _phosphor('T33 amber',(1.,.259,.023),3.67,.59)
    _phosphor('T33 rebate',(.26,.052,.006),1.04,.41)
    _phosphor('T33 legend',(1.,.314,.044),4.73,.37)
    _phosphor('T33 alarm',(1.,.047,.003),3.1,.17)
    dark='T33 graphite';bright='T33 etch';fog='T33 guide'
    b=A.Batch(col,'Visor / field marks and sensor tracks')
    def rect(x,y,w,h,mat=dark,z=.071):
        b.box((x+.5*w,-y-.5*h,z),(w,h,.025),mat)
    def line(x,y,xx,yy,d,mat,z=.18):
        b.box(((x+xx)*.5,-(y+yy)*.5,z),(hypot(xx-x,yy-y),d,d*.121),mat,(0.,0.,atan2(y-yy,xx-x)))
    def legend(string,x,y,h,w,mat=bright):
        _lettering(col,support,string,x,y,h,w,mat)
    # Left pickup, radio link and lens metadata.
    for x,tag in [(31.6,'2X'),(46.1,'16:9'),(60.3,'RAW')]:
        rect(x,6.3,8.1,3.62);legend(tag,x+1.25,6.98,1.92,5.64)
    rect(32.1,17.1,29.44,15.61)
    rect(30.45,17.1,.54,15.61)
    for y,word,w in [(18.8,'WIFI NET',14.1),(22.54,'CHANNEL 35-2',18.9),(27.41,'TAC CAM - G2',17.1)]:
        legend(word,34.14,y,2.09,w)
    for j in range(10):rect(35.1+2.21*j,30.79,1.53,.571,bright,.24)
    for j in range(3):
        line(52+j,19,57+j,23,.324,bright)
        line(52+j,23,57+j,19,.292,bright)
    rect(31.64,185.03,16.7,3.16);legend('AUTO',33.,185.74,1.69,8.2,bright)
    line(32.3,191.1,121.81,187.06,.779,dark)
    for j in range(18):
        x=32.3+j*5.1
        line(x,190.21-.224*j,x,189.07-.224*j-(.875 if j%3==1 else 0.),.261,dark)
    for j,word in enumerate(['100','250','800','1600']):
        legend(word,55.+17*j,183.94-.687*j,1.64,6.24,dark)
    # Navigation glass and the four-point position cross.
    rect(419.,25.1,27.43,10.83)
    for x in (418.,448.6):rect(x,24.9,.52,43.9)
    for y in (24.52,68.78):rect(418.,y,31.22,.53)
    for j,word in enumerate(('LOCATION','MANHATTAN','NEW YORK')):
        legend(word,420.4,26.3+3.04*j,1.938,13.65)
    for sense in (-1,1):
        for j in range(-9,10):
            offset=j*2.884
            x0=max(-13.71,-13.71-offset);x1=min(13.71,13.71-offset)
            if x1<=x0:continue
            line(432.7+sense*x0,52.7+x0+offset,432.7+sense*x1,52.7+x1+offset,
                 .179 if j%3 else .343,bright if j%3 else fog)
    rect(431.17,51.3,3.13,3.19,dark,.292);rect(432.13,52.2,1.22,1.14,bright,.44)
    legend('+ REC',434.48,15.85,2.26,11.68,dark)
    for y,word in ((78.42,'FX'),(108.98,'AFC'),(185.54,'AR')):
        rect(442.97,y,7.61,3.87);legend(word,444.25,y+.943,1.913,4.194)
    for j in range(14):
        rect(447.46,83.91+1.659*j,1.832 if j%4 else 3.109,.324)
    rect(418.56,122.48,28.29,10.47)
    for j,word in enumerate(('WEB SYS. 2.0','POLYMER 36.4','V. 11-2.1X')):
        legend(word,419.95,123.733+j*2.986,1.961,17.39)
    for j in range(9):
        rect(438.84,124.29+.757*j,5.661,.226,bright,.176)
        rect(438.84+j*.688,124.29,.253,6.3,bright,.203)
    rect(449.01,121.85,1.244,54.56)
    for y,t in ((141.87,'RGT 75%'),(163.96,'LFT 72%')):
        rect(391.2,y,52.59,1.236);rect(394.6,y+3.1,49.11,1.462)
        rect(377.48,y+2.13,10.2,.459)
        legend(t,389.4,y-4.04,2.169,14.2,dark)
        for j in range(23):rect(397.61+j*2.08,y+6.04,.254,1.714 if j%5 else 2.655)
    for j in range(46):
        x=329.95+1.917*j
        if j%6:rect(x,9.1,.528,1.122 if j%3 else 2.083,dark)
    _optic(b.finish(),support)
    # The orange tile translates up from its initial, smaller warning in
    # the margin. It holds still while the room and the cast turn beneath it.
    holder=bpy.data.objects.new('33 / Moving chronometer',None)
    col.objects.link(holder);holder.parent=support;holder.empty_display_size=4.
    for f,x,y,size in ((1719,36.8,85.8,.512),(1720,69.,85.8,.512),
                        (1721,143.,85.8,.512),(1722,202.,85.8,.512),
                        (1725,202.,85.8,.512),(1726,220.,86.8,.343),
                        (1727,207.,68.,.772),(1728,202.,47.4,1.),(1790,202.,47.4,1.)):
        holder.location=(x,-y,0.);holder.scale=(size,size,size)
        holder.keyframe_insert('location',frame=f);holder.keyframe_insert('scale',frame=f)
    _linear(holder)
    _lettering(col,holder,'DETONATION IN',.32,-7.41,4.329,36.681,'T33 legend',.32)
    b=A.Batch(col,'Chronometer / illuminated recess')
    rect(0.,0.,75.41,18.94,'T33 amber',.0)
    rect(.28,.0,74.82,.307,'T33 legend',.1)
    rect(.28,18.703,74.82,.307,'T33 legend',.1)
    _optic(b.finish(),holder)
    b=A.Batch(col,'Chronometer / first warning')
    for y in (85.69,95.3):rect(36.56,y,75.78,.725,'T33 alarm')
    rect(112.,85.61,.82,10.06,'T33 alarm')
    _optic(b.finish(),support,FIRST,FIRST+1)
    # Machined numerals: long chamfered zeros, narrow ones and a split
    # colon. The clock counts MINUTES AND SECONDS in the supplied footage.
    def numeral(x,ch):
        strokes={
            '0':[(1.45,0),(4.47,0),(5.72,1.33),(5.72,8.36),(4.47,9.66),(1.45,9.66),
                 (0.,8.36),(0.,1.33),(1.45,0.)],
            '1':[(1.1,1.68),(3.43,0.),(3.43,9.69)],
            '2':[(.02,1.39),(1.43,0.),(4.51,0.),(5.78,1.24),(5.78,3.68),(.02,8.35),(.02,9.65),(5.89,9.65)],
            '3':[(0.,.13),(4.42,.13),(5.65,1.33),(5.65,3.47),(4.52,4.61),
                 (2.05,4.61),(4.52,4.61),(5.65,5.79),(5.65,8.37),(4.37,9.68),(.1,9.68)],
            '8':[(1.53,4.67),(.11,3.28),(.11,1.39),(1.51,0.),(4.36,0.),
                 (5.74,1.36),(5.74,3.31),(4.38,4.67),(1.53,4.67),(.0,6.11),
                 (.0,8.33),(1.45,9.66),(4.45,9.66),(5.78,8.33),(5.78,6.11),(4.38,4.67)],
            '9':[(.97,9.56),(4.32,9.56),(5.78,8.19),(5.78,1.37),(4.31,0.),(1.49,0.),
                 (0.,1.34),(0.,3.61),(1.41,4.98),(5.68,4.98)]}
        if ch==':':
            for y in (6.72,11.45):rect(x,y,1.19,1.319,'T33 rebate',.267)
        else:
            pts=strokes[ch]
            for a,d in zip(pts,pts[1:]):
                if d==a:continue
                line(x+a[0],4.77+a[1],x+d[0],4.77+d[1],.913,'T33 rebate',.267)
            for a in pts:
                rect(x+a[0]-.368,4.77+a[1]-.366,.732,.732,'T33 rebate',.265)
    for a,z,txt in [(1719,1725,'31'),(1727,1731,'31'),(1732,1755,'30'),
                    (1756,1779,'29'),(1780,1790,'28')]:
        b=A.Batch(col,'Chronometer / 00:01:'+txt)
        for x,ch in zip((6.25,15.41,24.86,30.65,39.85,49.51,54.39,63.29),'00:01:'+txt):
            numeral(x,ch)
        _optic(b.finish(),holder,a,z)

def die(s,camera):
    for o in list(s.objects):
        if o.name.startswith('Die    /') and o.parent==camera:
            bpy.data.objects.remove(o,do_unlink=True)
    if len(ARM)!=(LAST-FIRST+1)*2:raise RuntimeError('S33 / incomplete forearm bake')
    col=A.make_collection(s,'33 / Mask unit • dial, hands, silk')
    _deck(s)
    _watches(s,col)
    _cables(col)
    _fill(s,col,camera)
    _housing(col,camera)
    s['S33 / stunt']='Mask rig and 161 free bodies. 1774 sash, 1775 clear; 31, 30, 29, 28 seconds.'
