"""SURGE   /   GX field service and dielectric event, revision three.

Native Blender 4.5. All corrections live on the actual wrist mechanism, including
its instanced floor version. The fast discharge states use editable mesh keys.
No scene-wide exposure adjustment, composites, footage, photos or 2D substitutes.
"""
import bpy
import numpy as np
import math
from mathutils import Vector
from math import sin,cos,pi,radians
from anatomy_spider import Nodes,label,mem,points

VERSION = 'Induction 3.4'
MARK = '_gx_r3'
INSERT = {'Relay','Reseat'}
TAKES = {'Gauntlet','Detect','Catch','Rush','Breach','Strain','Crush'} | INSERT
ACTIVE = {'Rush','Breach','Strain','Crush'}
FLOOR = {'Detect','Gauntlet'}

def v(a,b,c):
    return np.asarray((a,b,c),dtype='f')


def normalize(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-9)


def members(scene):
    todo = list(scene.objects)
    seen = set()
    while todo:
        ob = todo.pop()
        uid = ob.as_pointer()
        if uid in seen:
            continue
        seen.add(uid)
        if ob.instance_type=='COLLECTION' and ob.instance_collection:
            todo.extend(list(ob.instance_collection.all_objects))
        yield ob


def parented(name,data,anchor):
    # The collapsed floor unit may itself be a collection instance. The press
    # forms must be INSIDE that collection, not in a second copy at the origin.
    ob = bpy.data.objects.new('GX3 · '+name,data)
    anchor.users_collection[0].objects.link(ob)
    ob.parent = anchor
    ob[MARK] = VERSION
    return ob


def old(n,k):
    s = n.inputs[k]
    if s.is_linked:
        return s.links[0].from_socket
    try:
        return tuple(s.default_value)
    except TypeError:
        return s.default_value


def node(tree,kind):
    return next((n for n in tree.nodes if n.type==kind),None)


def material_code(m):
    if m is None:
        return 0
    n = label(m.name)
    if n.startswith('gx ') and n[3:5].isdigit() and n[5:8]==' / ':
        return int(n[3:5])
    return 0


# Linear albedo, metallic fraction, nominal roughness, oxide tint. Gold is pale on
# the raised lands, not yellow paint; unpolished retainers are nearly black-blue.
METAL = {
    1:((.407,.264,.124),.882,.361,(.097,.044,.017)),
    2:((.656,.474,.232),.928,.298,(.212,.119,.039)),
    3:((.297,.132,.052),.865,.384,(.076,.041,.019)),
    4:((.256,.299,.331),.876,.283,(.037,.055,.069)),
    5:((.479,.568,.610),.947,.202,(.097,.119,.139)),
    6:((.052,.067,.081),.773,.324,(.012,.021,.027)),
    7:((.021,.030,.044),.497,.341,(.009,.014,.022)),
    8:((.067,.047,.031),.722,.433,(.009,.014,.018)),
    9:((.018,.022,.025),.041,.616,(.006,.008,.009)),
    10:((.006,.008,.011),.246,.453,(.002,.004,.008)),
    11:((.011,.015,.021),.170,.527,(.004,.006,.012))
}


def active_shader(m):
    if not m or m.library or not m.use_nodes or m.node_tree is None:
        return None,None
    t = m.node_tree
    return t,next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)


def stain(m,code,take,stats):
    tree,bs = active_shader(m)
    if tree is None or not bs or m.get(MARK)==VERSION:
        return
    b = Nodes(tree)
    pos = b.node('TexCoord','GX3   /   Component datum').outputs['Object']
    if code in METAL:
        albedo,metal,rough,dark = METAL[code]
        floor = take in FLOOR
        fresh = take in FLOOR or take=='Catch'
        brass = code in (1,2,3,8)
        rubber = code in (9,10,11)
        # Broad polishing and localised, directional tool chatter stay on each
        # rigid piston or plate through its entire stroke, independent of pose.
        smear = b.noise(pos,69.,3.2,'Finger oil and oxide islands')
        grit = b.noise(pos,527.,2.4,'Pitting   /   work-hardened alloy')
        grain = b.node('VectorMath','Linear brushing along the machining axis')
        grain.operation = 'MULTIPLY'
        b.put(grain,0,pos)
        b.put(grain,1,(1.6,13.,19.) if brass else (14.,16.,1.25))
        streak = b.noise(grain.outputs[0],146.,2.15,'Draw plate   /   hairlines')
        face = b.node('NewGeometry','Machined bevels')
        bevel = b.smooth(face.outputs['Pointiness'],.476,.572,0.,1.,'Cut edge')
        oil = b.smooth(smear,.496,.764,.028,.349 if fresh else .549,'Uneven oxidation')
        spot = b.smooth(grit,.637,.77,.0,.167 if fresh else .248,'Stipple')
        mask = b.mul(b.add(oil,spot),b.sub(1.,b.mul(.662,bevel)))
        # Cold recesses against worn brass. Do not drive three separate materials
        # from one bright metallic response at the mechanical stops.
        c = tuple(albedo)+(1.,)
        c = b.mix(mask,c,tuple(dark)+(1.,),'Oil in the lowlands')
        bright = (.764,.614,.364,1.) if brass else (.497,.547,.587,1.)
        rub = b.smooth(streak,.43,.76,.008,.096 if fresh else .187,'Contact scars')
        if not rubber:
            c = b.mix(b.mul(bevel,rub),c,bright,'Bare edge')
        tone = b.smooth(grit,.252,.779,.879,1.089,'Micro contrast')
        c = b.mix(1.,c,tone,'Polish variation','MULTIPLY')
        if code in (1,2,6,7) and take in ('Rush','Crush'):
            c = b.mix(1.,c,(.849,.812,.762,1.),'Heated contact','MULTIPLY')
        if take in INSERT:
            c = b.mix(1.,c,(.363,.377,.398,1.),'Recessed beneath the cuff','MULTIPLY')
        if take=='Rush' and not rubber:
            c = b.mix(1.,c,(.45,.443,.428,1.) if brass else (.28,.307,.313,1.),
                      'Black nickel and aged bronze','MULTIPLY')
        b.put(bs,'Base Color',c)
        b.put(bs,'Metallic',metal)
        r = b.smooth(streak,.251,.769,rough+.056,rough-.046,'Machine finish')
        r = b.add(r,b.mul(.169,mask))
        if not rubber:
            r = b.sub(r,b.mul(.056,bevel))
        if take in INSERT or take=='Rush':
            r = b.add(r,.101 if take in INSERT else .089)
        b.put(bs,'Roughness',r)
        b.put(bs,'Coat Weight',.0 if rubber else .07 if code==7 else .027)
        b.put(bs,'Coat Roughness',.252)
        b.put(bs,'Specular IOR Level',.177 if rubber else .301)
        if 'Anisotropic' in bs.inputs:
            b.put(bs,'Anisotropic',.079 if rubber else .284)
        height = b.add(b.mul(grit,.494),b.mul(streak,.506))
        b.bump(bs,height,.249 if rubber else .209,.000079 if floor else .000055)
        m.diffuse_color = tuple(albedo)+(1.,)
    else:
        # Preserve the rig's keyed strength and custom-property drivers. Tune
        # the physical emission spectrum, not a downstream colour correction.
        if code==12:
            col = (.044,.311,.665,1.) if take in FLOOR else (.014,.762,.81,1.)
            if take=='Crush':
                col = (.002,.087,.108,1.)
            elif take=='Catch':
                col = (.008,.631,.777,1.)
            b.put(bs,'Emission Color',col)
            b.put(bs,'Metallic',.161)
            b.put(bs,'Roughness',.274)
            b.put(bs,'Coat Weight',.134)
            deep = (.006,.043,.104,1.) if take in FLOOR else (.005,.082,.117,1.)
            striae = b.noise(pos,1604.,1.9,'Diffusion behind the status glass')
            b.put(bs,'Base Color',b.mix(striae,deep,(.017,.148,.179,1.),'Sapphire backing'))
        elif code==13:
            b.put(bs,'Emission Color',(.012,.535,.412,1.))
            b.put(bs,'Roughness',.337)
            b.put(bs,'Coat Weight',.015)
        elif code==14:
            # Back off the old double-exposed high-energy carrier. The new
            # branching return follows the contacts on the two articulated jaws.
            col = {'Rush':(.001,.068,.056,1.),'Breach':(.012,.483,.42,1.),
                   'Strain':(.014,.443,.367,1.),'Crush':(.008,.294,.243,1.)}.get(take)
            if col:
                b.put(bs,'Emission Color',col)
                b.put(bs,'Base Color',(.004,.063,.061,1.))
        elif code==15:
            b.put(bs,'Emission Color',(.961,.367,.088,1.))
        else:
            return
    out = node(tree,'OUTPUT_MATERIAL')
    if out:
        b.finish(out,851,846,241)
    m[MARK] = VERSION
    stats['alloys'].append(m.name)


def sequence(data,path,index=None):
    action = data.animation_data.action if data.animation_data else None
    if not action:
        return None
    return next((fc for fc in action.fcurves if fc.data_path==path and
                 (index is None or fc.array_index==index)),None)


def linear(data):
    action = data.animation_data.action if data.animation_data else None
    if action:
        for fc in action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'


def animate(node,key,frames,values):
    inp = node.inputs[key]
    for f,val in zip(frames,values):
        inp.default_value = float(val)
        inp.keyframe_insert(data_path='default_value',frame=int(f))


def plateau(take,frames):
    # Brightness envelopes on the physical emitter. Flicker is restrained even
    # on the fastest approach; short-circuit and extinction are one-way events.
    beats = {
        'Rush':[(2567,.18),(2574,.37),(2579,.58),(2586,.73),(2592,.82),
                (2597,.95),(2601,.86),(2605,.92),(2606,.52),(2618,.61),
                (2632,.49),(2653,.66),(2666,.72)],
        'Breach':[(2667,.63),(2674,.66),(2679,.82),(2681,.91),(2685,.76),
                  (2687,.91),(2690,.81),(2696,.99),(2701,.92)],
        'Strain':[(2702,.72),(2709,.78),(2717,.94),(2722,.84),(2728,.72),
                  (2734,.85),(2737,.84),(2741,.96),(2746,.79)],
        'Crush':[(2747,.61),(2753,.71),(2759,.63),(2765,.74),(2773,.61),
                 (2778,.69),(2779,.68),(2783,.83),(2790,.91),(2794,1.),
                 (2796,.72),(2799,1.),(2801,.78),(2803,.18),(2805,.012)]}
    x,y = np.asarray(beats[take]).T
    envelope = np.interp(frames,x,y)
    tremor = .945+.052*np.sin(frames*1.833)+.042*np.cos(frames*.631+.371)
    return envelope*tremor


def phosphor(name,colour,frames,values):
    m = bpy.data.materials.new('GX3 · '+name)
    m.use_nodes = True
    if hasattr(m.cycles,'emission_sampling'):
        m.cycles.emission_sampling = 'NONE'
    t = m.node_tree
    t.nodes.clear()
    b = Nodes(t)
    out = b.node('OutputMaterial','Output')
    lamp = b.node('Emission','Arc temperature')
    b.put(lamp,'Color',tuple(colour)+(1.,))
    if frames is None:
        b.put(lamp,'Strength',float(values))
    else:
        animate(lamp,'Strength',frames,values)
        linear(t)
    b.put(out,'Surface',lamp.outputs[0])
    b.finish(out)
    m[MARK] = VERSION
    return m


class Mesh:
    """Millimetre fabrication bench; point ordering stays fixed between arc states."""
    def __init__(self):
        self.pieces = []
        self.polys = []
        self.idx = []
        self.smooth = []
        self.count = 0

    def add(self,p,faces,mat,smooth):
        self.pieces.append(np.asarray(p,dtype='f').reshape(-1,3))
        self.polys.extend(tuple((j+self.count) for j in face) for face in faces)
        self.count += len(self.pieces[-1])
        self.idx.extend([mat]*len(faces))
        self.smooth.extend([smooth]*len(faces))

    def tube(self,curve,r,slot,sides=6,smooth=True,closed=False):
        q = np.asarray(curve,dtype='f')
        length = len(q)
        d = np.roll(q,-1,axis=0)-np.roll(q,1,axis=0)
        if not closed:
            d[0] = q[1]-q[0]
            d[-1] = q[-1]-q[-2]
        tangent = normalize(d)
        axis = np.eye(3)[int(np.argmin(abs(tangent).mean(axis=0)))]
        a = np.cross(tangent,axis)
        invalid = np.linalg.norm(a,axis=1)<.05
        a[invalid] = np.cross(tangent[invalid],np.roll(axis,1))
        a = normalize(a)
        a *= np.cumprod(np.r_[1.,np.where(np.sum(a[1:]*a[:-1],axis=1)<0.,-1.,1.)])[:,None]
        b = np.cross(tangent,a)
        u = (np.arange(sides)*2.*pi/sides)[None,:,None]
        radii = np.broadcast_to(r,(length,))[:,None,None]
        points = q[:,None,:]+radii*(a[:,None,:]*np.cos(u)+b[:,None,:]*np.sin(u))
        faces = []
        for row in range(length if closed else length-1):
            base = row*sides
            end = ((row+1)%length)*sides
            for i in range(sides):
                j = (i+1)%sides
                faces.append((base+i,base+j,end+j,end+i))
        if not closed:
            faces += [tuple(reversed(range(sides))),tuple(range((length-1)*sides,length*sides))]
        self.add(points,faces,slot,smooth)

    def plate(self,center,size,axes,slot):
        c = np.asarray(center)
        p = np.asarray([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                        (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],dtype='f')
        p = c+(p*np.asarray(size)*.5)@np.asarray(axes)
        faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.add(p,faces,slot,False)

    def coords(self):
        return np.concatenate(self.pieces,axis=0)*.001

    def build(self,name,parent,mats,bevel=.0):
        me = bpy.data.meshes.new('GX3 · '+name)
        me.from_pydata(self.coords().tolist(),[],self.polys)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(self.idx,'i'))
        me.polygons.foreach_set('use_smooth',np.asarray(self.smooth,bool))
        me.update()
        o = parented(name,me,parent)
        if bevel>0.:
            mod = o.modifiers.new('GX3 · Milled edge','BEVEL')
            mod.width = .001*bevel
            mod.segments = 2
            mod.limit_method = 'ANGLE'
            mod.angle_limit = .645
            mod.harden_normals = True
        return o


def circular(x,y,z,axis,r,n=24):
    base = v(x,y,z)
    angle = np.arange(n)*2.*pi/n
    d = np.eye(3)
    return base+r*(np.cos(angle[:,None])*d[(axis+1)%3]+np.sin(angle[:,None])*d[(axis+2)%3])


def upper_case(anchor,sgn,mats,stats):
    """The ring seats, keeper slots and conductive rivets are separate real
    profiles. All follow the individual opening jaw, including the strike."""
    q = Mesh()
    for side in (-1,1):
        # Hub at the end of the side keeper. A dark hex leaf and thin copper
        # retaining ring sit inside the annular brass bearing.
        y = side*79.94
        q.tube(circular(24.,y,29.*sgn,1,10.3,37),.47,0,7,closed=True)
        q.tube(circular(24.,y+.31*side,29.*sgn,1,6.57,28),.37,2,6,closed=True)
        for theta in np.linspace(0.,2.*pi,6,endpoint=False):
            u = v(24.+10.5*cos(theta),y+.43*side,29.*sgn+10.5*sin(theta))
            q.tube([u,u+v(0.,side*.29,0.)],.64,1,8)
        q.plate(v(24.,y+.54*side,29.*sgn),(6.11,.63,1.24),np.eye(3),1)
        # Actual raised shoulder of the keeper, inset screw slot and countersink.
        path = np.array([[-8.,14.],[-2.,27.],[8.,44.],[18.,48.],[34.,41.],[51.,27.]])
        coords = [v(x,side*73.41,z*sgn) for x,z in path]
        q.tube(coords,.81,2,7)
        q.tube([v(29.,side*73.54,11.*sgn),v(44.,side*73.54,13.*sgn)],.87,1)
        for j in range(5):
            x = 42.+j*2.72
            q.tube([v(x,side*73.72,16.*sgn),v(x+2.11,side*73.72,20.05*sgn)],.43,1)
    # A small dark slot and exposed bridge on each land of the split punch.
    # Unlike a material decal the returns have depth and glint in profile.
    for lane in (-50.7,-16.9,16.9,50.7):
        for j in (1,3,5,7):
            a = radians(sgn*(7.1+10.7*j))
            radial = v(cos(a),0.,sin(a))
            along = v(0.,1.,0.)
            tangent = v(-sin(a),0.,cos(a))
            mat = np.stack((radial,along,tangent))
            c = radial*70.81+along*lane-tangent*2.64*sgn
            q.plate(c,(.87,12.4,1.28),mat,1)
            for t in (-1,1):
                q.plate(c+radial*.26+along*(t*6.46),(.75,1.91,1.71),mat,0)
    o = q.build('Latch • '+('dorsal' if sgn>0 else 'ventral'),anchor,mats,.081)
    stats['metal_parts'].append([o.name,q.count])


def sleeve(anchor,mats,floor,stats):
    """Inset datum ribs and a status glass light trap on opposite cuff faces."""
    q = Mesh()
    eye = np.eye(3)
    # Narrow bright lip on the lower brass collar, circular 360 degree profile.
    for x,r,w,k in ((-80.,66.91,.58,0),(-72.7,66.86,.49,1),(-4.2,69.01,.47,2)):
        p = circular(x,0.,0.,0,r,78)
        p[:,2] *= .969
        q.tube(p,w,k,6,closed=True)
    for s in (-1,1):
        a = radians(19.*s)
        b = np.asarray([[1.,0.,0.],[0.,cos(a),-sin(a)],[0.,sin(a),cos(a)]])
        def screen(x,y,z):
            return v(-46.,0.,0.)+b@v(x,s*y,z)
        # Narrow scored edges around the recessed display. Leave its luminous
        # centre readable under the cold window reflection.
        for side in (-1,1):
            q.plate(screen(side*22.9,78.84,1.8),(1.05,.51,24.63),b.T,1)
            q.plate(screen(0.,78.84,1.8+side*11.93),(44.85,.51,1.1),b.T,1)
        for j in range(4):
            q.plate(screen(-15.82+j*3.75,79.,9.3),(2.36,.21,.92),b.T,3)
        for x in (-27.75,27.75):
            for z in (-12.4,15.05):
                q.tube([screen(x,74.24,z),screen(x,75.48,z)],1.18,1,8)
                q.plate(screen(x,75.58,z),(1.36,.39,.38),b.T,2)
        # Rack teeth at the wrist carriage and the knurled central stop.
        for t in range(13):
            x = 42.+t*4.78
            z = (x-43.)*.069+.68
            q.plate((x,s*84.54,z),(1.18,1.21,3.52),eye,2 if t%4==0 else 1)
        for k,r in enumerate((7.19,9.21)):
            q.tube(circular(3.,s*84.05,-26.,1,r,24),.36,k,6,closed=True)
    o = q.build('Twin glass • stepped retainers',anchor,mats,.072)
    stats['metal_parts'].append([o.name,q.count])


def hoses(anchor,mats,stats):
    # The existing hydraulic cylinder rotates on a true tracking constraint.
    # A fine pair of crossing helixes therefore moves with it at all extensions.
    q = Mesh()
    for j in range(6):
        angle = np.linspace(0.,1.,88)*2.*pi*3.41*(1. if j%2==0 else -1.)+j*pi/3.
        z = np.linspace(14.7,110.,len(angle))
        r = 8.79+.122*np.sin(1.37*z+.681*j)
        p = np.stack([r*np.cos(angle),r*np.sin(angle),z],axis=1)
        q.tube(p,.255,1 if j%2 else 2,5)
    for j,base in enumerate((11.78,112.03)):
        for i in range(2):
            q.tube(circular(0.,0.,base+i*1.15,2,8.93,27),.44,0 if i==j else 2,6,closed=True)
    o = q.build('Nickel braid • '+anchor.name[:23],anchor,mats)
    stats['metal_parts'].append([o.name,q.count])


def rearm(ctrl,stats):
    """At the shoulder the crown is split but not fully telescoped. The trigger
    closes on release. The existing carriage and all its tracked linkages follow."""
    schedules = {
      'deploy':[(2567,.20),(2574,.27),(2583,.46),(2591,.492),(2597,.549),
                (2600,.742),(2604,.947),(2606,1.)],
      'jaw':[(2567,.053),(2576,.076),(2582,.165),(2587,.20),(2592,.378),
             (2597,.455),(2599,.397),(2603,.212),(2605,.143),(2606,.14)]}
    for key,beats in schedules.items():
        fc = sequence(ctrl,'["'+key+'"]')
        if not fc:
            continue
        f,vv = np.asarray(beats).T
        old_values = [float(fc.evaluate(n)) for n in (2576,2597,2604)]
        for frame in range(2567,2607):
            val = float(np.interp(frame,f,vv))
            point = fc.keyframe_points.insert(frame,val,options={'FAST'})
            point.interpolation = 'LINEAR'
        fc.update()
        stats['rearm'][key] = [old_values,[float(fc.evaluate(n)) for n in (2576,2597,2604)]]


def drawn(anchors,seed,rough,steps):
    """Pinned, correlated 3D Brownian bridges; electrode ends never wander."""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.,1.,steps)
    u0 = np.linspace(0.,1.,len(anchors))
    p = np.stack([np.interp(u,u0,a) for a in np.asarray(anchors).T],axis=1)
    law = np.sin(pi*u)**.61
    for k,mag in ((5,1.),(10,.562),(steps,.288)):
        a = rng.normal(size=(k,3))
        a[0] = a[-1] = 0.
        p += np.stack([np.interp(u,np.linspace(.0,1.,k),z) for z in a.T],axis=1)*(
                       rough*mag*law[:,None])
    return p


def brush(upper,phase,swarm):
    """A short conductive burst between adjacent shoes. Fine offshoots share
    actual vertices with their parent path and lose energy towards the tip."""
    s = 1. if upper else -1.
    base = 1123 if upper else 8341
    slots = np.random.default_rng(base)
    pulse = np.random.default_rng(base+1169*phase)
    q = Mesh()
    for j in range(14):
        row = slots.uniform(6.,32.)
        y0 = slots.choice([-52.,-19.,14.,49.])+slots.uniform(-5.,5.)
        y1 = (-y0 if j<6 else y0+slots.choice([-1.,1.])*slots.uniform(10.,42.))
        y1 = float(np.clip(y1,-63.,63.))
        a0 = radians(row)
        a1 = radians(slots.uniform(10.,46.))
        A = v(71.34*cos(a0),y0,s*71.34*sin(a0))
        B = v(71.65*cos(a1),y1,s*71.65*sin(a1))
        t = .45+.135*sin(j*.915+phase*.673)
        p = A*(1.-t)+B*t
        p[0] += slots.uniform(9.,27.)+pulse.uniform(-4.,4.)
        p[2] += s*pulse.uniform(-6.,5.)
        if j>10:
            B = p+v(pulse.uniform(2.,9.),pulse.uniform(-18.,18.),s*pulse.uniform(-12.,12.))
        line = drawn((A,p,B),int(pulse.integers(9513451)),2.8,24)
        rr = (.859 if j<6 else .481)*swarm*(.8+.381*pulse.random(len(line)))
        if j>10:
            rr *= np.linspace(1.,.039,len(line))
        q.tube(line,rr,0 if j<6 else 1,5)
        k = int(slots.integers(6,17))
        start = line[k]
        end = start+v(slots.uniform(3.,13.),slots.uniform(-19.,20.),s*slots.uniform(-16.,17.))
        sprig = drawn((start,end),int(pulse.integers(92318)),1.91,12)
        q.tube(sprig,np.geomspace(.421,.041,12)*swarm,1,4)
    return q


def charge_mesh(jaw,mats,upper,take,frames,stats):
    width = {'Rush':.78,'Breach':.99,'Crush':.68,'Strain':.524}[take]
    q = brush(upper,0,width)
    o = q.build('Conduction • '+('positive' if upper else 'negative'),jaw,mats)
    o.visible_shadow = False
    o.shape_key_add(name='Rest   /   Potential',from_mix=False)
    # Deliberately break the previous four-frame repeated cycle. Use a
    # deterministic nonrepeating phase order for this length of shot.
    rng = np.random.default_rng(51291 if upper else 7997)
    phase = [0]
    for f in frames[1:]:
        phase.append((phase[-1]+int(rng.integers(1,9)))%9)
    phase = np.asarray(phase)
    for state in range(1,9):
        key = o.shape_key_add(name='Corona   /   Path '+str(state),from_mix=False)
        q1 = brush(upper,state,width)
        key.data.foreach_set('co',mem(q1.coords()))
        for f,w in zip(frames,phase==state):
            key.value = float(w)
            key.keyframe_insert(data_path='value',frame=int(f))
    linear(o.data.shape_keys)
    for f in frames:
        o.hide_render = take=='Crush' and int(f)>=2804
        o.keyframe_insert(data_path='hide_render',frame=int(f))
    stats['electric_meshes'].append([o.name,q.count,9])
    stats['electric_keys'] += 8*len(frames)


def lamp(anchor,name,power,color,where,size,frames=None,target=None):
    led = bpy.data.lights.new('GX3 · '+name,'AREA' if target is not None else 'POINT')
    led.color = color
    o = parented(name,led,anchor)
    o.location = np.asarray(where)*.001
    if target is not None:
        led.shape = 'RECTANGLE'
        led.size,led.size_y = size
        o.rotation_euler = (Vector(target)-Vector(where)).to_track_quat('-Z','Y').to_euler()
        if hasattr(led,'spread'):
            led.spread = radians(63.)
        if hasattr(led,'diffuse_factor'):
            led.diffuse_factor = .36
    else:
        led.shadow_soft_size = size
    if frames is None:
        led.energy = float(power)
    else:
        for f,val in zip(frames,power):
            led.energy = float(val)
            led.keyframe_insert(data_path='energy',frame=int(f))
        linear(led)
    return o


def local_light(root,take,frames,stats):
    # Physically small reflection sources. They close with the unit and follow
    # the metal, so the background and the moving actors retain their own rigs.
    if take in FLOOR:
        strength = .198 if take=='Detect' else .348
        if take=='Gauntlet':
            fade = np.interp(frames,[1075,1119,1120,1138,1145,1150],[.94,1.,.68,.79,.33,.08])
        else:
            fade = np.interp(frames,[1035,1054,1074],[.54,.841,.94])
        lamp(root,'Window • brushed crown',strength*fade,(.977,.922,.766),
             (305.,-162.,289.),(.203,.126),frames,(185.,13.,12.))
        lamp(root,'Window • blue return',.41*strength*fade,(.423,.743,.985),
             (-84.,187.,172.),(.171,.039),frames,(37.,19.,7.))
        stats['lights'] += 2
    elif take=='Catch':
        fade = np.interp(frames,[1151,1156,1161,1163,1167],[.049,.093,.078,.074,.055])
        lamp(root,'Snap • warm bevel',fade,(1.,.821,.512),
             (171.,167.,229.),(.110,.035),frames,(128.,23.,7.))
        stats['lights'] += 1
    elif take=='Crush':
        response = np.interp(frames,[2747,2778,2779,2786,2794,2799,2803,2805],
                             [.0,.0,.41,.68,1.,1.44,.31,.0])*plateau(take,frames)
        lamp(root,'Arc • blue sleeve bounce',4.672*response,(.204,.854,.982),
             (-134.,-119.,126.),(.146,.103),frames,(-163.,-6.,-4.))
        stats['lights'] += 1
    elif take=='Rush':
        strength = np.interp(frames,[2567,2582,2597,2605,2606,2666],
                                     [.032,.069,.094,.075,.011,.025])
        lamp(root,'Linkage • warm return',strength,(.94,.653,.391),
             (138.,-193.,134.),(.124,.048),frames,(81.,0.,10.))
        stats['lights'] += 1


def cloud(name,anchor,center,radii,frames,strength,rgb,stats):
    """A short ray through glowing air has less energy than a long ray.
    Bounds are true closed solids in local 3D, with zero density at the surface."""
    mat = bpy.data.materials.new('GX3 · '+name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    b = Nodes(tree)
    out = b.node('OutputMaterial','Gas')
    volume = b.node('VolumePrincipled','Ionised atmosphere')
    b.put(out,'Volume',volume.outputs['Volume'])
    coord = b.node('TexCoord','Enclosure').outputs['Generated']
    radial = b.node('VectorMath','Distance from conductive shoe')
    radial.operation = 'DISTANCE'
    b.put(radial,0,coord)
    b.put(radial,1,(.5,.5,.5))
    gate = b.smooth(radial.outputs['Value'],.028,.494,1.,0.,'Gas envelope')
    dust = b.noise(coord,3.83,2.44,'Billowing eddies')
    radiance = b.mul(gate,b.smooth(dust,.179,.863,.617,1.362,'Local charge'))
    drive = b.node('Math','Keyed pulse')
    drive.operation = 'MULTIPLY'
    b.put(drive,0,radiance)
    animate(drive,1,frames,strength)
    linear(tree)
    b.put(volume,'Density',b.mul(.055,gate))
    b.put(volume,'Color',(.32,.68,.74,1.))
    b.put(volume,'Emission Color',tuple(rgb)+(1.,))
    b.put(volume,'Emission Strength',drive.outputs[0])
    b.finish(out)
    me = Mesh()
    me.plate(center,2.*np.asarray(radii),np.eye(3),0)
    ob = me.build(name,anchor,[mat])
    ob.visible_shadow = False
    stats['gas_cells'].append(ob.name)


def electrical(take,hub,jaws,frames,stats):
    pulse = plateau(take,frames)
    energy = {'Rush':4.82,'Breach':7.27,'Strain':4.85,'Crush':4.82}[take]*pulse
    mats = [phosphor('Silver-green channel',(.057,.987,.802),frames,energy),
            phosphor('Teal filigree',(.034,.868,.784),frames,energy*.537)]
    for i,anchor in enumerate(jaws):
        if not anchor:
            continue
        charge_mesh(anchor,mats,i==0,take,frames,stats)
    if not hub:
        return
    # Arc radiance and reflected spill are different things. Small through-cuff
    # lights put real highlights onto the bevels, hand and the approaching brow.
    power = {'Rush':1.15,'Breach':3.04,'Strain':.367,'Crush':1.088}[take]
    if take=='Crush':
        power = np.where(frames<2779,.154,power)
    lamp(hub,'Live contact • spill',power*pulse*pulse,(.036,.91,.858),
            (24.,-17.,23.),.065,frames)
    stats['lights'] += 1
    if take=='Rush':
        for i,anchor in enumerate(jaws):
            if not anchor:
                continue
            s = 1 if i==0 else -1
            cloud('Through the jaw • '+('upper' if s>0 else 'lower'),anchor,
                  (76.,.0,19.*s),(66.,101.,65.),frames,pulse*21.31,(.009,.887,.751),stats)
        cloud('Loose charge • air',hub,(29.,4.,1.),(217.,204.,177.),
              frames,pulse*1.781,(.018,.701,.819),stats)
    elif take=='Breach':
        cloud('Arc on contact • overpressure',hub,(8.,-9.,18.),(245.,198.,175.),
              frames,pulse*3.146,(.024,.802,.931),stats)
        cloud('Arc on contact • fused metal',hub,(6.,-10.,8.),(104.,135.,116.),
              frames,pulse*9.75,(.058,.961,.846),stats)
    elif take=='Crush':
        pulse = np.where(frames<2779,.082*pulse,pulse)
        cloud('Cuff rupture • gas',hub,(13.,-10.,22.),(123.,152.,124.),
              frames,pulse*8.14,(.043,.942,.813),stats)
        wider = pulse*np.interp(frames,[2747,2778,2779,2795,2799,2805],
                                  [1.26,.92,1.51,2.35,3.96,.283])
        # The inner cartridge vents a fraction before the outer flash. A
        # separate green return near the finger pads keeps the wrist legible.
        wider *= np.interp(frames,[2747,2794,2795,2796,2797,2798,2799,2800,2805],
                           [1.,1.,1.17,2.39,4.77,3.38,2.09,1.08,1.])
        cloud('Cuff rupture • pressure trail',hub,(34.,-19.,-8.),(343.,290.,314.),
              frames,wider,(.012,.759,.863),stats)


def reshaped(o,side,factor,smooth,stats,bundle=0):
    """Adjust a pre-existing arc on its OWN animated centreline. Maintain
    every ring's original number of sides and the authored physical endpoints."""
    me = o.data
    if len(me.vertices)%side or me.library:
        return
    blocks = list(me.shape_keys.key_blocks) if me.shape_keys else []
    def fitted(data,f):
        p = points(data).reshape(-1,side,3)
        c = p.mean(axis=1)
        diff = p-c[:,None,:]
        # Split the first-order radius from the centreline. Guard unrelated
        # topology and parked arc states in case a stage has been replaced.
        if np.percentile(np.linalg.norm(diff,axis=2),90)>.0077:
            return False
        q = diff*factor
        path = c.copy()
        if bundle and len(c)%bundle==0:
            size = len(c)//bundle
            # The discharge starts under the shadowed left knuckle, then sweeps
            # over the hand at the wide cut rather than obscuring every finger.
            if f<2779:
                masked = np.asarray([.011,.004,.008,.114,.01,.04,.073,.53,.41,.78,.148,.027])
                amount = float(np.interp(f,[2747,2752,2757,2761,2764,2769,2774,2778],
                                        [.78,.93,1.,1.,.95,.45,.12,.0]))
                gain = 1.+amount*(masked-1.)
            else:
                gain = np.asarray([1.,.917,.71,.875,.614,.474,.86,.795,.537,.614,.583,.69])
                gain *= np.interp(f,[2779,2787,2794,2798,2805],[.89,1.01,1.091,1.22,1.32])
            q *= np.repeat(gain,size*(bundle//12))[:,None,None]
        if smooth:
            prev = np.roll(c,1,axis=0)
            nxt = np.roll(c,-1,axis=0)
            valid = (np.linalg.norm(c-prev,axis=1)<.023)&(np.linalg.norm(c-nxt,axis=1)<.023)
            valid[[0,-1]] = False
            if bundle:
                valid[::size] = False
                valid[size-1::size] = False
            path[valid] += smooth*(.5*(nxt[valid]+prev[valid])-c[valid])
            if bundle and f>=2779:
                prev = np.roll(path,1,axis=0)
                nxt = np.roll(path,-1,axis=0)
                path[valid] += .61*smooth*(.5*(nxt[valid]+prev[valid])-path[valid])
        data.foreach_set('co',mem(q+path[:,None,:]))
        return True
    if blocks:
        for k in reversed(blocks):
            last = k.name.split()[-1]
            reshaped_k = fitted(k.data,int(last) if last.isdigit() else 2747)
            stats['revised_paths'] += int(reshaped_k)
    fitted(me.vertices,2747)
    me.update()


def return_paths(obs,take,stats):
    for o in obs:
        tag = label(o.name)
        if take=='Rush' and o.type=='CURVE' and tag.startswith('arc / '):
            if o.data.library:
                continue
            o.data.bevel_depth *= .093
            o.delta_scale = (.359,.359,.359)
            for s in o.data.splines:
                for k,p in enumerate(s.points):
                    p.radius *= .157+.843*sin(pi*k/max(1,len(s.points)-1))**.536
            stats['thinned_hoops'] += 1
        if o.type!='MESH':
            continue
        if take=='Crush':
            if tag=='ionisation | twelve principal contacts':
                reshaped(o,4,.925,.644,stats,12)
            elif tag=='ionisation | twenty-four tributaries':
                reshaped(o,3,.873,.483,stats,24)
            elif tag=='ionisation | radial breakdown':
                reshaped(o,4,.826,.103,stats)
        if take=='Strain':
            if tag=='induction | principal channels':
                reshaped(o,4,.878,.486,stats)
            elif tag=='induction | secondary channels':
                reshaped(o,4,.756,.299,stats)
    # Keep flashes turquoise and their offshoots cooler. Reduce the contributions
    # that clipped to white when several old channels overlapped at one point.
    old_sources = {
        'arc / cyan':((.021,.765,.69),2.211),
        'lamp | principal channels':((.052,.973,.812),9.674),
        'lamp | secondary channels':((.036,.793,.734),5.694),
        'corona | hot core':((.082,.952,.797),11.48),
        'corona | filigree':((.054,.917,.81),8.53),
        'corona | spall':((1.,.493,.159),49.8)}
    if take not in ACTIVE:
        return
    for m in bpy.data.materials:
        name = label(m.name)
        if name not in old_sources or m.library or not m.use_nodes:
            continue
        c,g = old_sources[name]
        for n in m.node_tree.nodes:
            if n.type in ('EMISSION','BSDF_PRINCIPLED'):
                key = 'Color' if n.type=='EMISSION' else 'Emission Color'
                power = 'Strength' if n.type=='EMISSION' else 'Emission Strength'
                if not n.inputs[key].is_linked:
                    n.inputs[key].default_value = tuple(c)+(1.,)
                if not n.inputs[power].is_linked:
                    n.inputs[power].default_value = g
                stats['spectrum'].append(m.name)


def pad_discharge(obs,stats):
    """A #57 brush discharge anchored to the finger's actual changing cross-section.
    Read the hand's one-hot construction keys, but never modify the hand."""
    surface = next((o for o in obs if label(o.name)=='hand.r | index • pads'),None)
    if not surface or len(surface.data.vertices)!=125*47 or not surface.data.shape_keys:
        return
    near = next((o for o in obs if label(o.name)=='hand.r | middle • pads'),None)
    if not near or not near.data.shape_keys or len(near.data.vertices)!=125*47:
        return
    def read_keys(ob):
        keys = ob.data.shape_keys
        result = {2747:points(keys.reference_key.data)}
        for k in keys.key_blocks:
            if k.name.startswith('Pose • '):
                suffix = k.name.split()[-1]
                if suffix.isdigit() and int(suffix)<=2778:
                    result[int(suffix)] = points(k.data)
        return result
    samples = read_keys(surface)
    second = read_keys(near)
    ids = np.asarray(sorted(set(samples).intersection(second)))
    if 2759 not in ids or 2778 not in ids:
        return
    def section(data,frame):
        idx = int(np.searchsorted(ids,frame))
        if frame in data:
            state = data[frame]
        else:
            lo,hi = ids[idx-1],ids[idx]
            t = (frame-lo)/(hi-lo)
            state = data[lo]*(1.-t)+data[hi]*t
        return state.reshape(125,47,3)*1000.
    states = []
    positions = []
    split_locs = []
    for frame in range(2747,2779):
        surface_rings = section(samples,frame)
        center = surface_rings[62]
        # Find the apex of the exposed proximal interphalangeal pad. Hook
        # over its crest, not around the crease towards the distant fingertip.
        crest = surface_rings[43:76].reshape(-1,3)
        high = center[int(np.argmax(center[:,2]-.089*center[:,1]))]
        def seek(delta):
            goal = high+v(*delta)
            return crest[int(np.argmin(np.linalg.norm(crest-goal,axis=1)))]
        A = seek((-28.,-3.,-1.))
        B = seek((1.,-.5,-.19))
        C = seek((-17.,-17.,-8.))
        middle = high+v(-9.,-.1,9.172+1.19*cos(.73*frame))
        path = drawn([A,A+v(2.,-1.,4.41),middle+v(-6.,.0,-.7),middle,
                      B+v(-2.,.0,6.51),B],frame+127,.765,33)
        q = Mesh()
        q.tube(path,.639+.237*np.sin(np.linspace(0.,pi,33)),0,6)
        q.tube(drawn((path[7],path[8]+v(-5.,-4.,1.),A+v(2.,-7.,.0),C),
                     frame+316,.89,15),np.linspace(.829,.421,15),1,5)
        positions.append(A+v(2.,-2.,3.44))
        # The other return is swept down the outside of the middle knuckle.
        # Every branch is pinned to a real sampled cross-section of that finger.
        rings = section(second,frame)
        outer = []
        for slot in (51,59,67,75,85,94):
            row = rings[slot]
            index = int(np.argmin(row[:,0]+.14*row[:,1]-.13*row[:,2]))
            outer.append(row[index])
        edge = rings[39:71].reshape(-1,3)
        peak = edge[int(np.argmax(edge[:,2]-.256*edge[:,0]-.112*edge[:,1]))]
        outer[0] = peak
        outer[1] = peak+v(-12.4,-3.97,.8)
        outer[2] = .58*outer[2]+.42*(peak+v(-26.,-1.,-14.))
        location = .53*peak+.47*outer[3]+v(-9.,-2.,-.0)
        split_locs.append(location)
        for j in range(5):
            aim = []
            for k,p in enumerate(outer):
                phase = k*1.393+j*2.171+.317*frame
                if k==0 or k==5:
                    aim.append(p)
                else:
                    aim.append(p+v(-5.67+5.83*cos(phase),-1.8+2.91*sin(phase),
                                    2.298*sin(phase*.86)))
            thread = drawn(aim,1171+frame*7+j,1.54,42)
            strength = .846+.183*cos(frame*.64+.972*j)
            q.tube(thread,(.658 if j<3 else .413)*strength,2 if j<3 else 3,5)
            start = thread[13+3*j]
            q.tube(drawn([start,start+v(-3.,.0,3.79),start+v(-4.,1.9,6.)],
                         frame*11+j,.744,13),np.geomspace(.463,.044,13),3,4)
        states.append(q)
    f = np.arange(2747,2780)
    pulse = np.interp(f,[2747,2750,2755,2757,2759,2761,2764,2768,2773,2778,2779],
                        [.055,.061,.193,.464,1.,.69,.148,.095,.004,.0,.0])
    pulse *= .89+.106*np.sin(f*2.393)
    split = np.interp(f,[2747,2753,2759,2764,2769,2773,2778,2779],
                        [.41,.64,.91,.73,.518,.436,.11,.0])
    split *= .919+.076*np.sin(f*2.061)
    mats = [phosphor('Return to earth',(.044,.945,.849),f,4.39*pulse),
            phosphor('Fine attenuation',(.038,.921,.851),f,6.137*pulse),
            phosphor('Outer contact',(.067,.934,.815),f,7.947*split),
            phosphor('Outer fringe',(.039,.877,.858),f,4.338*split)]
    o = states[0].build('Discharge • dorsal pad',surface,mats)
    o.visible_shadow = False
    if hasattr(o.cycles,'use_motion_blur'):
        o.cycles.use_motion_blur = False
    o.shape_key_add(name='Rest   /   contact',from_mix=False)
    for i,q in enumerate(states[1:],1):
        k = o.shape_key_add(name='Contact   /   '+str(2747+i),from_mix=False)
        k.data.foreach_set('co',mem(q.coords()))
        for frame,val in ((2746+i,0.),(2747+i,1.),(2748+i,0.)):
            k.value = val
            k.keyframe_insert(data_path='value',frame=frame)
    linear(o.data.shape_keys)
    for f0,val in ((2747,False),(2777,False),(2778,True)):
        o.hide_render = val
        o.keyframe_insert(data_path='hide_render',frame=f0)
    glow = lamp(surface,'Ion spill • dorsal pad',.0385*pulse,(.079,.928,.812),positions[0],.018,f)
    for j,p in enumerate(positions):
        glow.location = p*.001
        glow.keyframe_insert(data_path='location',frame=2747+j)
    linear(glow)
    sideglow = lamp(surface,'Side spill • pressure rim',.195*split,(.047,.914,.875),split_locs[0],.017,f)
    for j,p in enumerate(split_locs):
        sideglow.location = p*.001
        sideglow.keyframe_insert(data_path='location',frame=2747+j)
    linear(sideglow)
    cloud('Fissure • cold arc',sideglow,(.0,.0,.0),(44.,42.,73.),f,
          29.384*split,(.024,.859,.899),stats)
    stats['lights'] += 2
    stats['electric_meshes'].append([o.name,states[0].count,len(states)])
    stats['electric_keys'] += (len(states)-1)*3


def bridge_rim(obs,stats):
    """Lift the second discharge off the *moving* glove, with a path down
    the outside of the fist and a branching return over the trapped cuff."""
    surfaces = []
    for digit in ('index','middle','ring','little'):
        o = next((o for o in obs if label(o.name)=='hand.r | '+digit+' • pads'),None)
        if not o or not o.data.shape_keys or len(o.data.vertices)!=125*47:
            return
        surfaces.append(o)
    anchor = surfaces[0]
    bind = anchor.matrix_world.inverted_safe()
    data = []
    for o in surfaces:
        matrix = np.asarray(bind @ o.matrix_world,dtype='f')
        keys = {}
        for k in o.data.shape_keys.key_blocks:
            if not k.name.startswith('Pose • '):
                continue
            f = int(k.name.split()[-1])
            if 2779<=f<=2802:
                u = points(k.data)@matrix[:3,:3].T+matrix[:3,3]
                keys[f] = 1000.*u.reshape(125,47,3)
        data.append(keys)
    frames = list(range(2779,2803))
    if any(f not in table for table in data for f in frames):
        stats['preserved'].append('Forefinger charge: incomplete contact sequence')
        return
    rng = np.random.default_rng(53774)
    forms = []
    glints = []
    for f in frames:
        q = Mesh()
        def exposed(digit,j,bias):
            ring = data[digit][f][j]
            return ring[int(np.argmax(ring@v(*bias)))]
        # Opposed discharge across two gaps under the finger pads. Follow
        # the index's turning crest even on the opening and closing frames.
        lane = int(4.*sin(.628*f))
        first = exposed(0,80+lane,(.12,-1.,-.07))
        second = exposed(1,77+lane,(.02,-1.,.21))
        third = exposed(2,74+lane,(-.19,-1.,.31))
        low = exposed(3,87+lane,(.54,-.81,.0))
        knee = exposed(2,95+lane,(.51,-.9,-.23))
        centre = .39*first+.61*second+v(-2.,-9.,6.)
        glints.append(centre)
        paths = [(first,centre,second), (second,.5*(second+third)+v(-6.,-9.,-3.),third),
                 (knee,.58*knee+.42*low+v(18.,-6.,-4.),low)]
        for j,knots in enumerate(paths):
            length = np.linalg.norm(knots[-1]-knots[0])
            main = drawn(knots,415*f+91*j,3.21,34)
            w = .81+.171*sin(f*.39+1.93*j)
            if j==1:
                w *= .397
            if j==2 and f<2787:
                w *= .32
            if j==0:
                w *= 1.2
            if length>234.:
                w *= 1.e-4
            radius = (.49+.521*np.sin(np.linspace(0.,pi,len(main))))*w
            q.tube(main,radius,0 if j!=1 else 1,5)
            tip = main[19]+v(rng.uniform(3.,14.),-3.,rng.uniform(-17.,12.))
            twig = drawn([main[14],main[17]+v(2.,-2.,1.),tip],137*f+193*j,2.27,16)
            q.tube(twig,np.geomspace(.53,.029,16)*w,1,4)
        # Long low-energy streamer. Avoid the unbroken hazard stripe around
        # the whole hand: the perimeter trails fade into the surrounding air.
        pad = exposed(0,54+lane,(-.67,-.132,.73))
        edge = exposed(2,48+lane,(-.831,-.297,.27))
        for j in range(3):
            start = pad+v(j*2.1,.0,j*.67)
            end = edge+v(-77.+j*19.,9.*j,-39.+j*21.)
            middle = .61*start+.39*end+v(-16.,-.8,18.-j*2.3)
            joint = .37*start+.63*end+v(-22.,-8.,9.)
            line = drawn([start,middle,joint,end],1176*f+93*j,4.39,52)
            q.tube(line,np.linspace(.559,.021,len(line)),1,4)
        forms.append(q)
    ts = np.arange(2778,2804)
    pulse = np.interp(ts,[2778,2779,2784,2786,2789,2794,2796,2799,2802,2803],
                        [.0,.071,.312,.265,.581,1.,.941,.381,.062,.0])
    pulse *= .929+.068*np.cos(.766*ts+.3)
    mats = [phosphor('Across the knuckles',(.159,.982,.844),ts,8.917*pulse),
            phosphor('Escaping channel',(.013,.887,.892),ts,5.516*pulse)]
    obj = forms[0].build('Pressure • salt bridge',anchor,mats)
    obj.visible_shadow = False
    if hasattr(obj.cycles,'use_motion_blur'):
        obj.cycles.use_motion_blur = False
    obj.shape_key_add(name='Rest   /   hold',from_mix=False)
    key_count = 0
    for f,q in zip(frames[1:],forms[1:]):
        key = obj.shape_key_add(name='Induction   /   '+str(f),from_mix=False)
        key.data.foreach_set('co',mem(q.coords()))
        for at,w in ((f-1,.0),(f,1.),(f+1,.0)):
            key.value = w
            key.keyframe_insert(data_path='value',frame=at)
            key_count += 1
    linear(obj.data.shape_keys)
    for f,val in ((2747,True),(2778,True),(2779,False),(2802,False),(2803,True)):
        obj.hide_render = val
        obj.keyframe_insert(data_path='hide_render',frame=f)
    glint = lamp(anchor,'Contact • charging the pads',.312*pulse,(.18,.931,.847),glints[0],.036,ts)
    for f,p in zip(frames,glints):
        glint.location = p*.001
        glint.keyframe_insert(data_path='location',frame=f)
    linear(glint)
    flash = np.interp(ts,[2778,2795,2796,2797,2798,2799,2801,2803],
                      [1.,1.,1.8,5.45,4.29,2.23,1.,1.])
    cloud('Charged air • under the knuckle',glint,(.0,.0,.0),(119.,78.,109.),ts,
          pulse*6.137*flash,(.062,.907,.833),stats)
    stats['lights'] += 1
    stats['electric_keys'] += key_count
    stats['electric_meshes'].append([obj.name,forms[0].count,len(frames)])


def jaw_spall(jaws,stats):
    """Short showers of warm filings thrown from the jaw teeth at their
    actual stroke. All lives are pre-keyed; no particle simulation to load."""
    copper = phosphor('Copper • hot spall',(1.,.433,.16),None,9.17)
    edge = phosphor('Copper • liquid core',(1.,.707,.337),None,18.92)
    rng = np.random.default_rng(233526)
    count = 0
    for j,anchor in enumerate(jaws):
        if not anchor:
            continue
        sign = -1 if j else 1
        for k,birth in enumerate((2579,2581,2583,2589,2592,2595,2595,2596,2596,2597,2599,2601,2603)):
            q = Mesh()
            q.tube([(0.,0.,-4.8),(0.,0.,-.96),(0.,0.,.0)],[.042,.479,.516],0,5)
            q.tube([(0.,0.,.0),(0.,0.,1.9)],[.527,.153],1,5)
            o = q.build('Spall • '+str(count).zfill(2),anchor,[copper,edge])
            o.visible_shadow = False
            o.rotation_mode = 'QUATERNION'
            lifetime = int(rng.integers(2,5))
            angle = rng.uniform(.117,.63)
            first = Vector((.073*cos(angle),rng.uniform(-.068,.067),sign*.073*sin(angle)))
            velocity = Vector((rng.uniform(.438,1.366),rng.uniform(-.647,.726),
                               sign*rng.uniform(.42,1.694)))
            gravity = Vector((-.31,.0,-7.891))
            size = rng.uniform(.643,1.136)
            for age in range(-1,lifetime+1):
                frame = birth+age
                t = .019*age
                o.location = first+velocity*t+gravity*(.5*t*t)
                v = velocity+gravity*t
                o.rotation_quaternion = v.to_track_quat('Z','Y')
                d = .0 if age<0 else size*(1.-(age/lifetime)**2)
                o.scale = (d,d,d*(.657+.528*v.length))
                for prop in ('location','rotation_quaternion','scale'):
                    o.keyframe_insert(data_path=prop,frame=frame)
            linear(o)
            count += 1
    stats['hot_fragments'] = count


def apply(scene,ctx):
    take = str(ctx['take'])
    stats = dict(version=VERSION,take=take,alloys=[],metal_parts=[],rearm={},
                 electric_meshes=[],electric_keys=0,gas_cells=[],lights=0,
                 revised_paths=0,thinned_hoops=0,spectrum=[],preserved=[],errors=[])
    if take not in TAKES or scene.get(MARK)==VERSION:
        return stats
    frames = np.arange(int(ctx.get('start',scene.frame_start)),int(ctx.get('end',scene.frame_end))+1)
    obs = list(members(scene))
    data = {label(o.name):o for o in obs if not o.library}
    root = data.get('gx | control')
    hub = data.get('gx • plasma origin')
    jaws = [data.get('gx • upper jaw'),data.get('gx • lower jaw')]
    def run(name,func,*args):
        try:
            return func(*args)
        except Exception as exc:
            import traceback
            stats['errors'].append([name,str(exc),traceback.format_exc(limit=4)])
    # Many stages contain an unused second module. Only active assemblies and
    # visible instanced copies get this pass; don't mutate unrelated scenes.
    alloys = {}
    for o in obs:
        if o.type!='MESH' or o.library:
            continue
        for slot in o.material_slots:
            m = slot.material
            code = material_code(m)
            if not code:
                continue
            if m.library:
                stats['preserved'].append(m.name)
                continue
            alloys[code] = m
            if m.get(MARK)!=VERSION:
                run(m.name,stain,m,code,take,stats)
    if root:
        if take in INSERT:
            pass  # Strap follows the flexor via tailor.relay_release. No competing links.
        elif all(k in alloys for k in (3,10,6,12)):
            trim = [alloys[k] for k in (3,10,6,12)]
            run('sleeve',sleeve,root,trim,take in FLOOR,stats)
            for sign,jaw in zip((1,-1),jaws):
                if jaw:
                    run('keeper',upper_case,jaw,sign,trim,stats)
            for key,anchor in data.items():
                if key.startswith(('gx l • lower','gx r • lower')) and key.endswith('sleeve tilt'):
                    run('hydraulics',hoses,anchor,trim,stats)
        else:
            stats['preserved'].append('No complete active alloy palette')
        if take=='Rush':
            run('jaw travel',rearm,root,stats)
        run('hardware glints',local_light,root,take,frames,stats)
    else:
        stats['preserved'].append('Assembly root absent')
    if take in ACTIVE:
        run('secondary channels',return_paths,obs,take,stats)
        run('electrodes',electrical,take,hub,jaws,frames,stats)
    if take=='Strain':
        air = data.get('air | ion scatter 0')
        if air:
            run('quenched corona',cloud,'Corona • suspended vapour',air,
                (4.,-.0,7.),(72.,84.,94.),frames,plateau(take,frames)*4.912,(.024,.869,.825),stats)
    if take=='Crush':
        run('contact flash',pad_discharge,obs,stats)
        run('rim discharge',bridge_rim,obs,stats)
    if take=='Rush':
        run('hot fragments',jaw_spall,jaws,stats)
    if not stats['errors']:
        scene[MARK] = VERSION
    print('[Induction]',take,len(stats['alloys']),'finishes',len(stats['metal_parts']),
          'mechanical units',stats['electric_keys'],'path keys',stats['errors'],flush=True)
    return stats

