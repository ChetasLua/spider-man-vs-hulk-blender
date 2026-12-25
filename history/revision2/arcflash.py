"""Gravity, native aerial second unit. Apply after plunge.
All axes and distances are in world metres. Existing stunt contacts and the
active silk endpoints are checked against the incoming FK before committing.
No scene handlers, media, compositor changes or external inputs.
"""
import bpy
from math import sin, cos, radians, pi, sqrt
from mathutils import Vector, Quaternion, Euler
from random import Random
from movement import V, X, Y, Z, unit, ease, rail, beat, Camera, Tracks, find_cast
from plunge import visible, linear, trajectory, resolve, shear, lump
from air import focus
import atrium as A

START,END=2188,2341
def label(o):
    return ' '.join(o.name.split())

def tilt(p,q,axis,angle):
    return Quaternion(q@axis,radians(angle))@p

def power(s):
    a=s.at('Hand.R')
    return a+unit(a-s.at('Forearm.R'))*.214

def checks(s,h,f):
    # The ram axis and tip are both held, not just the fist centroid.
    marks=[s.at('Forearm.R'), s.at('Hand.R'), s.end('Hand.R'),
           s.at('Index.01.R'), power(s)]
    if 2266<=f<=2286 or 2325<=f<=2339:
        marks.extend((s.at('Hand.L'),s.end('Hand.L')))
    if f<=2227 or 2292<=f<=2325:
        marks.extend((h.at('Chest'),h.skull(),h.at('UpperArm.R')))
    if 2309<=f<=2312:
        marks.append(h.at('Chest')+h.rot('Chest')@V(-.396,-.263,2.356))
    return marks

def boot(actor,c,sd,foot,knee,w):
    if w>0.:
        p=actor.at('Pelvis')
        actor.ik(sd,True,p+c.q@V(*foot),p+c.q@V(*knee),w)

def catch_air(c,s,h):
    f=c.f
    if f<=2227:
        launch=beat(f,2185,2190,2195,2201)
        boot(s,c,-1,(-.641,-.409,.264),(-.488,-.071,.16),.86*launch)
        boot(s,c,1,(-.074,-.446,-.356),(.163,-.482,.156),.77*launch)
        # A heel whips back before the centre of mass; maintain the
        # diagonal silhouette as the head clears the bottom of the shot.
        scissor=beat(f,2195,2199,2201,2204)
        boot(s,c,1,(.308,-.593,-.227),(.443,-.184,.133),.68*scissor)
        sh=s.at('UpperArm.L')
        s.ik(1,False,sh+c.q@V(.357,-.211,-.238),sh+c.q@V(.153,-.27,.136),.88*scissor)
        drag=beat(f,2191,2209,2221,2227)
        boot(h,c,-1,(.531,-.657,-.612),(-.019,-.709,.42),.73*drag)
        boot(h,c,1,(.688,-.217,-.432),(.668,.184,.298),.69*drag)
        return
    if f<=2291:
        # Extend on entry, fold across the mullion, uncoil from the web.
        w=beat(f,2227,2233,2237,2246)
        boot(s,c,-1,(.757,.13,.036),(.408,.26,.214),w*.74)
        boot(s,c,1,(.648,-.303,-.143),(.452,-.056,-.228),w*.89)
        w=beat(f,2248,2255,2258,2263)
        boot(s,c,1,(-.561,-.588,.006),(-.442,-.188,-.234),w*.77)
        boot(s,c,-1,(-.402,-.259,.298),(-.351,-.24,.326),w*.56)
        w=beat(f,2265,2270,2272,2277)
        boot(s,c,-1,(-.762,-.239,-.104),(-.428,.06,.193),w*.899)
        boot(s,c,1,(-.347,-.45,.238),(-.223,-.417,.129),w*.783)
        w=beat(f,2279,2283,2286,2290)
        boot(s,c,-1,(-.224,-.39,-.195),(-.477,-.02,-.011),w*.851)
        boot(s,c,1,(.202,-.518,.288),(.36,-.109,.314),w*.763)
        return
    if f<=2310:
        # Wind up from the pelvis. Keep the entire powered arm rigid in
        # world space and seat the clavicle back at its original socket.
        wt=1.-ease(f,2305,2309)
        if wt>0:
            wrist=s.at('Hand.R')
            old={k:s.rot(k) for k in ('Pelvis','Spine','Chest','Neck','Head','UpperArm.R')}
            twist,load,cant=rail(f,[(2292,21.,32.,7.),(2297,26.,36.,9.),
                                  (2303,15.,23.,8.),(2306,9.,13.,3.),(2309,0.,0.,0.)])
            for k,a,b in [('Pelvis',load,cant),('Spine',.48*load+.52*twist,cant*.75),
                          ('Chest',twist,cant*.47),('Neck',twist*.31,0.)]:
                s.rotate(k,tilt(old[k]@Quaternion(Z,radians(a*wt)),c.q,Z,-b*wt))
            s.rotate('Head',old['Head'])
            s.rotate('UpperArm.R',old['UpperArm.R'])
            s.move(wrist-s.at('Hand.R'))
            # Left hand coming round the ribs; no symmetrical runner's pose.
            shoulder=s.at('UpperArm.L')
            s.ik(1,False,shoulder+c.q@V(.065,-.273,-.398),
                    shoulder+c.q@V(.146,-.342,.096),.945*wt)
            s.fingers(1,(.345,.46,.53,.622,.441),5.,wt)
        w=beat(f,2291,2297,2303,2307)
        boot(s,c,-1,(-.463,-.601,.315),(-.364,-.382,.247),.843*w)
        boot(s,c,1,(.188,-.599,-.213),(.539,-.251,.346),.793*w)
        w=beat(f,2301,2305,2307,2309)
        boot(s,c,1,(.281,-.484,.191),(.619,-.114,.284),.981*w)
        boot(s,c,-1,(-.499,-.648,.288),(-.37,-.332,.19),.898*w)
        w=ease(f,2306,2309)
        if w:
            sh=s.at('UpperArm.L')
            s.ik(1,False,sh+c.q@V(-.121,-.217,-.151),sh+c.q@V(-.361,.114,.04),w*.977)
            s.fingers(1,(.71,.83,.844,.82,.68),3.6,w)
            boot(s,c,1,(-.174,-.736,-.111),(-.262,-.37,-.118),.82*w)
            boot(s,c,-1,(.336,-.641,.197),(.355,-.321,.22),.922*w)
        # The shoulder socket stays fixed. Pull the giant's elbow behind
        # the collar so the ram and radius read as one connected silhouette.
        a=h.at('UpperArm.R')
        h.ik(-1,False,a+c.q@V(-.339,-.732,-.385),
             a+c.q@V(-.31,-.29,-.44),.966*beat(f,2305,2309,2310,2311))
        w=beat(f,2296,2304,2309,2311)
        a=h.at('UpperArm.L')
        h.ik(1,False,a+c.q@V(.232,-.751,-.202),a+c.q@V(.468,-.167,.139),.904*w)
        h.fingers(1,(.849,.918,.941,.969,.747),3.,.85*w)
        boot(h,c,-1,(.785,-.758,-.208),(-.011,-.684,.226),.827*w)
        boot(h,c,1,(.838,-.466,-.345),(.571,-.032,.481),.744*w)
        return
    # The other side of the cut uses the original contact solve, including
    # the swept arm discharge. Only the free legs of the web shooter change.
    w=beat(f,2310,2312,2313,2316)
    boot(s,c,-1,(-.528,-.486,.035),(-.179,-.44,.159),.94*w)
    boot(s,c,1,(-.375,.087,-.261),(-.366,.2,.211),.78*w)
    w=beat(f,2317,2321,2323,2327)
    boot(s,c,-1,(-.045,-.582,.175),(-.386,-.17,.116),.909*w)
    boot(s,c,1,(-.198,-.189,-.186),(-.44,.149,.175),.671*w)
    w=beat(f,2324,2327,2331,2336)
    boot(s,c,1,(.308,-.607,-.246),(.331,-.213,.226),.815*w)
    boot(s,c,-1,(-.276,-.428,.167),(-.34,-.142,.205),.838*w)
    w=beat(f,2330,2334,2337,2342)
    boot(s,c,-1,(.247,-.444,-.208),(-.319,-.119,-.156),.826*w)
    boot(s,c,1,(.461,-.066,.299),(.094,-.284,.423),.776*w)

def counter(c,s,h):
    # Two world-space subjects, one moving optical centre. For the ascent
    # solve the far subject's new distance from the length of the real
    # separation vector. Ease out of the two-point solve before contact.
    f=c.f
    a=s.at('Hand.R')
    b=h.at('Chest')
    aa=c.uv(a);bb=c.uv(b)
    if aa is None or bb is None:return
    zoom,roll,dx,dy,hx,hy=rail(f,[
        (2292,1.11,-3.,7.,8.,7.,2.),(2295,1.137,-2.,12.,3.,8.,-1.),
        (2299,1.163,.5,14.,-8.,-4.,-1.),(2304,1.188,1.53,12.,1.,-16.,12.),
        (2306,1.124,1.,3.,6.,-19.,11.),(2307,1.016,-1.,0.,7.,-9.,9.),
        (2308,1.04,-2.,6.,8.,0.,0.),(2309,1.074,1.4,11.,9.,0.,0.),
        (2310,1.061,3.,4.,6.,0.,0.)])
    lens=c.l*zoom
    fac=480.*lens/c.width
    def ray(screen,x,y):
        return V((screen.x*.5+x-240.+480*c.sx)/fac,
                 (100.25-screen.y*.5-y+480*c.sy)/fac,-1.)
    one=ray(aa,dx,dy)*aa.z
    q=c.q@Quaternion(Z,radians(roll))
    w=1.-ease(f,2304,2308)
    if w:
        two=ray(bb,hx,hy)
        d=b-a
        t=two.dot(one)
        rad=t*t-two.length_squared*(one.length_squared-d.length_squared)
        if rad>.0001:
            two=two*((t+sqrt(rad))/two.length_squared)
            dq=unit(q@(two-one)).rotation_difference(unit(d))
            q=q.slerp(dq@q,w)
    c.write(p=a-q@one,q=q,l=lens)
    # Focus racks to the fist when the approaching shoulder catches it.
    goal=s.at('Chest').lerp(a,.23+.52*ease(f,2304,2309))
    focus(c,max(.79,c.uv(goal).z),5.35)

def optical(c,s,h):
    f=c.f
    if f<=2227:
        zoom,angle,x,y=rail(f,[(2188,1.062,4.,-4.,2.),(2194,1.048,7.,-1.,1.),
                      (2201,1.047,8.,-3.,1.),(2208,1.076,6.,-4.,-3.),
                      (2218,1.079,2.,-8.,-5.),(2223,1.,-3.,-12.,-6.),(2227,.987,-4.,-6.,1.)])
        q=c.q@Quaternion(Z,radians(angle))
        # A rise on the boom clears the passing stuntman at the near mark.
        lift=.425*beat(f,2196,2201,2203,2211)
        c.write(p=c.p+q@V(x*.008,lift+y*.009,0.),q=q,l=c.l*zoom)
        d=c.uv(s.at('Chest')) if f<=2201 else c.uv(h.at('Chest'))
        focus(c,max(.65,d.z if d else 1.),6.61)
    elif f<=2291:
        zoom,roll,x,y,z=rail(f,[(2228,1.034,2.3,.031,-.026,0.),
             (2236,1.052,1.8,-.024,.036,0.),(2250,1.04,1.6,-.138,.052,0.),
             (2263,1.036,1.2,.025,-.062,0.),(2270,1.07,-1.1,.017,-.031,0.),
             (2278,1.073,-1.2,.029,-.015,.013),(2284,1.09,-.3,-.035,-.049,.032),
             (2288,1.061,.4,.157,.061,-.096),(2291,1.153,2.8,-.246,.245,-.138)])
        c.write(p=c.p+c.q@V(x,y,z),q=c.q@Quaternion(Z,radians(roll)),l=c.l*zoom)
        goal=s.at('Chest').lerp(s.at('Hand.R'),.57*ease(f,2284,2289))
        focus(c,max(.7,c.uv(goal).z),6.76)
    elif f<=2310:
        counter(c,s,h)
    else:
        zoom,roll,dx,dy=rail(f,[(2311,1.011,2.,4.,6.),(2313,1.023,2.8,3.,4.),
            (2318,1.031,3.6,4.,-2.),(2321,1.031,4.,4.,-4.),(2326,1.023,5.,6.,0.),
            (2331,1.04,5.2,5.,-7.),(2334,1.072,5.,-6.,-8.),(2341,1.102,4.9,-17.,-5.)])
        q=c.q@Quaternion(Z,radians(roll))
        c.write(p=c.p+q@V(-dx*.018,dy*.018,0.),q=q,l=c.l*zoom)
        focus(c,max(1.,c.uv(s.at('Chest')).z),5.25)

def stunts(scene,marks,bank,out):
    cast=find_cast(scene,bank,out)
    shots={};pts={}
    for f in range(START,END+1):
        o=next(o for a,o in reversed(marks) if a<=f)
        c=Camera(o,bank(o),bank(o.data),f)
        s=cast[0].pose(f);h=cast[1].pose(f)
        before=checks(s,h,f)
        catch_air(c,s,h)
        after=checks(s,h,f)
        err=max((x-y).length for x,y in zip(before,after))*1000.
        out['locked_endpoints_mm']=max(out['locked_endpoints_mm'],err)
        if s.dirty:s.write()
        if h.dirty:h.write()
        optical(c,s,h)
        shots[f]=c
        pts[f]=(s.at('Chest'),h.at('Chest'),power(s),s.skull(),h.skull())
        if f in (2194,2218,2235,2254,2271,2288,2291,2294,2299,2304,2307,2309,2312,2317,2325,2334):
            uv={}
            for k,p in zip(('S','H','power','mask','jaw'),pts[f]):
                a=c.uv(p)
                if a:uv[k]=[round(a.x*.5,2),round(a.y*.5,2),round(a.z,3)]
            out['marks'][f]=uv
    assert out['locked_endpoints_mm']<.55,out['locked_endpoints_mm']
    return shots,pts


def colour(g,bs,port,v):
    sock=bs.inputs.get(port)
    if sock is None:return
    if sock.is_linked:
        n=A.node(g,'MixRGB','Pigment response',bs.location.x-213,bs.location.y+245)
        n.blend_type='MULTIPLY';n.inputs[0].default_value=1.
        n.inputs[2].default_value=(*v,1.)
        g.links.new(sock.links[0].from_socket,n.inputs[1]);g.links.new(n.outputs[0],sock)
    else:
        sock.default_value=tuple(sock.default_value[j]*v[j] for j in range(3))+(1.,)

def level(g,bs,port,v):
    sock=bs.inputs.get(port)
    if sock is None:return
    if sock.is_linked:
        n=A.node(g,'Math','Power trim',bs.location.x-218,bs.location.y-294)
        n.operation='MULTIPLY';n.inputs[1].default_value=v
        g.links.new(sock.links[0].from_socket,n.inputs[0]);g.links.new(n.outputs[0],sock)
        return n.inputs[1]
    if g.animation_data:
        path=sock.path_from_id('default_value')
        for fc in g.animation_data.drivers:
            if fc.data_path==path and fc.driver.type=='SCRIPTED':
                fc.driver.expression='('+fc.driver.expression+')*'+str(v)
                return
    sock.default_value*=v

def paint(scene,out):
    # Lower the haze contribution of the concrete and restore a blue-grey
    # reflected sky to the glass. Keep the high-frequency cloth and skin.
    arc={'Arc / core':((.072,.611,1.),3.81),'Arc / cyan':((.023,.488,1.),2.72),
         'Arc / wake':((.027,.392,.782),2.25)}
    for m in list(bpy.data.materials):
        if m.library or not m.use_nodes:continue
        name=label(m)
        g=m.node_tree
        skin=m.get('H2_organic_12','')
        for sh in list(g.nodes):
            if sh.type=='EMISSION':
                if name in arc:
                    rgb,energy=arc[name]
                    sh.inputs['Color'].default_value=(*rgb,1.)
                    sh.inputs['Strength'].default_value=energy
                elif name.startswith(('Skyline •','Rooftops /','Glimmer /','River /','Water tank /')):
                    # Distant surfaces have real relief but used to carry
                    # nearly the same brightness as the stratus sky.
                    colour(g,sh,'Color',(.459,.481,.442) if name.startswith('Skyline') else (.602,.601,.579))
                elif name.startswith('Interior •'):
                    colour(g,sh,'Color',(.524,.69,.81));level(g,sh,'Strength',.44)
                elif name.startswith('Strobe /'):
                    level(g,sh,'Strength',.76 if 'blue' in name else .41)
                elif name.startswith('Silk /'):
                    level(g,sh,'Strength',1.19)
                elif name.startswith(('Rooftop •','Leaves /','Canopy •','Road markings','Traffic •','Asphalt')):
                    level(g,sh,'Strength',.566)
                elif name.startswith(('Piers •','Panels •','Spalled beds','Grouted rim','Sooted concrete','Slate glazing')):
                    level(g,sh,'Strength',.702)
            if sh.bl_idname=='ShaderNodeVolumePrincipled':
                if name=='Corona / glowing vapour':
                    sh.inputs['Emission Color'].default_value=(.009,.634,1.,1.)
                    sh.inputs['Color'].default_value=(.129,.33,.694,1.)
                    level(g,sh,'Emission Strength',.566)
                if name=='A2 · Electric envelope':
                    sh.inputs['Emission Color'].default_value=(.098,.511,.975,1.)
                    level(g,sh,'Emission Strength',.591)
                if name=='A2 · Flyback':
                    sh.inputs['Emission Color'].default_value=(.111,.483,1.,1.)
                    level(g,sh,'Emission Strength',.41)
                if name=='A2 · Glacier':
                    level(g,sh,'Emission Strength',.625)
                    level(g,sh,'Density',.838)
            if sh.type!='BSDF_PRINCIPLED':continue
            if name.startswith(('GX 13','GX 14','GX 15')):
                k=int(name[3:5])-13
                sh.inputs['Emission Color'].default_value=(*[(.009,.514,.997),(.023,.609,1.),(.126,.667,1.)][k],1.)
                level(g,sh,'Emission Strength',[.24,.146,.113][k])
            elif name.startswith(('GX 01','GX 02','GX 03','GX 04','GX 05')):
                colour(g,sh,'Base Color',(1.329,1.203,.98))
                level(g,sh,'Roughness',1.16)
            elif name.startswith(('A2 · Ozone','A2 · Spark','A2 · Nitrogen')):
                sh.inputs['Emission Color'].default_value=(.061,.576,1.,1.)
                level(g,sh,'Emission Strength',.774)
            elif name.startswith(('R2 · S / Structural knit','R2 · S / Glove','R2 · S / Cowl')):
                colour(g,sh,'Base Color',(1.072,1.141,1.219) if 'Structural' in name else (1.081,.927,.963))
                level(g,sh,'Sheen Weight',1.096)
                level(g,sh,'Roughness',1.074)
                level(g,sh,'Specular IOR Level',.916)
            elif name.startswith('R2 · S / Optical grille'):
                colour(g,sh,'Base Color',(1.71,1.368,1.196))
                level(g,sh,'Emission Strength',1.76)
            elif name.startswith('R2 · S / Dorsal'):
                colour(g,sh,'Base Color',(1.178,.892,.846))
            elif skin in ('skin','face','vein','palm'):
                colour(g,sh,'Base Color',(1.21,1.127,.926))
                level(g,sh,'Roughness',1.138)
                level(g,sh,'Coat Weight',.526)
                level(g,sh,'Specular IOR Level',.765)
            elif name.startswith(('H / Torn','H / Welt','H / Unraveled')):
                colour(g,sh,'Base Color',(.43,.59,.643))
            elif name.startswith(('Slate glazing','Anodized mullions')):
                colour(g,sh,'Base Color',(.741,.932,1.06))
                level(g,sh,'Roughness',1.37)
            elif name.startswith(('Leaves /','Canopy •')):
                colour(g,sh,'Base Color',(.618,.664,.758))
                level(g,sh,'Specular IOR Level',.47)
            elif name.startswith('Grid / units'):
                colour(g,sh,'Base Color',(.52,.549,.561))
            elif name.startswith('A2 · Travertine'):
                colour(g,sh,'Base Color',(.729,.772,.796))
                level(g,sh,'Emission Strength',.244)
        if name in arc:out['arc_materials']+=1
    if scene.world and scene.world.use_nodes:
        # Separate broad strata, not the previous tight turbulent checker.
        g=scene.world.node_tree
        for n in list(g.nodes):
            if n.type=='TEX_NOISE':
                n.inputs['Scale'].default_value=1.854
                n.inputs['Roughness'].default_value=.548
                n.inputs['Detail'].default_value=5.38
            elif n.type=='VALTORGB' and len(n.color_ramp.elements)==4:
                for e,rgb in zip(n.color_ramp.elements,[(.274,.443,.519),(.579,.741,.799),
                                                        (1.16,1.264,1.205),(1.53,1.59,1.461)]):
                    e.color=(*rgb,1.)
            elif n.type=='BACKGROUND':
                colour(g,n,'Color',(.841,1.027,1.061))

def arcs(scene,col,pts,bank,out):
    for o in list(scene.objects):
        name=label(o)
        if o.type=='CURVE':
            if name.startswith('Plasma /'):
                # Rewrite the curves about their moving source, not the
                # global origin. Avoid overlong straight spokes at impact.
                n=int(name.split('/')[-1].strip().split('.')[0])
                end={2284:2291,2292:2308,2309:2310,2311:2318,2319:2324}.get(n)
                if end is None:continue
                tr=bank(o.data)
                o.data.bevel_depth*=.367 if n in (2309,2311) else .54
                for spline in o.data.splines:
                    ps=spline.points
                    if not len(ps):continue
                    for j,p in enumerate(ps):
                        p.radius*=.37+.63*(1.-j/max(1,len(ps)-1))**.57
                    for f in range(n,end+1):
                        amount=rail(f,[(2284,.82),(2288,.632),(2291,.86),(2292,.769),
                               (2304,.642),(2308,.414),(2309,.137),(2310,.22),
                               (2311,.47),(2313,.525),(2317,.391),(2324,.45)])[0]
                        root=Vector(tr.read(ps[0].path_from_id('co'),f,ps[0].co)[:3])
                        for j,p in enumerate(ps):
                            path=p.path_from_id('co')
                            v=Vector(tr.read(path,f,p.co)[:3])
                            v=root+(v-root)*amount
                            tr.push(path,f,(*v,1.),p.co)
                out['compressed_arcs']+=1
            elif name.startswith('48 / Ion rollover'):
                o.data.bevel_depth*=.734
            elif name.startswith('Restraint /'):
                o.data.bevel_depth*=1.092
            elif name.startswith('Ejection /'):
                o.data.bevel_depth*=.712
        if name=='Air / concussion':
            tr=bank(o)
            for f in range(2284,2328):
                k=rail(f,[(2284,.917),(2288,.817),(2291,1.206),(2292,.872),
                           (2299,.838),(2306,.499),(2308,.363),(2309,.179),(2310,.248),
                           (2311,.785),(2313,.822),(2316,.656),(2323,.61)])[0]
                old=Vector(tr.read('scale',f,o.scale))
                tr.push('scale',f,k*old,o.scale)
                p=pts[f][2] if f<=2312 else Vector(tr.read('location',f,o.location))
                tr.push('location',f,p,o.location)
        if o.type!='LIGHT':continue
        d=o.data
        if name=='Coil / spill':
            d.color=(.009,.522,1.);d.shadow_soft_size=.147
            tr=bank(d)
            # Do not allow the powered spill to travel hundreds of metres
            # during the shutter gap between two physical locations.
            for f in range(2283,2327):
                k=rail(f,[(2283,.68),(2288,.164),(2291,.396),(2292,.079),
                     (2303,.042),(2307,.018),(2309,.0034),(2310,.006),(2311,.178),
                     (2313,.261),(2317,.386),(2325,.34)])[0]
                old=tr.read('energy',f,(d.energy,))[0]
                tr.push('energy',f,(old*k,),(d.energy,))
                loc=bank(o)
                p=pts[f][2] if f<=2312 else pts[f][2].lerp(pts[f][1],ease(f,2312,2316))
                loc.push('location',f,p,o.location)
        elif name.startswith('GX • corona'):
            d.color=(.011,.546,1.)
            d.shadow_soft_size=max(d.shadow_soft_size,.056)
            ad=d.animation_data
            if ad:
                for fc in ad.drivers:
                    if fc.data_path=='energy' and fc.driver.type=='SCRIPTED':
                        fc.driver.expression='('+fc.driver.expression+')*.071'
        elif 'Radiating charge' in name:
            d.color=(.077,.582,1.)
        elif 'Trailing voltage' in name:
            d.color=(.078,.509,1.)
    # A finite, high-pressure blue pocket at the actual end of the powered
    # arm. Its heat falls quickly outside the radius of the knuckles.
    A.volume('Arc / ram pocket','28ceff',6.09,.044,fall=1.31)
    pocket=A.mist(col,A.ALL,'Arc / ram pocket',(0,0,0),(.251,.256,.253))
    visible(pocket,2285,2315)
    tr=bank(pocket)
    for f in range(2285,2316):
        k=rail(f,[(2285,.24),(2288,.815),(2291,1.38),(2292,.843),(2299,.97),
             (2306,.655),(2307,.64),(2309,.483),(2310,.557),(2311,1.376),
             (2312,1.986),(2313,1.11),(2315,.043)])[0]
        tr.push('location',f,pts[f][2],pocket.location)
        tr.push('scale',f,(k,k,k),pocket.scale)

def lightset(col,pts):
    # Bounced sky, travelling with the stunt lifts. No source is parented
    # to the camera. Lights are soft rectangles; peak values are in watts.
    def travel(tag,lo,hi,actor,off,size,powers,rgb):
        lamp=A.lamp(col,A.ALL,tag,(0,0,0),(0,0,-1),1.,rgb,size)
        visible(lamp,lo,hi)
        lamp.rotation_mode='QUATERNION'
        lamp.rotation_quaternion=(-Vector(off)).to_track_quat('-Z','Y')
        for f in range(lo,hi+1):
            lamp.location=pts[f][actor]+Vector(off)
            lamp.data.energy=rail(f,powers)[0]*{2188:.63,2228:.247,2292:.045 if actor else .071,2311:.463}[lo]
            lamp.keyframe_insert('location',frame=f);lamp.data.keyframe_insert('energy',frame=f)
        linear(lamp);linear(lamp.data)
    travel('45 / cold reveal',2188,2227,1,(-2.714,-2.67,-1.847),(3.93,2.71),
           [(2188,448.),(2209,388.),(2219,268.),(2227,177.)],(.906,.952,1.))
    travel('45 / lift on crimson',2188,2203,0,(-1.835,-1.19,-1.373),(2.16,2.87),
           [(2188,209.),(2195,185.),(2202,91.)],(.877,.913,1.))
    travel('46 / overcast return',2228,2291,0,(-1.878,-.349,2.336),(2.51,1.687),
           [(2228,171.),(2240,212.),(2255,242.),(2272,182.),(2287,126.),(2291,81.)],(.807,.903,1.))
    travel('47 / blue skylight',2292,2310,0,(-1.727,-.734,-1.385),(2.687,3.119),
           [(2292,249.),(2299,269.),(2304,201.),(2309,130.)],(.68,.843,1.))
    travel('47 / windward cheek',2292,2310,1,(-2.431,-2.98,-1.797),(2.79,2.17),
           [(2292,429.),(2303,385.),(2308,216.),(2310,132.)],(.992,.938,.798))
    travel('48 / silver bounce',2311,2341,0,(-1.838,-2.697,1.34),(2.93,1.86),
           [(2311,176.),(2321,191.),(2331,168.),(2341,38.)],(.761,.866,.998))
    for lo,hi,tag,p,at,size,energy,rgb in [
        (2292,2310,'47 / bright limestone',(-247.48,-4.35,-5.19),(-249.21,-4.35,-5.19),
         (6.3,18.2),1576.,(.727,.888,1.)),
        (2228,2291,'46 / park break',(219.2,-15.,62.),(244.,11.,-8.),
         (64.,48.),31132.,(1.,.917,.816)),
        (2311,2341,'48 / upper bank',(506.7,-4.3,7.92),(511.1,.1,1.1),
         (8.6,13.85),259.,(.648,.791,.864))]:
        ob=A.lamp(col,A.ALL,tag,p,at,energy,rgb,size)
        visible(ob,lo,hi)

def quarry():
    # The library established by plunge is reused on both sides of the cuts.
    for m in list(bpy.data.materials):
        if m.name.startswith('A2 · '):A.MAT.setdefault(m.name[5:],m)
    A.mat('Wet slag','313a40',.724,.086,'14191e',(5.7,2.1,9.1))
    A.mat('Break face','a9a697',.853,.067,'43494b',(4.1,3.6,6.2))
    A.mat('Chalk edge','dadbce',.726,.061,'666862',(3.1,8.3,6.1))
    A.mat('Manganese','76848a',.355,.763)
    A.mat('Glaze','7396a1',.163,.684)
    A.mat('Mica','bfc7bd',.214,.643)
    A.mat('Room','162029',.755,.086)
    A.mat('Filament','cee0e1',.241,.334,em=.418)
    A.mat('Gravel','606063',.884,.075,'2d373c',(1.31,1.84,.761))
    A.mat('Lane','bdbb9f',.806,.058)
    A.mat('Sun on roof','8b999c',.616,.213)
    A.mat('Lake','24445a',.281,.37,'122739',(.23,.96,.691))
    A.mat('Wake','637c8c',.219,.42)
    A.mat('Path','937f66',.827,.031)
    A.mat('Copse','475440',.894,.033,'2d3430',(.53,.67,.33))
    for i,a in enumerate(['544f30','6c643b','765f37','595e3e','424c34','404d3c','505337']):
        A.mat('Crown'+str(i),a,.878,.027,'303a30',(1.51,.895,1.43))
    for i,a in enumerate(['24394a','354c5d','3e5561','273d4e','53646c','6e818a','849594']):
        A.mat('Bank'+str(i),a,.626,.135,em=.511)

def rib(b,r,center,length,angle,depth=.962):
    # Generate each broken terrace in its own local basis so that the
    # jagged return, conduit, dust and exposed edging inherit its rotation.
    n=len(b.v)
    shear(b,r,(0.,0.,0.),length,depth,.36,'Break face',.226)
    b.box((0,.065,-.247),(length-.18,.47,.175),'Wet slag')
    b.box((0,-.119,-.233),(length-.25,.07,.134),'Foundry')
    for sd in (-1,1):
        b.box((0,.17*sd,.166),(length-.31,.089,.081),'Chalk edge')
    for i in range(int(length*1.31)):
        x=i*.74-length*.45
        b.box((x,-.061,.198),(.701,.514,.067),r.choice(['Break face','Portland','Grit']))
        if i%3==1:
            b.line([(x,.23,.17),(x,.2,.76),(x-.241,.081,1.06)],.016,'Rebar')
    q=Euler(angle).to_matrix()
    for j in range(n,len(b.v)):b.v[j]=tuple(Vector(center)+q@Vector(b.v[j]))

def broken_hall(col,r):
    u=r.uniform
    for base,lo,hi in [(0.,2188,2227),(-240.,2292,2310)]:
        b=A.Batch(col,'Pressure / severed lintels '+str(lo))
        # Large, staggered voids between floors replace the rectangular rim
        # of the old opening. Bolt plates and dangling copper catch skylight.
        for x,y,z,l,a in [(-4.4,-.76,1.62,5.26,-.318),(3.67,-1.01,-1.68,5.22,.239),
               (-3.59,-1.37,-5.32,5.78,-.518),(4.27,-.85,-8.5,6.03,.314),
               (-.83,-1.28,-10.26,4.18,-.081),(1.27,-.716,5.19,6.37,.112)]:
            rib(b,r,(base+x,y,z),l,(u(-.33,.42),a,u(-.29,.29)),u(.76,1.67))
            for t in (-1,1):
                foot=V(base+x+t*.32*l,y+.17,z)
                head=foot+V(u(-1.7,1.47),u(-.87,.21),u(2.13,4.01))
                b.bar(foot,head,.16,.25,'Foundry')
                b.bar(foot-.127*Y,head-.131*Y,.195,.042,'Manganese')
                for j in range(3):
                    a=foot+V(u(-.15,.15),-.21,0)
                    b.line([a,a+V(.14,-.141,-.27),a+V(.28,-.31,-u(.67,2.28))],.018,'Rebar')
            for j in range(55):
                s=u(.032,.294)
                p=V(base+x+u(-.55,.55)*l,y+u(-.55,.86),z+u(-.27,.14))
                lump(b,r,p,(s*1.71,s,s*.71),r.choice(['Break face','Portland','Chalk edge','Wet slag']))
        # A few jagged sections of a curtain-wall are still attached.
        for j in range(28):
            x=base+u(-5.93,5.98);z=r.choice([1.54,-1.72,-5.09])
            a=V(x,u(-.847,.02),z)
            b.bar(a,a+V(u(-.71,.62),u(-.33,.24),u(.5,3.17)),.062,.084,'Iron')
            for i in range(4):
                v=a+V(i*.104,0.,.02)
                n=b.push([v,v+X*u(.079,.23),v+V(u(.04,.21),.053,u(.19,.97))])
                b.poly((n,n+1,n+2),r.choice(['Cobalt','Glaze','Mica']))
        visible(b.finish(),lo,hi)
    # Loose mineral fines, ballast and short lengths of reinforcing bar.
    for sn,lo,hi,x0 in [(45,2188,2227,0.),(47,2292,2310,-240.)]:
        for j in range(21):
            b=A.Batch(col,'Aggregate / %d.%02d'%(sn,j))
            for i in range(23):
                p=V(u(-1.92,1.78),u(-1.46,1.32),u(-1.71,1.42))
                s=u(.014,.127) if i else u(.19,.47)
                lump(b,r,p,(s*1.28,s*.81,s),r.choice(['Grit','Portland','Sand wash','Wet slag','Break face']))
            pos=V(x0+u(-8.61,7.35),u(-6.27,-1.11),u(-11.6,-.36))
            v=V(u(-2.37,1.87),u(-4.7,-.82),u(-5.38,-2.93))
            trajectory(b.finish(),lo,hi,lo+6,pos,v,V(0,0,-9.74),
                       Euler((u(-3,3),u(-2,2),.66)).to_quaternion(),(u(-2.,2.),1.31,u(-1.,1.)))

def downstage(col,shots,bank,r):
    u=r.uniform
    for o in list(bpy.data.objects):
        k=label(o)
        if o.library:continue
        if k.startswith('A2 · Limestone dust') and o.location.x < -200.:
            o.location.y+=1.188
            o.delta_scale=(.885,.59,.837)
        if k.startswith('A2 · Rim 2292'):o.data.energy*=.21
        if k.startswith('Parapet / east /'):o.location+=V(3.6,2.1,-16.4)
        if k.startswith('Right bay /'):o.location+=V(6.27,3.8,-4.5)
        if k.startswith('Left bay /'):o.location+=V(-.9,-.4,-1.57)
        if k.startswith('Corner return /'):o.location+=V(1.61,-.18,-3.)
        if k.startswith('South block /'):o.location.x-=67.4
        if k.startswith('East block /'):o.location.x+=57.6
        if k.startswith('Gantry /'):o.location.x-=51.33
        if k.startswith('Grid / emergency') or k.startswith('Emergency /'):
            o.location.x-=25.13
            if o.type=='LIGHT':o.data.shadow_soft_size=1.118
        if k.startswith('Island / spires'):
            o.location.x+=500.*.34;o.scale.x*=.66
            o.location.y+=23.16;o.location.z+=.24
        if k.startswith('Hudson / river'):o.location.z-=12.6
        if k.startswith('South bank /'):
            o.location.y+=13.64;o.location.z+=.65
        if k.startswith('Fall / 48'):
            # Break up the even shower of chunky blocks against the sky.
            o.delta_scale=o.delta_scale*u(.341,.792)
        elif k.startswith('Fall / 45'):
            o.delta_scale=o.delta_scale*u(.48,.889)
        elif k.startswith('Rivet /'):
            o.delta_scale=o.delta_scale*u(.49,.811)
        if k.startswith('A2 · 46 / Parted column'):
            rows=[(2228,-8.37,.12,-.595),(2239,-6.34,.04,-.41),(2250,-2.81,-.07,-.163),
                  (2258,-1.24,.05,-.12),(2264,-.44,.09,-.34),(2278,-.947,.16,-.572),(2291,-1.71,.27,-.938)]
        elif k.startswith('A2 · 46 / Plunging terrace'):
            rows=[(2228,-3.816,.746,-.781),(2243,-2.16,.664,-.711),
                  (2256,-.919,.412,-.569),(2278,-.234,.118,-.321),(2291,.127,-.375,-.115)]
            o.delta_scale=(.96,1.246,1.198)
        elif k.startswith('A2 · 46 / Fallen core'):
            rows=[(2228,-2.09,-.13,-.21),(2244,-1.99,-.44,-.128),
                  (2254,-1.64,-.783,-.175),(2263,.128,-.071,-.04),
                  (2272,.637,-.039,-.21),(2282,.422,.08,-.28),(2291,.145,.113,-.41)]
            # Small guide rail and damaged corner profile, in the same
            # rigid-body space as the travelling glazed transom.
            b=A.Batch(col,'46 / Crumbling edge of transom')
            for sd in (-1,1):
                for j in range(58):
                    x=u(-2.24,2.18);z=u(-.141,.296);s=u(.058,.263)
                    p=V(x,sd*u(2.124,2.297),z)
                    lump(b,r,p,(s*1.59,s,s*.872),r.choice(['Portland','Break face','Chalk edge']))
                for j in range(12):
                    x=u(-2.091,2.006);y=sd*u(1.66,2.05)
                    b.line([(x,y,.221),(x+.044,y+.104,.223),(x+u(-.12,.23),y+.241,.224)],.005,'Grit',4)
                x=sd*2.078
                b.box((x,0,.188),(.166,3.26,.067),'Manganese')
                b.box((x+sd*.081,0,.203),(.031,3.19,.081),'Grit')
            o2=b.finish();o2.parent=o;visible(o2,2228,2291)
        elif k.startswith('Displaced / steel panel'):
            rows=[(2261,0.,0.,0.),(2267,-.327,-.174,.017),
                  (2270,-1.489,-.576,.012),(2279,-1.65,-.742,-.112)]
        elif k.startswith('A2 · 48 / Return wipe'):
            rows=[(2322,-.389,-.242,.18),(2326,-.611,-.134,.147),
                  (2332,-.192,.02,.009),(2337,.34,.14,-.03),(2341,.63,.19,-.102)]
            o.delta_scale=(.682,.716,.738)
        elif k.startswith('Sheared slab / 02'):
            rows=[(2320,.96,.035,.18),(2327,.74,.128,.44),(2333,.314,.242,.58)]
        else:continue
        tr=bank(o)
        for f in range(rows[0][0],rows[-1][0]+1):
            orig=Vector(tr.read('location',f,o.location))
            tr.push('location',f,orig+Vector(rail(f,rows)),o.location)

def park(col,r):
    # Move the two high central buildings below the green, opening the view
    # past the ambulance column. The surrounding parapets stay three-dimensional.
    u=r.uniform
    roofs=A.Batch(col,'46 / Plant and water tanks')
    for o in list(bpy.data.objects):
        k=label(o)
        if o.type!='MESH' or o.library or k not in ('Grid / upper floors','Grid / rooftop plant'):continue
        me=o.data
        for v in me.vertices:
            if 234.46<v.co.x<261.54 and -3.58<v.co.y<27.58:v.co.z-=83.28
        me.update()
        if not k.endswith('upper floors'):continue
        # The stage builder laid down the grid as eight-vertex closed boxes.
        for j in range(0,len(me.vertices)-7,8):
            a=me.vertices[j].co;b=me.vertices[j+6].co
            if b.x-a.x<10.1 or abs((b.z-a.z)-.42)>.02 or b.z<0.:continue
            x=(a.x+b.x)*.5;y=(a.y+b.y)*.5;z=b.z
            if not 130<x<365 or not -66<y<81:continue
            for sd in (-1,1):
                for i in range(4):
                    p=V(x+sd*3.37,y+i*1.998-3.218,z)
                    roofs.box(p+.49*Z,(1.845,1.751,.928),'Wet slag')
                    roofs.box(p+.951*Z,(1.769,1.675,.046),'Sun on roof')
                    roofs.rod(p+.961*Z,p+1.083*Z,.652,'Iron',10)
                    roofs.rod(p+1.085*Z,p+1.109*Z,.404,'Grit',8)
                roofs.rod((x+sd*2.33,y-7.9,z+.41),(x+sd*2.33,y+7.9,z+.41),.117,'Manganese',6)
            if r.random()<.66:
                p=V(x+.71,y+6.21,z)
                roofs.rod(p,p+2.18*Z,1.156,'Gravel',10)
                roofs.rod(p+2.17*Z,p+2.81*Z,1.21,'Foundry',10,.133)
    o=roofs.finish()
    if o:visible(o,2228,2291)
    b=A.Batch(col,'46 / Park between concrete canyons')
    b.box((248.,12.,-16.642),(27.43,30.22,.548),'Copse')
    # A rippled reservoir, including a stepped stone rim.
    lake=V(241.6,17.21,-16.213)
    count=73
    for j in range(count):
        a=2*pi*j/count
        radius=1.+.17*sin(3*a)+.076*cos(6*a)+.049*sin(11*a)
        v=V(13.16*cos(a),9.33*sin(a),0)*radius
        n=b.push([lake+v,lake+v*1.05+.163*Z,lake+v*1.09+.204*Z])
        if j:
            b.poly((n-3,n,n+1,n-2),'Gravel')
            b.poly((n-2,n+1,n+2,n-1),'Path')
    i=n-3*(count-1)
    b.poly((n,i,i+1,n+1),'Gravel');b.poly((n+1,i+1,i+2,n+2),'Path')
    center=b.push([lake])
    for j in range(count):b.poly((center,i+3*j,i+3*((j+1)%count)),'Lake')
    for j in range(92):
        a=u(0.,pi*2);k=u(.12,.898)
        p=lake+V(k*11.3*cos(a),k*8.15*sin(a),u(.006,.031))
        b.box(p,(u(.21,.913),u(.018,.064),.012),'Wake',(0.,0.,u(-.16,.36)))
    for j in range(43):
        x=149.+j*5.21
        for y in (-10.42,-7.22):
            b.box((x,y,-16.89),(2.724,.123,.041),'Lane')
        if j%7==0:
            for i in range(8):b.box((x-.483*i,-8.57,-16.871),(.29,6.79,.05),'Lane')
    # Autumn crowns with independent satellite branches and colour patches.
    for j in range(138):
        x=u(194.,315.);y=u(-3.693,44.26)
        if ((x-lake.x)/12.29)**2+((y-lake.y)/8.75)**2<1.:continue
        if abs(x-248.)>15. and r.random()<.51:continue
        z=u(-11.73,-7.46);s=u(.63,1.89)
        base=V(x,y,z)
        b.rod((x,y,-16.617),base,s*.112,'Rebar',5,s*.058)
        key=r.randrange(7)
        for t in range(9):
            p=base+V(u(-.72,.81),u(-.62,.79),u(-.47,.61))*s
            d=s*u(.57,1.66)
            lump(b,r,p,(d*1.54,d*1.37,d),'Crown'+str(key if t%4 else r.randrange(7)))
    visible(b.finish(),2228,2291)

def throw(o,lo,hi,f0,origin,speed,spin,g=9.79):
    # The piece remains exactly in the building until the pressure front
    # reaches it. It then has an independent centre of mass and angular rate.
    visible(o,lo,hi)
    o.rotation_mode='QUATERNION'
    for f in range(max(lo,f0-1),hi+2):
        t=max(0.,(f-f0)*1001./24000.)
        o.location=origin+t*speed-Z*(.5*g*t*t)
        o.rotation_quaternion=Euler(tuple(t*x for x in spin)).to_quaternion()
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    linear(o)

def split_bays(col,r,out):
    # Pull disconnected closed solids from the actual two curtain-wall bays
    # struck by the giant. Preserve all face materials and initial transforms.
    import bmesh
    u=r.uniform
    parts={}
    for o in list(bpy.data.objects):
        if o.type!='MESH' or o.library or o.data.library:continue
        k=label(o)
        if not k.startswith('Impact / curtainwall /') or 'crumbled edge' in k:continue
        me=o.data;bm=bmesh.new()
        bm.from_mesh(me);bm.verts.index_update()
        gone=set();seen=set()
        R=o.rotation_euler.to_matrix()
        for seed in bm.verts:
            if seed in seen or abs(seed.co.x-6.9)>3.5 or abs(seed.co.z-3.13)>2.28:continue
            vs=set([seed]);search=[seed]
            while search:
                v=search.pop()
                for e in v.link_edges:
                    other=e.other_vert(v)
                    if other not in vs:vs.add(other);search.append(other)
            seen.update(vs)
            coords=sorted(vs,key=lambda a:a.index)
            c=sum((a.co for a in coords),V(0,0,0))/len(vs)
            if ((c.x-6.84)/2.29)**2+((c.z-3.14)/1.914)**2>1. or c.y>1.03:continue
            if len(vs)>32 or any(abs(v.co.x-c.x)>1.67 or abs(v.co.z-c.z)>2.1 for v in vs):continue
            gone.update(vs)
            group=(round(c.x*.99),round(c.z*1.16),int(c.y>.032))
            verts,faces,ix,mats=parts.setdefault(group,([],[],[],[]))
            index={v:j+len(verts) for j,v in enumerate(coords)}
            verts.extend(o.location+R@v.co for v in coords)
            fs={f for v in coords for f in v.link_faces}
            for face in sorted(fs,key=lambda a:a.index):
                faces.append(tuple(index[v] for v in face.verts))
                m=me.materials[face.material_index]
                if m not in mats:mats.append(m)
                ix.append(mats.index(m))
        if gone:
            bmesh.ops.delete(bm,geom=list(gone),context='VERTS')
            bm.to_mesh(me);me.update()
        bm.free()
    for i,(verts,faces,ix,mats) in enumerate(parts.values()):
        center=sum(verts,V(0.,0.,0.))/len(verts)
        me=bpy.data.meshes.new('48 / Window implosion %02d'%i)
        me.from_pydata([v-center for v in verts],[],faces)
        for mat in mats:me.materials.append(mat)
        me.polygons.foreach_set('material_index',ix);me.update()
        o=bpy.data.objects.new(me.name,me);col.objects.link(o)
        handed=-1. if i%4 else 1.
        v=V(handed*u(2.22,6.874),(center.y+.14)*1.86+u(-.79,1.13),u(-6.72,1.52))
        if max((p-center).length for p in verts)>1.19:
            v.z-=5.713;v.y=max(.314,v.y)
        throw(o,2311,2341,2321+i%3,center,v,(u(-4.,3.),u(-4.,5.),u(-4.,4.)))
    out['released_panes']=len(parts)

def drift(col,r):
    # Turbulence in the object volume. Both smoke attenuation and scattered
    # daylight roll off radially, avoiding a visible boundary on the cloud.
    u=r.uniform
    A.volume('Failure / cement','a6b3ba',.083,.335,fall=1.46)
    A.volume('Failure / beam haze','94a5ab',.023,.096,fall=1.67)
    for key in ('Failure / cement','Failure / beam haze'):
        g=A.MAT[key].node_tree
        src=g.nodes.get('Beam domain')
        noise=A.node(g,'TexNoise','Eddies',-653,-327)
        noise.inputs['Scale'].default_value=4.41
        noise.inputs['Detail'].default_value=4.27
        noise.inputs['Roughness'].default_value=.568
        A.wire(g,src,'Generated',noise,'Vector')
        mask=A.node(g,'MapRange','Suspended grit',-328,-334)
        for i,v in enumerate((.275,.71,.043,2.71)):mask.inputs[i+1].default_value=v
        mask.clamp=True;A.wire(g,noise,'Fac',mask,0)
        for j,key2 in enumerate(('Density','Emission Strength')):
            n=g.nodes.get(key2+' · local')
            m=A.node(g,'Math','Turbulent '+key2,155,-226-j*192)
            m.operation='MULTIPLY'
            g.links.new(n.inputs[0].links[0].from_socket,m.inputs[0])
            g.links.new(mask.outputs[0],m.inputs[1]);g.links.new(m.outputs[0],n.inputs[0])
    # Collapse in two beats: primary impact high in the tower, secondary
    # loss of the lintel at the bottom of the pilot opening.
    for t0,origin,number in [(2321,V(511.11,-.14,2.647),19),(2335,V(511.16,-.686,.761),23)]:
        for j in range(number):
            b=A.Batch(col,'48 / Blast %d • %02d'%(t0,j))
            w=u(.089,.364)
            for i in range(15):
                p=V(u(-.27,.29),u(-.63,.69),u(-.63,.57))
                s=w if not i else w*u(.088,.512)
                if i%5==1:
                    n=b.push([p,p+V(s*.38,s*1.12,.012),p+V(.025,-s*.84,.084)])
                    b.poly((n,n+1,n+2),r.choice(['Glaze','Mica','Cobalt']))
                else:
                    lump(b,r,p,(1.58*s,s,.719*s),r.choice(['Break face','Wet slag','Grit','Chalk edge']))
            off=V(u(-.12,.28),u(-1.53,1.54),u(-1.27,.918))
            v=V(u(-11.713,-2.371),off.y*u(.52,3.18)-1.12,off.z*u(1.27,3.56)-2.09)
            t=t0+r.randrange(3)
            throw(b.finish(),t,2341,t,origin+off,v,(u(-6.,6.),u(-5.,4.),u(-7.,6.)))
        for j in range(4):
            fog=A.mist(col,A.ALL,'Failure / cement',(0,0,0),(1.,1.,1.))
            t=t0+(j%3)
            visible(fog,t,2341)
            p=origin+V(-.12,u(-1.23,1.08),u(-.97,1.12))
            v=V(u(-5.233,-2.124),u(-2.24,2.31),u(-2.22,.895))
            if t0==2321:v=V(v.x*.577,v.y*.5,v.z+.961)
            for f in range(t,2343):
                dt=(f-t)*1001./24000.
                k=.116+min(1.724 if t0==2321 else 2.497,(dt*5.6)**.78*1.216)
                fog.scale=(k*1.314,k*.956,k*1.29)
                fog.location=p+v*(dt/(1.+.37*dt))-Z*(1.781*dt*dt)
                fog.rotation_euler=(dt*.55,j*.96+dt*.19,dt*.841)
                for a in ('location','scale','rotation_euler'):fog.keyframe_insert(a,frame=f)
            linear(fog)
    for lo,hi,p,size in [(2188,2227,(.13,-2.63,-7.965),(8.14,2.45,6.03)),
        (2292,2310,(-237.87,-.84,-4.36),(6.43,1.14,7.84)),
        (2311,2341,(509.62,6.93,1.17),(3.28,7.41,11.63))]:
        fog=A.mist(col,A.ALL,'Failure / beam haze',p,size)
        visible(fog,lo,hi)

def skyline(col,r):
    u=r.uniform
    b=A.Batch(col,'48 / Upper East Side')
    # Individual parapets, setbacks, beacon masts and mechanical floors.
    for j in range(19):
        y=55.6+j*8.25
        for i in range(-27,18):
            x=495.+i*3.799-j*.92
            w=u(1.26,3.74);d=u(2.13,4.67)
            z=u(-21.14,-15.3)-j*.511+1.77*sin(i*.63)
            if r.random()<.046:z+=u(1.28,4.681)
            m='Bank'+str(min(4,int(.136*j+r.random()*2.68)))
            b.box((x,y,z-7.5),(w,d,15.),m)
            b.box((x,y,z+.045),(w*1.032,d*1.015,.089),'Bank4')
            b.box((x-.226*w,y-.173*d,z+.24),(w*.481,d*.457,.434),'Bank3')
            if r.random()<.22:b.rod((x,y,z),(x,y,z+u(.68,2.29)),.055,'Bank2',5,.016)
            for k in range(8):
                b.box((x,y-d*.5-.019,z-.416-k*.724),(w*.866,.084,.125),
                      'Bank'+str(r.choice([1,2,3,4,4,5,6])))
    visible(b.finish(),2311,2341)
    for lo,hi,name,center,radii,glow,density in [
        (2311,2341,'Atlantic air',(469.,148.,-19.7),(287.,118.,42.),.00355,.00583),
        (2228,2291,'Park air',(253.,11.,24.),(141.,97.,28.),.00281,.00915)]:
        A.volume(name,'a2b9c7',glow,density,fall=1.21)
        visible(A.mist(col,A.ALL,name,center,radii),lo,hi)

def silk(scene,col,bank,out):
    r=Random(817)
    for o in list(scene.objects):
        if o.type!='CURVE' or not label(o).startswith('Restraint /'):continue
        ps=o.data.splines[0].points
        if len(ps)<5:continue
        tr=bank(o.data)
        cu=bpy.data.curves.new('45 / Torn silk %02d'%out['silk_splits'],'CURVE')
        cu.dimensions='3D';cu.bevel_depth=r.uniform(.00191,.00431)
        cu.bevel_resolution=1;cu.materials.append(A.MAT['Filament'])
        ob=bpy.data.objects.new(cu.name,cu);col.objects.link(ob)
        visible(ob,2188,2227)
        sp=cu.splines.new('POLY');sp.points.add(len(ps)-1)
        dst=bank(cu)
        angle=r.uniform(0.,2*pi);sag=r.uniform(.082,.234)
        for j,p in enumerate(sp.points):
            t=j/(len(ps)-1);p.radius=.93-.584*t
            old=ps[j];path=old.path_from_id('co')
            for f in range(2188,2228):
                v=Vector(tr.read(path,f,old.co)[:3])
                phi=angle+6.2*t+.223*(f-2188)
                v+=sin(t*pi)*V(.092*cos(phi),.062*sin(phi),-sag+.064*cos(2*phi))
                dst.push(p.path_from_id('co'),f,(*v,1.),p.co)
        out['silk_splits']+=1

def apply(scene,ctx):
    if ctx['take']!='Gravity':return {}
    out=dict(actors=[],preserved=[],locked_endpoints_mm=0.,marks={},
             compressed_arcs=0,arc_materials=0,silk_splits=0)
    marks=sorted([(m.frame,m.camera) for m in scene.timeline_markers if m.camera],key=lambda pair:pair[0])
    cuts={f for f,o in marks}
    assert {2188,2228,2292,2311}<=cuts
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,START,END,cuts)
        return banks[o]
    col=A.make_collection(scene,'08   /   Gravity • Arc flash')
    shots,pts=stunts(scene,marks,bank,out)
    paint(scene,out)
    quarry()
    arcs(scene,col,pts,bank,out)
    lightset(col,pts)
    silk(scene,col,bank,out)
    downstage(col,shots,bank,Random(81113))
    broken_hall(col,Random(52892))
    park(col,Random(926))
    skyline(col,Random(945003))
    split_bays(col,Random(64843),out)
    drift(col,Random(64144))
    if scene.render.use_motion_blur:
        ad=scene.animation_data
        act=ad.action if ad else None
        if not act or not any('motion_blur_shutter' in c.data_path for c in act.fcurves):
            for f,v in [(2188,.44),(2227,.44),(2228,.505),(2284,.505),(2291,.427),
                    (2292,.412),(2306,.406),(2308,.312),(2309,.19),(2310,.253),
                    (2311,.381),(2321,.366),(2331,.429),(2341,.478)]:
                scene.render.motion_blur_shutter=v
                scene.keyframe_insert('render.motion_blur_shutter',frame=f)
            for fc in scene.animation_data.action.fcurves:
                if fc.data_path=='render.motion_blur_shutter':
                    for p in fc.keyframe_points:p.interpolation='LINEAR'
    out['keys']=sum(tr.commit() for tr in banks.values())
    out['new_objects']=len(col.objects)
    out['new_vertices']=sum(len(o.data.vertices) for o in col.objects if o.type=='MESH')
    scene.frame_set(START)
    print('ARCFLASH',out['new_vertices'],'new vertices;',out['released_panes'],
          'released assemblies;',out['locked_endpoints_mm'],'mm attachment error',flush=True)
    return out
