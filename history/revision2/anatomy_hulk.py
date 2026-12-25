"""H2 / live anatomy, Blender 4.5 LTS.

The only inputs are the native character meshes (rest space, in metres except
the large bust), the original animation channels and editorial timecode.
No plate, UV, camera coordinates, image datablock, texture bake, plug-in,
handler, script driver, or dependency on an evaluated pose. All paint
attributes and additional shapes can be edited independently after saving.
"""
import math
import re
from collections import Counter
import numpy as np
import bpy

STAMP = "H2_organic_12"
REST, COLOUR, SHEEN, RELIEF = ("H2 / rest m", "H2 / dermis", "H2 / oil", "H2 / relief")
K0 = "H2 / "
sin, cos = np.sin, np.cos


def sat(a):
    return np.clip(a, 0., 1.)


def gate(a, low, high):
    x = sat((a-low)/(high-low))
    return x*x*(3.-2.*x)


def g(x, width):
    return np.exp(-(x/width)**2)


def ellipse(x, y, u, v, r, h, slope=0.):
    return g(x-u, r)*g(y-v-slope*(x-u), h)


def col(n, c):
    return np.tile(np.asarray(c, 'f'), (n, 1))


def mix(c, w, t):
    a = sat(np.asarray(t))[..., None]
    return c*(1.-a)+np.asarray(w, 'f')*a


def mul(c, t):
    return c*np.asarray(t)[..., None]


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1).astype('f')


def curve(t, keys, values):
    return np.interp(t, keys, values).astype('f')


def smoothstep(t):
    return t*t*(3.-2.*t)


# Definition by physical role. Values are linear scene primaries, not display swatches.
PALETTE = dict(
    skin=(.078, .118, .064), face=(.080, .117, .066), palm=(.093, .121, .067),
    vein=(.055, .095, .064), pale=(.174, .173, .097), nail=(.165, .157, .088),
    mouth=(.0060, .0028, .0032), fold=(.027, .029, .014),
    lip=(.094, .068, .040), tear=(.104, .060, .045), enamel=(.221, .208, .158),
    sclera=(.184, .166, .137), iris=(.044, .075, .042), pupil=(.00085, .0013, .0011),
    lash=(.0080, .0070, .0060), scruff=(.014, .015, .010),
    root=(.0060, .0085, .0115), lock=(.013, .017, .020), ash=(.034, .039, .042),
)
SKIN = {'skin', 'face', 'palm', 'vein', 'lip', 'fold'}
HAIR = {'lash', 'scruff', 'root', 'lock', 'ash'}
WET = {'iris', 'pupil', 'sclera', 'tear', 'mouth', 'enamel'}
_OCULAR = {'iris', 'pupil', 'sclera'}


def _input(node, key, value):
    p = node.inputs.get(key)
    if p is not None:
        p.default_value = value


def material(role, portrait=False):
    """Construct a new surface from scratch. No changes to shared source materials."""
    m = bpy.data.materials.new('H2   /   '+role.title()+'   •   live tissue')
    m[STAMP] = role
    if portrait:
        m[PRIME] = True
        m.name = 'H2.1   /   '+role.title()+'   •   close range'
    m.diffuse_color = (*PALETTE[role], 1.)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    def node(t, name, x, y):
        a = nt.nodes.new('ShaderNode'+t)
        a.location = (x, y)
        a.label = name
        return a
    def link(source, target, key):
        if isinstance(source, (float, int)):
            target.inputs[key].default_value = source
        else:
            nt.links.new(source, target.inputs[key])
    def attr(n, x, y, output='Fac'):
        a = node('Attribute', n, x, y)
        a.attribute_name = n
        return a.outputs[output]
    def noise(coords, freq, detail, roughness, label, x, y):
        a = node('TexNoise', label, x, y)
        a.noise_dimensions = '3D'
        link(coords, a, 'Vector')
        _input(a, 'Scale', freq)
        _input(a, 'Detail', detail)
        _input(a, 'Roughness', roughness)
        return a.outputs['Fac']
    def math2(a, b, mode, x, y, title=''):
        q = node('Math', title or mode.title(), x, y)
        q.operation = mode
        link(a, q, 0); link(b, q, 1)
        return q.outputs[0]
    def ma(a, b, c, x, y, title):
        q = node('Math', title, x, y)
        q.operation = 'MULTIPLY_ADD'
        link(a, q, 0); link(b, q, 1); link(c, q, 2)
        return q.outputs[0]
    def ramp(value, stops, x, y, title):
        a = node('ValToRGB', title, x, y)
        r = a.color_ramp
        r.interpolation = 'EASE'
        r.elements[0].position = stops[0][0]
        r.elements[-1].position = stops[-1][0]
        for i, (point, rgb) in enumerate(stops):
            elem = r.elements[0] if not i else r.elements[-1] if i==len(stops)-1 else r.elements.new(point)
            elem.color = (*rgb, 1.)
        link(value, a, 0)
        return a.outputs['Color']
    def multiply(base, mask, strength, x, y, title):
        n = node('MixRGB', title, x, y)
        n.blend_type = 'MULTIPLY'
        link(strength, n, 0); link(base, n, 1); link(mask, n, 2)
        return n.outputs[0]
    sh = node('BsdfPrincipled', 'Contact and surface', 590, 520)
    out = node('OutputMaterial', 'Cycles / physical', 960, 520)
    link(sh.outputs[0], out, 'Surface')
    c = attr(COLOUR, -1200, 800, 'Color')
    rest = attr(REST, -1580, 250, 'Vector')
    oil = attr(SHEEN, -1100, -150)
    if portrait and role in {'face','skin'}:
        # Three normal lobes. Separate broad undulations, torn grain/pore
        # walls and individual clear beads; don't sand all three down into
        # a single frequency lost in the farm's reduced-size proofs.
        beard = attr(WHISKERS,-2200,-550)
        salt = attr(SALT,-2200,-1100)
        thin = attr(THIN,-2200,-1500)
        rest.node.location = (-2620,460)
        oil.node.location = (-2180,-170)
        c.node.location = (-2120,1290)
        complexity = attr(RELIEF,-1170,-1319)
        def pit(coords, hz, title, x, y):
            q = node('TexVoronoi',title,x,y)
            q.voronoi_dimensions = '3D'
            q.feature = 'F1'
            link(coords,q,'Vector')
            _input(q,'Scale',hz); _input(q,'Randomness',.993)
            return q.outputs['Distance']
        def scale(coords,vec,x,y,title):
            q = node('VectorMath',title,x,y)
            q.operation = 'MULTIPLY'
            link(coords,q,0)
            q.inputs[1].default_value = vec
            return q.outputs[0]
        def product(a,b,x,y,title=''):
            return math2(a,b,'MULTIPLY',x,y,title)
        def sat_ma(a,b,c,x,y,title):
            val = ma(a,b,c,x,y,title)
            val.node.use_clamp = True
            return val
        def offset(a,b,x,y,title):
            return math2(a,b,'ADD',x,y,title)
        broad = noise(rest,19.7,3.2,.61,'Warm blood / cool mineral • 51 mm',-2250,991)
        flake = noise(rest,76.,3.1,.616,'Dermal plaques • 13 mm',-2250,653)
        grain = noise(rest,231.,2.4,.648,'Scuff and stipple • 4.3 mm',-2250,318)
        bloom = noise(rest,1480.,1.77,.615,'Loose cells • 670 μm',-2260,-1916)
        pock = pit(rest,541.,'Pores • variable rims',-2230,-2326)
        fibres = scale(rest,(1.071,.989,.621),-2510,-2853,'Follicle axis • laid bristles')
        teardrop = pit(fibres,487.,'Beard • blue root shadow',-2220,-2830)
        beads = pit(rest,173.,'Damp flecks • broken film',-2220,-3330)
        hue = ramp(broad,[(.199,(.516,.652,.698)),(.388,(.784,.819,.923)),
                          (.511,(.986,.982,.936)),(.624,(1.25,1.138,1.012)),
                          (.791,(1.239,1.268,1.13))],-1810,1216,'Malar flush / olive tissue')
        c = multiply(c,hue,.897,-1510,1269,'Capillary undertone')
        detail = ma(flake,1.064,.479,-1760,818,'Broad olive mottling')
        c = multiply(c,detail,.95,-1240,1174,'Translucent islands')
        c = multiply(c,ma(grain,1.057,.467,-1740,513,'Broken patches'),.87,-969,1118,'Surface colour breakup')
        c = multiply(c,ma(bloom,.661,.671,-1738,-1892,'Powder'),.68,-709,1058,'Dry skin')
        # Hair is a volume mesh plus shorter root shadows between those hairs.
        roots = ramp(teardrop,[(.066,(1.,)*3),(.131,(.821,)*3),(.249,(.0,)*3)],
                     -1770,-2677,'Follicle and cut root')
        stubble = product(roots,beard,-1373,-2489,'Moustache / jaw')
        c = multiply(c,ma(stubble,-.757,1.,-552,822,'Shadow under clipped shaft'),1.,-293,1058,'Subsurface scruff')
        grain_polish = ma(grain,-.28,.629,-1689,-116,'Rough / worn')
        rough = ma(oil,-.243,grain_polish,-1458,-118,'Sweat absorbed')
        damp = sat_ma(flake,2.781,-.896,-1707,-815,'Broken wet regions')
        zones = product(damp,salt,-1499,-969,'Condensation zones')
        angle = ramp(beads,[(.016,(1.,)*3),(.052,(.876,)*3),(.119,(.38,)*3),(.184,(.0,)*3)],
                     -1731,-3233,'Rounded bead • point glints')
        film = product(zones,angle,-1329,-3179,'Local bead height')
        # Specular energy is controlled by wetness, never by an emission node.
        wet = sat_ma(film,1.18,ma(oil,.226,.028,-1211,-195,'Sweat veil'),-963,-208,'Vary coat depth')
        lip = ma(thin,.119,wet,-748,-192,'Lip and water line')
        base_rough = ma(film,-.114,rough,-916,75,'Clear islands')
        link(ma(bloom,.131,offset(base_rough,-.046,-501,123,'Base'),-244,178,'Grain breaks reflection'),sh,'Roughness')
        link(lip,sh,'Coat Weight')
        gloss = ma(grain,-.14,.273,-719,-495,'Dust on film')
        link(ma(film,-.139,gloss,-452,-474,'Damp glint'),sh,'Coat Roughness')
        _input(sh,'Coat IOR',1.376)
        _input(sh,'IOR',1.414)
        _input(sh,'Specular IOR Level',.417)
        _input(sh,'Subsurface Weight',.047 if role=='face' else .038)
        _input(sh,'Subsurface Radius',(1.,.637,.336))
        _input(sh,'Subsurface Scale',.00166)
        coarse = ma(flake,.984,product(grain,.571,-1267,-628,'Small elevations'),-1000,-700,'Scar and coarse grain')
        coarse_bump = node('Bump','01 / Soft skin, millimetre scale',-613,-772)
        link(complexity,coarse_bump,'Strength')
        _input(coarse_bump,'Distance',.00148)
        link(coarse,coarse_bump,'Height')
        divot = ramp(pock,[(.024,(.035,)*3),(.109,(.197,)*3),(.216,(.618,)*3),
                            (.293,(.537,)*3),(.394,(.504,)*3)],-1763,-2290,'Sunken pit • raised collar')
        wall = ma(bloom,.827,divot,-1351,-2112,'Irregular pore walls')
        wall = ma(stubble,.336,wall,-1059,-1955,'Cut whiskers')
        micro = node('Bump','02 / Folded grain • pores',-265,-1036)
        link(complexity,micro,'Strength')
        _input(micro,'Distance',.000541)
        link(wall,micro,'Height')
        link(coarse_bump.outputs[0],micro,'Normal')
        drop = node('Bump','03 / Wet meniscus',88,-1267)
        _input(drop,'Strength',.671)
        _input(drop,'Distance',.000662)
        link(film,drop,'Height')
        link(micro.outputs[0],drop,'Normal')
        link(micro.outputs[0],sh,'Normal')
        link(drop.outputs[0],sh,'Coat Normal')
    elif role in SKIN:
        # Spatial wavelengths in object rest metres; offset the tiny pores
        # below the broad sebum lobe instead of adding uniform white noise.
        bands = noise(rest, 31., 3.7, .62, 'Blood supply • 32 mm', -1250, 470)
        fine = noise(rest, 164., 2.3, .61, 'Oil breaks • 6 mm', -1250, 125)
        pigment = ramp(bands, [
            (.19, (.53, .61, .68)), (.405, (.845, .86, .94)),
            (.522, (1.01, 1.008, .992)), (.68, (1.17, 1.075, .95)),
            (.78, (1.19, 1.21, 1.025))], -890, 700, 'Warm / cool blood islands')
        c = multiply(c, pigment, .78, -535, 755, 'Translucent chroma breakup')
        micro = ma(fine, .58, .716, -855, 355, 'Small pigment')
        c = multiply(c, micro, .88, -282, 686, 'Follicular variation')
        rough = ma(oil, -.19, .545, -688, -105, 'Sebum distribution')
        rough = ma(fine, -.21, math2(rough, .115, 'ADD', -436, -75),
                   -165, 145, 'Broken dry edges')
        link(rough, sh, 'Roughness')
        link(ma(oil, .129, .013, -130, -126, 'Oily patches'), sh, 'Coat Weight')
        _input(sh, 'Coat Roughness', .205 if role=='lip' else .245)
        _input(sh, 'Coat IOR', 1.385)
        _input(sh, 'IOR', 1.424)
        _input(sh, 'Specular IOR Level', .361)
        _input(sh, 'Subsurface Weight', .048 if role in {'lip', 'face'} else .026)
        _input(sh, 'Subsurface Scale', .0021 if role!='face' else .00152)
        _input(sh, 'Subsurface Radius', (1., .57, .31))
        q = node('TexVoronoi', 'Follicle wells • irregular', -1250, -473)
        q.voronoi_dimensions = '3D'
        q.feature = 'F1'
        link(rest, q, 'Vector')
        _input(q, 'Scale', 824. if role in {'face', 'lip'} else 618.)
        _input(q, 'Randomness', .939)
        holes = ramp(q.outputs['Distance'], [
            (.018, (.04,)*3), (.108, (.133,)*3), (.216, (.553,)*3),
            (.29, (.62,)*3), (.46, (.523,)*3)], -900, -491, 'Pit / raised collar')
        grains = noise(rest, 1641., 1.9, .648, 'Stratum • fine grain', -1250, -875)
        h = ma(grains, .744, holes, -587, -547, 'Grain + follicle')
        h = ma(fine, .491, h, -354, -512, 'Sweat film')
        amplitude = attr(RELIEF, -522, -898)
        bump = node('Bump', 'Epidermis • submillimetre', 67, -510)
        link(amplitude, bump, 'Strength')
        _input(bump, 'Distance', .00036 if role in {'face', 'lip'} else .00053)
        link(h, bump, 'Height')
        link(bump.outputs[0], sh, 'Normal')
        link(bump.outputs[0], sh, 'Coat Normal')
    elif role in HAIR:
        fiber = noise(rest, 395., 1.4, .535, 'Melanin breakup', -940, 346)
        mult = ma(fiber, .884, .57, -648, 473, 'Shaft streaks')
        c = multiply(c, mult, .82, -350, 630, 'Groom variation')
        link(ma(fiber, .174, .342 if role!='root' else .458, -314, 206, 'Cuticle'), sh, 'Roughness')
        _input(sh, 'Specular IOR Level', .246)
        _input(sh, 'Sheen Weight', .048)
        _input(sh, 'Sheen Roughness', .523)
        _input(sh, 'Sheen Tint', (.166, .189, .201, 1.))
    elif role in WET:
        enamel = role=='enamel'
        _input(sh, 'Roughness', .291 if enamel else .134 if role!='mouth' else .448)
        _input(sh, 'Specular IOR Level', .314 if enamel else .425)
        _input(sh, 'Coat Weight', .092 if enamel else .41 if role!='mouth' else .026)
        _input(sh, 'Coat Roughness', .176 if enamel else .072)
        _input(sh, 'Coat IOR', 1.375)
        _input(sh, 'IOR', 1.457 if enamel else 1.382)
        if enamel or role=='sclera':
            _input(sh, 'Subsurface Weight', .072 if enamel else .043)
            _input(sh, 'Subsurface Scale', .00081)
            fiber = noise(rest, 443. if enamel else 773., 2., .504, 'Dentine / sclera', -914, 235)
            c = multiply(c, ma(fiber, .357, .82, -616, 297, 'Translucent variation'), .86, -342, 644, 'Fine colour')
            b = node('Bump', 'Damp micro texture', -116, 198)
            _input(b, 'Strength', .141 if enamel else .064)
            _input(b, 'Distance', .000135)
            link(fiber, b, 'Height')
            link(b.outputs[0], sh, 'Normal')
    else:
        # Nail beds.
        n = noise(rest, 442., 2.2, .602, 'Keratin crystal', -914, 234)
        c = multiply(c, ma(n, .492, .756, -618, 318, 'Nail grain'), .872, -331, 636, 'Keratin breakup')
        link(ma(oil, -.137, .443, -192, 161, 'Keratin gloss'), sh, 'Roughness')
        _input(sh, 'Coat Weight', .145)
        _input(sh, 'Coat Roughness', .231)
        _input(sh, 'Subsurface Weight', .05)
        _input(sh, 'Subsurface Scale', .0014)
        b = node('Bump', 'Dry ridges', -338, -130)
        _input(b, 'Distance', .00023); _input(b, 'Strength', .251)
        link(n, b, 'Height'); link(b.outputs[0], sh, 'Normal')
    link(c, sh, 'Base Color')
    return m


# Animation envelopes. Existing sculpt channels are untouched. The compact
# action-cues on the large bust use the original one-based editorial clock.
# Main-body corrective contractions are tied to the loaded brow action if
# present; the interpolated rest/effort rhythm is a fallback, not joint motion.
def _keys_for(kb, needle, a, b):
    try:
        action = kb.animation_data.action
        f = next(f for f in action.fcurves if needle in f.data_path and f.data_path.endswith('.value'))
        vals = [(a, f.evaluate(a)), (b, f.evaluate(b))]
        vals.extend((int(round(p.co.x)), float(p.co.y)) for p in f.keyframe_points if a < p.co.x < b)
        return sorted({int(t):float(sat(v)) for t, v in vals}.items())
    except (AttributeError, StopIteration, RuntimeError, TypeError):
        return []


CUES = {
    'Snarl': [(3132,.80), (3137,.94), (3142,.68), (3149,.86), (3154,.78),
              (3162,.985), (3169,.932), (3176,.568), (3181,.63), (3187,.484)],
    'Resolve': [(3269,.85), (3276,.96), (3282,.74), (3289,.651), (3295,.562),
                (3308,.43), (3316,.595), (3319,.66), (3324,.512), (3331,.278),
                (3338,.351), (3347,.24)],
    'Crush': [(2747,.434), (2751,.52), (2756,.68), (2761,.58), (2765,.79),
              (2772,.925), (2777,.875), (2786,.945), (2794,.68), (2805,.589)],
    'End': [(3348,.37), (3399,.41), (3406,.53), (3415,.356), (3421,.40),
            (3432,.19), (3443,.32), (3453,.158)]
}


class Motion:
    def __init__(self, ctx, head):
        self.a, self.b = int(ctx['start']), int(ctx['end'])
        self.take = str(ctx['take'])
        self.channels = {}
        a, b = self.a, self.b
        def pulse(length, phase):
            frames = sorted({a,b,*range(a+3, b, 5)})
            return [(f, float(.491+.283*math.sin(f*math.tau/length+phase)+.127*math.sin(f*.283+phase))) for f in frames]
        self.channels['breathe'] = pulse(56., 1.360)
        self.channels['brace'] = pulse(31., .773)
        self.channels['effort'] = pulse(32., 1.016)
        self.channels['sniff'] = pulse(32., .721)
        if head is not None:
            tr = _keys_for(head.data.shape_keys, 'tension', a, b)
            if tr:
                self.channels['brace'] = [(t, float(sat(.173+.771*v+.044*math.sin(.566*t)))) for t,v in tr]
        tr = CUES.get(self.take)
        if tr and tr[0][0] <= b and tr[-1][0] >= a:
            pts = sorted({a, b, *(t for t,v in tr if a<t<b)})
            t, v = list(zip(*tr))
            self.channels['effort'] = [(f, float(np.interp(f, t, v))) for f in pts]
            self.channels['sniff'] = [(f, float(sat(.84*np.interp(f-1.65,t,v)+.084*math.sin(f*.391)+.082))) for f in pts]


class Paint:
    """Per-mesh material fields and non-destructive relative correctives."""
    def __init__(self, o, family, label, role, v):
        self.o, self.family, self.label, self.role = o, family, label, role
        self.v = v
        self.n = len(v)
        self.rest = v*(.20 if family=='bust' else 1.)
        self.c = col(self.n, PALETTE[role])
        self.oil = .432
        self.relief = .321
        self.keys = []
        self.prime = False
        self.whisk, self.salt, self.thin = 0.,.17,0.

    def key(self, name, d, channel=None, cap=.016):
        if d.shape != self.v.shape or not np.isfinite(d).all():
            raise ValueError('invalid corrective '+name)
        peak = float(np.linalg.norm(d,axis=1).max())
        if peak < .000005:
            return
        if peak > cap:
            d = d*(cap/peak)
        self.keys.append((K0+name, d, channel))

    def transfer(self):
        me = self.o.data
        def send(name, kind, prop, arr):
            a = me.attributes.get(name)
            if a is None:
                a = me.attributes.new(name, kind, 'POINT')
            if a.domain!='POINT' or a.data_type!=kind or len(a.data)!=self.n:
                raise ValueError('attribute collision: '+name)
            buf = np.ascontiguousarray(arr, dtype='f').ravel()
            if not np.isfinite(buf).all():
                raise ValueError('nonfinite field: '+name)
            a.data.foreach_set(prop, buf)
        send(REST, 'FLOAT_VECTOR', 'vector', self.rest)
        send(COLOUR, 'FLOAT_COLOR', 'color', np.column_stack((np.clip(self.c, .0002, .52), np.ones(self.n, 'f'))))
        if self.role in SKIN or self.role in {'nail','pale'}:
            send(SHEEN, 'FLOAT', 'value', np.broadcast_to(sat(self.oil), (self.n,)))
            if self.role in SKIN:
                send(RELIEF, 'FLOAT', 'value', np.broadcast_to(np.clip(self.relief,.05,.69),(self.n,)))
        if self.prime and self.role in {'skin','face'}:
            for name, arr in ((WHISKERS,self.whisk),(SALT,self.salt),(THIN,self.thin)):
                send(name,'FLOAT','value',np.broadcast_to(sat(arr),(self.n,)))
        me.update()

    def sculpt(self, motion, stats):
        if not self.keys:
            return
        o, me = self.o, self.o.data
        if me.shape_keys is not None and (not me.shape_keys.use_relative or me.shape_keys.library):
            stats['unsupported_keys'].append(o.name)
            return
        active = o.active_shape_key_index
        try:
            if me.shape_keys is None:
                o.shape_key_add(name='Basis', from_mix=False)
            for name, d, ch in self.keys:
                kb = me.shape_keys
                if kb.key_blocks.get(name) is not None:
                    continue
                k = o.shape_key_add(name=name, from_mix=False)
                k.relative_key = kb.reference_key
                k.data.foreach_set('co', np.ascontiguousarray(self.v+d, dtype='f').ravel())
                if ch:
                    points = motion.channels[ch]
                    for frame, val in points:
                        k.value = val
                        k.keyframe_insert(data_path='value', frame=frame, group='H2   /   Facial effort & respiration')
                    k.value = float(np.interp(motion.a, *zip(*points)))
                    stats['motion_keys'] += len(points)
                else:
                    k.value = 1.
                stats['correctives'][name] += 1
        finally:
            o.active_shape_key_index = active


def _mottle(p):
    x, y, z = p.rest.T
    # Broad, irregularly varying zones. Hand-authored analytic fields only.
    a = sin(19.*x+24.*z+1.38*sin(y*41.+x*31.))
    b = sin(42.*y+18.*z+1.48*sin(38.*x-z*33.))
    c = sin(99.*z-104.*y+123.*x+1.8*cos(x*65.+z*113.))
    return .46*a+.35*b+.19*c


def _live_body(p):
    # Coordinates of the metric A-rest; this field also deforms the little
    # superficial vascular mesh so its roots stay below the skin.
    x, y, z = p.v.T
    a, s = np.abs(x), np.sign(x)
    front, back = gate(y,-.075,-.206), gate(y,.084,.197)
    def E(u,v,r,h,slope=0.):
        return ellipse(a,z,u,v,r,h,slope)
    n = _mottle(p)
    chest = E(.223,2.088,.217,.171,.096)
    # Distinct clavicular head and sternocostal insertion, upper/lower margin.
    sternum = E(.0,2.105,.024,.143)
    claw = E(.247,2.224,.179,.015,.134)
    costal = E(.212,1.935,.163,.014,.090)
    preaxillary = E(.379,2.117,.041,.132,1.83)
    groove = E(.226,2.179,.145,.014,.191)
    stria = np.zeros_like(x)
    for j, slope in enumerate((.085,.171,.256,.393,.514)):
        h = 2.090-.035*j+.003*sin(33.*x+j*1.79)
        crease = (z-h)-(a-.159)*slope
        stria += g(a-.232,.164)*(.00107*g(crease,.013)-.00104*g(crease+.013,.011))
    abs_relief = np.zeros_like(x)
    ab_line = np.zeros_like(x)
    along = .0041*sin(z*15.)+.0016
    for j,(height,width) in enumerate(((1.883,.129),(1.768,.121),(1.658,.116),(1.554,.107))):
        h = height+s*.0036+.0065*sin(j*1.319)
        fold = E(width,h-.052,width*.86,.014,.136-.07*j)
        ab_line += fold
        abs_relief += (.0046-.00066*j)*E(width,h,width*.735,.047,.104)-.00294*fold
    linea = g(x-along,.014)*g(z-1.774,.205)
    oblique = np.zeros_like(x)
    serratus = np.zeros_like(x)
    for j in range(3):
        center = .326-.023*j
        h = 1.941-.081*j
        oblique += E(center,h,.068,.031,-.461)
        serratus += E(center,h-.036,.065,.014,-.492)
    # Tendon fans. Confine the neck work below the head's intersection.
    tendon = E(.079,2.326,.046,.042,2.022)
    suprasternal = E(.009,2.239,.045,.042)
    throat = E(.0,2.347,.027,.039)
    front_mm = (4.17*claw-4.8*sternum-4.4*groove-5.14*costal-3.2*preaxillary
                +4.94*E(.222,1.975,.148,.04,.135)-3.35*chest
                +5.8*E(.078,2.074,.063,.114,.295)+4.14*E(.287,2.126,.146,.063,.216)
                -3.18*linea+3.73*oblique-3.78*serratus+4.2*tendon-6.*suprasternal+3.6*throat)
    advance = front*(.001*front_mm+abs_relief+stria)
    # Actual back planes: trapezius chord, lower scapular border, spinal groove.
    trap = E(.239,2.271,.216,.061,-.364)
    rhomboid = E(.155,2.102,.137,.046,.463)
    scapula = E(.265,2.152,.146,.108,.216)
    border = E(.252,2.017,.092,.021,.438)
    lat = E(.286,1.887,.133,.163,1.03)
    erectors = E(.055,1.931,.047,.301,.942)
    spine = E(0.,2.057,.017,.265)
    back_form = (5.56*trap+3.6*rhomboid+4.87*scapula-5.34*border+5.04*lat+3.78*erectors
                 -4.66*spine-3.86*E(.196,2.222,.152,.028,-.353))
    back_form += .85*sin(z*132.+a*64.+.86*cos(z*62.))*trap
    dorsal = back*.001*back_form
    # Right and left upper arms in local biceps / outer head axes. Axial
    # gates vanish at the elbow and wrist, and never touch the rigid hand.
    u = .7547096*(a-.456)-.656059*(z-2.226)
    r = .656059*(a-.456)+.7547096*(z-2.226)
    v = -y-.020
    radius = np.maximum(np.hypot(v,r), .052)
    theta = np.arctan2(r,v)
    cuff = gate(a,.352,.523)*gate(u,.548,.472)
    biceps = g(u-.302,.151)*gate(v,.015,.133)
    triceps = g(u-.328,.166)*gate(v,.015,-.119)
    delt = g(u-.074,.142)*gate(r,-.064,.118)
    cleft = g(u-.180-.057*cos(2.*theta+.447),.021)*gate(u,.053,.168)
    fibers = (.76*sin(14.*theta-4.64*u-.29*s)+.48*sin(22.*theta+9.*u))*delt
    b_sulcus = g(r-.102+.175*(u-.323),.022)*gate(v,.04,.148)*g(u-.302,.142)
    dr = .001*cuff*(5.24*delt+5.32*biceps+3.61*triceps-4.17*cleft+fibers-3.56*b_sulcus)
    # Radial extensors; split at the distal insertion rather than ballooning the elbow.
    u2 = .642788*(a-.87109)-.766044*(z-1.86517)
    r2 = .766044*(a-.87109)+.642788*(z-1.86517)
    radius2 = np.maximum(.049,np.hypot(v,r2))
    theta2 = np.arctan2(r2,v)
    fore = gate(u2,.016,.098)*gate(u2,.431,.326)*gate(a,.739,.871)
    t2 = theta2-.84*u2
    tendon2 = .5*cos(7.*t2)+.41*cos(11.*t2+.69*s)+.09*sin(19.*theta2)
    dr2 = fore*(.00316*tendon2+.00319*g(t2-.8,.59)*g(u2-.165,.112))
    # Shin and kneecap relief; leave the garment boundary and shoe/floor untouched.
    tibia = g(a-(.207+.009*sin(z*6.1)),.017)*g(z-.394,.181)*gate(y,-.032,-.090)
    patella = E(.194,.675,.056,.076)*gate(y,-.059,-.125)
    dx = s*(.656059*r/radius*dr+.766044*r2/radius2*dr2)
    dy = dorsal-advance-v/radius*dr-v/radius2*dr2-.0027*tibia-.00326*patella
    dz = .7547096*r/radius*dr+.642788*r2/radius2*dr2-.00178*front*chest
    p.key('01   chest • scapula • arm insertions', xyz(dx,dy,dz), cap=.013)
    # Breathe through the ribs rather than scaling or translating the character.
    expand = E(.204,1.979,.234,.234)
    p.key('02   rib cage / inspiration', xyz(.00214*s*expand*gate(a,.125,.295),
           -.00668*front*expand+.00255*back*expand,.00259*front*chest+.00101*back*scapula),
           'breathe', .0082)
    charge = .00318*cuff*(biceps+.54*delt)
    p.key('03   isometric effort', xyz(.656059*s*charge*r/radius,
          -charge*v/radius-.00265*front*(tendon+.52*chest)+.00272*back*trap,
          .7547096*charge*r/radius+.00131*front*claw), 'brace', .0068)
    shade = (front*(.22*sternum+.17*costal+.089*groove+.153*serratus+.14*ab_line+.17*linea
                  +.12*suprasternal)+back*(.226*spine+.115*border)+.123*cuff*cleft)
    wash = front*(.293*claw+.23*chest+.117*throat)+.17*back*trap+.263*cuff*delt
    earthen = .26*g(z-.69,.122)+.275*g(z-.088,.144)+.27*g(u-.544,.095)*gate(a,.786,.847)
    c = mix(p.c,(.108,.108,.051),.37*earthen+.117*sat(n*1.3))
    c = mix(c,(.055,.088,.057),.32*gate(y,.112,.266)+.19*sat(-n))
    p.c = mul(c,1.-shade+.045*n+.061*wash-.198*gate(z,.31,.061))
    p.oil = .314+.113*n+.353*wash+.136*g(z-2.11,.194)+.141*fore
    p.relief = .315+.043*n+.073*fore+.069*g(z-2.32,.165)
    if p.role=='vein':
        # Collapse the thin, fully circular wires into the dermis. Keep the
        # subcutaneous path; don't move the skinning weights or exposed ends.
        if p.n%300==0:
            ring = p.v.reshape(-1,6,3)
            cent = ring.mean(axis=1,keepdims=True)
            radius = np.linalg.norm(ring-cent,axis=2)
            if float(radius.max()) < .0091:
                p.key('04   subcutaneous vessel depth', (-(ring-cent)*.236).reshape(-1,3), cap=.002)
        p.c = mix(p.c,(.069,.106,.062),.57)
        p.oil = .43+.07*n


def _live_face(p):
    """Coherent rest surface, also applied to lashes, folds, lids, beard and lip mesh."""
    x,y,z = p.v.T
    a,s = np.abs(x),np.sign(x)
    front = gate(y,-.122,-.222)
    def E(u,v,r,h,slope=0.):
        return ellipse(a,z,u,v,r,h,slope)
    n = _mottle(p)
    lid_axis = 2.592+(a-.068)*.151
    opening = g((a-.068),.041)*g(z-lid_axis,.014)
    orbital = E(.065,2.591,.053,.021,.145)
    brow = E(.054,2.628,.058,.024,.291)
    high = E(.094,2.640,.041,.021,.106)
    brow_cut = E(.081,2.653,.054,.0047,.085)
    median = g(x-.0018*sin((z-2.628)*78.),.0046)*g(z-2.655,.027)
    frown = E(.019,2.661,.0068,.031,.849)
    furrow = np.zeros_like(x)
    for i in range(3):
        arch = 2.677+i*.013+.0074*(x/.079)**2+.00146*sin(x*97.+i*1.87)
        furrow += g(z-arch,.0023+.00034*i)*g(x-.009*sin(i*4.2),.074-.007*i)
    crescent = 2.560-.0082*cos((a-.062)*64.)+.104*(a-.063)
    trough = g(z-crescent,.0038)*g(a-.062,.035)
    infra = g(z-crescent-.010,.0122)*g(a-.066,.041)
    crow = E(.118,2.580,.022,.00255,-.442)+.77*E(.120,2.591,.021,.0025,.22)
    crow += .41*E(.128,2.598,.018,.00208,.331)
    # Nose socket to commissure.
    f = curve(z,[2.443,2.461,2.484,2.503,2.526,2.534,2.55],[.096,.089,.086,.079,.059,.042,.037])
    groove = g(a-f,.0042)*g(z-2.492,.052)
    roll = g(a-f-.012,.0127)*g(z-2.503,.043)
    zygoma = E(.107,2.549,.042,.028,.352)
    buccal = E(.114,2.498,.035,.031,.762)
    angle = E(.117,2.45,.032,.033,.247)
    nose = E(.0,2.548,.031,.022)
    radix = E(.0,2.593,.018,.036)
    ala = E(.038,2.543,.018,.015,.21)
    nostril = E(.026,2.529,.011,.0065,.016)
    philtrum = E(.0,2.495,.0067,.022)
    chin = E(.047,2.402,.057,.027,.142)
    cleft = E(.0,2.407,.008,.018)
    mouth = 2.459-.0125*(x/.081)**2+.001*sin(x*95.)
    gap = .0118*np.maximum(0.,1.-(x/.081)**2)**.73+.0009
    lipline = (g(z-mouth-gap,.0066)+g(z-mouth+gap,.0079))*gate(a,.089,.068)
    upper = E(.036,2.477,.038,.012,-.273)
    lower = E(.023,2.435,.046,.009,-.056)
    lipshadow = E(.017,2.426,.045,.0061)
    corner = E(.081,2.448,.017,.012,.081)
    # A low narrow medial brow, higher outer arch, squared jaw at the angle,
    # sharper cheek apex and recessed soft buccal triangle.
    dx = s*(.00257*angle-.00361*buccal+.00206*zygoma+.00152*ala-.00096*brow)
    dx += .00076*radix-.00138*nose
    relief = (5.61*brow+3.81*high-2.31*brow_cut-1.44*median+1.98*frown-.86*furrow
              +1.22*infra-1.41*trough-.658*crow+3.48*zygoma-4.69*buccal
              +1.54*angle-1.27*groove+2.41*roll+2.91*radix+1.17*ala-.793*nose
              -1.59*philtrum+1.41*upper+2.14*lower-1.65*lipshadow-1.53*cleft
              +3.11*chin-.87*corner)
    dz = -.00175*brow-.00122*ala+.00127*zygoma-.00149*chin+.00108*corner*s
    lock = front*(1.-.969*opening)
    p.key('11   scowl planes / cheek and chin', mul(xyz(dx,-.001*relief,dz),lock),cap=.0081)
    # Tension additional to existing brow and jaw animation. Don't move the
    # eye aperture or edges of the tooth bed as the old rig closes the lips.
    strain_x = s*(-.00123*brow+.00111*ala+.00216*angle-.00083*roll)
    strain_y = -.00173*brow+.00102*median-.00112*infra-.00109*roll+.00067*crow+.00074*groove
    strain_z = -.00139*brow+.00089*infra+.00112*ala+.00143*roll+.00057*angle
    p.key('12   corrugator / clenched jaw',mul(xyz(strain_x,strain_y,strain_z),lock),
          'brace', cap=.0043)
    if p.role in _OCULAR or p.label=='limbus':
        _eye(p, a-.0685+s*.0036, z-2.5915, .0091, a-.068, z-lid_axis, .036)
        return
    if p.role in HAIR:
        _groom(p)
        return
    if p.role=='enamel':
        _teeth(p)
        return
    if p.role=='mouth':
        p.c = mul(p.c,.67+.51*g(a,.058))
        return
    if p.role=='lip':
        line = (z-mouth)
        c = mix(p.c,(.124,.089,.055),gate(line,.0,-.009))
        p.c = mul(c,(.80+.214*g(a,.057))*(.946+.063*sin(x*787.+z*90.)+.029*sin(x*1058.-z*307.)))
        p.relief = .234
        p.oil = .787+.105*g(line+.011,.006)
        return
    if p.role=='fold':
        p.c = mix(p.c,(.0069,.0071,.0045),.924*nostril+.28*groove)
        p.oil = .231
        return
    beard = gate(z,2.498,2.404)*gate(y,-.089,-.191)+.58*g(a-.132,.027)*g(z-2.494,.073)
    paint = front*(.354*groove+.133*trough+.114*crow+.315*median+.167*furrow
                  +.084*brow_cut+.263*lipshadow+.356*corner+.672*nostril+.165*philtrum+.155*cleft)
    c = mix(p.c,(.045,.057,.031),front*(.465*orbital+.273*infra))
    c = mix(c,(.105,.093,.046),front*(.48*nose+.462*ala+.265*zygoma+.37*roll)+.41*gate(a,.144,.176))
    c = mix(c,(.049,.073,.044),.703*sat(beard)+.167*buccal)
    c = mix(c,(.080,.062,.036),.58*front*lipline)
    p.c = mul(c,(1.-sat(paint)*.923)*(.964+.064*n+.085*zygoma*front))
    p.oil = .378+.084*n+front*(.282*nose+.219*radix+.23*zygoma+.155*brow+.167*infra+.18*upper)
    p.relief = .367+.06*n+.12*beard+.052*front*zygoma-.087*orbital


def _eye(p, dx, dy, rad, lateral, height, extent):
    """Each sphere or patch gets its own centre, including the off-axis pupils."""
    t = np.arctan2(dy,dx)
    r = np.hypot(dx,dy)/rad
    if p.label=='limbus':
        p.c[:] = (.0041,.0065,.0038)
    elif p.role=='iris':
        # Crypt-like sublobes in a warm central starburst surrounded by a
        # muted grey-green limbus. Values live in the iris mesh, so gaze rolls
        # and lids can be posed without lag in the pigment.
        fine = sin(37.*t+5.43*r+.515*sin(11.*t+.86))*sin(13.*t+2.45*r)
        coarse = .44*sin(19.*t+1.72*r-1.4)+.43*cos(28.*t-2.15*r)+.13*sin(9.*t)
        collarette = .587+.030*sin(t*14.+.4)+.012*sin(t*21.)
        h = g(r-collarette,.077)
        c = mix(p.c,(.137,.102,.041),.604*h+.534*gate(r,.665,.401))
        c = mix(c,(.079,.117,.074),.46*g(r-.743,.155))
        c = mul(c,1.+.278*coarse+.234*fine-.185*g(r-collarette-.076,.029))
        c = mix(c,(.0061,.0107,.0079),.89*gate(r,.805,.996))
        p.c = mix(c,(.0085,.0092,.0067),.81*gate(r,.535,.426))
    elif p.role=='sclera':
        u, w = (lateral/extent), (height/extent)
        corner = gate(abs(u),.364,.952)
        limbus = g(np.hypot(dx,dy)/rad-1.01,.237)
        vessel = np.zeros_like(u)
        for i,(cy,slope,amp) in enumerate([(-.107,.211,.91),(.043,-.142,.88),(-.217,.119,.66),(.127,.218,.83)]):
            line = cy+slope*(abs(u)-.627)+.014*sin(28.*u+2.26*i)+.011*sin(43.*u-1.639*i)
            vessel += g(w-line,.0131)*gate(abs(u),.285,.82)*amp
        c = mix(p.c,(.179,.078,.056),.391*corner+.361*vessel)
        # Leave a warm ivory central triangle. The corners recede into the lids.
        p.c = mul(c,(.947-.454*corner-.232*limbus-.123*gate(w,.052,.269)))
    elif p.role=='pupil':
        p.c = mul(p.c,.91+.31*gate(r,.29,.445))


def _teeth(p):
    # Taper central enamel towards the umber of the roots, softly break up
    # the incisal edge. Preserve the articulation and seal of the two arches.
    whole = p.family=='live'
    groups = 16 if whole else 1
    if p.n%groups:
        return
    v = p.v.reshape(groups,-1,3)
    x,y,z = [v[...,i] for i in range(3)]
    center = x.mean(axis=1, keepdims=True)
    width = np.maximum(1.e-6,np.ptp(x,axis=1,keepdims=True))
    u = (x-center)/width
    h = np.maximum(1.e-5,np.ptp(z,axis=1,keepdims=True))
    t = (z-z.min(axis=1,keepdims=True))/h
    if whole:
        bottom = np.arange(groups)[:,None]%2==0
        distance = np.abs(center)/.060
        typ = np.arange(groups)[:,None]*2.273
        unit = 1.
    else:
        bottom = p.label=='lower'
        distance = np.abs(center-.016)/.416
        typ = center*64.371
        unit = 5.
    cut = np.where(bottom,t,1.-t)
    salt = (.52*sin(typ+1.5)+.48*cos(3.56*typ))
    root = gate(cut,.727,.095)
    bark = g(cut-.882,.134)
    edge = gate(cut,.855,.991)
    shade = (1.-.58*sat(distance)**1.64)*(.867+.117*salt)*(.825+.169*sat(1.-abs(u)*2.))
    shade = shade*np.where(bottom,1.,.762 if not whole else 1.)
    c = mix(col(p.n,(.221,.215,.174)),(.139,.112,.067),.795*root.ravel())
    c = mix(c,(.219,.214,.197),.346*edge.ravel())
    p.c = mul(c,(shade*(1.+.077*bark+.035*sin(27.*u+1.3*typ))).ravel())
    # Small asymmetric wear on each incisor. No additional whole-jaw motion.
    chip = g(u-(.134+.192*sin(typ*4.)),.105)*(.49+.43*cos(typ*.914))
    notch = gate(cut,.826,.996)*(.52*chip+.24*smoothstep(sat(abs(u)*2.))+.119*salt)
    dz = np.where(bottom,-1.,1.)*unit*.00063*notch
    dy = unit*.000109*sin(u*22.+typ)*g(cut-.689,.393)
    p.key('21   incisal bevels / enamel wear',xyz(dy*0.,dy,dz).reshape(-1,3),cap=.00061*unit)


def _groom(p):
    """Break up solid ribbons by varying colour, profile and cuticle width."""
    n = _mottle(p)
    p.c = mul(p.c, 1.+.228*n)
    if p.family=='live':
        defs = {'curl':(9,6,.889), 'grey':(9,6,.84), 'wisp':(9,4,.692), 'brow':(7,5,.851)}
    elif p.family=='bust':
        defs = {'main':(9,6,.958), 'veils':(8,4,.94), 'forelocks':(12,5,.886),
                'silvers':(7,3,.819), 'flyaway':(7,3,.897)}
    else:
        defs = {'locks':(9,5,.906), 'veils':(9,5,.962), 'frost':(9,5,.851)}
    if p.label not in defs:
        return
    steps, sides, shrink = defs[p.label]
    if p.n%(steps*sides):
        return
    q = p.v.reshape(-1,steps,sides,3)
    # Guard against a different release of an asset carrying non-tube topology.
    axis = q.mean(axis=2,keepdims=True)
    rad = q-axis
    metric = .20 if p.family=='bust' else 1.
    if (np.max(np.linalg.norm(rad,axis=3))*metric > .018 or
        np.max(np.linalg.norm(np.diff(axis,axis=1),axis=3))*metric > .075):
        return
    i = np.arange(len(q), dtype='f')[:,None,None]
    t = np.linspace(0.,1.,steps,dtype='f')[None,:,None]
    k = np.arange(sides,dtype='f')[None,None,:]
    seed = sin(i*97.353+12.722)*.59+cos(i*14.32+.11)*.41
    scale = (.876+.227*seed+.132*t+.136*sin(k*2.67+1.78*seed+t*1.9)+.089*sin(57.*i+4.1*t))
    if p.role=='ash':
        scale = scale*(1.016+.344*seed)
    p.c = mul(p.c,scale.ravel())
    adjust = shrink-1.+.063*seed+.032*cos(k*math.tau/sides*2.+t+seed)
    d = rad*adjust[...,None]
    p.key('22   tapered fibres • cuticle breakup',d.reshape(-1,3),cap=.0027/metric)


def _fine_hairs(source, p, mats, stats):
    """Add tapered 3-sided skinned wisps. Reuse head binding, channels and
    view-layer membership; never add armature objects or edit their actions."""
    if p.family!='live' or p.label!='curl' or p.n%54 or p.n>66000:
        return
    if not any(m.type=='ARMATURE' and m.object for m in source.modifiers):
        return
    if len(source.vertex_groups)!=1 or source.vertex_groups[0].name!='Head':
        return
    if not source.users_collection or any(c.library for c in source.users_collection):
        return
    strands = p.v.reshape(-1,9,6,3)
    if len(strands)<64 or len(strands)>1000:
        return
    center = strands.mean(axis=2)
    ax = strands[:,:,0]-center
    ay = (strands[:,:,1]-strands[:,:,5])*.57735027
    if max(float(np.linalg.norm(ax,axis=2).max()),float(np.linalg.norm(ay,axis=2).max()))>.0171:
        return
    rng = np.random.default_rng(243844)
    def norm(x):
        return x/np.maximum(1.e-10,np.linalg.norm(x,axis=-1,keepdims=True))
    bundle = []
    for count in range(4):
        w = np.linspace(0.,1.,9)[None,:,None]
        jitter = rng.uniform(-1.,1.,(len(ax),1,1))
        angle = math.tau*(count+.50+jitter*.4)/4+.41*w+.36*sin(6.111*w+6.75*jitter)
        outward = ax*cos(angle)+ay*sin(angle)
        reach = gate(w,.0,.29)*(.98+.175*jitter)+.18
        path = center + outward*reach
        # Anchor roots into the solid bed and split tips in a loose fan.
        path += w**2.71*(norm(outward)*(.0031+.0032*jitter)+norm(ax)*.0047*jitter)
        direction = norm(np.gradient(path,axis=1))
        width = norm(np.cross(direction,norm(outward)))
        height = np.cross(direction,width)
        arc = np.arange(3)*math.tau/3.
        radius = (.000248+.000079*jitter)*(1.-.889*w**1.417)
        sweep = cos(arc)[None,None,:,None]*width[:,:,None,:]+sin(arc)[None,None,:,None]*height[:,:,None,:]
        bundle.append(path[:,:,None,:]+radius[:,:,None,:]*sweep)
    vertices = np.concatenate(bundle).astype('f')
    count = len(vertices)
    verts = vertices.reshape(-1,3)
    # Closed angular cross sections, tiny open terminal bevels.
    ids = np.arange(len(verts),dtype='i').reshape(count,9,3)
    nxt = np.roll(ids,-1,axis=2)
    quads = np.stack([ids[:,:-1],nxt[:,:-1],nxt[:,1:],ids[:,1:]],axis=-1).reshape(-1,4)
    me = bpy.data.meshes.new('H2   /   Secondary flyaways • four guides per curl')
    child = None
    try:
        me.vertices.add(len(verts))
        me.vertices.foreach_set('co',verts.ravel())
        me.loops.add(quads.size)
        me.loops.foreach_set('vertex_index',np.ascontiguousarray(quads,dtype='i').ravel())
        me.polygons.add(len(quads))
        me.polygons.foreach_set('loop_start',np.arange(len(quads),dtype='i')*4)
        me.polygons.foreach_set('use_smooth',np.ones(len(quads),dtype=bool))
        me.update(calc_edges=True)
        child = source.copy()
        child.name = 'H2   /   Groom • follow-through fibres'
        child.data = me
        # Vertex group definitions may be on the mesh in this Blender release.
        head = child.vertex_groups.get('Head') or child.vertex_groups.new(name='Head')
        head.add(list(range(len(verts))),1.,'REPLACE')
        if 'lock' not in mats:
            mats['lock'] = material('lock')
        me.materials.append(mats['lock'])
        pigment = Paint(child,'live','detail','lock',verts)
        value = rng.uniform(.636,1.812,(count,1,1))*(.864+.25*np.linspace(0.,1.,9)[None,:,None])
        value = np.broadcast_to(value,(count,9,3)).ravel()
        pigment.c = mul(pigment.c,value)
        pigment.transfer()
        child[STAMP] = 'fibres'
        me[STAMP] = 'fibres'
        for c in source.users_collection:
            c.objects.link(child)
        stats['new_fibres'] += int(count)
        stats['new_vertices'] += int(len(verts))
    except Exception:
        if child is not None:
            bpy.data.objects.remove(child,do_unlink=True)
        if not me.users:
            bpy.data.meshes.remove(me)
        raise


def _anatomical(p):
    # Inverse of the portrait mesh's modelling transform. U and H describe
    # transverse/vertical intervals, D is anterior. All three are substantial:
    # the back, inner mouth and inside of the orbits must not pick up face detail.
    x,y,z = p.v.T
    return 466.+250.*x, 155.-250.*z, 195.-250.*y


def _volume(dx,h,depth):
    return xyz(dx,-depth,-h)*.004



# H2.1 / close-portrait unit only. The action double, reflective bust and
# pressure inserts use the lighter base shaders and their unmodified shapes.
PRIME = 'H2_1_portrait'
WHISKERS = 'H2 / beard roots'
SALT = 'H2 / condensation'
THIN = 'H2 / mobile skin'


def _smooth_curve(x, keys, values):
    """Cubic lower/upper anatomical guide with continuous first derivative."""
    xx, yy = np.asarray(keys,'f'), np.asarray(values,'f')
    slopes = np.diff(yy)/np.diff(xx)
    k = np.zeros(len(xx),'f')
    k[0],k[-1] = slopes[0],slopes[-1]
    a,b = slopes[:-1],slopes[1:]
    good = a*b>0.
    k[1:-1][good] = 2.*a[good]*b[good]/(a[good]+b[good])
    i = np.clip(np.searchsorted(xx,x)-1,0,len(xx)-2)
    w = xx[i+1]-xx[i]
    u = sat((x-xx[i])/w)
    return (1.-u)**2*((1.+2.*u)*yy[i]+w*u*k[i])+u*u*((3.-2.*u)*yy[i+1]+w*(u-1.)*k[i+1])


def _field(x,h,d,scale,seed):
    """Continuous 3-D value field in the physical tissue, independent of vertex order."""
    rng = np.random.default_rng(seed)
    lattice = rng.uniform(-1.,1.,(49,49,49)).astype('f')
    t = xyz(.788*x+.563*h-.243*d,-.488*x+.815*h+.316*d,
            .384*x-.131*h+.914*d)/scale
    cell = np.floor(t).astype('i')
    u = smoothstep(t-cell)
    i,j,k = (cell%49).T
    v,w,a = u.T
    i1,j1,k1 = (i+1)%49,(j+1)%49,(k+1)%49
    def plane(z):
        return (1.-w)*((1.-v)*lattice[i,j,z]+v*lattice[i1,j,z])+w*((1.-v)*lattice[i,j1,z]+v*lattice[i1,j1,z])
    return ((1.-a)*plane(k)+a*plane(k1)).astype('f')


def _portrait_masses(x,h,d):
    """Re-loft the deepest scored parts of the bust without remeshing.
    D is depth in the original three-dimensional modelling chart. All the
    supported fine hair meshes receive these same corrective fields."""
    def E(u,v,r,k,s=0.):
        return ellipse(x,h,u,v,r,k,s)
    large = _field(x,h,d,24.7,218)
    grain = _field(x,h,d,7.39,710)
    grit = _field(x,h,d,3.845,444)
    # Recover the underlying fat plane under the five thin sculpted grooves.
    # The old ridges are part of the mesh, not a displacement texture.
    rails = np.zeros_like(x)
    for xx,hh,amp,w in [
        ([430,443,456,460,465],[4,50,91,114,139],4.9,2.9),
        ([450,469,481,482,475],[7,56,95,118,142],7.7,2.9),
        ([476,494,500,493,480],[9,60,95,120,147],8.3,4.1),
        ([521,516,518,522,536],[6,75,110,132,147],6.7,3.6),
        ([555,542,545,554],[2,71,116,150],5.3,2.75),
        ([586,568,563,567],[10,68,105,141],3.8,2.9)]:
        rel = x-_smooth_curve(h,hh,xx)+1.39*sin(h/14.+amp)+.42*sin(h/4.9+w)
        rails += amp*(-.70*g(rel,w*1.09)+.52*g(rel+6.5,7.9))*g(h-89.,57.)
    # Different volumes of the two corrugators under compression. One chief
    # crease rotates into the nasal bridge and a shallow secondary breaks away.
    right = _smooth_curve(h,[-31,18,52,82,105,127,145],[451,467,486,493,488,478,462])
    left = _smooth_curve(h,[-41,12,43,86,112,126,144],[565,544,531,524,526,532,547])
    off = .68*grain+1.34*large+.48*sin(h*.124)
    R,L = x-right+off,x-left-.81*off
    pinch = g(h-88.,45.)*gate(h,142.,120.)
    frown = g(R,4.7+1.36*g(h-63.,19.))*pinch
    frown += .56*g(L,5.3)*g(h-77.,44.)
    pad = .97*g(R+14.,13.1)*g(h-84.,47.)+.73*g(L-15.,18.2)*g(h-83.,54.)
    branch = g(R+33.-.24*(h-68.),3.46)*g(h-61.,32.)+.69*g(L-36.+.43*(h-49.),3.8)*g(h-52.,33.)
    cross = np.zeros_like(x)
    for i in range(3):
        ridge = 146.-8.11*i+.0027*(x-505.)**2+1.34*sin(x*.124+i*.951)+.76*grain
        cross += (.89-.14*i)*g(h-ridge,2.21)*g(x-497.+6.*i,37.-3.*i)
    bossR = E(432,109,61,27,.27)
    bossL = E(571,120,53,29,.061)
    outer = E(641,109,41,32,.264)+.68*E(325,89,54,34,-.139)
    bridge = E(505,156,33,55,-.16)
    soft = (-.947*rails+6.1*pad-5.8*frown-1.71*branch-1.72*cross+
            5.83*bossR+4.38*bossL+4.57*outer+2.26*bridge+3.07*E(513,68,45,46,-.51))
    tension = 3.56*pad-3.24*frown-.75*branch-.741*cross+1.32*bossR+1.17*bossL
    dx = .037*(497.-x)*pad+.023*(498.-x)*g(h-86.,53.)*g(x-499.,61.)
    dh = 1.45*bossR+1.51*bossL+.461*pad
    # Recover much of the over-scored diagonal furrow. Keep it short,
    # tucked underneath the cheek. The far side is visibly more compressed.
    fold = np.zeros_like(x)
    for j,(xx,hh,side) in enumerate([
        ([479,445,421,391,354,316,296,293],[150,173,188,218,255,302,348,378],-1.),
        ([527,546,564,584,605,614,619,620],[169,188,216,260,295,326,365,389],1.)]):
        knot = _smooth_curve(h,hh,xx)
        q = (x-knot)*side
        a = gate(h,147.+12*j,207.)*gate(h,376.,289.)
        raw = (-8.5*g(q,6.4 if not j else 5.1)+8.1*g(q-19.,17. if not j else 13.)
               +8.5*g(q+18.,18. if not j else 15.)-2.9*g(q-44.,6.)*g(h-241.,55.))
        q1 = q+2.3*large+1.17*grain+2.81*sin(h*.041+j*2.4)
        trench = g(q1+1.42,7.6-j*.97)*g(h-249.-j*9.,64.)
        fold += trench
        fulcrum = g(q1-23.,25.-4.*j)*g(h-229.,53.)
        soft += (-.628*raw*a-2.7*trench+4.7*fulcrum-1.16*g(q1-34.,4.1)*g(h-249.,42.))
        dh -= 1.64*fulcrum
    cheek = E(327,221,71,53,-.267)+.86*E(634,234,46,52,.312)
    muzzle = E(437,316,98,64,-.172)+.611*E(543,309,54,62,.253)
    # The commissures pull in opposite directions; one cheek retains more
    # fat at the base of the smile fold. Reduce the straight philtral canal.
    soft += (4.41*E(620,249,49,51,.28)+1.93*E(335,224,66,54,-.305)
             -2.64*E(572,297,23,62,.381)+2.77*E(405,318,54,51,-.433)
             +4.14*g(x-489.+.16*(h-282.),9.1)*g(h-300.,46.)
             -1.01*g(x-481.+.118*(h-276.)+1.48*large,6.4)*g(h-331.,23.))
    dx += -1.44*E(430,333,63,58)+1.58*E(555,319,48,51)+2.97*E(615,240,47,43)
    dh += -1.49*E(425,354,69,21,.262)+1.86*E(541,352,39,32,-.449)
    # Round alar pad and a pear-shaped vestibule tapering into a deep recess.
    # First lift the solid-looking, slit-like old opening. Then form an
    # asymmetric bowl with a separate alar rim, columella and tip break.
    old = 20.*E(454,233,18,5.9,.38)+14.*E(542,238,10,4.9,-.32)
    nare = np.zeros_like(x)
    rim = np.zeros_like(x)
    for j,(u,v,r,k,tilt) in enumerate([(454.5,234.,20.6,8.24,.29),(541.,238.,13.06,6.9,-.318)]):
        q = (x-u)/r
        b = h-v-(x-u)*tilt-1.78*q*q
        t = b/(k*(1.-.13*np.tanh(q*(1.-j*2.))))
        rr = q*q+t*t
        hole = np.exp(-.865*rr**1.29)
        rim_j = g(np.sqrt(rr)-1.165,.314)*gate(t,.71,-.41)
        rim += rim_j
        nare += hole
        soft -= (24.7 if not j else 18.9)*hole
        soft += (3.3 if not j else 2.71)*rim_j
    soft += .914*old+4.74*E(441,215,21,22,-.24)+3.77*E(551,220,14,19,.321)
    soft += 4.23*E(500,222,33,27,.2)+2.9*E(486,241,17,13,.018)-2.61*E(514,195,17,6,.161)
    dx += -2.28*E(446,227,33,21)+1.74*E(545,229,27,23)-1.64*E(501,222,41,27,.27)
    dh += 2.76*E(495,230,39,27,-.163)-1.66*E(548,228,21,17,.186)
    # Orbicularis compression and layered lower lid. Stop before the rim.
    tear, pouch = np.zeros_like(x), np.zeros_like(x)
    for j,(cx,cy,wide,sign) in enumerate([(388.,149.6,52.,-1.),(581.3,168.3,47.,1.)]):
        q = x-cx
        b = h-cy+.00253*q*q-.054*q-.632*grain
        w = g(q,wide*.873)
        line = g(b-17.6,2.57)*w
        roll = g(b-11.2,7.9)*w
        tear += line+.731*g(b-5.6,1.95)*w
        pouch += roll
        soft += 2.09*roll-.968*line+1.126*g(b-25.1,7.44)*g(q+11.,29.)
        dh -= .78*roll
        for k in range(3):
            path = (h-cy-6.-4.9*k-(.07+.139*k)*sign*(q-sign*wide)
                    -.83*grain-1.11*sin(.119*q+k))
            soft -= .746*g(path,1.47)*g(q-sign*(wide+11.),24.)
    skin_grain = (.897*large+.513*grain+.248*grit)
    soft += skin_grain*sat(.81*cheek+.611*muzzle+.584*pad+.539*bridge+.399*outer+.28)
    return (dx,dh,soft,tension,nare,rim,frown,fold,cheek,muzzle,pouch,tear,
            large,grain,grit,bossL,bossR,outer)


def _infra(p, x,h,d,top,bottom,span,front,lower,upper,scruff,orbital,chin,button,wing,bridge,br,side,features):
    _,_,_,_,nare,rim,frown,fold,cheek,muzzle,pouch,tear,large,grain,grit,bossL,bossR,outer = features
    def E(u,v,r,k,s=0.):
        return ellipse(x,h,u,v,r,k,s)
    # Vary both melanin and capillary warmth, most visible on the hot side.
    central = E(500,201,58,49,-.078)
    flushed = E(612,233,46,63,.336)+.627*E(338,224,54,56,-.301)
    bruise = E(554,181,32,16,-.273)+.66*E(350,166,41,22,.18)
    bow = E(414,114,64,16,.264)+E(604,121,61,17,-.057)
    brow_root = gate(br,.211,.754)*sat(.73*bow+.311*br)
    c = mix(p.c,(.118,.128,.056),front*(.61*central+.53*wing+.31*flushed))
    c = mix(c,(.066,.051,.046),front*(.51*bruise+.26*tear+.171*fold))
    c = mix(c,(.031,.047,.041),front*(.44*scruff+.201*muzzle))
    c = mix(c,(.048,.053,.031),front*sat(.177*rim+.141*orbital+.243*frown))
    c = mix(c,(.013,.016,.011),front*sat(.716*brow_root))
    c = mix(c,(.072,.058,.041),front*sat(.554*upper+.468*lower))
    c = mix(c,(.006,.005,.003),front*gate(nare,.31,.808))
    c = mul(c,1.+front*(.101*large+.071*grain+.128*grit-.199*tear-.164*frown-.161*fold+.063*flushed))
    # True follicle mask follows the stubbled region but not the lip itself.
    whisk = sat(scruff+.65*gate(h,258.,289.)*gate(h,top+1.,top-20.)*g(x-476.,112.))
    p.whisk = front*sat(whisk*(1.-gate(upper+lower,.173,.865))*(.819+.223*large+.167*grain))
    p.thin = front*sat(.94*upper+.861*lower+.77*tear+.613*pouch+.315*orbital)
    p.salt = front*sat(.284+.446*cheek+.462*button+.28*wing+.584*br+.398*outer
             +.341*bridge+.23*chin+.235*large+.201*grain-.318*whisk-.83*nare-.531*orbital)
    p.oil = sat(.391+.12*large+.186*grain+.087*grit+
         front*(.362*br+.376*bridge+.392*cheek+.51*button+.391*rim+.222*wing+
          .243*pouch+.452*upper+.549*lower+.35*tear+.16*chin-.11*whisk-.619*nare))
    p.relief = .481+.112*grain+.066*large+front*(.113*whisk+.119*cheek+.092*br-.252*p.thin)
    p.c = c


def _shoulder_prime(p,x,h,d):
    # Dorsal light breaks on stretched tendon fans. Stay behind the web.
    side = np.sign(x-440.)
    a = abs(x-440.+.065*(h-428.))
    front = gate(d,-231.,-41.)
    oxide = _field(x,h,d,43.,953)
    large = _field(x,h,d,19.4,761)
    grain = _field(x,h,d,8.3,751)
    crest = g(h-200.+.042*(a-361.),67.)*gate(a,176.,348.)
    delt = g(a-548.,143.)*g(h-366.+.095*(a-501.),186.)
    fascia = g(a-404.,154.)*g(h-318.+.18*(a-466.),131.)
    valley = g(h-302.+.321*(a-340.),32.)*g(a-419.,188.)
    path = h-260.+.411*(a-399.)-.0013*(a-410.)**2+2.83*large
    fiber = sin(path*.182+.521*sin(.067*h)+oxide*1.05)+.41*sin(path*.286+.8*large)
    add = (3.91*delt+1.91*crest-2.51*valley+.774*fascia*fiber
          +1.04*oxide+.984*large+.585*grain)*front
    # The shoulder threads contact the superior anterior plane.
    add *= gate(a,191.,303.)*(1.-.784*g(h-218.+.36*(a-355.),91.))
    if p.label=='pectoral':
        p.key('35   deltoid / clavicular grain',_volume(0.,0.,add),cap=.023)
    c = mix(p.c,(.043,.075,.049),.69+.139*oxide)
    c = mix(c,(.095,.097,.047),sat(.122+.256*large+.222*grain+.141*oxide))
    p.c = mul(c,.886+.135*oxide+.139*large+.127*grain+.044*fascia*fiber-.186*valley)
    p.oil = sat(.414+.121*oxide+.164*large+.103*grain+.313*crest+.199*delt)
    p.relief = .52+.117*large+.153*delt
    p.whisk = 0.
    p.thin = 0.
    p.salt = sat(.349+.132*oxide+.229*large+.187*grain+.268*delt+.151*crest)


def _dental_prime(p):
    # Individual incisal bevel, asymmetrical canine wear, deeper roots.
    x,h,d = _anatomical(p)
    cx = float(np.mean(x))
    lower = p.label=='lower'
    span = max(.0001,float(np.ptp(h)))
    edge = 1.-(h-h.min())/span if lower else (h-h.min())/span
    side = (x-x.mean())/max(.0001,float(np.ptp(x)))
    ca = abs(cx-466.)
    row = int(np.argmin(abs(np.asarray(
        [367,381,396,413.8,434.7,456.5,478.4,499,517.1,533.6,549.5,565] if lower else
        [367,383,400,418,438.3,462.3,487.7,511,530,548,565])-cx)))
    change = ([-.36, .46, .66, 1.23, -.56, 1.37, 1.71, -.43, 1.11, .066, .51, .44] if lower else
              [-.21,.38,.59,1.47,-.66,1.46,1.88,.13,1.29,-.22,.019])[row]
    fit = gate(edge,.125,.967)
    wear = (.389*sin(row*7.35+.53)+.246)*side+.347*g(side-.216*sin(row*2.88),.13)
    lift = (1. if lower else -1.)*(change+wear)*fit
    p.key('24   incisor arc / stagger and bite',_volume(.36*sin(row*3.42)*fit,lift,.47*fit*cos(row*2.27)),cap=.011)
    c = mix(p.c,(.237,.241,.219),.414*gate(edge,.21,.927))
    bright = 1.21+.14*gate(edge,.441,.967)+.194*g(ca,54.)
    p.c = mul(c,bright*(1.-.439*gate(ca,53.,103.))*(1.-.161*gate(abs(side),.29,.5)))


def _brow_prime(p):
    # Give sparse tips a growth fan, not a horizontal painted eyebrow.
    if p.n%18:
        return
    q = p.v.reshape(-1,6,3,3)
    cloud = q.mean(2)
    root = cloud[:,:1]
    r = np.arange(len(q),dtype='f')[:,None]
    t = np.linspace(0.,1.,6,dtype='f')[None,:]
    a = .504*sin(17.144*r)+.496*cos(54.17*r)
    dh = ((3.4*a-.46)*t**1.57+1.41*sin(8.*t+a*2.4)*t)
    dx = (.247*np.sign(root[:,0,0])[:,None]+2.81*a)*t**1.96
    depth = (.43+.627*a)*t+.53*sin(t*2.83)
    shift = _volume(dx,dh,depth)
    disp = shift[:,:,None,:]+(q-cloud[:,:,None,:])*(.052+.133*a)[:,:,None,None]
    p.key('36   arch / feather tips',disp.reshape(-1,3),cap=.015)
    tint = np.broadcast_to((.913+.263*a+.193*t)[:,:,None],(len(q),6,3)).ravel()
    p.c = mul(p.c,tint)



def _beard_prime(p):
    # Nine vertices per existing hair: three sections, triangular cross-section.
    # The base remains embedded while the outer cut end catches the edge light.
    if p.n%9:
        return
    v = p.v.reshape(-1,3,3,3)
    axis = v.mean(2)
    radius = v-axis[:,:,None,:]
    if float(np.max(np.linalg.norm(radius,axis=-1)))>.0047:
        return
    ix = np.arange(len(v),dtype='f')[:,None]
    t = np.asarray([0.,.49,1.],dtype='f')[None,:]
    seed = .618*sin(35.817*ix+.61)+.382*cos(4.29*ix)
    # A little more fibre density through thickness instead of longer whiskers.
    x,h,d = _anatomical(p)
    x,h = x.reshape(-1,9).mean(1)[:,None],h.reshape(-1,9).mean(1)[:,None]
    whisk = g(x-482.,116.)*g(h-321.,59.)
    shift = _volume(.34*seed*t,.24*seed*t,.111+.167*seed+(.531+.41*seed+.29*whisk)*t)
    disp = shift[:,:,None,:]+radius*(.146*seed+.188*whisk+.197*t)[:,:,None,None]
    p.key('37   scruff / unshaven muzzle',disp.reshape(-1,3),cap=.006)
    tint = np.broadcast_to((.823+.393*seed+.662*t)[:,:,None],(len(v),3,3)).ravel()
    p.c = mul(p.c,tint)


def _bust_face(p):
    x,h,d = _anatomical(p)
    n = _mottle(p)
    front = gate(d,47.,139.)
    def E(u,v,r,k,s=0.):
        return ellipse(x,h,u,v,r,k,s)
    # The extended arcs of the brow disappear under the temporalis.
    ridgeR = curve(x,[251,298,340,380,420,451,469,495],[91,89,89,99,111,113,99,84])
    ridgeL = curve(x,[494,534,551,585,620,653,704],[100,109,119,120,121,128,120])
    mr = gate(x,262.,330.)*gate(x,492.,450.)
    ml = gate(x,508.,550.)*gate(x,696.,638.)
    br = (mr*g(h-ridgeR-6.,25.)+ml*g(h-ridgeL-6.,23.))
    boss = E(429,111,55,30,.201)+.94*E(553,123,45,25,.081)
    medial = E(457,103,29,43,-.27)+.93*E(540,108,26,44,.18)
    glabella = E(501,97,48,54,-.34)
    supra = mr*g(h-ridgeR+23.,8.4)+ml*g(h-ridgeL+19.,7.9)
    # Sculpted lid layback. Avoid touching the opening itself so the
    # existing blink target still makes full contact with the cornea.
    aperture = np.zeros_like(x)
    orbital = np.zeros_like(x)
    bag = np.zeros_like(x)
    trough = np.zeros_like(x)
    fine = np.zeros_like(x)
    outer = np.zeros_like(x)
    lid = np.zeros_like(x)
    for i,(cx,cy,sign) in enumerate(((388.,143.6,-1.),(581.3,161.4,1.))):
        if not i:
            uu = [318,342,357,375,390,410,421,435,451]
            top = curve(x,uu,[143,143,141,137,134.6,137.8,141,146,149])
            bottom = curve(x,uu,[143,144,147,150.6,151.9,151,149.5,148,149])
            width = 52.
        else:
            uu = [530,543,554,570,584,599,613,627,641]
            top = curve(x,uu,[160,159,157,154.5,154.8,158.1,162.5,168,172])
            bottom = curve(x,uu,[160,161,163,166.1,168.6,170.4,170.7,170,172])
            width = 46.
        a = x-cx
        reach = gate(abs(a),width+12.,width-11.)
        aperture += gate(h,top-9.,top-1.)*gate(h,bottom+9.,bottom+1.)*reach
        orbital += E(cx,cy,width+19.,30.,.063)
        pad = bottom+12.3-.0025*a*a+.813*sin(a*.171+i)
        bag += g(h-pad,9.7)*g(a,width)
        trough += g(h-pad-8.7,2.06)*g(a+7.,width*.91)
        lid += g(h-top+7.9,5.56)*g(a,width-.6)
        for j in range(3):
            flap = pad+12.+j*4.63-.0021*a*a+1.26*sin(a*.126+j)
            fine += g(h-flap,1.27+.251*j)*g(a+7.-j*6.,width*.713)
        edge = cx+sign*(width+7.)
        for j,slope in enumerate((-.372,-.119,.061,.248,.431)):
            dh = h-cy-2.19*j-((x-edge)*sign)*slope-.76*sin(.175*x+2.*j)
            outer += g(dh,1.62+.264*sin(j*2.71))*g(x-edge-sign*9.,34.-1.76*j)
    # Vertical frown channels with rolled shoulders. The two central
    # creases are unequal even at full exertion.
    grooves = np.zeros_like(x)
    knuckles = np.zeros_like(x)
    for j,(xs,ys) in enumerate([
            ([430,443,456,460,465],[4,50,91,114,139]),
            ([450,469,481,482,475],[7,56,95,118,142]),
            ([476,494,500,493,480],[9,60,95,120,147]),
            ([521,516,518,522,536],[6,75,110,132,147]),
            ([555,542,545,554],[2,71,116,150])]):
        center = curve(h,ys,xs)
        u = x-center+.963*sin(h*.076+j*1.59)+.41*sin(h*.206+j*.81)
        amp = g(h-91.-4.*cos(j*3.),52.)
        grooves += g(u,2.72+.234*j)*amp
        knuckles += g(u+6.86,6.01)*amp
    horizontal = np.zeros_like(x)
    for j in range(3):
        line = 20.-17.5*j+.000556*(x-468.)**2+.046*(x-461.)+1.82*sin((x-380.)/26.+j*.91)
        horizontal += g(h-line,1.64)*g(x-461.,135.)
    # The nasolabial roll wraps back up into the anterior cheek.
    sulcus = np.zeros_like(x)
    cheek_roll = np.zeros_like(x)
    marionette = np.zeros_like(x)
    for i,(xs,ys,sign) in enumerate([
        ([479,445,421,391,354,316,296,293],[150,173,188,218,255,302,348,378],-1.),
        ([527,546,564,584,605,614,619,620],[169,188,216,260,295,326,365,389],1.)]):
        path = curve(h,ys,xs)
        q = (x-path)*sign+.72*sin(h*.077+1.46*i)
        amp = gate(h,159.+13.*i,220.)*gate(h,378.,283.)
        sulcus += g(q,5.6-i*.523)*amp
        cheek_roll += g(q-17.,16.-2.8*i)*amp
        marionette += g(q+17.,15.1)*amp
    cheek = E(321,216,74,49,-.147)+.82*E(625,235,44,47,.158)
    jaw = E(289,344,56,78,-.49)+.78*E(610,331,34,74,.27)
    hollow = E(308,301,44,61,-.62)+.873*E(630,291,28,54,.481)
    bridge = E(506,172,27,57,.07)
    button = E(501,217,34,26,.072)
    wingR = E(448,218,22.,15.5,-.32)
    wingL = E(547,226,15.6,14.1,.214)
    wing = wingR+wingL
    nares = E(454,233,17.,5.5,.38)+E(542,238,10.,5.1,-.32)
    undernose = g(h-254.+.0078*(x-498.)**2,3.28)*g(x-497.,41.)
    septum = E(489,244,15.1,12.8,.179)
    # The inner vermilion and the outer cutaneous lip are separate volumes
    # on this one connected sculpt. Preserve its true shaded mouth cavity.
    along = [337,351,362,376,394,414,434,454,469,485,495,514,533,548,562,574,582,596,606]
    top = curve(x,along,[364,365,365,363,360,358,358.5,360,362.4,364.1,364.7,364.4,363.6,363.2,362.9,362.7,363.3,366.7,371])
    bottom = curve(x,along,[364,365,368,373.3,380,383.5,387,390.5,393,393.1,391.6,388.6,384.4,379.5,373,366.8,363.9,366.7,371])
    span = gate(x,340.,378.)*gate(x,606.,566.)
    gap = gate(h,top-2.1,top+3.15)*gate(h,bottom+4.2,bottom-3.1)*span
    lower = g(h-bottom-11.,14.75)*span
    upper = g(h-top+10.,9.91)*span
    dryline = g(h-bottom-26.,4.6)*g(x-475.,101.)
    philtrum = g(x-489.+.16*(h-282.),8.7)*g(h-301.,46.)
    fold = g(h-438.+.00171*(x-465.)**2,7.62)*g(x-464.,91.)
    corners = E(353,365,22,19,.195)+E(588,366,19,17,-.261)
    chin = E(465,458,92,56)
    cleft = E(462,478,9.7,24,.38)
    mouth_fan = x+.084*h+1.23*sin(.086*h+.067*x)+.882*sin(.203*x+.106*h)
    lines = (.52*cos(.532*mouth_fan)+.31*sin(.892*mouth_fan+.039*h)+.27*sin(1.264*mouth_fan-.14*h))
    # Tangible skin displacement across the cheek and forehead; drawn in
    # local arc length, not screen space. Leave both aperture and lip seals free.
    ripple = (.351*sin(.539*x+.927*h+.671*sin(.287*d))+
              .287*cos(.738*d+.907*x-.468*h)+.182*sin(1.296*h+.648*d))
    live = front*(1.-.993*sat(aperture))*(1.-.989*gap)
    mask = sat(cheek+br+.641*bridge+.421*chin+.32*glabella)
    if p.prime:
        features = _portrait_masses(x,h,d)
        fx,fh,fd,ft = features[:4]
        # The old frown, long nasolabial grooves and lip canal were cut
        # too deep in the original loft. Ease them out under the new planes.
        grooves = np.zeros_like(x)
        knuckles = np.zeros_like(x)
        sulcus *= .389
        cheek_roll *= .557
        marionette *= .472
        nares *= .49
        philtrum *= .295
        # Wider lower vermilion to catch an irregular strip of moisture,
        # and retain the sealed contact as the teeth pull back.
        volume = g(h-bottom-10.,11.)*span
        microfold = (.67*sin(.418*mouth_fan+.728*features[13])+.42*sin(.797*mouth_fan+.137*h))
        liproll = (2.74*volume+.811*microfold*(.83*upper+volume)
                   +1.44*g(h-top+11.,13.)*span-.988*dryline)
        p.key('38   organic compression / vestibules and lip roll',
              mul(_volume(fx,fh-.782*volume,fd+liproll),live),cap=.131)
        p.key('39   secondary squeeze / fold and release',
              mul(_volume(.0,.0,ft),live),'effort',cap=.031)
    dx = (-2.32*wingR+1.49*wingL+.85*bridge-.693*button+
          .015*(x-482.)*(.923*jaw-.684*hollow)-.46*corners)
    dh = 2.57*br+2.19*boss+.89*medial-.67*bag-1.26*cheek-.94*lower+.715*button
    depth = (9.07*br+4.96*boss+2.19*medial+2.74*lid-2.38*supra
             +1.64*knuckles-1.52*grooves-.917*horizontal+1.76*bag-1.29*trough
             -.627*fine-.974*outer-2.68*sulcus+4.23*cheek_roll+1.32*marionette
             +4.91*cheek-3.71*hollow+1.76*jaw+2.74*bridge+2.73*button+2.57*wing
             -1.76*nares-.88*undernose+1.79*septum+4.87*lower+2.52*upper
             -.882*dryline-1.83*corners-1.57*philtrum-.862*fold+2.16*chin-1.17*cleft
             +.957*lines*(lower+.609*upper)+.465*ripple*mask)
    p.key('31   planes / orbital ledge • cartilage • vermilion',
          mul(_volume(dx,dh,depth),live),cap=.081)
    # Squeeze and nasal dilation are offset by a couple of frames. The
    # transmitted pull continues through the stubble and eyebrow roots.
    knit = -3.02*grooves+2.21*knuckles+3.57*boss+2.82*medial-.974*outer-1.12*trough+.92*bag
    p.key('32   knitted brow / infraorbital squeeze',
          mul(_volume(.052*(491.-x)*medial, 1.98*medial+1.42*br-1.24*bag, knit),live),
          'effort',.033)
    effort = (2.81*wing-1.32*nares+1.42*button-1.84*sulcus+2.53*cheek_roll
              +1.85*jaw-.71*philtrum+1.51*lower-1.64*corners-.87*fold+.83*chin)
    p.key('33   alar flare • jaw pressure',
          mul(_volume(2.62*(wingL-wingR)+.017*(x-465.)*jaw,
                      -2.34*wing-.78*button-1.13*cheek_roll-1.65*corners-.82*lower, effort),live),
          'sniff',.032)
    if p.role in HAIR:
        _groom(p)
        if p.prime and p.label=='brow':
            _brow_prime(p)
        if p.prime and p.label=='beard':
            _beard_prime(p)
        return
    if p.role=='tear':
        p.c = mul(p.c,.881+.107*n)
        return
    # Soft, blue-black beard shadow over a warmer exterior cheek plane.
    whiskers = gate(h,249.,309.)*gate(h,top-5.,top-31.)*g(x-485.,125.)
    side = (gate(abs(x-(470.-.126*(h-346.))),103.,161.)*
            gate(h,221.,312.)*gate(h,467.,405.))
    jowl = gate(h,bottom+22.,bottom+62.)*gate(h,534.,467.)
    scruff = sat(.819*whiskers+.84*side+.746*jowl)
    pigment = mix(p.c,(.114,.111,.054),sat(.48*cheek+.171*br+.58*wing+.41*button+.286*jaw)*front)
    pigment = mix(pigment,(.050,.068,.041),front*sat(.646*orbital+.763*bag+.449*lid))
    pigment = mix(pigment,(.047,.069,.051),front*scruff)
    pigment = mix(pigment,(.111,.077,.048),sat(.798*lower+.846*upper)*front)
    pigment = mix(pigment,(.013,.010,.008),front*sat(.813*nares+.917*gap+.473*corners))
    dark = (.24*grooves+.115*horizontal+.234*trough+.089*fine+.136*outer+
            .351*sulcus+.141*undernose+.192*philtrum+.144*fold+.19*dryline+
            .145*cleft+.173*hollow+.141*supra+.312*lid+.214*corners)
    pigment = mul(pigment,1.-.826*sat(dark)*front)
    pigment = mul(pigment,.993+.078*n+.084*cheek+.034*lines*lower+.068*ripple*scruff)
    p.c = pigment
    p.oil = (.326+.119*n+front*(.371*cheek+.28*button+.33*bridge+.274*wing
              +.29*br+.32*glabella+.312*bag+.453*lower+.321*upper+.09*chin-.192*scruff))
    p.relief = (.327+.062*n+front*(.103*cheek+.124*br+.071*bridge+.236*scruff
                -.201*lower-.174*upper-.126*orbital+.051*button))
    if p.prime:
        _infra(p,x,h,d,top,bottom,span,front,lower,upper,scruff,orbital,chin,
               button,wing,bridge,br,side,features)


def _bust(p):
    x,h,d = _anatomical(p)
    if p.label in {'portrait','brow','beard','lashes','tear'}:
        _bust_face(p)
    elif p.role in _OCULAR:
        left = float(np.mean(x)) > 488.
        cx, cy, u, v = (581.3,161.4,.44,-.31) if left else (388.,143.6,-.65,-.46)
        _eye(p, x-cx-u, h-cy-v, 17.39, x-cx, h-cy, 46. if left else 50.)
    elif p.role=='enamel':
        _teeth(p)
        if p.prime:
            _dental_prime(p)
    elif p.role in HAIR:
        _groom(p)
    elif p.label=='pinna':
        q = p.v
        # Cartilage rim cooler than the thin vascular lobule and conchal bowl.
        top, bottom = q[:,2].max(),q[:,2].min()
        t = (q[:,2]-bottom)/max(1.e-6,float(top-bottom))
        n = _mottle(p)
        p.c = mix(p.c,(.109,.084,.049),.36*gate(t,.56,.03)+.12*sat(n))
        p.oil = .388+.093*n
        p.relief = .287
    else:
        n = _mottle(p)
        dist = np.abs(x-466.)
        # Rib webbing sits over this shoulder; short relief and mild shading
        # only. Keep the support silhouette under the attached silk intact.
        fan = g(h-220.-.31*dist,92.)*gate(dist,159.,338.)
        t = dist*.043+h*.069+.43*sin(dist*.067)+.49*n
        p.c = mul(p.c,.945+.121*n+.058*fan*cos(t))
        p.oil = .399+.161*fan+.102*n
        p.relief = .38+.073*fan
        if p.label=='pectoral':
            line = (.73*cos(t)+.42*sin(2.2*t))*.803
            side = gate(d,-86.,55.)*gate(dist,207.,310.)
            p.key('34   trapezius • fascicles',_volume(dist*0.,dist*0.,side*fan*line),cap=.0047)
        if p.prime:
            _shoulder_prime(p,x,h,d)


def _rake(scene, ctx, cast):
    if ctx['take'] not in {'Snarl','Resolve'}:
        return None
    if not any(f=='bust' and label=='portrait' for o,f,label,role in cast):
        return None
    for o in scene.objects:
        if o.type=='LIGHT' and o.get(STAMP)=='rake':
            return o.name
    from mathutils import Vector
    group = next((o.users_collection[0] for o in scene.objects
                  if o.type=='LIGHT' and 'Distant haze' in o.name and o.users_collection
                  and not o.users_collection[0].library), scene.collection)
    # Static rake in the common stage coordinates of S66 and S68. 177 mm per
    # local bust unit, base on y=3.323 m. Never follows camera or expression.
    lamp = bpy.data.lights.new('Sky | H2 • brow rake', type='AREA')
    lamp.shape = 'RECTANGLE'
    lamp.size = .137
    lamp.size_y = .473
    lamp.energy = 1.10
    lamp.color = (.943,1.,.905)
    lamp.spread = 2.14675
    source = bpy.data.objects.new(lamp.name,lamp)
    source[STAMP] = 'rake'
    source.location = (.443,3.091,.151)
    target = Vector((.031,3.298,-.013))
    source.rotation_euler = (target-source.location).to_track_quat('-Z','Y').to_euler()
    group.objects.link(source)
    # Restrict the strip to skin and hair so the existing catchlight remains
    # the only small source in the wet eye. The collection isn't linked as
    # a second visible copy; it is only a receiver list.
    receivers = bpy.data.collections.new('H2   /   Rake receivers • skin only')
    try:
        for o,f,label,role in cast:
            if f=='bust' and role in SKIN|HAIR and not o.library:
                receivers.objects.link(o)
        source.light_linking.receiver_collection = receivers
    except (AttributeError, RuntimeError, TypeError):
        # If a Blender build lacks light linking, keep the falloff diffuse.
        if not receivers.users:
            bpy.data.collections.remove(receivers)
        source.visible_glossy = False
    return source.name


def _hands(p):
    # The contact insert fingers carry large sampled positional blendshapes.
    # Parameterise by phalanx station and radial ring, never displace those
    # keyed contacts statically along an arbitrary world-space normal.
    n = _mottle(p)
    p.c = mul(p.c,1.+n*.088)
    p.oil = .417+.098*n
    p.relief = .371+.06*n
    if p.label=='digit' and p.n%47==0:
        t = np.unique(np.r_[np.linspace(0,1,79),np.linspace(.375,.56,23),
                            np.linspace(.644,.773,17),np.linspace(.952,1.,7)])
        if len(t)*47!=p.n:
            return
        u = np.repeat(t,47)
        a = np.tile(np.linspace(0,math.tau,47,endpoint=False),len(t))
        dorsal = np.maximum(0.,cos(a))
        knuckles = g(u-.465,.076)+.84*g(u-.698,.05)
        folds = np.zeros_like(a)
        for j, at in enumerate((.448,.47,.496,.665,.704,.721)):
            dh = (.012*cos(a*2.+j)+.003*sin(a*6.2+j))*(.7+math.cos(j*.6)*.24)
            folds += g(u-at-dh,.00729)
        contact = gate(u,.611,.944)*(1.-dorsal)
        c = mix(p.c,(.127,.108,.057),.59*knuckles+.55*contact)
        c = mix(c,(.062,.096,.058),.76*dorsal*gate(u,.758,.893))
        p.c = mul(c,1.-.255*folds*dorsal-.083*gate(u,.213,.04))
        p.oil += .113*dorsal+.12*contact
        p.relief += .086*knuckles
    elif p.label=='plate' and p.n==27*29:
        t = np.repeat(np.linspace(0.,1.,27),29)
        a = np.tile(np.linspace(-1.,1.,29),27)
        bed = g(t-.38,.329)*g(a,.815)
        lune = g(t-.118+.123*a*a,.089)*g(a,.733)
        margin = gate(abs(a),.78,1.)+gate(t,.143,.0)
        c = mix(p.c,(.178,.126,.078),.499*bed)
        c = mix(c,(.229,.226,.127),.631*lune+.83*gate(t,.854,.981))
        c = mix(c,(.056,.054,.027),.692*sat(margin))
        p.c = mul(c,.956+.046*sin(24.2*a+.76*t)+.032*sin(39.7*a-1.16*t))
        p.oil = .721-.223*sat(margin)+.058*n
    elif p.family=='live' and p.label=='hand':
        x,y,z = p.v.T
        # Longitudinal offsets from the A-pose wrist.
        t = (abs(x)-1.1584)*.642788-(z-1.52275)*.766044
        a = (abs(x)-1.1584)*.766044+(z-1.52275)*.642788
        u = (g(t-.216,.025)+.83*g(t-.304,.022)+.771*g(t-.369,.017))
        p.c = mix(p.c,(.109,.093,.047),gate(a,-.062,.025)*.431*u)
        p.oil += .162*u
        p.relief += .085*u
    elif p.role=='fold':
        p.c = mul(p.c,.935+.111*n)
        p.oil = .235


def _back(p):
    if p.role in HAIR:
        _groom(p)
        return
    n = _mottle(p)
    if p.label!='scapula':
        p.c = mix(p.c,(.117,.094,.049),.179+.128*n)
        p.oil = .327+.068*n
        return
    x,y,z = p.v.T
    a = abs(x)
    wall = gate(z,-.127,-.014)
    safe = wall*gate(np.hypot(x,y),.077,.146)
    trap = ellipse(a,y,.203,.023,.175,.066,-.394)
    ridge = ellipse(a,y,.217,-.112,.144,.036,.436)
    groove = ellipse(a,y,.218,-.158,.126,.016,.442)
    blade = ellipse(a,y,.289,-.062,.091,.104,.204)
    cord = ellipse(a,y,.067,-.247,.049,.159,.792)
    midline = ellipse(a,y,0.,-.22,.018,.219)
    fan = trap*sin(138.*y+65.*a+.572*sin(43.*a))
    fan += ridge*.57*cos(143.*y-62.*a)
    relief = (3.81*trap+3.18*ridge-3.53*groove+4.07*blade+2.61*cord-3.49*midline+.784*fan)
    p.key('41   posterior deltoid / rhomboids',xyz(0.,0.,safe*.001*relief),cap=.0064)
    p.key('42   diaphragm / shoulder load',xyz(0.,.00135*trap*safe,(.00338*blade+.00213*cord)*safe),
          'breathe',cap=.0054)
    c = mix(p.c,(.105,.117,.065),sat(.41*trap+.294*blade+.132*n))
    c = mix(c,(.056,.088,.054),sat(.31*groove+.19*cord-.118*n))
    p.c = mul(c,1.+.113*n-.211*midline-.19*groove+.054*fan)
    p.oil = .417+.135*n+.151*blade+.127*trap
    p.relief = .409+.093*blade+.052*n


LIVE = (
    ('anatomy sculpted musculature','body','skin'),
    ('veins deltoid','vasculature','vein'),
    ('sculpted hand','hand','skin'),
    ('toenails','nail','nail'), ('nails','nail','nail'),('fingernails','nail','nail'),
    ('face knitted brow','head','face'), ('face recess detail','fold','fold'),
    ('eyes sclera','white','sclera'), ('eyes limbal','limbus','lash'),
    ('eyes irises','iris','iris'), ('eyes pupils','pupil','pupil'),
    ('eyes lower lid','lower_lid','face'), ('eyes lash lines','lash','lash'),
    ('brow bristles','brow','scruff'), ('mouth recessed','cavity','mouth'),
    ('mouth sculpted lips','lip','lip'), ('mouth individual teeth','teeth','enamel'),
    ('stubble jaw','beard','scruff'), ('hair sculpted bed','scalp','root'),
    ('hair curls','curl','lock'), ('hair temple ash','grey','ash'), ('hair flyaways','wisp','lock'),
)
BUST = (
    ('sculpt face','portrait','face'), ('pinna','pinna','skin'), ('globe','white','sclera'),
    ('iris','iris','iris'),('pupil','pupil','pupil'),('wet rim','tear','tear'),
    ('lashes','lashes','lash'),('brow','brow','scruff'),('shadow stubble','beard','scruff'),
    ('pectoral trapezius','pectoral','skin'), ('nape sternocleidomastoid','neck','skin'),
    ('groom crown','crown','root'), ('groom main','main','lock'),('groom veils','veils','lock'),
    ('groom flyaway','flyaway','lock'), ('groom silvers','silvers','ash'),
    ('groom forelocks','forelocks','lock'),
)
DORSAL = (
    ('hulk shoulder girdle','scapula','skin'),('hulk occiput','occiput','skin'),
    ('hulk auricle','ear','skin'),('groom root volume','root','root'),('groom locks','locks','lock'),
    ('groom veils','veils','lock'),('groom frost','frost','ash'),
)


def _normalize(name):
    return re.sub('[^a-z0-9]+',' ',re.sub(r'\.\d{3}$','',name.lower())).strip()


def _inspect(o, portrait, dorsal):
    for name in (_normalize(o.name),_normalize(o.data.name)):
        if name.startswith('h2 '):
            continue
        norm = ' '+name+' '
        for stem,label,role in LIVE:
            if ' h '+stem+' ' in norm:
                return 'live',label,role
        if portrait:
            for stem,label,role in BUST:
                if label in {'pinna','white','iris','pupil','tear','lashes','brow'}:
                    if not re.search(r'(?:^| )'+stem+r' (?:l|r)$',name):
                        continue
                if ' '+stem+' ' in norm:
                    return 'bust',label,role
            m = re.search(r'(?:^| )(upper|lower) ([01]\d)$',name)
            if m and 1<=int(m.group(2))<=12 and len(o.data.vertices)==704:
                return 'bust',m.group(1),'enamel'
        if dorsal:
            for stem,label,role in DORSAL:
                if ' '+stem+' ' in norm:
                    return 'back',label,role
        if re.match(r'^(pressure|hand r) (?:index|middle|ring|little|thumb)(?: |$)',name):
            return ('insert','crease','fold') if 'cuticle' in name else ('insert','digit','palm')
        if re.match(r'^(keratin|nail) (?:index|middle|ring|little|thumb)(?: |$)',name):
            return 'insert','plate','nail'
        if name.startswith(('hand r metacarpals','hand palm','hulk left palm','hulk finger l')):
            return 'insert','palm','palm'
        if name.startswith(('hand r shoulder active','hand forearm','hulk left arm','hulk waist')):
            return 'insert','forearm','skin'
        if name.startswith('brachial vein'):
            return 'insert','strand','vein'
    return None


def _objects(scene):
    # Scene-linked meshes, plus a rig inside a collection instance. Do not
    # accidentally edit a different saved scene just because it is in bpy.data.
    todo = list(scene.objects)
    seen, collections = set(),set()
    while todo:
        o = todo.pop()
        ptr = o.as_pointer()
        if ptr in seen:
            continue
        seen.add(ptr)
        if o.type=='MESH' and o.data is not None:
            yield o
        elif o.type=='EMPTY' and o.instance_type=='COLLECTION':
            c = o.instance_collection
            if c is not None and c.as_pointer() not in collections:
                collections.add(c.as_pointer())
                todo.extend(c.all_objects)


def _basis(me):
    points = me.shape_keys.reference_key.data if me.shape_keys else me.vertices
    if len(points)!=len(me.vertices) or not len(points):
        raise ValueError('rest topology unavailable')
    v = np.empty(len(points)*3,'f')
    points.foreach_get('co',v)
    if not np.isfinite(v).all():
        raise ValueError('nonfinite rest mesh')
    return v.reshape(-1,3)


def _paint(p):
    if p.family=='live':
        if p.label in {'body','vasculature'}:
            _live_body(p)
        elif p.label in {'hand','nail'}:
            _hands(p)
        elif p.label in {'curl','grey','scalp','wisp'}:
            _groom(p)
        else:
            _live_face(p)
    elif p.family=='bust':
        _bust(p)
    elif p.family=='back':
        _back(p)
    else:
        _hands(p)


def _assign(o, role, m):
    # Replace both the data slot and its possible OBJECT override; use
    # procedural point colours on the nail edge and cuticle faces as well.
    slots = o.material_slots
    if not len(slots):
        o.data.materials.append(m)
        return
    for i in range(len(slots)):
        o.data.materials[i] = m
        if slots[i].link=='OBJECT':
            slots[i].material = m


def apply(scene, ctx):
    """Patch one local, independent working copy. Return a JSON-safe receipt."""
    stats = dict(module=STAMP,take=str(ctx['take']),objects=0,mesh_count=0,vertices=0,
                 roles=Counter(),families=Counter(),correctives=Counter(),motion_keys=0,
                 new_fibres=0,new_vertices=0,skipped_existing=0,linked=[],unsupported_keys=[],
                 errors=[],materials=[],rake=None)
    meshes = list(_objects(scene))
    names = [_normalize(o.name)+' '+_normalize(o.data.name) for o in meshes]
    portrait = any('sculpt face' in name for name in names)
    dorsal = any('hulk shoulder girdle' in name for name in names)
    cast = []
    for o in meshes:
        tag = _inspect(o,portrait,dorsal)
        if tag is not None:
            cast.append((o,*tag))
    head = next((o for o,f,label,role in cast if f=='live' and label=='head'),None)
    motion = Motion(ctx,head)
    mats = {}
    prime_unit = ctx['take'] in {'Snarl','Resolve'} and portrait
    stats['portrait_unit'] = PRIME if prime_unit else None
    for o,f,label,role in cast:
        me = o.data
        if o.get(STAMP):
            stats['skipped_existing'] += 1
            continue
        if o.library or me.library or not getattr(o,'is_editable',True) or not getattr(me,'is_editable',True):
            stats['linked'].append(o.name)
            continue
        if len(me.materials)>1 and not (f=='insert' and label=='plate' and len(me.materials)<=3):
            stats['errors'].append([o.name,'mixed material asset; left unchanged'])
            continue
        try:
            prime_mesh = bool(prime_unit and f=='bust')
            close_shader = prime_mesh and role in {'skin','face'}
            shader_id = PRIME+role if close_shader else role
            if shader_id not in mats:
                mats[shader_id] = next((m for m in bpy.data.materials
                    if m.get(STAMP)==role and bool(m.get(PRIME))==close_shader and not m.library),
                    None) or material(role,close_shader)
            if not me.get(STAMP):
                v = _basis(me)
                p = Paint(o,f,label,role,v)
                p.prime = prime_mesh
                _paint(p)
                p.transfer()
                _assign(o,role,mats[shader_id])
                p.sculpt(motion,stats)
                me[STAMP] = f+':'+label
                stats['mesh_count'] += 1
                stats['vertices'] += int(len(v))
            else:
                p = None
                _assign(o,role,mats[shader_id])
            o[STAMP] = f+':'+label
            stats['families'][f] += 1
            stats['roles'][role] += 1
            stats['objects'] += 1
            if p is not None and f=='live' and label=='curl':
                _fine_hairs(o,p,mats,stats)
        except Exception as exc:
            import traceback
            stats['errors'].append([o.name,type(exc).__name__+': '+str(exc),traceback.format_exc()[-500:]])
    try:
        stats['rake'] = _rake(scene,ctx,cast)
    except Exception as exc:
        stats['errors'].append(['Sky | H2',str(exc)])
    stats['materials'] = sorted(m.name for m in mats.values())
    for key in ('roles','families','correctives'):
        stats[key] = dict(stats[key])
    print('H2:',stats['take'],stats['families'],'meshes',stats['mesh_count'],'shapes',
          sum(stats['correctives'].values()),'fibres',stats['new_fibres'],'errors',stats['errors'],flush=True)
    return stats
