"""High-wire unit. Physical reprise of the swing, collar inserts and shove.
All drawing coordinates are blocking marks for a 960 x 401 gate, not pixels.
Independent FK, editable cameras, real dust volumes and rigid stone fragments.
"""
from math import radians, sin, cos, pi
from random import Random
import bpy
from mathutils import Quaternion, Vector
from movement import V, R, X, Y, Z, Camera, Tracks, find_cast, unit, beat, ease, rail, suf, limit
from escape import mark, screen_guard, audit, arm_len

def iris(c,d,stop):
    a=c.ob.data.dof
    a.focus_object=None
    a.use_dof=True
    for k,x in [('focus_distance',max(.12,d)),('aperture_fstop',stop)]:
        c.d.push('dof.'+k,c.f,(x,),(getattr(a,k),))

def anchor(p,sd,leg=False):
    a=suf(sd)
    tip=('Foot' if leg else 'Hand')+a
    return p.at(tip),p.at(('Shin' if leg else 'Forearm')+a),p.rot(tip)

def plant(p,sd,a,leg=False):
    p.ik(sd,leg,a[0],a[1],rebuild=True)
    p.rotate(('Foot' if leg else 'Hand')+suf(sd),a[2])

def bank(p,c,roll,tilt,weight,base):
    Q=c.q@Quaternion(Z,radians(roll*weight))@Quaternion(X,radians(tilt*weight))@c.q.inverted()
    A=Quaternion((1,0,0,0)).slerp(Q,.64)
    p.body(None,A@p.rot('Pelvis'),Q@p.rot('Chest'),A@p.rot('Head'))
    p.move(base-p.skull())

def descent(f,s,h,c):
    # Successive checks on the pendulum. Keep both web sockets fixed.
    d=c.uv(h.skull())
    if d is not None:iris(c,d.z-.055,3.4 if f<1201 else 1.387 if f<1220 else .868)
    whip=beat(f,1215,1220,1222,1225)
    if whip:
        h.move(c.q@V(.032,.382,.028)*whip)
        s.move(c.q@V(-.169,.013,-.219)*whip)
        a=h.at('Pelvis')
        h.ik(-1,True,a+c.q@V(-.216,.593,.497),a+c.q@V(-.407,.291,.754),whip*.763,rebuild=True)
        h.ik(1,True,a+c.q@V(.209,.851,-.152),a+c.q@V(.169,.543,.642),whip*.722,rebuild=True)
    if f<1226 or f>1274:return
    hold=beat(f,1226,1241,1254,1274)
    N=c.q
    L=anchor(h,-1)
    base=h.at('Pelvis')
    bank(h,c,10.,-11.,hold,h.skull())
    h.move((base-h.at('Pelvis'))*.39)
    plant(h,-1,L)
    h.move(L[0]-h.at("Hand.R"))
    sh=h.at('UpperArm.L')
    impulse=beat(f,1228,1241,1244,1252)
    dst=sh+N@V(-.82,-.137+.307*impulse,-.089)
    h.ik(1,False,dst,sh+N@V(-.53,-.408,.106),hold,rebuild=True)
    h.wrist(1,N@V(-.43,.234+.244*impulse,.014),N@V(.17,.16,.91),hold)
    h.fingers(1,(.19,.16,.25,.29,.22),10.,hold)
    # One heel crosses the spine first; the opposite leg scissors open.
    hip=h.at('Pelvis')
    for sd in (-1,1):
        kick=beat(f,1231,1241,1243,1249) if sd<0 else beat(f,1236,1243,1245,1252)
        a=hip+N@V(-sd*(.306+(.511 if sd<0 else -.192)*kick),-.878+(.983 if sd<0 else .417)*kick+.26*(sd<0),.19+.46*kick)
        h.ik(sd,True,a,hip+N@V(-sd*.478,-.467,-.636),hold*.86,rebuild=True)
    # The smaller fighter gets one boot high rather than a straight pike.
    st=s.at('Pelvis')
    s.ik(-1,True,st+N@V(-.656,.232,.081),st+N@V(-.356,.351,-.571),hold*.88,rebuild=True)
    s.ik(1,True,st+N@V(-.524,-.163,-.244),st+N@V(-.211,-.413,-.26),hold*.77,rebuild=True)

def grapple(f,s,h,c):
    w=beat(f,1297,1318,1329,1337)
    kick=beat(f,1312,1319,1320,1324)
    back=beat(f,1320,1324,1326,1331)
    reach=beat(f,1297,1307,1309,1315)
    N=c.q
    L=anchor(h,1);H=anchor(h,-1)
    bank(h,c,19.,-6.,w,h.skull()+N@V(.015,.084,-.063)*w)
    h.rotate('Head',R(42.,14.,-19.),.76*w)
    plant(h,1,L);plant(h,-1,H)
    start=s.skull()
    bank(s,c,-10.-9.*kick-31.*reach,4.+9.*back,max(w,.871*reach),start+N@V(-.041,.069-.113*back,.014)*w)
    s.rotate('Head',R(112.-17.*back,4.+6.*back,9.*kick-6.*back),.86*w)
    # Force converges at the collar rather than the elbow. Allow the thrower
    # to reel the body back by any length beyond his anatomical span.
    sh=h.at('UpperArm.R')
    d=H[0]+s.skull()-start-sh
    s.move(limit(d,arm_len(h)-.003)-d)
    plant(h,-1,(sh+d,H[1]+N@V(.027,-.194,.021)*w,H[2]))
    hip=s.at('Pelvis')
    for sd in (-1,1):
        m=sd<0
        x=(-.254-.112*kick+.061*back-.224*reach) if m else (.046-.178*back-.257*reach)
        y=(-.613+.415*kick-.143*back+.267*reach) if m else (-.69+.061*back+.371*reach)
        foot=hip+N@V(x,y,.157 if m else -.08)
        knee=hip+N@V(-.213 if m else .076,-.164,.45 if m else .21)
        s.ik(sd,True,foot,knee,max(w*.928,.893*reach),rebuild=True)
        s.rotate('Foot'+suf(sd),R(31. if m else 82.,33.+24.*kick,sd*12.),w*.76)
        a=s.at('UpperArm'+suf(sd))
        delta=N@V(sd*(.387-.122*reach),(-.019+.024*kick+.357*reach if m else .157-.382*reach),.104*sd)
        s.ik(sd,False,a+delta,a+N@V(sd*.267,-.13,-.363),max(w,.916*reach),rebuild=True)
        s.wrist(sd,N@V(sd,.072+.028*back,.067),N@V(.06,.17,.911),w)
        s.fingers(sd,(.22,.27,.38,.42,.48) if m else (.11,.134,.143,.18,.224),8.,w)
    # Move out on the cable; the nearer jamb clears the raised shoulder.
    outer=-Y*(.394*w+.094*reach)
    s.move(outer);h.move(outer)
    c.write(p=c.p+outer)
    jamb=L[0]+V(.318,-.034,.206)*w
    h.ik(1,False,jamb,L[1]+V(.191,-.123,.347)*w,rebuild=True)
    h.rotate('Hand.L',L[2])
    # Lift the horizon clear of the leading pose; the angle, not a matte,
    # determines the slice of sky behind the mask.
    p=c.uv(h.skull())
    if p:
        forward=c.q@(-Z)
        forward.z+=.085*w
        roll=rail(f,[(1294,-22.),(1300,-14.),(1310,-8.),(1319,-4.),(1327,-.6),(1338,2.)])[0]
        c.aim(h.skull(),forward,p.z*(1.-.035*w),c.l,p.x,p.y,roll+4.*w-6.*reach)
        screen_guard(c,h.skull(),{})
        iris(c,p.z-.28,1.056)

def hero(f,s,h,c,rec):
    face=s.skull()
    device=beat(f,1340,1346,1351,1356)
    whip=beat(f,1355,1361,1364,1369)
    lock=ease(f,1363,1369)
    face+=V(.017,-.447,.031)*device
    s.move(face-s.skull())
    s.rotate('Head',R(165.,-34.,-29.),.97*whip)
    s.rotate('Head',R(145.,-20.,-15.),.6*lock)
    s.move(face-s.skull())
    # The carrier hammers a closed right fist across the receiver. Its
    # central shaft is in profile while the other hand opens beyond it.
    for sd in (-1,1):
        a=s.at('UpperArm'+suf(sd));Rhand=sd<0
        if Rhand:
            dst=face+V(.313,-.171,-.347)
            pole=face+V(.273,-.514,-.456)
            direction=V(.038,.941,.161);dorsal=V(.981,-.131,.267)
        else:
            dst=face+V(.113,.289,-.214)
            pole=a+V(-.251,-.021,-.341)
            direction=V(-.134,.867,-.081);dorsal=V(.453,-.116,.86)
        s.ik(sd,False,dst,pole,device,rebuild=True)
        s.wrist(sd,direction,dorsal,device)
        s.fingers(sd,(.84,.896,.936,.94,.63) if Rhand else (.124,.196,.24,.32,.283),6.,device)
    u,v,d,bearing,slope,mm,roll=rail(f,[
        (1339,351,155,.981,.357,-.056,39,-6),
        (1342,222,139,.812,.305,-.061,41,-9),
        (1346,173,278,.929,.066,-.093,43,-7),
        (1349,191,289,.903,-.071,-.057,43,-4),
        (1351,157,285,.861,-.16,-.012,43,-2),
        (1355,283,164,.857,-.496,.089,42,-8),
        (1358,218,176,.73,-.607,.078,42,-9),
        (1360,431,192,.667,-.27,.115,42,-4),
        (1361,631,162,.644,-.021,.149,43,1),
        (1363,835,137,.597,.253,.094,43,7),
        (1365,571,157,.647,.33,.012,44,2),
        (1368,389,182,.699,.29,-.031,45,-8),
        (1370,401,152,.731,.27,-.053,45,-9),
        (1374,428,144,.746,.256,-.04,45,-5)])
    focus=face.lerp(face+V(.327,.014,-.321),device)
    c.aim(focus,V(-1.,bearing,slope),d,mm,u,v,roll)
    screen_guard(c,focus,rec)
    iris(c,(c.uv(focus).z-.083),4.41-1.84*whip-.32*device)
    # Match the secondary face at its own (deeper) plane. Keep the wall
    # brace planted and keep the free shoulder off the rider's silhouette.
    left=anchor(h,1);old=anchor(h,-1)
    amt=max(device,whip,lock)
    ha,hb,hz=rail(f,[(1339,272,9,1.61),(1348,441,61,1.862),(1353,449,68,1.727),
                      (1357,815,93,1.219),(1361,243,106,1.32),(1363,219,114,1.289),
                      (1368,41,83,1.343),(1374,39,96,1.321)])
    h.rotate('Head',R(101.-11.*lock,9.+6.*lock,-13.),amt)
    delta=limit(mark(c,ha,hb,hz)-h.skull(),.843)
    h.move(delta*amt)
    plant(h,1,left)
    plant(h,-1,(old[0]+V(.017,-.447,.031)*device,old[1],old[2]))
    # Wrist flexion brings the index side and thumb onto the near jaw.
    touch=max(whip,lock)
    wrist=face+V(-.033,-.207,-.324+.022*whip)
    sh=h.at('UpperArm.R')
    h.ik(-1,False,wrist,sh+V(.284,-.716,-.317),touch,rebuild=True)
    h.wrist(-1,unit(V(.31,.857,.389)),V(.41,.23,-.89),touch)
    h.fingers(-1,(.47,.482,.535,.597,.142),5.1,touch)
    # Complete the thumb solve against the jaw. All changes are at the
    # elbow/shoulder; the phalanges retain their lengths and opposition.
    if touch>.001 and 'Thumb.03.R' in h.r.rest:
        nail=h.end('Thumb.03.R')
        cheek=mark(c,u-46.-69.*whip,v+141.+45.*whip,d-.096)
        fix=limit(cheek-nail,.173)
        h.ik(-1,False,h.at('Hand.R')+fix,sh+V(.284,-.716,-.317),touch,rebuild=True,keep_tip=True)
    # Raise bracing hand at impact; lower right forearm remains in frame.
    L=s.at('UpperArm.L')
    a=face+V(.111,.217,-.274);a.y=min(-.168,a.y)
    s.ik(1,False,a,L+V(-.173,-.318,-.322),.81*lock,rebuild=True)
    s.wrist(1,V(-.067,-.013,.997),V(.369,-.85,.11),.8*lock)
    if f in (1350,1362,1373):
        row={}
        for label,p in [('wrist',s.at('Hand.R')),('thumb',h.end('Thumb.03.R' if 'Thumb.03.R' in h.r.rest else 'Hand.R')),('left',s.at('Hand.L'))]:
            val=c.uv(p)
            row[label]=[round(q,3) for q in val] if val else None
        rec['hand_marks'][str(f)]=row

def send(f,s,h,c):
    w=beat(f,1375,1380,1381,1386);N=c.q
    openhand=ease(f,1380,1385)
    L=anchor(h,1);H=anchor(h,-1)
    bank(h,c,27.,-10.,w,h.skull()+N@V(-.11,-.051,.013)*w)
    h.rotate('Head',R(65.-29.*openhand,12.,-19.),w*.78)
    plant(h,1,L)
    if f>=1378:
        s.move(N@V(.097,.131,.116)*w)
        a=h.at('UpperArm.R')
        target=s.at('Chest')+N@V(-.349,.199,.047)
        U,VV=rail(f,[(1380,207.,277.),(1383,361.,257.),(1385,433.,233.),(1387,447.,243.),(1391,513.,214.)])
        p=c.uv(a)
        tip=mark(c,U,VV,(p.z if p else 4.3)+.545)
        dst=target.lerp(tip,ease(f,1380,1384))
        h.ik(-1,False,dst,a+N@V(-.538,-.246,.219),max(.918*w,openhand),rebuild=True)
        h.wrist(-1,N@V(-.184-.641*openhand,-.512+.744*openhand,.217),N@V(.199,.311,.929),max(.88*w,openhand))
        h.fingers(-1,(.44,.461,.45,.402,.343),7.,1.-openhand)
        h.fingers(-1,(.116,.162,.207,.268,.334),5.3,openhand)
    p=c.uv(h.skull())
    if p:iris(c,p.z-.106,1.54)

def copy_edge(tree,n,k,src):
    dst=n.inputs[k]
    if src.is_linked:tree.links.new(src.links[0].from_socket,dst)
    else:dst.default_value=src.default_value

def grade(tree,bs,port,rgb):
    if not bs.inputs.get(port):return
    n=tree.nodes.new('ShaderNodeMixRGB')
    n.location=(bs.location.x-261,bs.location.y+316)
    n.label='Stunt unit • daylight dye'
    n.blend_type='MULTIPLY'
    n.inputs[0].default_value=1.
    n.inputs[2].default_value=(*rgb,1.)
    copy_edge(tree,n,1,bs.inputs[port])
    tree.links.new(n.outputs[0],bs.inputs[port])

def gain(tree,bs,key,scale,bias=0.):
    p=bs.inputs.get(key)
    if p is None:return
    if p.is_linked:
        n=tree.nodes.new('ShaderNodeMath');n.operation='MULTIPLY_ADD'
        n.location=(bs.location.x-285,bs.location.y-395.)
        n.label='Stunt unit • '+key
        copy_edge(tree,n,0,p)
        n.inputs[1].default_value=scale
        n.inputs[2].default_value=bias
        tree.links.new(n.outputs[0],p)
    else:p.default_value=p.default_value*scale+bias

def skin(tree,bs):
    # Smaller, broken-up patches of moisture instead of broad white lobes.
    gain(tree,bs,'Roughness',.94,.127)
    gain(tree,bs,'Coat Weight',.188)
    gain(tree,bs,'Specular IOR Level',.541)
    gain(tree,bs,'Subsurface Weight',1.74)
    rest=next((n for n in tree.nodes if n.type=='ATTRIBUTE' and n.attribute_name=='H2 / rest m'),None)
    if rest is None:return
    def node(kind,x,y):
        n=tree.nodes.new('ShaderNode'+kind);n.location=(x,y);return n
    noise=node('TexNoise',-1260,-1073)
    noise.label='Rest space • distressed mantle'
    tree.links.new(rest.outputs['Vector'],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=16.6
    noise.inputs['Detail'].default_value=6.41
    noise.inputs['Roughness'].default_value=.694
    tint=node('ValToRGB',-1000,-1073);r=tint.color_ramp
    r.elements[0].position=.243;r.elements[0].color=(.389,.457,.598,1.)
    r.elements[1].position=.74;r.elements[1].color=(1.31,1.238,1.247,1.)
    t=r.elements.new(.498);t.color=(.852,.873,.937,1.)
    tree.links.new(noise.outputs['Fac'],tint.inputs[0])
    n=node('MixRGB',268,988);n.blend_type='MULTIPLY'
    n.inputs[0].default_value=.893
    copy_edge(tree,n,1,bs.inputs['Base Color'])
    tree.links.new(tint.outputs[0],n.inputs[2])
    tree.links.new(n.outputs[0],bs.inputs['Base Color'])
    bump=node('Bump',272,-938)
    bump.inputs['Strength'].default_value=.375
    bump.inputs['Distance'].default_value=.0058
    copy_edge(tree,bump,'Normal',bs.inputs['Normal'])
    tree.links.new(noise.outputs[0],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],bs.inputs['Normal'])

def airlight(scene,out):
    # This is an analytic sky, not a dome carrying any source texture.
    # Large cloud banks at infinity replace only fine-scale sky contrast.
    if not scene.world or not scene.world.use_nodes:return
    tree=scene.world.node_tree
    def node(k,x,y):
        n=tree.nodes.new('ShaderNode'+k);n.location=(x,y);return n
    output=next((n for n in tree.nodes if n.type=='OUTPUT_WORLD' and n.is_active_output),None)
    if not output or not output.inputs['Surface'].is_linked:return
    source=output.inputs['Surface'].links[0].from_socket
    pos=node('TexCoord',-1236,-1013)
    band=node('VectorMath',-970,-1015);band.operation='MULTIPLY'
    band.inputs[1].default_value=(1.,.817,1.744)
    tree.links.new(pos.outputs['Normal'],band.inputs[0])
    n=node('TexNoise',-743,-1019);n.label='Low stratus • cloudbreak'
    n.inputs['Scale'].default_value=2.337
    n.inputs['Detail'].default_value=4.228;n.inputs['Roughness'].default_value=.513
    n.inputs['Distortion'].default_value=.248
    tree.links.new(band.outputs[0],n.inputs['Vector'])
    tint=node('ValToRGB',-472,-1021);rr=tint.color_ramp
    rr.interpolation='EASE'
    rr.elements[0].position=.203;rr.elements[0].color=(.078,.142,.19,1.)
    rr.elements[1].position=.789;rr.elements[1].color=(1.28,1.34,1.3,1.)
    low=rr.elements.new(.435);low.color=(.191,.302,.367,1.)
    high=rr.elements.new(.619);high.color=(.516,.666,.655,1.)
    tree.links.new(n.outputs[0],tint.inputs[0])
    bg=node('Background',-152,-1021)
    bg.inputs['Strength'].default_value=.846
    tree.links.new(tint.outputs[0],bg.inputs['Color'])
    mix=node('MixShader',371,-804)
    # A restrained lighting change as well as the visible sky.
    ray=node('LightPath',-72,-478)
    frac=node('Math',184,-530);frac.operation='MULTIPLY_ADD'
    tree.links.new(ray.outputs['Is Camera Ray'],frac.inputs[0])
    frac.inputs[1].default_value=.668;frac.inputs[2].default_value=.089
    tree.links.new(frac.outputs[0],mix.inputs[0])
    tree.links.new(source,mix.inputs[1]);tree.links.new(bg.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],output.inputs['Surface'])
    out['cloudbank']=True

def texture(scene,out):
    airlight(scene,out)
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.library:continue
        g=m.node_tree
        name=m.name.lower();label=m.get('H2_organic_12','')
        leaves=name.startswith('metropolis') and ('autumn' in name or 'jacqueline' in name)
        towers=name.startswith('metropolis') and 'piers' in name
        gx=('gx' in name or any(tag in name for tag in ('corona','transmitter','plasma','arc light','ion glow')))
        if gx:out['coupler'].append(m.name)
        if gx and ('ionized air' in name or 'hot fleck' in name):
            # A virtually discharged receiver: keep the physical contacts
            # but damp their very hot crackle between the brass ferrules.
            for terminal in list(g.nodes):
                if terminal.type!='OUTPUT_MATERIAL' or not terminal.inputs['Surface'].is_linked:continue
                source=terminal.inputs['Surface'].links[0].from_socket
                null=g.nodes.new('ShaderNodeBsdfTransparent')
                mix=g.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.024
                g.links.new(null.outputs[0],mix.inputs[1])
                g.links.new(source,mix.inputs[2])
                g.links.new(mix.outputs[0],terminal.inputs['Surface'])
        for n in list(g.nodes):
            if n.type=='MAP_RANGE' and (leaves or towers):
                n.inputs[1].default_value=8. if leaves else 17.
                n.inputs[2].default_value=253. if leaves else 313.
                n.inputs[3].default_value=.094 if leaves else .076
                n.inputs[4].default_value=.738 if leaves else .815
            if n.type=='EMISSION':
                if leaves:n.inputs['Strength'].default_value=.743
                elif gx:
                    gain(g,n,'Strength',.046)
                    grade(g,n,'Color',(1.,.296,.143))
            if n.type!='BSDF_PRINCIPLED':continue
            if leaves:
                grade(g,n,'Base Color',(.791,.803,.856))
                gain(g,n,'Specular IOR Level',.282)
            elif label=='skin':skin(g,n)
            elif label=='face':
                gain(g,n,'Specular IOR Level',.761)
                gain(g,n,'Coat Weight',.622)
            elif name.startswith('r2') and 'optical grille' in name:
                grade(g,n,'Base Color',(1.91,1.23,.89))
                grade(g,n,'Emission Color',(1.99,1.16,.916))
                gain(g,n,'Emission Strength',1.744)
            elif name.startswith('r2') and 'cowl' in name:
                grade(g,n,'Base Color',(1.225,1.089,1.093))
                gain(g,n,'Sheen Weight',1.47)
            elif any(k in name for k in ('torn','trouser','denim','canvas','khaki','breeches','belt','twill','tatter','pants','shorts')):
                grade(g,n,'Base Color',(.303,.392,.436))
            elif gx:
                gain(g,n,'Emission Strength',.079)
                grade(g,n,'Emission Color',(1.,.221,.071))
                if not n.inputs['Metallic'].is_linked and n.inputs['Metallic'].default_value>.387:
                    grade(g,n,'Base Color',(1.44,.988,.638))
                    gain(g,n,'Roughness',.897)
    for ob in list(scene.objects):
        if ob.type=='LIGHT' and 'gx' in ob.name.lower():
            data=ob.data
            data.color=(1.,.677,.323)
            action=data.animation_data.action if data.animation_data else None
            curve=action.fcurves.find('energy') if action else None
            if curve:
                for k in curve.keyframe_points:
                    k.co.y*=.058;k.handle_left.y*=.058;k.handle_right.y*=.058
                curve.update()
            else:data.energy*=.058
        # Push the distant street down to the level of the low park roofs.
        # Leave the detailed row of roof parapets along the facade intact.
        if ob.type=='MESH' and ob.name.startswith('Metropolis') and 'parapets' in ob.name:
            for v in ob.data.vertices:
                if v.co.x< -124.:
                    v.co.z=(v.co.z+143.)*.694-143.
            ob.data.update()

def old_gold(name,rgb,met,rough):
    m=bpy.data.materials.new('Impact   /   '+name)
    m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*rgb,1.)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=met
    return m

def solid(coll,name,verts,faces,mats,indices):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    for mat in mats:me.materials.append(mat)
    for i,k in enumerate(indices):me.polygons[i].material_index=k
    me.update()
    ob=bpy.data.objects.new(name,me);coll.objects.link(ob)
    return ob

def ferrule(coll,rig):
    # Elbow → wrist is local Y. Nine ribbed, interrupted phosphor bronze
    # bands slip over the receiver. Locked to the forearm, not the lens.
    m=[old_gold('Gunmetal',(.027,.031,.03),.743,.306),
       old_gold('Au • die cast',(.608,.33,.106),.832,.244),
       old_gold('Au • brushed edges',(.87,.618,.299),.899,.212)]
    verts=[];faces=[];indices=[]
    def shell(lo,hi,r0,r1,midx,k=32):
        j=len(verts)
        for y,r in [(lo,r0-.005),(lo,r0),(hi,r1),(hi,r1-.005)]:
            for i in range(k):
                a=(i+.5)*2*pi/k
                verts.append((r*cos(a),y,r*sin(a)))
        for u in range(4):
            for i in range(k):
                idx=lambda a,b:j+(a%4)*k+(b%k)
                faces.append((idx(u,i),idx(u+1,i),idx(u+1,i+1),idx(u,i+1)))
                indices.append(midx if u==1 else 0 if u==3 else min(midx+1,2))
    shell(-.149,-.019,.075,.066,0)
    for k in range(9):
        r=.0779-.00099*k
        shell(-.146+.014*k,-.136+.014*k,r,r-.0007,1 if k not in (0,4,8) else 2,24)
    for k in range(9):
        t=k*(2*pi/9)
        j=len(verts)
        for i in range(8):
            y=-.145 if i<4 else -.023
            r=(.073 if i>=4 else .082)-(.007 if i%4 in (0,1) else 0)
            a=t+(.032 if i%4 in (0,3) else -.032)
            verts.append((r*cos(a),y,r*sin(a)))
        for idx in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(1,5,6,2),(3,7,4,0)]:
            faces.append(tuple(i+j for i in idx));indices.append(2 if idx[0]==2 else 0)
    ob=solid(coll,'GX • phosphor cuff / floating rails',verts,faces,m,indices)
    ob.parent=rig.ob;ob.parent_type='BONE';ob.parent_bone='Forearm.R'
    bevel=ob.modifiers.new('Milled return','BEVEL')
    bevel.width=.00103;bevel.segments=2

def expose(o,start,end):
    for f,state in [(start-1,True),(start,False),(end,False),(end+1,True)]:
        o.hide_render=state
        o.keyframe_insert('hide_render',frame=f)

def cloud():
    # The radial coordinate controls only extinction inside the moving
    # ellipsoid; its billows are sampled in 3D, lit by the actual sky.
    m=bpy.data.materials.new('Impact   /   limestone in suspension')
    m.use_nodes=True
    g=m.node_tree;g.nodes.clear()
    def node(k,x,y):
        n=g.nodes.new('ShaderNode'+k);n.location=(x,y);return n
    pos=node('TexCoord',-1190,136)
    noise=node('TexNoise',-909,-213)
    g.links.new(pos.outputs['Generated'],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=3.91
    noise.inputs['Detail'].default_value=4.46
    noise.inputs['Roughness'].default_value=.679
    noise.inputs['Distortion'].default_value=.467
    dist=node('VectorMath',-891,302);dist.operation='DISTANCE'
    g.links.new(pos.outputs['Generated'],dist.inputs[0])
    dist.inputs[1].default_value=(.5,.5,.5)
    rim=node('MapRange',-623,320)
    rim.clamp=True
    g.links.new(dist.outputs['Value'],rim.inputs[0])
    for i,v in enumerate([.092,.482,1.,0.],1):rim.inputs[i].default_value=v
    billow=node('MapRange',-598,-203)
    billow.clamp=True
    g.links.new(noise.outputs['Fac'],billow.inputs[0])
    for i,v in enumerate([.283,.722,0.,3.64],1):billow.inputs[i].default_value=v
    extinct=node('Math',-329,160)
    extinct.operation='MULTIPLY'
    g.links.new(rim.outputs[0],extinct.inputs[0]);g.links.new(billow.outputs[0],extinct.inputs[1])
    fog=node('VolumeScatter',-88,159)
    fog.inputs['Color'].default_value=(.64,.613,.542,1.)
    fog.inputs['Anisotropy'].default_value=.067
    g.links.new(extinct.outputs[0],fog.inputs['Density'])
    out=node('OutputMaterial',140,167);g.links.new(fog.outputs[0],out.inputs['Volume'])
    return m

def quarry(coll):
    rng=Random(500828)
    u=rng.uniform
    rock=[old_gold('Lime • raw',(.239,.218,.184),.01,.865),
          old_gold('Lime • shaded',(.09,.085,.076),.017,.858),
          old_gold('Shale • steel',(.042,.047,.047),.081,.685)]
    dust=cloud()
    for i in range(96):
        # Each chip starts at a real strike point. One long edge is shared
        # by the polished outside and the broken dark bedding plane.
        late=i>77
        origin=V(.23 if late else -.709,-.231,1.822 if late else 2.126)
        f=rng.randrange(1375,1383) if late else rng.randrange(1303,1324)
        p=origin+V(u(-.21,.432),u(-.17,-.01),u(-.364,.229))
        velocity=V(u(-1.3,4.7),-u(.57,4.7),u(-1.23,3.61))
        scale=u(.008,.034)*(2.388 if i%8==0 else 1.)
        lift=u(.18,.76)
        coords=[(-1.,-.537,-.24),(.612,-.628,-.27),(.981,.216,-.16),(-.453,.612,-.3),
                (-.413,-.241,.33),(.63,-.37,lift),(.692,.415,.245),(-.43,.364,.34)]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        o=solid(coll,'Fault / flake %02d'%i,coords,faces,rock,[1,0,2,1,0,1])
        o.scale=V(scale,scale*u(.4,1.3),scale*u(.31,1.))
        spin=V(u(-9.,9.),u(-13.,13.),u(-10.,10.))
        angle=V(u(0.,6.),u(0.,6.),u(0.,6.))
        life=min(1391 if late else 1338,f+29)
        expose(o,f,life)
        for t in sorted({f,life,*range(f+3,life,4)}):
            dt=(t-f)/24.
            o.location=p+velocity*dt-4.905*Z*dt**2
            o.rotation_euler=angle+spin*dt
            o.keyframe_insert('rotation_euler',frame=t)
            o.keyframe_insert('location',frame=t)
        for fc in o.animation_data.action.fcurves:
            if fc.data_path=='rotation_euler':
                for k in fc.keyframe_points:k.interpolation='LINEAR'
    # The individual dust cells extend beyond the face of the stone. Their
    # edges disappear through density falloff rather than alpha or cards.
    box=[(x,y,z) for z in (-1.,1.) for x,y in [(-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.)]]
    for i,(f,end,p,d,scale) in enumerate([
        (1305,1338,(-.73,-.206,2.064),(.84,-.298,-.346),(.615,.427,.834)),
        (1310,1338,(-.42,-.257,2.133),(.78,-.45,.516),(.849,.664,.799)),
        (1314,1338,(-.279,-.187,1.873),(1.184,-.327,-.85),(.692,.517,1.29)),
        (1318,1338,(-.11,-.304,1.485),(1.283,-.16,.843),(.446,.588,1.272)),
        (1375,1391,(.49,-.218,1.66),(1.052,-.073,.582),(.798,.471,1.376)),
        (1375,1391,(.81,-.176,1.23),(1.288,-.184,-.31),(.854,.574,1.242)),
        (1377,1391,(.681,-.244,1.742),(1.231,-.084,.127),(.788,.499,.985))]):
        o=solid(coll,'Fault / limestone cloud %02d'%i,box,faces,[dust],[0]*6)
        expose(o,f,end)
        for t in (f,(end+f)//2,end):
            a=(t-f)/(end-f)
            o.location=V(*p)+V(*d)*a
            o.scale=V(*scale)*(.19+a**.61)
            o.rotation_euler=(.21*a,.16*i-.61*a,.27*i+.45*a)
            for k in ('location','rotation_euler','scale'):o.keyframe_insert(k,frame=t)

def bounce(coll):
    for name,p,t,clr,size,powers in [
        ('Rebound / wrist', (2.11,-1.45,2.237),(1.285,-.711,1.534),
         (1.,.846,.642),(.221,.708),[(1340,0.),(1346,14.),(1350,19.),(1354,0.)]),
        ('Rebound / jaw', (1.948,-1.110,2.198),(.874,-.398,1.761),
         (1.,.864,.736),(.537,.881),[(1358,0.),(1362,4.6),(1369,10.4),(1374,11.25),(1375,0.)])]:
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.color=clr;lamp.shape='RECTANGLE';lamp.size,lamp.size_y=size
        o=bpy.data.objects.new(name,lamp);coll.objects.link(o)
        o.location=p;o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
        for k,x in powers:
            lamp.energy=x;lamp.keyframe_insert('energy',frame=k)
        for fc in lamp.animation_data.action.fcurves:
            for point in fc.keyframe_points:point.interpolation='LINEAR'


def suburbs(coll,scene):
    from metro import Streets
    # Thousands of small buildings, with atmospheric skylight increasing
    # towards the distant edge. Extend the skyline out beyond the high-rise
    # canyons without an abrupt void at the back of the stage.
    rng=Random(1481)
    u=rng.uniform
    mats=[]
    for i,tint in enumerate([.413,.546,.69,.751,.849,.911,1.,1.137]):
        m=old_gold('High haze / %d'%i,(.117*tint,.143*tint,.166*tint),.103,.657)
        for sh in m.node_tree.nodes:
            if sh.type!='BSDF_PRINCIPLED':continue
            sh.inputs['Emission Color'].default_value=(.112,.192,.253,1.)
            sh.inputs['Emission Strength'].default_value=tint*.731
        mats.append(m)
    blocks=Streets(coll,mats)
    for j in range(67):
        dist=398.+17.55*j
        for i in range(-52,33):
            y=i*18.5+u(-1.,1.)
            if abs(y)>.833*dist:continue
            x=-dist+u(-1.7,1.7)
            z=u(-83.,-53.)+11.*sin(.143*j+.24*i)
            h=155.+z
            w=u(11.,17.4);d=u(12.,18.)
            k=min(7,int(j/21.+u(0.,5.224)))
            blocks.box(x,y,z-.5*h,w,d,h,k)
            if rng.random()<.183:blocks.box(x,y,z+.89,w*.7,d*.49,1.84,4)
    blocks.done()
    for ob in scene.objects:
        if ob.type=='CAMERA' and ob.data.clip_end<1750.:ob.data.clip_end=1750.

def weather(scene):
    from cues import alter
    # Recessed interior to overcast daylight. Shelf under the top light so
    # even during the break there is detail on the back and the cloth.
    for lamp in list(bpy.data.lights):
        label=lamp.name.lower()
        if not any(tag in label for tag in ('cloudbreak','pavement','rooftop','east')):continue
        shoulder='rooftop' in label or 'cloudbreak' in label
        gain={f:rail(f,[(1168,.28 if shoulder else .41),(1187,.262 if shoulder else .393),
                        (1198,.467),(1205,.693),(1212,.644),(1220,.831),
                        (1243,.835 if shoulder else .964),(1277,.916),(1293,1.)])[0]
               for f in range(1168,1294)}
        alter(lamp,'energy',gain)
    # Ordinary 156 degree shutter for the dive and elbow impact.
    if scene.render.use_motion_blur:
        action=scene.animation_data.action if scene.animation_data else None
        if not action or not any('motion_blur_shutter' in fc.data_path for fc in action.fcurves):
            scene.render.motion_blur_shutter=.433

def threshold(coll):
    # Side jamb and vent rails shear off as the shoulder clears the opening.
    # Actual metre-sized black aluminium sections; no border geometry.
    anodized=old_gold('Mullion / black anodised',(.006,.009,.012),.665,.419)
    edge=old_gold('Mullion / torn rebate',(.114,.136,.147),.793,.288)
    for i,(size,curve) in enumerate([
        ((.126,.149,2.936),[(1201,(1.384,-.063,1.706),(.01,0.,.01)),
            (1206,(1.36,-.453,1.843),(.14,-.025,.217)),
            (1209,(1.012,-1.06,1.867),(.317,-.128,.429)),
            (1212,(.941,-1.68,1.706),(.643,-.104,.607)),
            (1218,(.912,-2.68,1.132),(1.3,-.443,1.224)),
            (1226,(1.017,-4.56,-1.773),(2.013,-.731,1.902))]),
        ((.041,.043,2.316),[(1201,(-.282,-.082,1.77),(0.,0.,0.)),
            (1206,(-.518,-.704,1.666),(.18,-.221,.2)),
            (1209,(-.868,-1.346,1.579),(.327,-.733,.34)),
            (1212,(-1.156,-1.857,1.432),(.437,-1.009,.538)),
            (1218,(-1.404,-2.741,1.081),(.735,-1.563,.894)),
            (1226,(-2.027,-4.519,-1.98),(1.156,-2.19,1.259))])]):
        x,y,z=[a*.5 for a in size]
        profile=[(-x,-y),(x,-y),(x,-y*.66),(.29*x,-y*.66),(.29*x,y*.72),
                 (x,y*.72),(x,y),(-x,y),(-x,y*.72),(-.29*x,y*.72),(-.29*x,-y*.66),(-x,-y*.66)]
        points=[(a,b,c) for c in (-z,z) for a,b in profile]
        faces=[tuple(reversed(range(12))),tuple(range(12,24))]
        faces.extend([(k,(k+1)%12,(k+1)%12+12,k+12) for k in range(12)])
        ob=solid(coll,'Mullion / tumbling edge %02d'%i,points,faces,[anodized,edge],[1,1]+[0]*12)
        be=ob.modifiers.new('Flange • return','BEVEL');be.width=.0021;be.segments=2
        expose(ob,1201,1226)
        for f,p,r in curve:
            ob.location=p;ob.rotation_euler=r
            ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
    # The sharp high-frequency slivers inherit the individual collisions and
    # tumbling angular velocity of the existing 167 tracked larger shards.
    glass=old_gold('Break • sunward',(.539,.564,.532),.89,.154)
    frosted=old_gold('Break • tarnished edge',(.141,.165,.169),.544,.327)
    for bs in glass.node_tree.nodes:
        if bs.type=='BSDF_PRINCIPLED':bs.inputs['Transmission Weight'].default_value=.242
    from mathutils import Euler
    rng=Random(524)
    u=rng.uniform
    for ob in list(bpy.data.objects):
        parts=ob.name.split('/')
        if ob.type!='MESH' or len(parts)!=2 or parts[0].strip()!='Break':continue
        try:n=int(parts[-1].strip().split('.')[0])
        except ValueError:continue
        if not (0<=n<167):continue
        if ob.library:continue
        ob.delta_scale=ob.delta_scale*.778
        if n%4:continue
        pts=[];faces=[];indices=[]
        for k in range(11):
            L=u(.035,.157);w=L*u(.159,.493)
            offset=V(u(-.734,.734),u(-.442,.442),u(-.557,.557))
            q=Euler((u(-3.,3.),u(-3.,3.),u(-3.,3.))).to_quaternion()
            j=len(pts)
            pts.extend([tuple(offset+q@v) for v in [V(-L*.56,-w*.49,0),V(L*.55,-w*.45,.001),V(L*.044,w*.51,.002)]])
            faces.append((j,j+1,j+2));indices.append(k%2)
        child=solid(coll,'Fracture / splinter field %03d'%n,pts,faces,[glass,frosted],indices)
        child.parent=ob
        expose(child,1204,1225)

def apply(scene,ctx):
    out=dict(actors=[],preserved=[],keys=0,frames=0,marks=[],coupler=[],hand_marks={})
    if ctx['take']!='Breakout' or scene.get('V2 / impact'):return out
    first=max(1168,int(ctx['start']),scene.frame_start)
    last=min(1391,int(ctx['end']),scene.frame_end)
    if first>last:return out
    saved=scene.frame_current;sub=scene.frame_subframe
    cams=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda x:x[0])
    cuts={x for x,_ in cams}
    banks={}
    def bank_for(ob):
        if ob not in banks:banks[ob]=Tracks(ob,first,last,cuts)
        return banks[ob]
    cast=find_cast(scene,bank_for,out)
    if 0 not in cast or 1 not in cast:
        out['preserved'].append('No paired cast');return out
    for f in range(first,last+1):
        camera=scene.camera
        for t,ob in cams:
            if f<t:break
            camera=ob
        if not camera:continue
        c=Camera(camera,bank_for(camera),bank_for(camera.data),f)
        if not c.usable or camera.rotation_mode!='QUATERNION':continue
        s=cast[0].pose(f);h=cast[1].pose(f)
        if f<1294:descent(f,s,h,c)
        elif f<1339:grapple(f,s,h,c)
        elif f<1375:hero(f,s,h,c,out)
        else:send(f,s,h,c)
        if f in (1184,1209,1243,1249,1308,1320,1323,1345,1350,1359,1362,1373,1380,1385,1387):
            audit(f,c,s,h,out)
        s.write();h.write();out['frames']+=1
    for b in banks.values():out['keys']+=b.commit()
    texture(scene,out)
    coll=bpy.data.collections.new('08   /   Impact • FX & metalwork')
    scene.collection.children.link(coll)
    ferrule(coll,cast[0])
    quarry(coll);bounce(coll)
    threshold(coll);suburbs(coll,scene);weather(scene)
    scene['V2 / impact']=True
    scene.frame_set(saved,subframe=sub)
    out['fx_objects']=len(coll.objects)
    return out

