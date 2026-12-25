"""Character finish for the physical fight, revision 2. Blender 4.5 LTS; no operators.

apply(scene, ctx) works on the loaded edit copy. Reset by reopening the original.
All detail uses native meshes, fitted bind-space coordinates and shader nodes.
Optional studio/Mask/Source/construction.npz is a geometric control cage only.
No raster file, plate, screen coordinate, captured pigment or projected UV is read.
"""
import bpy
import numpy as np
import re
from pathlib import Path
from math import pi, sin, cos, radians

VERSION = 'Spider 2.2'
STAMP = '_r2_spider'
BIND = 'R2 · bind position'
CLOTH_UV = 'R2 · tailored grain'
HERO = ('mask • form', 'mask • radial seam relief', 'eyes • deep rolled bezel',
        'eyes • inner stepped trim', 'eyes • curved diffusion shell')
MISFIT = 'classic_mask'


def label(s):
    return ' '.join(re.sub(r'(?:\.\d{3})+$', '', s.strip()).casefold().split())


def item(ob):
    for name in (ob.name, ob.data.name):
        tag = label(name)
        if tag.startswith('r2 · s / '):
            return tag[len('r2 · s / '):]
        if tag.startswith('s / '):
            return tag[4:]
    return ''


def mem(arr, ty='f'):
    return np.ascontiguousarray(arr, dtype=ty).ravel()


def points(seq):
    v = np.empty((len(seq), 3), dtype='f')
    seq.foreach_get('co', v.ravel())
    return v


def attrib(me, name, array):
    attr = me.attributes.get(name)
    if attr is None:
        attr = me.attributes.new(name, 'FLOAT_VECTOR', 'POINT')
    if attr.data_type != 'FLOAT_VECTOR' or attr.domain != 'POINT':
        raise ValueError('Not a point-vector attribute: '+name)
    attr.data.foreach_set('vector', mem(array))


def loop_index(me):
    vi = np.empty(len(me.loops), 'i')
    me.loops.foreach_get('vertex_index', vi)
    return vi


def uv(me, name, loops):
    if len(loops) != len(me.loops) or not np.isfinite(loops).all():
        raise ValueError('Invalid loop chart')
    layer = me.uv_layers.get(name)
    if layer is None:
        layer = me.uv_layers.new(name=name, do_init=False)
    layer.data.foreach_set('uv', mem(loops))


def ease(x, lo, hi):
    a = np.clip((x-lo)/(hi-lo), 0., 1.)
    return a*a*(3.-2.*a)


def gaussian(v, width):
    return np.exp(-np.square(np.clip(v/width, -8., 8.)))


def recursively_used(scene):
    # Some edit copies use nested collection instances. Don't change an unrelated stage.
    pending = list(scene.objects)
    seen = set()
    while pending:
        obj = pending.pop()
        p = obj.as_pointer()
        if p in seen:
            continue
        seen.add(p)
        if obj.instance_type == 'COLLECTION' and obj.instance_collection:
            pending.extend(obj.instance_collection.all_objects)
        if obj.type == 'MESH' and len(obj.data.vertices):
            yield obj


def skeleton(ob):
    return next((m.object for m in ob.modifiers if m.type == 'ARMATURE' and m.object),
                ob.parent if ob.parent and ob.parent.type == 'ARMATURE' else None)


def role(ob, material, take):
    n = label(material.name)
    tag = item(ob)
    # Special calibrated optical sets; do not classify a mirror, city or anatomy as a mask.
    if take == 'Mask':
        return {'cowl • oxblood bias knit':'study_head', 'torso • oxblood bias knit':'study_body',
                'lens • diffusing microgrid':'study_lens', 'bezel • brushed graphite':'rail',
                'gasket • elastomer':'groove', 'emboss • black pewter':'piping'}.get(n)
    if take in ('Reflection', 'End') and n.startswith(('67 / ', '69 / ')):
        return {'scarlet knit':'study_head', 'black pewter':'piping', 'rail':'rail',
                'groove':'groove', 'diffuser':'study_lens', 'revealing mesh':'veil',
                'glove':'glove', 'palm seam':'piping'}.get(n[5:])
    if n == 'glove | deep carmine • knit' and ob.data.attributes.get('Weft') is not None:
        return 'insert'
    if n == 'glove | spider piping' and ob.data.attributes.get('Weft') is not None:
        return 'piping'
    if not tag:
        return None
    if tag == 'seamless athletic form':
        return 'body' if ob.data.attributes.get('tone') is not None else ('inset' if 'inset' in n else 'red')
    if tag in ('mask • form', 'mask • contoured shell'):
        return 'hood'
    if tag in ('eyes • curved diffusion shell', 'right • optical dome', 'left • optical dome'):
        return 'lens'
    if tag in ('eyes • inner stepped trim', 'eyes • deep rolled bezel', 'left • stepped rail', 'right • stepped rail'):
        return 'groove' if ('anthracite' in n or 'groove' in n) else 'rail'
    if tag.startswith(('suit • raised', 'mask • radial seam', 'glove web', 'knitted web • gloves',
                       'relief • facial courses', 'relief • occipital')):
        return 'piping'
    if tag.startswith(('glove.l', 'glove.r')):
        return 'glove'
    if tag.startswith('crest • back'):
        return 'back'
    if 'crest' in tag and ('chest' in tag or 'front' in tag):
        return 'crest'
    if tag.startswith('web shooters • receiver'):
        return 'mount'
    if tag.startswith('web shooters • cartridges'):
        return 'cartridge'
    if tag.startswith('suit • fitted panel'):
        return 'welt'
    return None


def arm_field(p):
    # Continuous cylindrical coordinates through the A-pose elbow.
    hub = np.array([.197, 0., 1.443], 'f')
    upper = np.array([sin(radians(47)), 0., -cos(radians(47))], 'f')
    lower = np.array([sin(radians(36)), 0., -cos(radians(36))], 'f')
    elbow = hub + .305*upper
    a = ((p-hub)*upper).sum(axis=1)
    b = ((p-elbow)*lower).sum(axis=1)
    blend = ease(.5*(a-.305+b), -.055, .052)
    t = a*(1.-blend)+(.305+b)*blend
    c = (hub+a[:, None]*upper)*(1.-blend[:, None])+(elbow+b[:, None]*lower)*blend[:, None]
    return t, c, np.linalg.norm(p-c, axis=1)


def tailor_delta(p, take):
    """Millimetre-scale pose-independent sculpt. Same displacement on raised trims and cloth.
    All pivots, soles, finger contacts and cuffs retain their original world transforms.
    """
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    x, y, z = q.T
    t, axis, radius = arm_field(q)
    arm = ease(t, -.021, .104)*ease(t, .472, .375)*ease(x, .177, .253)*ease(radius, .154, .082)
    pinch = np.interp(t, [-.03, .086, .158, .243, .30, .37, .451],
                      [.015, .072, .095, .041, .019, .073, .005])
    # Do not double-taper the already cut stunt costume in the two floor shots.
    gain = .32 if take == 'Aftershock' else .78 if take in ('Pressure', 'Crush') else 1.
    delta = (axis-q)*(gain*arm*pinch)[:, None]
    dome = gaussian(x-.207, .068)*gaussian(z-1.481, .077)*ease(z, 1.355, 1.497)
    delta[:, 2] -= gain*.0102*dome
    delta[:, 0] -= gain*.00635*dome*ease(x, .12, .236)
    delta[:, 1] -= .066*gain*y*dome
    # Oblique front of deltoid flattens into the lesser pectoral rather than a ball.
    torso = ease(x, .252, .183)*ease(z, .847, 1.027)*ease(z, 1.574, 1.48)
    f = torso*ease(y, -.025, -.091)
    back = torso*ease(y, .033, .104)
    pec = gaussian(x-.09, .11)*gaussian(z-1.372, .082)
    lower = gaussian(z-(1.316+.078*x), .015)*gaussian(x-.081, .089)
    clav = gaussian(z-(1.452+.168*x-.684*x*x), .016)*gaussian(x-.079, .066)
    cut = gaussian(x-.019-(z-1.405)*.33, .014)*gaussian(z-1.413, .043)
    waist = gaussian(z-1.092, .127)
    delta[:, 1] += f*(gain*(.0032*pec+.0015*lower-.0017*clav+.00145*cut)
                      +.00128*gaussian(z-1.214, .124)*gaussian(x-.05, .062))
    delta[:, 1] += back*(.0024*gaussian(x-.091, .058)*gaussian(z-1.395, .096)
                         -.0019*gaussian(x, .026)*gaussian(z-1.302, .139))
    delta[:, 0] += gain*x*torso*(.033*waist-.021*gaussian(z-1.32, .104))
    # Deliberately uneven gathers at the belt, axillary fold, collar and elbow.
    handed = np.sign(p[:, 0])
    s = z-.052*handed*x-.187*x-.0042*np.sin(24.*x+.36*handed)
    edge = ease(x, .014, .122)*gaussian(x-.131, .074)*ease(x, .229, .186)
    ripples = np.zeros_like(x)
    for station, strength, breadth in ((1.004,.00158,.0071),(1.021,.00121,.008),
                                       (1.067,.00091,.0078),(1.196,.00103,.0092),
                                       (1.229,.00077,.0076),(1.282,.00089,.0081)):
        a = s-station
        ripples += strength*(gaussian(a,breadth)-.73*gaussian(a-.009,breadth*1.137))
    collar = ease(x, .113, .056)*gaussian(z-1.532, .046)
    ripples *= edge
    ripples += collar*(.00067*np.sin(278.*(z+.28*x)+11.*y)
                       +.00051*np.sin(421.*(z-.342*x)-23.*y))
    ripples += .00082*gaussian(z-1.365+x*.218,.012)*gaussian(x-.177,.041)
    delta[:, 0] += ripples*ease(x, .0, .142)
    delta[:, 1] += ripples*np.clip(y/.084,-1.,1.)
    a = t-.19*y-.014*(x-axis[:,0])
    fold = gaussian(t-.304,.052)*arm*ease(y,.023,-.038)
    crease = (.00136*np.sin(262.*a)+.00059*np.sin(514.*a-.911))*fold
    delta += (q-axis)*(crease/np.maximum(.019,radius))[:,None]
    # Soft medial knee and a light tension ridge on each thigh. No floor or ankle shifts.
    kneecap = gaussian(z-.461,.073)*gaussian(x-.121,.078)*ease(y,.013,-.053)
    delta[:,1] -= kneecap*(.00145*gaussian(z-.466,.036)+.00094*np.sin(213.*(z+.215*x)))
    legs = ease(z,.196,.397)*ease(z,.939,.798)*ease(x,.263,.161)
    delta[:,0] -= legs*(x-.123)*.036*gaussian(z-.667,.183)
    delta[:,1] -= legs*y*.033*gaussian(z-.707,.137)
    delta[:,0] *= handed
    return np.clip(delta,-.015,.015).astype('f')


def tailor(ob, take):
    me = ob.data
    p = points(me.vertices)
    if np.max(np.abs(p)) > 2.4 or np.min(p[:,2]) < -.04:
        return False
    d = tailor_delta(p,take)+seam_delta(p,item(ob))
    if not np.isfinite(d).all():
        raise ValueError('Bad tailoring coordinates')
    # Move all keys by the same delta so their existing shape offsets and curves survive.
    if me.shape_keys:
        layers = list(me.shape_keys.key_blocks)
        if any(len(k.data) != len(p) for k in layers):
            return False
        for k in reversed(layers):
            k.data.foreach_set('co', mem(points(k.data)+d))
    me.vertices.foreach_set('co', mem(p+d))
    if me.attributes.get('sculpt_coords'):
        attrib(me,'sculpt_coords',p+d)
    me.update()
    return True




# 1-based editorial beats. Values are optical travel, not object scale. Existing deformed
# hero shots and their measured aperture actions take precedence over this choreography.
APERTURE = (
    (1,.14),(68,.10),(100,.09),(129,.18),(132,-.055),(160,.076),(187,.17),
    (203,.16),(245,.035),(271,.04),(304,.09),(329,.30),(341,.19),(393,.11),
    (432,.082),(441,.12),(451,.32),(471,.18),(501,.06),(513,.015),(529,.08),
    (543,.12),(566,.088),(580,.31),(611,.084),(626,.29),(648,.093),(673,.13),
    (703,.09),(734,.31),(767,.043),(798,.14),(818,.33),(840,.13),(851,.015),
    (858,-.083),(864,-.062),(874,.21),(884,.27),(901,.18),(909,.04),(914,.29),
    (934,.33),(947,.36),(956,.23),(976,.31),(990,.43),(1018,.26),(1034,-.06),
    (1060,-.025),(1080,.14),(1116,.03),(1137,.19),(1186,.07),(1250,.32),
    (1276,.13),(1302,.16),(1353,.27),(1415,.13),(1453,.24),(1519,.062),
    (1583,.18),(1647,.033),(1706,.17),(1754,.19),(1813,.11),(1876,.09),
    (1932,.16),(1973,.10),(2007,.06),(2021,.27),(2054,.21),(2109,.09),
    (2170,.31),(2207,.10),(2315,.27),(2360,.18),(2406,.34),(2454,.096),
    (2480,.02),(2513,.13),(2548,.27),(2579,.08),(2616,.16),(2654,.23),
    (2698,.11),(2724,.20),(2759,.095),(2786,.19),(2805,.23),(2814,.495),
    (2828,-.074),(2883,.7),(2918,.43),(2919,.44),(2955,.4),(2967,.52),
    (2991,.32),(3002,.19),(3012,.13),(3033,.05),(3060,.31),(3080,.13),
    (3128,.08),(3131,.21),(3163,.09),(3188,.015),(3453,.13)
)


def travel_keys(ob, shell, offsets, pieces, ctx):
    if not offsets:
        return 0
    a, b = int(ctx['start']), int(ctx['end'])
    frames = sorted({a,b}.union({k for k, _ in APERTURE if a < k < b}))
    motion = np.asarray(APERTURE)
    values = np.interp(frames, motion[:,0], motion[:,1])
    ob.shape_key_add(name='Open • neutral', from_mix=False)
    for j, first, last in offsets:
        side = 'R' if j in (3,4) else 'L'
        key = ob.shape_key_add(name='Vanes • '+side, from_mix=False)
        key.slider_min = -.18
        target = shell.copy()
        target[first:last] = pieces[j]['focus']
        key.data.foreach_set('co', mem(target))
        for frame, value in zip(frames,values):
            key.value = float(value)*(.935 if side=='R' else 1.)
            key.keyframe_insert(data_path='value', frame=frame)
    ac = ob.data.shape_keys.animation_data.action
    ac.name = 'R2 · Aperture / '+ob.name
    for fc in ac.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = 'LINEAR'
    return len(offsets)


def bind_helmet(arr):
    # Local optical millimetre chart into the bind space of the full-size stunt performer.
    return ((arr[:,[0,2,1]]+[0.,0.,10.])*[.000837,.000824,-.000833]+
            [0.,-.044,1.661]).astype('f')


def shell_parts(path):
    # Deliberate allowlist: only the constructed polygonal pattern & geometric aperture stops.
    parts = {}
    with np.load(str(path), allow_pickle=False) as archive:
        for j in range(7):
            src = archive['v%d'%j]
            v = bind_helmet(src[10] if src.ndim==3 and len(src)>10 else src.reshape(-1,3))
            f = np.asarray(archive['f%d'%j], dtype='i')
            if (not len(f) or f.ndim!=2 or f.shape[1]!=4 or np.min(f)<0 or
                    np.max(f)>=len(v) or not np.isfinite(v).all()):
                raise ValueError('Malformed mesh '+str(j))
            d = parts[j] = {'v':v, 'f':f}
            if j in (0,4,6):
                uv0 = archive['uv%d'%j].astype('f').reshape(-1,2)
                if len(uv0)!=len(v) or not np.isfinite(uv0).all():
                    raise ValueError('Malformed loom coordinates '+str(j))
                d['uv'] = uv0
            if j in (3,5):
                m = np.asarray(archive['mat%d'%j], dtype='i').ravel()
                if len(m)!=len(f) or np.min(m)<0 or np.max(m)>1:
                    raise ValueError('Malformed nested vane '+str(j))
                d['mat'] = m
            if j>=3:
                target = bind_helmet(archive['focus%d'%j].reshape(-1,3))
                if (len(target)!=len(v) or not np.isfinite(target).all() or
                        np.max(np.abs(target-v))>.039):
                    raise ValueError('Invalid aperture end stop '+str(j))
                d['focus'] = target
    if np.max(np.abs(parts[0]['v']-[0,0,1.66]))>.215:
        raise ValueError('Helmet control cage is not at rig scale')
    return parts


def cage(name, ids, pieces, materials):
    verts, polys, charts, indices, offsets = [], [], [], [], []
    n = 0
    for j in ids:
        d = pieces[j]
        verts.append(d['v'])
        polys.append(d['f']+n)
        if 'focus' in d:
            offsets.append((j,n,n+len(d['v'])))
        if 'uv' in d:
            charts.append(d['uv'])
        if 'mat' in d:
            indices.append(d['mat'])
        n += len(d['v'])
    v = np.concatenate(verts, axis=0)
    f = np.concatenate(polys, axis=0)
    me = bpy.data.meshes.new('R2 · '+name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(f),bool))
    for mat in materials:
        me.materials.append(mat)
    if indices:
        me.polygons.foreach_set('material_index', mem(np.concatenate(indices),'i'))
    if charts:
        loops = np.concatenate(charts, axis=0)[loop_index(me)]
        if ids==(0,):
            u = loops.reshape(-1,4,2)[:,:,0]
            u += (np.ptp(u,axis=1)[:,None]>.5)&(u<.25)
        uv(me,'Thread',loops)
    attrib(me,'sculpt_coords',v)
    return me, v, offsets


def preserve_contacts(old,parts):
    """Conform only the low-frequency envelope where the stunt skull has been gripped.
    Old and new meshes are sampled in *local* space. The implicit displacement travels
    with the rig; the new nose, brow, eyelids and all millimetre-scale relief survive.
    """
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    center = np.array([0.,-.044,1.661])
    old_v, new_v = points(old.data.vertices), parts[0]['v']
    old_mesh = BVHTree.FromPolygons(old_v.tolist(),[tuple(p.vertices) for p in old.data.polygons])
    new_mesh = BVHTree.FromPolygons(new_v.tolist(),parts[0]['f'].tolist())
    m,n = 41,76
    phi = np.linspace(-pi/2.,pi/2.,m)[:,None]
    theta = np.linspace(0.,2.*pi,n,endpoint=False)[None,:]
    rays = np.stack(np.broadcast_arrays(np.cos(phi)*np.sin(theta),-np.cos(phi)*np.cos(theta),
                                        np.sin(phi)),axis=-1)
    low = np.zeros((m,n),'f')
    origin = Vector(center.tolist())
    for j,d in enumerate(rays.reshape(-1,3)):
        direction = Vector(d.tolist())
        oa = old_mesh.ray_cast(origin,direction,.232)[3]
        nb = new_mesh.ray_cast(origin,direction,.232)[3]
        if oa is not None and nb is not None:
            low.flat[j] = oa-nb
    for _ in range(4):
        k = np.pad(low,((1,1),(0,0)),mode='edge')
        low = .466*low+.1335*(np.roll(low,1,axis=1)+np.roll(low,-1,axis=1)+k[:-2]+k[2:])
    if np.max(np.abs(low))>.05 or not np.isfinite(low).all():
        raise ValueError('Old skull envelope at incompatible scale')
    lo = np.clip(low,-.011,.015)
    lo[0,:] = lo[0,:].mean()
    lo[-1,:] = lo[-1,:].mean()
    def fit(p):
        direction = p-center
        direction /= np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),.002)
        x,y,z = direction.T
        v = (np.arcsin(np.clip(z,-1.,1.))/pi+.5)*(m-1)
        u = (np.arctan2(x,-y)/(2.*pi)%1.)*n
        i = np.clip(np.floor(v).astype('i'),0,m-2)
        j = np.floor(u).astype('i')%n
        r = (j+1)%n
        b = u-np.floor(u)
        a = v-i
        off = (1.-a)*((1.-b)*lo[i,j]+b*lo[i,r])+a*((1.-b)*lo[i+1,j]+b*lo[i+1,r])
        # Let the calibrated face read through; follow the original actor at either ear,
        # the high forehead, crown and occiput, where the larger hand meets the cowl.
        gain = .918+.082*ease(y,-.965,-.57)
        gain = np.maximum(gain,.985*ease(z,.19,.69))
        return (p+direction*(gain*off)[:,None]).astype('f')
    fresh = {k:d.copy() for k,d in parts.items()}
    for d in fresh.values():
        d['v'] = fit(d['v'])
        if 'focus' in d:
            d['focus'] = fit(d['focus'])
    return fresh, [round(float(q)*1000.,3) for q in np.percentile(lo,[2.,50.,98.])]


def graft(rig, objects, pieces, ctx, report):
    # Five existing actor objects retain parents, shot-specific visibility and action data.
    # Right and left stepped rails each have two separate graphite material assignments.
    ordered = [objects[tag] for tag in HERO]
    if not rig or not rig.data.bones.get('Head'):
        return 'No compatible Head joint'
    if any(o.data.shape_keys or o.data.animation_data for o in ordered):
        return 'Authored face morphs preserved'
    if any(not any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)
           or any(m.type not in {'ARMATURE','SUBSURF','SOLIDIFY','SMOOTH','WEIGHTED_NORMAL'}
                  for m in o.modifiers) for o in ordered):
        return 'Custom head stack preserved'
    if any(not o.material_slots or not o.material_slots[0].material or
           any(s.link!='DATA' for s in o.material_slots) for o in ordered):
        return 'Actor-specific material overrides preserved'
    if ctx['take']=='Pressure' and ctx.get('preserve_grip',True):
        pieces, stats = preserve_contacts(ordered[0],pieces)
        report['grip_envelope_mm_p02_p50_p98'] = stats
    original = [o.data for o in ordered]
    bindings = [o.material_slots[0].material for o in ordered]
    specs = [((0,),[bindings[0]]), ((1,2),[bindings[1]]),
             ((3,),bindings[2:4]), ((5,),bindings[2:4]), ((4,6),[bindings[4]])]
    built = [cage(o.name, ids, pieces, mats) for o,(ids,mats) in zip(ordered,specs)]
    added = []
    shutters = 0
    try:
        for idx, (o, (me, v, stops)) in enumerate(zip(ordered,built)):
            o.data = me
            group = o.vertex_groups.get('Head') or o.vertex_groups.new(name='Head')
            group.add(list(range(len(v))),1.,'REPLACE')
            if not any(m.type=='SUBSURF' for m in o.modifiers):
                smooth = o.modifiers.new('R2 · molded contours','SUBSURF')
                added.append((o,smooth))
                smooth.levels = 1
                smooth.render_levels = 1
                smooth.show_only_control_edges = True
            if idx>=2 and not any(m.type=='SOLIDIFY' for m in o.modifiers):
                shell = o.modifiers.new('R2 · sealed profile','SOLIDIFY')
                added.append((o,shell))
                shell.offset = -1.
                shell.thickness = .000392
            shutters += travel_keys(o,v,stops,pieces,ctx)
        for i, o in enumerate(ordered):
            o['R2 · part'] = ('Fitted cowl','Relief','R vane stack','L vane stack','Diffusers')[i]
    except Exception:
        for o, m in added:
            o.modifiers.remove(m)
        for o, me in zip(ordered,original):
            o.data = me
        for me, v, stops in built:
            if me.users==0:
                bpy.data.meshes.remove(me)
        raise
    report['shutters'] += shutters
    report['transplants'] += 1
    report['cage_vertices'] += sum(len(v) for me,v,stops in built)
    return ''


def transplant(meshes, ctx, report):
    rigs = {}
    for ob in meshes:
        tag = item(ob)
        if tag not in HERO:
            continue
        rig = skeleton(ob)
        if rig:
            rigs.setdefault(rig,{}).setdefault(tag,[]).append(ob)
    if not rigs or ctx.get(MISFIT,False):
        return
    path = Path(ctx['root'])/'studio'/'Mask'/'Source'/'construction.npz'
    if not path.is_file():
        report['warnings'].append('No constructed shell archive; retained classic silhouette')
        return
    pieces = None
    for rig, slots in rigs.items():
        try:
            if any(len(slots.get(tag,[]))!=1 for tag in HERO):
                report['preserved'].append(rig.name+': partial or duplicated face rig')
                continue
            if pieces is None:
                pieces = shell_parts(path)
            message = graft(rig,{tag:slots[tag][0] for tag in HERO},pieces,ctx,report)
            if message:
                report['preserved'].append(rig.name+': '+message)
        except Exception as exc:
            report['warnings'].append(rig.name+': helmet retained: '+repr(exc))




def face_anchors(me):
    starts = np.empty(len(me.polygons), 'i')
    me.polygons.foreach_get('loop_start', starts)
    return np.repeat(starts, np.diff(np.r_[starts, len(me.loops)]))


def cut_pieces(me,p,kind):
    """Analytical pattern drafting in unposed metres; one chart per anatomical panel.
    The 2D repeat belongs to the manufactured garment, not to its view. Adjacent loops
    on a wrap can use the next full turn, preventing UVs running through the limb.
    """
    vi = loop_index(me)
    x,y,z = p.T
    if kind=='lens':
        a = np.abs(x)
        r = (.865*a-.50*y)
        return np.column_stack([(r*.906+.423*z)*1090.,(z*.906-r*.423)*1080.])[vi]
    if kind=='insert':
        wf = me.attributes.get('Weft')
        if wf and wf.data_type=='FLOAT_VECTOR' and wf.domain=='POINT':
            yarn = np.empty((len(p),3),'f')
            wf.data.foreach_get('vector',yarn.ravel())
            x,y,z = yarn.T
        return np.column_stack([(x+.347*y-.23*z)*299.,(z-.38*y+.132*x)*231.])[vi]
    if kind=='glove':
        # In the cuff axis: warp runs to the fingertips, weft wraps the thumb pad.
        a = np.abs(x)
        across = .809*a+.588*z
        along = .588*a-.809*z
        return np.column_stack([(.934*y+.368*across)*318.,
                                (along-.177*y+.152*across)*190.])[vi]
    ref = face_anchors(me)
    if kind=='hood':
        phi = np.arctan2(x,-y-.041)
        u = phi[vi]/(2.*pi)
        u -= np.rint(u-u[ref])
        return np.column_stack([126.*u,z[vi]*99.])
    # Select by face, not by vertex: a boundary corner belongs to both charts.
    q = p.copy()
    q[:,0] = np.abs(x)
    t,ax,rad = arm_field(q)
    x0 = q[:,0]
    arm = ((t>.056)&(x0>.202)&(rad<.112)) | (x0>.266)
    leg = (z<.899)&~arm
    foot = (z<.108)&~arm
    # Keep the same handedness on the two panels even when tucked under an arm.
    theta = np.arctan2(x,-y+.004)/(2.*pi)
    t_axis = (x0-ax[:,0])*.761+(z-ax[:,2])*.649
    sleeve = np.arctan2(t_axis,-y)/(2.*pi)
    calf = np.interp(z,[.075,.463,.916],[.186,.157,.102])
    turn = np.arctan2(x0-calf,-y+np.interp(z,[.075,.463,.916],[0,-.022,0]))/(2.*pi)
    choose_arm,choose_leg,choose_foot = arm[vi[ref]],leg[vi[ref]],foot[vi[ref]]
    u = np.where(choose_arm,sleeve[vi],np.where(choose_leg,turn[vi],theta[vi]))
    u -= np.rint(u-u[ref])
    repeats = np.where(choose_arm,86.,np.where(choose_leg,98.,184.))
    across = u*repeats
    height = np.where(choose_arm,-t[vi],z[vi])*131.
    across = np.where(choose_foot,x[vi]*251.,across)
    height = np.where(choose_foot,(y[vi]-.31*z[vi])*136.,height)
    return np.column_stack([across+.082*height, height+.009*across])


def chart(ob,roles):
    me = ob.data
    p = points(me.vertices)
    attrib(me,BIND,p)
    if roles.intersection({'study_head','study_body','study_lens','veil'}):
        if me.uv_layers.get('Pattern') is None:
            raise ValueError('Missing manufactured Pattern coordinates')
        return 'Pattern', (1.,1.)
    if 'hood' in roles or 'lens' in roles:
        if me.uv_layers.get('Thread') is not None:
            return 'Thread', ((95.,117.) if 'lens' in roles else (126.,37.))
    for kind in ('body','red','inset','hood','lens','glove','insert'):
        if kind in roles:
            if kind=='glove' and not item(ob):
                kind='insert'
            uv(me,CLOTH_UV,cut_pieces(me,p,kind))
            return CLOTH_UV,(1.,1.)
    return '',(1.,1.)


class Nodes:
    """A small builder for plain, inspectable Blender nodes. No scripted shaders or drivers."""
    def __init__(self, tree):
        self.tree = tree
        self.columns = {}
        self.depth = {}
        self.created = []

    def node(self, name, title):
        n = self.tree.nodes.new(name if name.startswith('Node') else 'ShaderNode'+name)
        n.name = title
        n.label = title
        self.created.append(n)
        return n

    def put(self,n,port,value):
        slot = n.inputs[port]
        if hasattr(value,'is_output') and value.is_output:
            self.tree.links.new(value,slot)
        else:
            for old in list(slot.links):
                self.tree.links.remove(old)
            slot.default_value = value

    def scalar(self,op,a,b=None,title=None):
        node = self.node('Math',title or op.title())
        node.operation = op
        self.put(node,0,a)
        if b is not None:
            self.put(node,1,b)
        return node.outputs[0]

    def add(self,a,b):
        return self.scalar('ADD',a,b)

    def sub(self,a,b):
        return self.scalar('SUBTRACT',a,b)

    def mul(self,a,b):
        return self.scalar('MULTIPLY',a,b)

    def smooth(self,a,lo,hi,c=0.,d=1.,title='Soft knee'):
        n = self.node('MapRange',title)
        n.interpolation_type = 'SMOOTHSTEP'
        n.clamp = True
        for k,q in enumerate((a,lo,hi,c,d)):
            self.put(n,k,q)
        return n.outputs[0]

    def attr(self,name,port='Vector'):
        n = self.node('Attribute',name)
        n.attribute_name = name
        return n.outputs[port]

    def noise(self,co,scale,detail,title):
        n = self.node('TexNoise',title)
        n.noise_dimensions = '3D'
        self.put(n,'Vector',co)
        self.put(n,'Scale',scale)
        self.put(n,'Detail',detail)
        self.put(n,'Roughness',.63)
        return n.outputs['Fac']

    def mix(self,fac,a,b,title,mode='MIX'):
        n = self.node('MixRGB',title)
        n.blend_type = mode
        for k,q in enumerate((fac,a,b)):
            self.put(n,k,q)
        return n.outputs[0]

    def bump(self,bs,h,strength,distance):
        n = self.node('Bump','Emboss · microscopic height')
        self.put(n,'Strength',strength)
        self.put(n,'Distance',distance)
        self.put(n,'Height',h)
        self.put(bs,'Normal',n.outputs['Normal'])

    def uv(self,layer):
        n = self.node('UVMap','Sewn chart')
        n.uv_map = layer
        return n.outputs['UV']

    def finish(self,root,x=560,y=600,step=239):
        # Right-align by remaining distance to the output. Works for shared subgraphs.
        visit = [(root,0)]
        depth = {}
        while visit:
            n,d = visit.pop()
            if depth.get(n,-1)>=d or d>80:
                continue
            depth[n] = d
            for slot in n.inputs:
                for link in slot.links:
                    visit.append((link.from_node,d+1))
        row = {}
        for n,d in sorted(depth.items(),key=lambda pair:pair[1]):
            top = row.get(d,y)
            n.location = (x-step*d,top)
            n.width = min(211,max(157,n.width))
            if n.type=='BSDF_PRINCIPLED':
                h = 920
            elif n.type in ('TEX_NOISE','BUMP','MAP_RANGE','ATTRIBUTE','GROUP'):
                h = 360
            elif n.type in ('MATH','VECT_MATH'):
                n.hide = True
                h = 94
            else:
                h = 255
            row[d] = top-h


def relief_group(lens):
    name = 'R2 · punched diffuser' if lens else 'R2 · double bias jacquard'
    g = bpy.data.node_groups.get(name)
    if g and g.get(STAMP)==VERSION:
        return g
    g = bpy.data.node_groups.new(name,'ShaderNodeTree')
    g[STAMP] = VERSION
    g.interface.new_socket(name='Repeat',in_out='INPUT',socket_type='NodeSocketVector')
    g.interface.new_socket(name='Height',in_out='OUTPUT',socket_type='NodeSocketFloat')
    b = Nodes(g)
    inp = b.node('NodeGroupInput','Manufactured pitch')
    out = b.node('NodeGroupOutput','Embossing')
    split = b.node('SeparateXYZ','Courses / wales')
    b.put(split,0,inp.outputs[0])
    X,Y = split.outputs[0],split.outputs[1]

    def folded(s):
        return b.sub(b.scalar('FRACT',b.add(s,.5)),.5)
    def phase(v):
        return b.scalar('ABSOLUTE',folded(v))
    u,v = phase(X),phase(Y)
    if lens:
        a,c = b.mul(u,2.32),b.mul(v,2.75)
        r2 = b.add(b.mul(a,a), b.mul(c,c))
        r = b.scalar('SQRT',r2,title='Die radius')
        edge = b.smooth(r,.46,.75,.15,.89,'Punched edge')
        dr = b.mul(b.sub(r,.77),10.)
        lip = b.scalar('EXPONENT',b.mul(-1.,b.mul(dr,dr)),title='Pressed lip')
        signal = b.add(edge,b.mul(.1,lip))
    else:
        def rib(a,c):
            return b.scalar('MAXIMUM',a,b.add(b.mul(.5,a),b.mul(1.5,c)),'Paired knit')
        field = b.mul(2., b.scalar('MINIMUM',rib(u,v),rib(b.sub(.5,u),b.sub(.5,v))))
        base = b.smooth(field,.77,.98,.92,.53,'Recess between adjacent warps')
        s,t = folded(b.add(X,Y)),folded(b.sub(X,Y))
        notch = b.mul(.13,b.add(b.mul(s,s),b.mul(t,t)))
        p1 = b.mul(.035,b.scalar('COSINE',b.mul(s,12.*pi),title='Filament · forward'))
        p2 = b.mul(.033,b.scalar('COSINE',b.mul(t,14.*pi),title='Filament · reverse'))
        signal = b.add(b.sub(base,notch),b.add(p1,p2))
    b.put(out,0,signal)
    b.finish(out,400,700,193)
    return g


def relief(b,layer,pitch,lens):
    coords = b.uv(layer)
    if tuple(pitch)!=(1.,1.):
        p = b.node('VectorMath','Pitch · physical courses')
        p.operation = 'MULTIPLY'
        b.put(p,0,coords)
        b.put(p,1,(float(pitch[0]),float(pitch[1]),1.))
        coords = p.outputs[0]
    n = b.node('Group','Rolled optical die' if lens else 'Warp × weft')
    n.node_tree = relief_group(lens)
    b.put(n,0,coords)
    return n.outputs[0]




def wipe_disconnected(tree):
    keep = set()
    todo = [n for n in tree.nodes if n.type in {'OUTPUT_MATERIAL','OUTPUT_AOV'}]
    while todo:
        node = todo.pop()
        if node in keep:
            continue
        keep.add(node)
        for slot in node.inputs:
            todo.extend(link.from_node for link in slot.links)
    for n in list(tree.nodes):
        if n not in keep and n.type!='FRAME':
            tree.nodes.remove(n)


def study(old,kind,take):
    # Preserve the calibrated optics; re-drive only diaphragm material response.
    # The eye backing, cornea and true mirror remain actual 3-D surfaces in the scene.
    m = old.copy()
    m.name = 'R2 · '+old.name
    tree = m.node_tree
    b = Nodes(tree)
    ramp = tree.nodes.get('Substrate and ridge') or tree.nodes.get('Shaded relief')
    bump = tree.nodes.get('Woven relief') or tree.nodes.get('Emboss')
    lens = kind in ('study_lens','veil')
    pitch = tree.nodes.get('Pitch') or tree.nodes.get('Pattern pitch')
    if pitch is not None and pitch.type=='VECT_MATH':
        rate = tuple(pitch.inputs[1].default_value[:2])
    elif lens:
        rate = (1.,1.) if take=='Reflection' else (95.,117.) if take=='Mask' else (99.,124.)
    elif kind=='study_body':
        rate = (176.,53.)
    else:
        rate = {'Mask':(126.,37.),'Reflection':(182.,75.)}.get(take,(146.,58.))
    if not ramp or not bump or min(rate)<=0.:
        raise ValueError('Original physical ramp or emboss was not found: '+old.name)
    height = relief(b,'Pattern',rate,lens)
    b.put(ramp,'Fac',height)
    b.put(bump,'Height',height)
    if kind=='veil':
        # The wide physical shutter remains driven by its original eye-point object.
        # Perforations admit more light through the little holes than through the metal.
        veil = next((n for n in tree.nodes if n.type=='GROUP' and n.node_tree and
                     'Natural eye transmission' in n.node_tree.name),None)
        if veil:
            gate = veil.node_tree.copy()
            gate.name = 'R2 · natural aperture / eye point'
            veil.node_tree = gate
            mod = gate.nodes.get('Workshop transmission')
            if mod:
                gg = Nodes(gate)
                pore = relief(gg,'Pattern',rate,True)
                maximum = float(mod.inputs[1].default_value)
                amount = gg.smooth(pore,.21,.89,maximum*1.64,maximum*.827,
                                   'Perforation · ocular transmittance')
                gg.put(mod,1,amount)
                gg.finish(next(n for n in gate.nodes if n.type=='GROUP_OUTPUT'),940,721,238)
        else:
            raise ValueError('Eye transmission group absent; source material kept')
    # Remove the obsolete substitute tile branch, not any downstream light or control.
    wipe_disconnected(tree)
    b.finish(next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'))
    m[STAMP] = VERSION
    return m


def program(kind,take,layer,pitch,old):
    if kind in ('study_head','study_body','study_lens','veil'):
        return study(old,kind,take)
    names = {'body':'Structural knit','red':'Crimson','inset':'Compression',
             'hood':'Cowl','glove':'Glove','insert':'Insert · glove','piping':'Pewter web',
             'welt':'Panel welt','groove':'Elastomer','rail':'Nested vanes',
             'crest':'Chest insignia','back':'Dorsal insignia','lens':'Optical grille',
             'cartridge':'Anodised reservoir','mount':'Moulded receiver'}
    m = bpy.data.materials.new('R2 · S / '+names[kind])
    m.use_nodes = True
    m[STAMP] = VERSION
    tree = m.node_tree
    tree.nodes.clear()
    b = Nodes(tree)
    out = b.node('OutputMaterial','Material Output')
    bs = b.node('BsdfPrincipled','Principled BSDF')
    b.put(out,'Surface',bs.outputs[0])
    pos = b.attr(BIND)
    # Constant dye identity across edits. Dirt is physical, tied to a point on the costume.
    rubble = take in ('Aftershock','Pressure','Crush','Slab','End','Snarl')
    debris = take in ('Regency','Clap','Glance','Detect','Breach','Tether','Collision',
                      'Gravity','Collapse','Breakout','Strain','Rush')
    worn = 1. if rubble else .52 if debris else .18
    if kind in ('body','glove','insert','hood','red','inset'):
        knit = relief(b,layer,pitch,False)
        pile = b.noise(pos,36.,3.3,'Dye · fabric bundles')
        fleck = b.noise(pos,447.,2.2,'Sateen · spun strand')
        flaw = b.noise(pos,112.,3.9,'Contact · dry dust')
        tint = b.smooth(pile,.29,.713,.838,1.067,'Dye density')
        edge = b.smooth(knit,.511,.936,.659,1.033,'Interstitial shadows')
        strand = b.smooth(fleck,.224,.742,.945,1.037,'Twist · broken nap')
        oxblood = (.322,.0099,.0203,1.)
        indigo = (.0063,.0304,.0675,1.)
        if take in ('Regency','Glance','Clap','Detect'):
            oxblood = (.285,.0095,.0178,1.)
        if kind in ('hood','glove','insert'):
            oxblood = (.288,.0083,.0196,1.) if rubble else (.309,.0101,.0217,1.)
        if kind=='body':
            ink = b.smooth(b.attr('tone','Fac'),.467,.533,0.,1.,'Panel relief · red to navy')
            dye = b.mix(ink,indigo,oxblood,'Tailoring · main and inset')
        else:
            dye = indigo if kind=='inset' else oxblood
        base = b.mix(1.,dye,b.mul(tint,b.mul(edge,strand)),'Bound dye × knuckle relief','MULTIPLY')
        # Convex knuckles and brow pick up stone powder. Deep pigment still shows through.
        d = b.smooth(flaw,.443,.707,0.,.191*worn,'Chalk transfer')
        seams = b.smooth(pile,.38,.71,.12,1.,'Abraded high spots')
        abrasion = b.mul(d,seams)
        lod = b.smooth(flaw,.31,.649,1.-.265*worn,1.,'Ground-in dirt')
        base = b.mix(1.,base,lod,'Embedded grit','MULTIPLY')
        base = b.mix(abrasion,base,(.162,.121,.104,1.),'Mineral dust')
        b.put(bs,'Base Color',base)
        rough = b.smooth(pile,.29,.723,.496,.606,'Matte finish · wear')
        b.put(bs,'Roughness',b.add(rough,b.mul(.164,abrasion)))
        b.put(bs,'IOR',1.445)
        b.put(bs,'Specular IOR Level',.189 if kind=='hood' else .215)
        b.put(bs,'Sheen Weight',.041 if kind=='body' else .032)
        b.put(bs,'Sheen Roughness',.713)
        b.put(bs,'Coat Weight',.006)
        b.put(bs,'Coat Roughness',.47)
        # Suppress sub-pixel sparkle at long lens distances without changing silhouettes.
        height = b.add(knit,b.mul(fleck,.125))
        gain = b.smooth(b.node('CameraData','Weave · optical falloff').outputs['View Distance'],
                        1.05,5.35,.37,.106,'Micro-relief falloff')
        b.bump(bs,height,gain,.000172 if kind=='hood' else .000213)
        color = indigo if kind=='inset' or 'inset' in label(old.name) else oxblood
    elif kind=='lens':
        pore = relief(b,layer,pitch,True)
        # Thin convex diffusion polymer over a black microperforated return.
        dark = (.031,.074,.086,1.)
        color = (.411,.585,.639,1.) if not rubble else (.323,.488,.532,1.)
        if take in ('Regency','Clap','Glance','Detect'):
            color = (.343,.451,.495,1.)
        dist = b.node('CameraData','Perforation · optical falloff').outputs['View Distance']
        resolvable = b.smooth(dist,.86,4.5,1.,.294,'Diffraction limit')
        grille = b.add(.734,b.mul(b.sub(pore,.734),resolvable))
        gel = b.mix(grille,dark,color,'Light return · pearl')
        dust = b.noise(pos,197.,2.42,'Pitting · surface wear')
        soot = b.smooth(dust,.257,.728,1.-.156*worn,1.,'Pitting · shadow')
        gel = b.mix(1.,gel,soot,'Dielectric carrier','MULTIPLY')
        b.put(bs,'Base Color',gel)
        b.put(bs,'Roughness',b.smooth(grille,.18,.91,.466,.359,'Scuffed polymer'))
        b.put(bs,'Specular IOR Level',.204)
        b.put(bs,'Coat Weight',.086)
        b.put(bs,'Coat Roughness',.227)
        b.put(bs,'Metallic',.069)
        b.put(bs,'Emission Color',gel)
        intensity = .037 if take in ('Regency','Glance','Clap','Detect') else .111 if rubble else .129
        b.put(bs,'Emission Strength',intensity)
        b.bump(bs,pore,b.mul(.286,resolvable),.000071)
    else:
        # Linear die colors, roughness, metal, clearcoat, IOR specular.
        colors = {
            'rail':((.0093,.0161,.0237,1.),.341,.387,.107,.235),
            'groove':((.00184,.00368,.0068,1.),.551,.032,.011,.172),
            'piping':((.0125,.0149,.0208,1.),.424,.334,.029,.184),
            'welt':((.0056,.0083,.0135,1.),.484,.158,.041,.153),
            'crest':((.0064,.0117,.019,1.),.318,.543,.116,.29),
            'back':((.376,.0206,.0316,1.),.416,.168,.084,.216),
            'cartridge':((.195,.229,.25,1.),.349,.77,.038,.236),
            'mount':((.008,.012,.018,1.),.476,.119,.056,.197)}
        color,rough,metal,coat,spec = colors[kind]
        grain = b.noise(pos,1738. if kind=='rail' else 949.,2.4,'Tool marks · satin')
        scuff = b.noise(pos,153.,2.5,'Micro-abrasion')
        shading = b.smooth(grain,.254,.771,.754,1.163,'Metal flakes')
        base = b.mix(1.,color,shading,'Soft rolled edge','MULTIPLY')
        if kind!='groove':
            scuffed = b.smooth(scuff,.618,.783,0.,worn*.129,'Exposed primer')
            base = b.mix(scuffed,base,(.091,.084,.075,1.),'Worn corners')
        b.put(bs,'Base Color',base)
        b.put(bs,'Metallic',metal)
        b.put(bs,'Roughness',b.smooth(grain,.226,.788,rough+.068,rough-.038,'Brushed finish'))
        b.put(bs,'Coat Weight',coat)
        b.put(bs,'Coat Roughness',.26)
        b.put(bs,'Specular IOR Level',spec)
        b.bump(bs,grain,.192,.000064)
    m.diffuse_color = color
    if hasattr(m.cycles,'emission_sampling'):
        m.cycles.emission_sampling = 'NONE'
    b.finish(out)
    return m




def seam_delta(p,tag):
    # The stunt mesh came with round cord. Press each original six-sided section
    # against the garment while slightly widening its face. Skip the five-side toes.
    ret = np.zeros_like(p)
    n = len(p)//6
    if n<2 or not tag.startswith(('suit • raised','suit • fitted')):
        return ret
    section = p[:n*6].reshape(n,6,3)
    c = section.mean(axis=1)
    offsets = section-c[:,None,:]
    radius = np.linalg.norm(offsets,axis=2)
    valid = ((np.ptp(radius,axis=1)<.00014)&(radius.max(axis=1)<.00178)&
             (radius.min(axis=1)>.00072)&(c[:,2]>.101))
    # Infer the outward direction from the rest centre line, not nearby posed limbs.
    q = c.copy()
    q[:,0] = np.abs(q[:,0])
    x,y,z = q.T
    t,axis,r = arm_field(q)
    arm = (t>.049)&(x>.202)&(r<.139)
    leg = (z<.884)&~arm
    normal = np.column_stack((x*.614,y-.004,np.maximum(z-1.444,0.)*.45))
    normal[leg,0] = x[leg]-np.interp(z[leg],[.075,.463,.916],[.186,.157,.102])
    normal[leg,1] = y[leg]-np.interp(z[leg],[.075,.463,.916],[0.,-.022,0.])
    normal[arm] = q[arm]-axis[arm]
    normal[:,0] *= np.sign(c[:,0])
    # Each tube is curved; project normal into the plane of each section.
    along = np.cross(offsets[:,0],offsets[:,1])
    along /= np.maximum(1.e-10,np.linalg.norm(along,axis=1,keepdims=True))
    normal -= along*(normal*along).sum(axis=1,keepdims=True)
    normal /= np.maximum(.0001,np.linalg.norm(normal,axis=1,keepdims=True))
    lift = ((offsets*normal[:,None,:]).sum(axis=2))[:,:,None]
    d = offsets*.073-(.365*lift+.000227)*normal[:,None,:]
    d[~valid] = 0.
    ret[:n*6] = d.reshape(-1,3)
    return ret


def fingers(ob):
    # Four shallow compression bands across the individual phalanges. Use actual bone
    # positions; leave fingertip contacts, thumb opposition and custom insert rigs alone.
    rig = skeleton(ob)
    if not rig or ob.data.shape_keys:
        return False
    tag = item(ob)
    suffix = '.L' if tag.startswith('glove.l') else '.R'
    base = rig.data.bones.get('Hand'+suffix)
    if not base:
        return False
    p = points(ob.data.vertices)
    d = np.zeros_like(p)
    for digit in ('Index','Middle','Ring','Little'):
        for k in (1,2):
            joint = rig.data.bones.get(digit+'.0'+str(k)+suffix)
            if not joint:
                continue
            center = np.asarray(joint.tail_local,dtype='f')
            axis = center-np.asarray(joint.head_local,dtype='f')
            axis /= max(.001,float(np.linalg.norm(axis)))
            mask = np.flatnonzero(np.sum((p-center)**2,axis=1)<.00049)
            v = p[mask]-center
            a = (v*axis).sum(axis=1)
            cross = v-a[:,None]*axis
            r = np.linalg.norm(cross,axis=1)
            f = a+.142*v[:,1]-.196*v[:,0]
            rib = (.000285*gaussian(f-.0024,.00185)-.000389*gaussian(f+.00084,.00227)
                   +.000175*gaussian(f+.004,.0016))
            d[mask] += cross*(rib*ease(r,.0153,.0118)/np.maximum(r,.005))[:,None]
    if not np.isfinite(d).all() or np.max(abs(d))>.0016:
        return False
    if not np.any(d):
        return False
    ob.data.vertices.foreach_set('co',mem(p+d))
    if ob.data.attributes.get('sculpt_coords'):
        attrib(ob.data,'sculpt_coords',p+d)
    ob.data.update()
    return True


def apply(scene,ctx):
    """Patch the loaded local stage. No saves, frame changes, networking or context ops.
    To retain original hero shell geometry, build against the unmodified stage with
    ctx['classic_mask']=True. Each altered object is tagged independently for repeat calls.
    """
    take = str(ctx['take'])
    report = dict(version=VERSION,take=take,classic_mask=bool(ctx.get(MISFIT,False)),
                  matched=0,objects=0,vertices=0,tailored=0,hands=0,transplants=0,
                  shutters=0,cage_vertices=0,materials=0,roles={},charts={},
                  preserved=[],warnings=[],already_applied=0)
    meshes = []
    for ob in recursively_used(scene):
        if ob.get(STAMP)==VERSION:
            report['already_applied'] += 1
            continue
        if not any(slot.material and role(ob,slot.material,take) for slot in ob.material_slots):
            continue
        report['matched'] += 1
        if ob.library or ob.data.library or ob.mode!='OBJECT':
            report['preserved'].append(ob.name+': linked or non-object mode')
            continue
        meshes.append(ob)
    if not meshes:
        return report
    transplant(meshes,ctx,report)
    cache = {}
    for ob in meshes:
        try:
            jobs = []
            for j,s in enumerate(ob.material_slots):
                if s.material is None:
                    continue
                material = s.material
                kind = role(ob,material,take)
                if kind:
                    jobs.append((j,material,kind))
            if not jobs:
                continue
            tag = item(ob)
            if ob.data.users>1:
                ob.data = ob.data.copy()
            roles = {kind for _,_,kind in jobs}
            if ob.get(STAMP+'_cut')==VERSION:
                pass
            elif tag=='seamless athletic form' or tag.startswith(('suit • raised','suit • fitted',
                                                                  'crest •','embedded grit')):
                if tailor(ob,take):
                    report['tailored'] += 1
            elif tag.startswith(('glove.l','glove.r')) and take not in ('Aftershock','Pressure'):
                if fingers(ob):
                    report['hands'] += 1
            ob[STAMP+'_cut'] = VERSION
            layer,pitch = chart(ob,roles)
            patches = []
            for j,old,kind in jobs:
                key = (old.as_pointer(),kind,layer,pitch)
                if key not in cache:
                    material = program(kind,take,layer,pitch,old)
                    if any(n.type in {'TEX_IMAGE','TEX_ENVIRONMENT'} for n in material.node_tree.nodes):
                        raise ValueError('Retained an unexpected image node on '+old.name)
                    cache[key] = material
                patches.append((j,cache[key],kind))
            for j,mat,kind in patches:
                ob.material_slots[j].material = mat
                report['roles'][kind] = report['roles'].get(kind,0)+1
            if layer:
                report['charts'][layer] = report['charts'].get(layer,0)+1
            ob[STAMP] = VERSION
            ob.data.update()
            report['objects'] += 1
            report['vertices'] += len(ob.data.vertices)
        except Exception as exc:
            report['warnings'].append(ob.name+': '+repr(exc))
    report['materials'] = len(cache)
    print('[native spider]',take,'|',report['objects'],'objects,',report['transplants'],
          'new cowl(s),',report['shutters'],'shutters,',report['warnings'],flush=True)
    return report
