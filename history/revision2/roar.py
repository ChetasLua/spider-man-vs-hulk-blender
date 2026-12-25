"""Corridor 623–839: wall run, heel plant, jaw mechanics and the recoil.
Use on a fresh local shot after movement + H2. Only native object, mesh,
action, armature, curve and lamp-independent camera edits survive the save.
There is no render handler, supplied driver, image, projected colour or rail file.
Blender 4.5.9. Positions are in metres, editorial measurements in a 960×401 gate.
"""
from math import pi, sin, cos, sqrt, radians
from collections import Counter
import numpy as np
import bpy
from mathutils import Vector, Quaternion, Matrix
import movement as m
import anatomy_hulk as anatomy

V, X, Y, Z, O = m.V, m.X, m.Y, m.Z, m.O
R, ease, beat, unit, suf = m.R,m.ease,m.beat,m.unit,m.suf
g, gate, sat, xyz = anatomy.g, anatomy.gate, anatomy.sat, anatomy.xyz
STAMP = 'R3 / Corridor 12–14'
JAW = 'R3   /   mandibular opening'
STRESS = 'R3   /   orbicularis tension'
NOSE = 'R3   /   nasal and palatal recoil'
MOUTH_W = .0854
TAU = 2.*pi


def spline(f, rows):
    """Non-overshooting cubic tracks with continuous velocity at each mark."""
    if f<=rows[0][0]:
        return tuple(rows[0][1:])
    if f>=rows[-1][0]:
        return tuple(rows[-1][1:])
    i=next(i for i in range(len(rows)-1) if f<=rows[i+1][0])
    a,b=rows[i],rows[i+1]
    dt=b[0]-a[0]
    t=(f-a[0])/dt
    result=[]
    for j in range(1,len(a)):
        v=(b[j]-a[j])/dt
        def tangent(p,q):
            return 0. if p*q<=0 else 2.*p*q/(p+q)
        l=tangent(v,(a[j]-rows[i-1][j])/(a[0]-rows[i-1][0])) if i else 0.
        r=tangent(v,(rows[i+2][j]-b[j])/(rows[i+2][0]-b[0])) if i+2<len(rows) else 0.
        value=((1.-t)**2*((1.+2.*t)*a[j]+t*dt*l)+t*t*((3.-2.*t)*b[j]+(t-1.)*dt*r))
        result.append(value)
    return tuple(result)


# Opening, orbital tension, inhale, blink, brow, gaze. Each channel is
# independent; the nose and eyelids lead the jaw on the break and recovery.
ACTING = [
    (623,.061,.13,.11,.16,.76,-.47),(640,.094,.24,.14,.23,.86,.08),
    (650,.153,.39,.23,.11,.882,.279),(664,.103,.27,.19,.281,.74,-.121),
    (684,.082,.29,.16,.13,.899,.062),(698,.134,.42,.27,.091,.925,-.134),
    (710,.201,.38,.39,.236,.917,-.172),(743,.097,.32,.37,.28,.761,-.231),
    (764,.091,.397,.23,.33,.84,-.44),
    (765,.064,.46,.19,.32,.847,-.48),(769,.013,.57,.28,.357,.93,-.55),
    (772,.032,.72,.48,.47,.984,-.467),(773,.107,.837,.69,.36,1.,-.343),
    (775,.411,.941,.938,.19,.96,-.207),(777,.738,.983,1.,.067,.965,-.024),
    (780,.925,.936,.892,.037,.976,.073),(783,.996,.906,.838,.044,1.,.118),
    (786,.988,.975,.957,.024,1.,.094),(789,1.,.984,.868,.041,.993,.046),
    (792,.957,.927,.779,.076,.96,-.04),(795,.873,.881,.837,.101,.951,-.123),
    (798,.635,.802,.683,.151,.925,-.155),(801,.337,.723,.527,.087,.921,-.198),
    (805,.112,.649,.283,.111,.894,-.278),(808,.033,.591,.212,.334,.876,-.314),
    (811,.011,.512,.291,.166,.814,-.224),(818,.046,.579,.464,.126,.819,-.191),
    (823,.118,.741,.632,.181,.902,-.098),(827,.239,.779,.584,.15,.956,-.046),
    (832,.321,.651,.576,.225,.949,.162),(836,.247,.69,.415,.174,.957,.072),
    (839,.178,.591,.34,.21,.847,.028)
]


def _path_key(o, name, delta, bank, profile, stats, bound):
    """Relative to the untouched Basis. Never freeze a current evaluated blink."""
    v=anatomy._basis(o.data)
    if delta.shape!=v.shape or not np.isfinite(delta).all():
        raise ValueError(('invalid anatomical displacement',o.name,name))
    maxlen=float(np.linalg.norm(delta,axis=1).max())
    if maxlen < .00001:
        return
    if maxlen>bound:
        raise ValueError(('anatomical bound',o.name,name,round(maxlen,5),bound))
    if o.data.shape_keys is None:
        o.shape_key_add(name='Basis',from_mix=False)
    shape=o.data.shape_keys
    if not shape.use_relative:
        raise ValueError('absolute shape keys on '+o.name)
    k=shape.key_blocks.get(name)
    old=o.active_shape_key_index
    if k is None:
        k=o.shape_key_add(name=name,from_mix=False)
    k.relative_key=shape.reference_key
    k.data.foreach_set('co',np.ascontiguousarray(v+delta,dtype='f').ravel())
    ch=bank(shape)
    for t,amount in profile:
        ch.push(k.path_from_id('value'),t,(float(amount),),(0.,))
    o.active_shape_key_index=old
    stats['shape_counts'][name]+=1
    stats['largest_delta_mm']=max(stats['largest_delta_mm'],round(1000.*maxlen,3))


def _deltas(o,v,starts=('Jaw',)):
    """Corrections must add to the existing Jaw channel, never double it."""
    kb=o.data.shape_keys
    answer=np.zeros_like(v)
    if kb:
        for k in list(kb.key_blocks)[1:]:
            if k.name.startswith(starts):
                q=np.empty(v.size,'f')
                k.data.foreach_get('co',q)
                answer += q.reshape(-1,3)-v
    return answer


def _old(x):
    return 2.459-.0125*(x/.081)**2+.001*np.sin(x*95.)


def _arcs(x):
    u=x/MOUTH_W
    a=np.abs(u)
    bend=(1.-np.minimum(1.,a)**2.386)**.455
    center=2.428+.00218*u-.00124*np.sin(5.15*u)+.00243*u*u
    crest=center+(.0613+.00246*np.cos(7.48*u))*bend
    lip=center-(.0701-.0027*np.cos(6.81*u))*bend
    return center,crest,lip


def _jaw_sculpt(v):
    """Re-lay the connected face skin around an actual deep concavity.
    The oral centre goes back into the head, not forward as a decal. Roll
    fleshy cheeks and chin down, away from the upper dentition."""
    x,y,z=v.T
    a,s=np.abs(x),np.sign(x)
    u=a/MOUTH_W
    zbase=_old(x)
    edge=.0131*np.sqrt(np.maximum(0.,1.-np.minimum(1.,u)**2))+.00169
    high,low=zbase+edge,zbase-edge
    center,upper,lower=_arcs(x)
    # A smooth vertical map under each half of the upper lip; constant
    # extensions carry the beard and chin rather than stretching their roots.
    side=gate(a,.161,.082)
    transition=sat((z-low)/(2.*edge))
    reach=gate(y,-.082,-.215)*gate(z,2.554,2.504)
    lift=(upper-high)*g(np.maximum(0.,z-high),.0337)
    lower_drop=lower-low
    # Keep thick bone in the chin but let the mandible recede as it rotates.
    lower_drop*=.79+.21*g(np.minimum(0.,z-low),.078)
    dz=(lower_drop*(1.-transition)+lift*transition)*reach*side
    jawline=gate(z,zbase+.009,zbase-.015)*side*gate(y,-.093,-.233)
    chin=g(a,.081)*g(z-2.392,.06)
    cheek=g(a-.112,.038)*g(z-2.491,.067)*gate(y,-.116,-.214)
    jaw=gate(z,2.503,2.438)*gate(y,-.007,-.116)*g(a-.124,.031)
    # Long radial tunnel, then sharp inner cheek turn into the mouth cavity.
    r=(a/.0868)**2.41+(np.abs(z-zbase)/.0153)**2.08
    void=gate(r,1.296,.415)*gate(y,-.191,-.256)
    inner_rim=gate(r,1.41,.932)*gate(y,-.178,-.237)
    dy=.0869*void+.0238*inner_rim
    dy+=.0133*jawline+.0141*jawline*chin+.00453*jaw+.00221*cheek
    dx=(.00481*jaw-.00574*cheek-.00173*jawline)*s
    dz-=.0128*jaw+.00615*cheek
    # All supports retract before the knuckle of the nose.
    return xyz(dx,dy,dz)


def _pressure(v,tag):
    """Medial brow down and forward, upper lid pulled against it. Open the
    eye itself, preserve the existing acquisition and blink tracks."""
    x,y,z=v.T
    a,s=np.abs(x),np.sign(x)
    front=gate(y,-.14,-.217)
    def E(A,B,W,H,slope=0.):
        return anatomy.ellipse(a,z,A,B,W,H,slope)
    center=2.592+(a-.068)*.151
    brow=E(.039,2.624,.042,.026,.268)
    outer=E(.106,2.628,.038,.024,.15)
    ridge=E(.061,2.643,.068,.031,.274)
    medial=E(.019,2.64,.014,.03,.992)
    groove=E(.0,2.65,.0046,.034,-.06)
    cheek=E(.098,2.549,.044,.031,.283)
    wing=E(.034,2.542,.018,.016,.224)
    ala_dark=E(.024,2.528,.0099,.0053,.142)
    lip=E(.037,2.482,.038,.014,-.184)
    fold=E(.067,2.512,.027,.014,-.81)
    crow=E(.114,2.581,.021,.0027,-.477)+.83*E(.119,2.593,.022,.0026,.21)
    pouch=E(.065,2.571,.037,.0081,.138)
    jaw=E(.116,2.459,.039,.047,.282)
    orbit=E(.067,2.592,.049,.016,.154)
    # Nose flare and asymmetric lift of the levator.
    sniff=xyz(s*(.00262*wing+.00147*lip),-.00264*wing+.00163*ala_dark-.00173*fold,
              .00157*wing+.00213*fold+(.00254+.0009*s)*lip)
    sniff=anatomy.mul(sniff,front)
    # Avoid a horizontal cut across the forehead. Sloped brow and transverse
    # folds are relieved into the actual surface with two irregular creases.
    furrow=(g(z-2.671-.0061*(x/.072)**2-.0012*np.sin(x*121.),.00288)*g(a,.074)+
            .51*g(z-2.686-.0069*(x/.072)**2-.0013*np.sin(x*103.),.00271)*g(a,.068))
    dx=s*(-.00215*brow-.00197*medial+.00193*jaw+.00071*cheek)
    dy=(-.00628*brow-.00387*outer-.00281*ridge-.00231*medial+.00209*groove
        -.00377*cheek+.00114*crow-.0017*pouch+.00141*furrow-.00176*jaw)
    dz=(-.00596*brow-.00183*outer+.00192*pouch+.00247*cheek+.000817*s*ridge)
    d=anatomy.mul(xyz(dx,dy,dz),front*(1.-.948*orbit))
    if tag in {'white','limbus','iris','pupil','lower_lid','lash'}:
        if tag in {'limbus','iris','pupil'}:
            cx=s*.0685-.0036
            # Keep the iris round; do not stretch it into an oval during the shout.
            dx=(x-cx)*.193+.00126
            dz=(z-2.5915)*.176-.000792
            dy=dx*s*(.33+.018*(a-.067)/(.036**2))-.00146
        else:
            dx=(a-.068)*.027*s
            dz=.527*(z-center)
            dy=-.00081+.0037*(z-center)
            if tag=='lower_lid' and len(v)==2*8*72:
                follow=np.tile(np.repeat([1.,.923,.781,.582,.394,.23,.063,0.],72),2)
                dx=dx*follow+d[:,0]*(1.-follow)
                dy=dy*follow+d[:,1]*(1.-follow)
                dz=dz*follow+d[:,2]*(1.-follow)
        d=xyz(dx,dy,dz)
        sniff[:]=0.
    return d,sniff


def _mouth_wall(v):
    """Concave buccal vault with an irregular rim and a shaded inner throat."""
    if len(v)!=118*15:
        raise ValueError('expected native grimace rings')
    q=v.reshape(15,118,3)
    r=np.linspace(1.,.002,15,dtype='f')[:,None]
    # Read the existing strip's correspondence. This avoids a twisted
    # interpolation if a version starts its ring one quarter turn earlier.
    xa=q[0,:,0]/.081
    za=(q[0,:,2]-_old(q[0,:,0]))/.01263
    theta=np.arctan2(za,xa)[None,:]
    x=MOUTH_W*np.sign(np.cos(theta))*np.abs(np.cos(theta))**.84
    mid,top,bot=_arcs(x)
    z=np.where(np.sin(theta)>0.,top,bot)
    # Every radial band turns backwards. The back is distinctly behind
    # the advancing incisors but in front of the throat and neck intersection.
    X=x*r
    Z=2.426+(z-2.426)*r
    y=-.2924+.0284*(X/MOUTH_W)**2+.0135*gate(Z,2.454,2.384)+.0679*(1.-r)**.516
    y+=.0016*np.sin(theta*9.7+2.*r)*r*(1.-r)
    return xyz(X,y,Z).reshape(-1,3)


def _lip_mesh(v):
    if len(v)!=2020:
        raise ValueError('unexpected native lip strip')
    q=v.reshape(2,101,10,3)
    t=q.mean(axis=2)[:,:,0]/.084
    t=np.clip(t,-1.,1.)
    x=MOUTH_W*(.407*t+.593*np.sin(t*pi*.5))
    mid,upper,lower=_arcs(x)
    y=-.29345+.0322*(x/MOUTH_W)**2
    z=np.where(np.arange(2)[:,None]==0,upper+.00163,lower-.00176)
    y[1]+=.01457
    # Normal arch bevels. One subtle dip in the lower lip and a cupid's bow.
    z[0]+=.00139*np.sin(x[0]*132.)*g(x[0],.043)
    z[1]-=.00115*g(x[1]+.021,.014)
    centers=xyz(x,y,z)
    delta=np.gradient(centers,axis=1)
    first=np.cross(delta,np.array([0.,1.,0.]))
    first/=np.maximum(1.e-8,np.linalg.norm(first,axis=-1,keepdims=True))
    second=np.cross(delta,first)
    second/=np.maximum(1.e-8,np.linalg.norm(second,axis=-1,keepdims=True))
    arc=np.arange(10)*TAU/10.
    width=np.array([.0079,.0102])[:,None]*(.276+.724*sat(1.-t*t)**.38)
    width*=1.+.064*np.sin(x*143.+.71)+.036*np.sin(x*449.)
    outer=first[:,:,None]*np.cos(arc)[None,None,:,None]
    depth=second[:,:,None]*np.sin(arc)[None,None,:,None]
    return (centers[:,:,None]+width[:,:,None,None]*(outer+.885*depth)).reshape(-1,3).astype('f')


def _dental_mesh(v):
    """Open on short, dissimilar lower incisors and a broad upper arcade."""
    if len(v)!=3200:
        raise ValueError('unexpected native dental count')
    src=v.reshape(16,200,3)
    groups=[]
    for i,q in enumerate(src):
        row=i//2
        lower=i%2==0
        xx=[-.05291,-.03813,-.02352,-.0081,.00824,.0244,.03987,.05458][row]
        xx=xx*(.923 if lower else 1.)
        mid,top,bot=_arcs(xx)
        height=[.0139,.0151,.0159,.0163,.01794,.01473,.0162,.01363][row]
        if lower:
            height*=.695
        width=[.0148,.0147,.01462,.01573,.01586,.01467,.0147,.01428][row]
        if lower:
            width*=.937
        # Preserve the original surface parameterisation with true upper and
        # lower edges. The two canines descend further and carry slight wear.
        extent=np.maximum(.000001,np.ptp(q,axis=0))
        u,w,k=((q-(q.max(0)+q.min(0))*.5)/(extent*.5)).T
        near=np.sign(k)*np.abs(k)**.92
        tip=(.5+.5*near) if lower else (.5-.5*near)
        x=xx+width*.5*u*(.827+.161*tip)
        root=bot-.00187 if lower else top+.00219
        z=root+(1. if lower else -1.)*(height*tip+.00039*sin(row*1.44)*u)
        if row in (1,6):
            z+=(1. if lower else -1.)*.00168*g(u,.511)*tip**3
        z+=.00035*np.sin(8.14*u+row)*tip**3
        y=-.2817+.0381*(x/MOUTH_W)**2+.0058*w+.00034*np.sin(17.*u+row*1.364)
        if lower:
            y+=.0189
        groups.append(xyz(x,y,z))
    return np.concatenate(groups)


def _point_tint(o,name,color):
    a=o.data.attributes.get(name)
    if a is None:
        a=o.data.attributes.new(name,'FLOAT_COLOR','POINT')
    rgba=np.column_stack((np.clip(color,.00009,.63),np.ones(len(color),'f')))
    a.data.foreach_set('color',np.ascontiguousarray(rgba,dtype='f').ravel())


def _organic(o,tag,v):
    """Borrow only H2's analytic 3D pore shader; never a colour image."""
    p=anatomy.Paint(o,'live',tag,'skin' if tag=='body' else 'face',v)
    x,y,z=v.T
    a=np.abs(x)
    c=o.data.attributes.get(anatomy.COLOUR)
    if c is not None and c.domain=='POINT' and c.data_type=='FLOAT_COLOR':
        values=np.empty(len(v)*4,'f')
        c.data.foreach_get('color',values)
        p.c=values.reshape(-1,4)[:,:3].copy()
    if tag=='body':
        crest=g(z-2.222,.142)*g(a-.395,.26)
        chest=gate(y,-.145,-.288)*g(z-2.014,.24)
        shade=gate(y,-.086,-.24)*g(x,.128)*g(z-2.318,.167)
        under=gate(y,-.219,-.105)*g(z-2.327,.095)
        p.c=anatomy.mul(p.c,.873-.19*shade-.14*under+.041*crest)
        p.oil=.422+.211*crest+.086*chest
        p.relief=.452+.104*crest
        p.salt=.491+.243*crest+.097*chest
        p.whisk=0.
        p.thin=0.
    else:
        front=gate(y,-.102,-.218)
        def E(A,B,W,H,slope=0.):
            return anatomy.ellipse(a,z,A,B,W,H,slope)
        nostril=E(.0245,2.528,.0111,.00714,.361)
        bridge=E(.0,2.567,.032,.056)
        brows=E(.069,2.626,.081,.029,.198)
        fold=E(.086,2.482,.018,.038,.31)
        cheek=E(.097,2.536,.043,.041,.239)
        aperture=E(.066,2.592,.051,.019,.143)
        # Shadow cut directly into the recessed part of the head, behind
        # the wet inner mouth. This stays dark even at an oblique angle.
        r=(a/.085)**2.45+(np.abs(z-_old(x))/.0164)**2.22
        inside=front*gate(r,1.543,.821)
        scruff=front*sat(g(z-2.403,.042)+.927*E(.042,2.493,.045,.018,-.162)+.78*E(.13,2.46,.028,.076))
        p.c=anatomy.mix(p.c,(.035,.049,.034),scruff*.536)
        p.c=anatomy.mix(p.c,(.105,.109,.056),front*(.502*bridge+.324*cheek))
        p.c=anatomy.mix(p.c,(.016,.022,.015),front*(.352*aperture+.761*nostril+.291*fold))
        p.c=anatomy.mix(p.c,(.010,.0049,.0047),inside*.966)
        p.oil=sat(.388+.321*cheek+.321*bridge+.317*brows+.287*fold-.13*scruff-.668*inside)
        p.relief=.475+.096*scruff+.081*cheek-.118*aperture
        p.whisk=scruff
        p.salt=front*sat(.168+.551*cheek+.412*brows+.561*bridge-.37*inside)
        p.thin=aperture*front
    if hasattr(anatomy,'PRIME'):
        p.prime=True
        p.transfer()
        key='R3 / '+p.role
        mat=bpy.data.materials.get(key)
        if mat is None:
            mat=anatomy.material(p.role,True)
            mat.name=key
        o.data.materials[0]=mat
    else:
        p.transfer()


def _tooth_paint(o,v):
    groups=v.reshape(16,200,3)
    colors=[]
    for i,q in enumerate(groups):
        bottom=i%2==0
        u=(q[:,2]-np.min(q[:,2]))/max(float(np.ptp(q[:,2])),1.e-6)
        t=u if bottom else (1.-u)
        z=anatomy.mix(anatomy.col(len(q),(.155,.122,.067)),(.298,.296,.231),gate(t,.114,.923))
        factor=(.58 if bottom else .958)*(.9+.091*sin(i*2.76))
        factor*=1.-.368*gate(abs(i//2-3.5),1.,4.)
        colors.append(z*factor)
    _point_tint(o,anatomy.COLOUR,np.concatenate(colors))


def _flesh(label,rgb,rough,coat):
    mat=bpy.data.materials.new('R3   /   '+label)
    mat.use_nodes=True
    mat.diffuse_color=(*rgb,1.)
    nt=mat.node_tree
    ps=nt.nodes.get('Principled BSDF')
    for key,value in [('Base Color',(*rgb,1.)),('Roughness',rough),
                      ('Specular IOR Level',.281),('Coat Weight',coat),('Coat IOR',1.362),
                      ('Coat Roughness',.153),('Subsurface Weight',.041),('Subsurface Scale',.00071)]:
        if ps.inputs.get(key) is not None:
            ps.inputs[key].default_value=value
    attr=nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name='R3 / bind tissue'
    attr.location=(-912,160)
    grain=nt.nodes.new('ShaderNodeTexNoise')
    grain.location=(-626,120);grain.noise_dimensions='3D'
    grain.inputs['Scale'].default_value=539.
    grain.inputs['Detail'].default_value=2.391
    grain.inputs['Roughness'].default_value=.606
    bump=nt.nodes.new('ShaderNodeBump');bump.location=(-321,49)
    bump.inputs['Distance'].default_value=.00029
    bump.inputs['Strength'].default_value=.393
    nt.links.new(attr.outputs['Vector'],grain.inputs['Vector'])
    nt.links.new(grain.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],ps.inputs['Normal'])
    return mat


def _grid(count,sides):
    a=np.arange(count*sides,dtype='i').reshape(count,sides)
    b=np.roll(a,-1,axis=1)
    return np.stack((a[:-1],b[:-1],b[1:],a[1:]),axis=-1).reshape(-1,4)


def _join(parts):
    vs=[];fs=[];index=0
    for a in parts:
        v=a.reshape(-1,3)
        vs.append(v)
        fs.append(_grid(*a.shape[:2])+index)
        index+=len(v)
    return np.concatenate(vs).astype('f'),np.concatenate(fs).astype('i')


def _attach(label,face,rig,collection,rest,open_shape,material,bank,jaw,stats):
    v,faces=_join(rest)
    dst,ts=_join(open_shape)
    if not np.array_equal(faces,ts):
        raise ValueError('mismatched oral topology')
    me=bpy.data.meshes.new('R3   /   '+label)
    me.vertices.add(len(v));me.vertices.foreach_set('co',np.ascontiguousarray(v).ravel())
    me.loops.add(faces.size);me.loops.foreach_set('vertex_index',np.ascontiguousarray(faces).ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start',np.arange(len(faces),dtype='i')*4)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    me.update(calc_edges=True)
    bind=me.attributes.new('R3 / bind tissue','FLOAT_VECTOR','POINT')
    bind.data.foreach_set('vector',dst.ravel())
    me.materials.append(material)
    o=bpy.data.objects.new(me.name,me)
    collection.objects.link(o)
    o.parent=rig
    o.matrix_parent_inverse=face.matrix_parent_inverse.copy()
    o.matrix_basis=face.matrix_basis.copy()
    o.vertex_groups.new(name='Head').add(list(range(len(v))),1.,'REPLACE')
    arm=o.modifiers.new('Head attachment • preserve volume','ARMATURE')
    arm.object=rig
    arm.use_deform_preserve_volume=True
    o['Parent note']='Native Head group, one unit weight. Mouth action added to the live head performance.'
    _path_key(o,JAW,dst-v,bank,jaw,stats,.169)
    stats['oral_meshes'].append([str(o.name),int(len(v)),int(len(faces))])


def _ellipsoid(x0,y0,z0,rx,ry,rz,rows=33,sides=72,organ=''):
    t=np.linspace(-pi*.5+.00002,pi*.5-.00002,rows)[:,None]
    theta=np.arange(sides,dtype='f')[None,:]*TAU/sides
    x=rx*np.cos(t)*np.cos(theta)
    y=ry*np.cos(t)*np.sin(theta)
    z=rz*np.sin(t)+x*0.
    if organ=='tongue':
        z+=gate(z,0.,rz*.78)*(-.0034*g(x,.0041)+.00186*g(x-.019,.015)+
                .00191*g(x+.018,.015)+.00046*np.sin(x*779.+.24)*np.sin(y*673.))
        z-=.128*y
    if organ=='uvula':
        x*=.891+.17*np.cos(t*4.3)
        y+=.229*z
    return xyz(x+x0,y+y0,z+z0)


def _gum(lower,opened):
    theta=(np.arange(16)*TAU/16)[None,:]
    u=np.linspace(-.873,.873,87)[:,None]
    xx=MOUTH_W*u
    mid,up,lo=_arcs(xx)
    if opened:
        zz=lo+.00177 if lower else up-.00186
        yy=-.277+.0357*u*u+(.019 if lower else 0.)
    else:
        zz=_old(xx)+(-.009 if lower else .009)
        yy=-.268+.022*u*u
    # The lower edge of the upper gum scallops around each tooth root.
    ripple=(.00126+.00017*np.cos(231.*xx))*np.sin(404.*xx+.21)
    zz+=ripple*(1. if lower else -1.)
    thick=.0049*gate(abs(u),.912,.691)+.00102
    return xyz(xx+0.*theta,yy+.0041*np.sin(theta),zz+thick*np.cos(theta))


def _strand(sign,opened):
    # One slim wet thread inside each rear commissure. Not a particle sprite.
    t=np.linspace(0.,1.,20)[:,None]
    arc=np.arange(6)[None,:]*TAU/6.
    x=(.0646 if sign>0 else -.0607)+(.00191*np.sin(t*pi)*sign)
    _,up,lo=_arcs(x)
    if opened:
        z=lo+.0017+(up-lo-.0039)*t
        y=-.2576+.0078*(1.-t)+.0028*np.sin(t*pi)
        width=.000154+.000362*(2.*t-1.)**4
    else:
        y=-.219+0.*t
        z=_old(x)-.003+.008*t
        width=.000111
    return xyz(x+width*np.cos(arc),y+width*np.sin(arc),z+0.*arc)


def _oral_unit(face,rig,bank,jaw,stats):
    c=bpy.data.collections.new('R3   /   Oral cavity • mobile soft tissues')
    face.users_collection[0].children.link(c)
    def build(label,rest,target,rgb,rough,coat):
        _attach(label,face,rig,c,rest,target,_flesh(label,rgb,rough,coat),bank,jaw,stats)
    build('Tongue • centre sulcus',
        [_ellipsoid(0.,-.228,2.445,.058,.021,.009,organ='tongue')],
        [_ellipsoid(-.0027,-.235,2.385,.0551,.0258,.0251,organ='tongue')],
        (.0244,.0061,.0069),.376,.182)
    build('Alveolar arches • gingiva',
        [_gum(lo,False) for lo in (True,False)],[_gum(lo,True) for lo in (True,False)],
        (.052,.0118,.0096),.341,.184)
    build('Rear palate • uvula',
        [_ellipsoid(-.001,-.207,2.461,.0064,.0046,.0123,17,24,'uvula')],
        [_ellipsoid(-.0038,-.228,2.447,.0067,.0055,.0177,17,24,'uvula')],
        (.0127,.0031,.0037),.361,.127)
    build('Salivary filaments • tension',
        [_strand(sd,False) for sd in (-1,1)],[_strand(sd,True) for sd in (-1,1)],
        (.055,.055,.043),.216,.593)


def _expression(scene,rig,bank,first,last,report):
    sample=[(f,*spline(f,ACTING)) for f in range(first,last+1)]
    jaw=[(s[0],s[1]) for s in sample]
    tension=[(s[0],s[2]) for s in sample]
    inhale=[(s[0],s[3]) for s in sample]
    source={};head=None
    for o in scene.objects:
        if o.type!='MESH' or o.library or o.data.library or o.parent!=rig:
            continue
        tag=anatomy._inspect(o,False,False)
        if tag is None or tag[0]!='live':
            continue
        source[tag[1]]=o
    must={'head','white','iris','pupil','cavity','lip','teeth','brow','lower_lid'}
    if not must.issubset(source):
        report['preserved'].append('Absent sculpt: '+str(sorted(must-set(source))))
        return
    # The original strip builder added a 116-triangle fan over the mouth's
    # *front* ring. Remove only that fan. Keep its rear cap, ring vertices,
    # original weights, attributes and the relative keys on this working copy.
    import bmesh
    wall=source['cavity'].data
    if len(wall.vertices)!=1770 or wall.users!=1:
        raise ValueError('expected single-user 15 x 118 buccal surface')
    shell=bmesh.new()
    try:
        shell.from_mesh(wall)
        shell.verts.index_update()
        cap=[poly for poly in shell.faces if all(v.index<118 for v in poly.verts)]
        report['removed_front_cap']=len(cap)
        if len(cap) not in (0,116):
            raise ValueError(('unexpected buccal fan count',len(cap)))
        if cap:
            bmesh.ops.delete(shell,geom=cap,context='FACES_ONLY')
            shell.to_mesh(wall)
            wall.update()
    finally:
        shell.free()
    if len(wall.vertices)!=1770 or wall.shape_keys is None:
        raise ValueError('buccal vertex correspondence lost')
    # Explicitly keep the existing facial action groups. The additional
    # correctives co-exist with the motion pass, and use its original jaw key.
    for name,o in source.items():
        kb=o.data.shape_keys
        if not kb:
            continue
        for k in kb.key_blocks:
            channel=k.name.split(' ')[0]
            col={'Jaw':1,'Lids':4,'Brow':5,'Gaze':6}.get(channel)
            if col is None:
                continue
            path=k.path_from_id('value')
            for row in sample:
                bank(kb).push(path,row[0],(min(k.slider_max,max(k.slider_min,row[col])),),(k.value,))
    for name in ('head','beard','fold','cavity','lip','teeth','brow','white','iris',
                 'pupil','lower_lid','lash','limbus','body'):
        o=source.get(name)
        if o is None:
            continue
        v=anatomy._basis(o.data)
        if name in {'head','beard','fold'}:
            d=_jaw_sculpt(v)-_deltas(o,v)
            _path_key(o,JAW,d,bank,jaw,report,.158)
        if name in {'head','beard','fold','brow','white','lower_lid','lash','iris','limbus','pupil'}:
            d,h=_pressure(v,name)
            _path_key(o,STRESS,d,bank,tension,report,.024)
            _path_key(o,NOSE,h,bank,inhale,report,.012)
        if name in {'head','body'}:
            _organic(o,name,v)
        if name in {'lip','teeth','cavity'}:
            target={'lip':_lip_mesh,'teeth':_dental_mesh,'cavity':_mouth_wall}[name](v)
            d=target-v-_deltas(o,v,('Jaw','H2 / 11','H2 / 21'))
            _path_key(o,JAW,d,bank,jaw,report,.16)
            if name=='teeth':
                _tooth_paint(o,v)
            if name=='cavity':
                u=np.linspace(1.,0.,15)[:,None]
                tint=np.broadcast_to(u,(15,118)).ravel()
                c=anatomy.mix(anatomy.col(len(v),(.00137,.00043,.00077)),
                              (.029,.0068,.0062),gate(tint,.61,1.))
                _point_tint(o,anatomy.COLOUR,c)
        if name=='brow':
            # Shorter roots and fuller fan; bring the bristles onto the
            # scowling pad rather than letting two shiny plates float above it.
            x,y,z=v.T
            c=anatomy.col(len(v),(.012,.014,.010))
            c=anatomy.mul(c,.944+.231*np.sin(178.*x+116.*z))
            _point_tint(o,anatomy.COLOUR,c)
        if name=='body':
            x,y,z=v.T
            a=np.abs(x)
            w=g(a-.123,.045)*g(z-2.331,.063)*gate(y,-.044,-.19)
            w2=g(a,.047)*g(z-2.302,.067)*gate(y,-.039,-.166)
            _path_key(o,NOSE,xyz(np.sign(x)*.0024*w,-.0056*w+.0034*w2,.00148*w),
                      bank,inhale,report,.012)
    _oral_unit(source['head'],rig,bank,jaw,report)
    # True rest-space inner dimensions of the two key poses, not a picture score.
    _,top,low=_arcs(0.)
    report['mouth']={'open_arc_mm':round(1000.*(top-low),3),
                     'open_width_mm':round(MOUTH_W*2000.,3),
                     'crests':16,'corrective_samples':len(jaw)}


# Three preserve-cut camera and body solves. The rolling camera keeps its
# own angular path; the action double climbs the tray, not a second floor.
def _ray(c,lens,x,y):
    return V((x-480.+960.*c.sx)*c.width/(960.*lens),
             (200.5-y+960.*c.sy)*c.width/(960.*lens),-1.)


def _point(p,b,rest):
    """World position of a point carried by the named skin space."""
    return p.at(b)+p.rot(b) @ ((rest-p.r.rest[b].translation)*p.world.to_scale().x)


def _eyes(h):
    return _point(h,'Head',V(0.,-.267,2.592))


def _camera_pair(c,p,q,x1,y1,x2,y2,d,lens,rot,w):
    # Two actual attachment points and a known near distance determine a
    # rotation, up to the free camera roll supplied by the original stage.
    u=_ray(c,lens,x1,y1)*d
    v=_ray(c,lens,x2,y2)
    diff=q-p
    b=u.dot(v)
    disc=b*b-v.length_squared*(u.length_squared-diff.length_squared)
    if disc<.001:
        return
    k=(b+sqrt(disc))/v.length_squared
    if min(k,d)<.26:
        return
    needed=rot @ (v*k-u)
    turn=unit(needed).rotation_difference(unit(diff))
    if turn.angle>radians(39.):
        turn=Quaternion().slerp(turn,radians(39.)/turn.angle)
    cam_q=turn @ rot
    cam_p=p-cam_q @ u
    # The chase never passes behind a switchboard or through the steel cable tray.
    clipped=cam_p.copy()
    clipped.x=max(-1.54,min(1.54,clipped.x))
    clipped.z=max(.212,min(2.984,clipped.z))
    if (clipped-cam_p).length>.0001:
        turn=unit(cam_q @ u).rotation_difference(unit(p-clipped))
        cam_q=turn @ cam_q
        cam_p=clipped
    c.write(c.p.lerp(cam_p,w),c.q.slerp(cam_q,w),c.l*(1.-w)+lens*w)


# Bank of the physical support, not an optical roll. The wall is at x=-1.77;
# the ceiling grid is 3.31 m high. One hand and the shoes trail on the trays.
CHASE=[
    # f, support roll, pelvis x/z, pelvis turn, chest turn / pitch, head
    (623,48., .23,1.53,151.,102.,42.,72.),
    (628,83., .31,1.84,112.,65.,38.,35.),
    (632,122., .39,2.041,63.,31.,42.,12.),
    (637,149., .15,2.317,29.,31.,47.,23.),
    (642,173.,-.183,2.533,12.,16.,56.,11.),
    (647,184.,-.378,2.647,8.,17.,65.,16.),
    (651,181.,-.472,2.696,3.,12.,68.,-9.),
    (654,167.,-.553,2.624,-7.,-18.,59.,-21.),
    (658,135.,-.89,2.413,-21.,-46.,48.,-45.),
    (662,103.,-1.107,2.203,-52.,-65.,51.,-58.),
    (667,91.,-1.188,1.895,-86.,-91.,46.,-98.),
    (672,74.,-1.159,1.72,-103.,-124.,38.,-103.),
    (677,59.,-.88,1.557,-143.,-157.,39.,-143.),
    (683,39.,-.47,1.536,-166.,-154.,34.,-163.),
    (689,19., .188,1.426,-166.,-189.,32.,-164.),
    (695,5., .461,1.341,-157.,-185.,27.,-158.),
    (700,0., .246,1.44,-121.,-99.,24.,-76.)
]


BLOCKING=[
    # contact frame, weighted near point, far eye midpoint, near distance, glass
    (626,404,209,576,244,1.194,23.1),
    (632,481,157,401,277,1.641,24.),
    (637,475,236,403,174,2.312,23.6),
    (643,461,287,469,118,2.921,24.6),
    (649,482,298,464,79,3.194,24.8),
    (653,503,326,447,96,3.327,24.7),
    (658,536,262,493,116,3.618,24.1),
    (663,542,211,466,166,3.624,23.9),
    (667,537,176,461,183,3.651,23.3),
    (674,530,212,476,139,3.394,22.7),
    (679,507,257,504,88,2.93,22.8),
    (684,525,267,445,63,2.595,22.9),
    (689,467,263,413,97,2.477,23.2),
    (696,481,298,427,69,2.913,24.1),
    (701,484,226,393,85,2.714,24.2),
    (707,489,222,531,165,2.468,24.3),
    (710,473,236,538,147,2.411,24.)
]


def _chase(f,s,h,c):
    if f<=625:
        return
    bank,px,pz,hipturn,turn,lean,head=spline(f,CHASE)
    strength=beat(f,625,635,682,701)
    root=s.at('Pelvis')
    if strength>.00001:
        world=Quaternion(Y,radians(bank))
        root=root.lerp(V(px,root.y,pz),strength)
        s.move(root-s.at('Pelvis'))
        # Wind on first reach, opposition as the free wrist shoots forward.
        for name,yaw,pitch,roll in [
                ('Pelvis',hipturn,lean*.67,-9.),('Spine',hipturn*.44+turn*.56,lean*.879,-2.),
                ('Chest',turn,lean,6.),('Neck',turn*.39+head*.61,lean*.52,2.),
                ('Head',head,lean*.228,-4.2)]:
            s.rotate(name,world @ R(yaw,pitch,roll),strength)
        tray=beat(f,635,646,654,663)
        wall=beat(f,655,665,670,683)
        for sd in (-1,1):
            a=suf(sd)
            phase=sin((f-628)*pi/6.)*sd
            hip=s.at('Thigh'+a)
            shoulder=s.at('UpperArm'+a)
            drive=world @ R(hipturn)
            foot=hip+drive @ V(.127*sd,.185+.339*phase,-.472+.165*phase)
            # The planted left ankle stays on the overhead grid for a few
            # frames while the right leg comes through in front of the lens.
            contact=V(root.x-.274*sd+.051*phase,root.y+.214+.288*phase,
                      3.196-.191*max(0.,phase))
            foot=foot.lerp(contact,tray)
            foot=foot.lerp(V(-1.675,root.y+.381*sd+.091*phase,root.z-.24+.247*phase),wall)
            foot.z=max(.095,min(3.201,foot.z));foot.x=max(-1.65,min(1.65,foot.x))
            pole=hip+world @ V(.539*sd,-.468,-.233)
            s.ik(sd,True,foot,pole,strength,rebuild=True)
            s.rotate('Foot'+a,world @ R(hipturn*.52+12.*sd,5.+11.*phase,-4.*sd),strength)
            # Shape the different hand contacts rather than mirroring the two arms.
            cast=beat(f,628,631,633,636) if sd>0 else beat(f,635,638,640,643)
            cast=max(cast,beat(f,650,652,654,658) if sd>0 else beat(f,656,660,662,665),
                     beat(f,666,669,671,674) if sd>0 else beat(f,676,679,682,685))
            near=shoulder+world @ R(turn) @ V(sd*.313,-.219,-.332+.146*phase)
            shot=shoulder+world @ R(turn) @ V(.37*sd,.447,.076)
            wrist=near.lerp(shot,cast)
            palm=beat(f,640,648,652,657) if sd>0 else beat(f,645,650,654,659)
            tip=V(root.x-.394*sd,root.y+(-.586 if sd>0 else .065),3.192 if sd>0 else 3.087)
            wrist=wrist.lerp(tip,palm*(1.-.733*cast))
            wrist=wrist.lerp(V(-1.661,root.y+.388*sd,root.z+.221*sd),wall*(1.-.542*cast))
            wrist.x=max(-1.641,min(1.641,wrist.x));wrist.z=min(3.175,wrist.z)
            pole=shoulder+world @ R(turn) @ V(sd*.59,.129,-.153)
            s.ik(sd,False,wrist,pole,strength,rebuild=True)
            dr=world @ R(turn) @ V(.261*sd,-.814,-.251)
            dr=dr.lerp(world @ V(sd*.413,.881,-.19),cast)
            s.wrist(sd,dr,world @ Z,.83*strength)
            s.fingers(sd,(.073,.143,.194,.282,.32),9.7,palm*strength)
            s.fingers(sd,(.039,.876,.823,.054,.274),10.1,cast*strength)
    # Reach through the spark stream with a real bent elbow, not scaling the
    # forearm. Preserve the restrained trajectory once the bindings appear.
    effort=beat(f,630,643,658,686)
    if effort>.00001:
        for sd in (-1,1):
            a=suf(sd)
            shoulder=h.at('UpperArm'+a)
            t=(1.+sd*sin((f-642)*.427))*.5
            desire=shoulder+V(.274*sd,-.272-.724*t,-.706+.524*t)
            h.ik(sd,False,desire,shoulder+V(.724*sd,.14,-.169),effort*.894,rebuild=True)
            h.wrist(sd,V(.136*sd,-.74,-.35),V(.251*sd,.18,.77),effort*(.452+.318*t))
            h.fingers(sd,(.31,.38,.46,.573,.425),6.8,effort*(.31+.52*t))
        h.rotate('Head',h.rot('Head') @ R(-6.,-7.1,2.1),effort)
    if c and c.usable:
        u,v,tx,ty,d,lens=spline(f,BLOCKING)
        pivot=s.at('Pelvis')*.42+s.at('Chest')*.33+s.skull()*.25
        _camera_pair(c,pivot,_eyes(h),u,v,tx,ty,d,lens,c.q,beat(f,626,636,700,711))


def _plant(f,h,c):
    # Two different plants. The trailing ankle is raised and rolls over the
    # metatarsal heads while the advancing foot flattens onto the slab.
    for sd in (-1,1):
        a=suf(sd)
        p=h.at('Foot'+a)
        w=ease(f,736,746) if sd<0 else ease(f,746,756)
        if w>.00001:
            scale=h.world.to_scale().x
            tilt=(spline(f,[(742,1.92),(750,9.3),(757,28.),(764,25.9)])[0] if sd<0 else
                  spline(f,[(746,-3.2),(752,-5.2),(756,1.05),(759,.18),(764,.0)])[0])
            yaw=-11.7 if sd<0 else 4.86
            toeZ=.127*scale
            if tilt>0:
                toeZ=scale*(.13*cos(radians(tilt))+.354*sin(radians(tilt)))
            else:
                toeZ+=-.077*sin(radians(tilt))*scale
            target=V(-.347,-21.986,toeZ) if sd<0 else V(.394,-22.944,toeZ)
            target.y+=.35*scale*(cos(radians(tilt))-1.)
            pole=h.at('Thigh'+a)+V(.259*sd,-.773,-.222)
            m.foot_plant(h,sd,target,yaw,pole,w,tilt=tilt,fresh=True)
    if not c or not c.usable:
        return
    a,b=h.at('Foot.R'),h.at('Foot.L')
    # Preserve foreground passes, then settle at ankle level on the two contacts.
    pair=(a+b)*.5
    behind=pair.y+.182*(1.-ease(f,734,752))-.047
    unroll=spline(f,[(711,1.6),(721,-1.3),(733,2.6),(741,-.95),(749,.47),(758,-.77),(764,-.468)])[0]
    target=V(.019,behind,.202+.011*sin((f-713)*.426))
    near=ease(f,735,752)
    # Orthogonal view of the stride, a little behind the forward toe.
    direction=unit(V(1.,-.036+.091*near,-.009+.017*near))
    rot=direction.to_track_quat('-Z','Y') @ Quaternion(Z,radians(unroll))
    focal=30.1+1.99*near
    depth=1.535+.033*cos((f-720)*.143)
    x=452.+116.*near+28.*sin(.173*(f-724))*(1.-near)
    y=229.-14.*near
    pos=target-rot @ (_ray(c,focal,x,y)*depth)
    pos.x=max(-1.601,min(-1.38,pos.x))
    c.write(pos,rot,focal)


# Midpoint of the two irides, inter-pupil spacing, cranial roll, yaw and
# pitch of the shout in a local eyeline frame. These are independent of
# the stage pitch, camera sway and focal pull. Original one-based frames.
TIGHT=[
    # f / eye x,y / separation / clockwise roll / yaw / pitch / glass
    (765,369,149,112, -18,-13,24,40.6),
    (769,451,168,134, -11, -9,21,41.1),
    (772,517,161,137,   9,  1,20,42.3),
    (774,577,141,142,  13,  7,12,43.1),
    (775,609,134,145,  14, 10, 9,43.5),
    (778,686,100,142,  18, 15, 1,44.),
    (781,717, 83,138,  19, 17,-1,44.3),
    (784,722, 75,135,  20, 17,-1,44.6),
    (787,706, 91,130,  19, 16, 0,44.9),
    (789,686,112,131,  18, 15, 1,45.1),
    (793,650,105,112,  17, 14, 3,45.5),
    (796,627,112,101,  16, 12, 7,45.9),
    (799,606,118, 88,  14, 10, 9,46.),
    (802,594,119, 78,  12,  9,11,46.1),
    (805,578,114, 69,  11,  8,12,45.8),
    (808,559,123, 61,   9,  7,13,45.3),
    (811,535,134, 55,   7,  7,15,44.5),
    (815,508,126, 50,   4,  6,14,43.7),
    (819,492, 96, 45,   4,  5,12,42.6),
    (822,479, 84, 42,   2,  4, 7,41.7),
    (826,462, 68, 39,  -1,  3, 3,40.9),
    (830,470, 75, 36,  -2,  1, 0,40.5),
    (834,473, 85, 34,  -3,  0,-3,40.1),
    (837,459, 94, 32,  -5,  0,-5,39.9),
    (839,453,102, 31,  -5,  1,-5,39.8)
]
POSTURE=[
    # f / chest pitch / thoracic bank / neck extension / camera tilt, azimuth, roll
    (765,51.,-11.,56.,-7., -7.,-2.4),
    (770,58., -7.,65.,-9., -5.,-3.7),
    (774,59.,  2.,64.,-9.8,-4.,-1.86),
    (779,55.,  4.,60.,-10.1,-2.,.39),
    (784,53.,  6.,59.,-10.6,-1.,1.49),
    (789,54.,  6.,61.,-10.9,-2.,1.17),
    (796,57.,  4.,64.,-10.1,-4.,.61),
    (802,58.,  3.,65.,-8.8,-5.,-.813),
    (811,55.,  2.,62.,-6.,-3.,-.45),
    (818,46.,  2.,54.,-2.5,-1.,.47),
    (823,37., -1.,43.,.78,0.,.31),
    (828,19., -2.,22.,4.4,1.,-.627),
    (833, 4., -3., 6.,7.,2.,-.469),
    (839,-3., -2.,-6.,8.2,3.,.263)
]


def _free_hands(f,h):
    # The elbow finds the opening first. The fingers peel off one at a time
    # with a right/left delay, then flare at the end of the throw.
    for sd in (-1,1):
        a=suf(sd)
        t=f+(.82 if sd<0 else -.42)
        shoulder=h.at('UpperArm'+a)
        outward,depth,high,elbow,curl,flare=spline(t,[
            (765,.317,-.286,-.856,-.49,.664,3.42),
            (773,.388,-.327,-.841,-.38,.759,3.2),
            (780,.462,-.411,-.654,-.224,.456,6.4),
            (790,.456,-.486,-.687,-.206,.315,7.4),
            (803,.396,-.551,-.774,-.394,.599,4.6),
            (811,.428,-.532,-.751,-.326,.779,3.1),
            (817,.469,-.563,-.689,-.301,.821,3.1),
            (821,.537,-.627,-.527,-.157,.79,4.6),
            (826,.809,-.634,-.246,.044,.669,6.5),
            (830,.898,-.508,.047,.227,.468,8.9),
            (834,.901,-.394,.276,.368,.197,11.1),
            (837,.957,-.303,.435,.446,.128,12.1),
            (839,.978,-.277,.524,.473,.163,11.4)])
        weight=.38+.52*ease(t,791,810)
        expand=ease(t,819,836)
        wrist=shoulder+V(sd*outward,depth,high+.054*sd*expand)
        pole=shoulder+V(sd*(.628+.155*expand),.284-.033*expand,elbow)
        h.ik(sd,False,wrist,pole,weight,rebuild=True)
        direction=unit(V(sd*(.317+.51*expand),-.39-.09*expand,-.77+1.26*expand))
        dorsal=unit(V(sd*(.624-.537*expand),.447+.46*expand,.161+.088*expand))
        h.wrist(sd,direction,dorsal,.52+.44*expand)
        h.fingers(sd,(max(.06,curl*.769),curl,min(.95,curl+.062),
                      min(.948,curl+.117),min(.82,curl*.684+.087)),flare,.891+.094*expand)


def _break(f,h,c,stats):
    if not c or not c.usable:
        return
    u,v,spacing,roll,yaw,pitch,lens=spline(f,TIGHT)
    bend,bank,neck,tilt,pan,spin=spline(f,POSTURE)
    # Forward extension is shared by the spine and the neck. Feet and the
    # root keep their original world action. Compensate the chest roll to
    # avoid lifting the distant arm under the ear.
    h.rotate('Spine',R(-2.8,bend*.615,bank*.637),.684)
    h.rotate('Chest',R(-5.74+4.96*ease(f,792,827),bend,bank),.932)
    h.rotate('Neck',R(-1.78,neck,.521*bank),.951)
    aim=R(pan,tilt,0.) @ Y
    cam_q=unit(aim).to_track_quat('-Z','Y') @ Quaternion(Z,radians(spin))
    ray=_ray(c,lens,u,v)
    # Roll about the off-axis line of sight rather than the camera centre.
    steer=Vector((0.,0.,-1.)).rotation_difference(unit(ray))
    cranial=cam_q @ steer @ Quaternion(Z,radians(-roll)) @ Quaternion(X,-pi*.5) @ R(yaw,pitch,0.)
    h.rotate('Head',cranial)
    _free_hands(f,h)
    eye=_eyes(h)
    ipd=h.world.to_scale().x*.136
    a=cam_q.inverted() @ (cranial @ (X*ipd*.5))
    # Exact angular width in the perspective camera after the tilt.
    wide=2.*sqrt((a.x+ray.x*a.z)**2+(a.y+ray.y*a.z)**2)
    depth=max(.851,min(5.551,lens*960.*wide/(c.width*spacing)))
    origin=eye-ray.length*depth*unit(cam_q @ ray)
    c.write(origin,cam_q,lens)
    if f in (765,772,775,784,789,793,799,805,811,819,826,834,839):
        def proj(pt):
            q=c.uv(pt)
            return [round(float(i),3) for i in q] if q is not None else None
        stats['shot14'].append(dict(frame=f,iris=proj(eye),jaw=proj(_point(h,'Head',V(0.,-.28,2.428))),
             near_shoulder=proj(h.at('UpperArm.R')),far_shoulder=proj(h.at('UpperArm.L')),
             wrist_R=proj(h.at('Hand.R')),wrist_L=proj(h.at('Hand.L')),glass=round(lens,3)))



def _anchors(p):
    out={}
    for sd in (-1,1):
        a=suf(sd)
        for show,key in [('ankle','Foot'),('knee','Shin'),('shoulder','UpperArm'),('elbow','Forearm'),('wrist','Hand')]:
            out[show+a]=p.at(key+a)
    return out


def _filament_width(o):
    # Anchor cables are fine fibres, not rigid steel tubes.
    if o.data.bevel_depth>=.003:
        o.data.bevel_depth*=.451



def _web_tag(ob):
    if ob.type not in {'CURVE','MESH'}:
        return None
    for label in (ob.name,ob.data.name):
        words=anatomy._normalize(label).split()
        if not words:
            continue
        if words[:2]==['restraint','chest']:
            return 'restraint'
        if words[0]=='drag' and len(words)>=3 and words[1] in ('l','r'):
            return 'drag'
        if words[0]=='cast' and 'filament' in words:
            return 'cast'
    return None


def _separate_web_actions(scene,first,last,stats):
    """Blender 4.5 sometimes makes object visibility and data points two
    slots of the same action. Isolate only the generated filament channels
    on this stage so that the ordinary single-id motion bank can edit them."""
    revised=0
    counts=Counter()
    # The set can live in a collection instance; it need not be linked
    # directly into the active view layer or enumerated by scene.objects.
    for ob in list(bpy.data.objects):
        tag=_web_tag(ob)
        if tag is None:
            continue
        counts[tag]+=1
        for item in (ob,ob.data):
            if item.library:
                continue
            ad=item.animation_data
            if not ad or not ad.action or len(ad.action.slots)<2 or not ad.action_slot:
                continue
            ident=ad.action_slot.identifier
            layered=ad.action.copy()
            for slot in list(layered.slots):
                if slot.identifier!=ident:
                    layered.slots.remove(slot)
            if len(layered.slots)!=1:
                raise ValueError(('ambiguous filament slot',item.name))
            layered.name='R3.2   /   '+item.name+' • '+ad.action_slot.target_id_type
            ad.action=layered
            ad.action_slot=layered.slots[0]
            revised+=1
    stats['isolated_curve_slots']=revised
    stats['filament_inventory']=dict(counts)
    print('ROAR | original restraint slots',revised,'inventory',dict(counts),flush=True)


def _move_web(scene,bank,poses,first,last,report):
    """Advance the original animated curve points with the wrist/elbow changes.
    Preserve the switchboard anchors and the staggered visibility actions."""
    launches=[(627,'.L'),(634,'.R'),(645,'.R'),(652,'.L'),(660,'.R'),
              (669,'.L'),(679,'.R'),(686,'.L'),(697,'.R'),(704,'.L')]
    for o in list(bpy.data.objects):
        if o.type!='CURVE' or o.data.library or not o.data.splines:
            continue
        label=next((k for k in (o.name,o.data.name) if k.startswith(('Drag .','Cast ','Restraint • chest'))),None)
        if not label:
            continue
        if o.data.users!=1 or o.parent or o.location.length>.000002:
            continue
        sp=o.data.splines[0]
        if sp.type!='POLY' or len(sp.points)!=8:
            continue
        _filament_width(o)
        cache=bank(o.data)
        if not cache.ok or not cache.action:
            continue
        begin,stop=first,last
        chest=label.startswith('Restraint')
        if label.startswith('Cast '):
            ix=label.split()[1]
            if not ix.isdecimal() or int(ix)>=len(launches):
                continue
            j=int(ix);time,side=launches[j]
            begin=max(first,time)
            stop=min(last,time+12,710)
            origin='wrist'+side
            role=0
        elif chest:
            ix=label.split('.')[-1]
            j=int(ix) if ix.isdecimal() else 0
            side='.R' if j<6 else '.L'
            other='.L' if j<6 else '.R'
            role=1
            begin=max(first,765)
        else:
            origin=label.split('•')[-1].strip()
            if origin[-4:-3]=='.' and origin[-3:].isdigit():
                origin=origin[:-4]
            if origin not in poses[first][1]:
                continue
            begin=max(first,736 if origin.startswith(('ankle','knee')) else 765)
            role=1
        if begin>stop:
            continue
        fields=[pt.path_from_id('co') for pt in sp.points]
        # Touch only animation data, never the data-block transform or parent.
        for f in range(begin,stop+1):
            delta=poses[f][role]
            if chest:
                da=delta['shoulder'+side]
                db=delta['elbow'+other]
            else:
                da=delta[origin]
                db=(1.-ease(f,time-.25,time+3.))*da if role==0 else O
            if max(da.length,db.length)<.00001:
                continue
            for i,pt in enumerate(sp.points):
                path=fields[i]
                q=cache.read(path,f,pt.co)
                dv=da.lerp(db,i/7.)
                cache.push(path,f,(q[0]+dv.x,q[1]+dv.y,q[2]+dv.z,q[3]),pt.co)
        report['retargeted_webs']+=1




def _gallery_finish(scene,rig,bank,first,last,report):
    """Close-range insert only. Retain the shared mouth aperture and all
    keys used by other units. The front-fan removal is done in _expression."""
    if last<765:
        return
    prefix='R3.2   /   '
    rows=[(f,*spline(f,ACTING)) for f in range(max(first,765),last+1)]
    openjaw=[(q[0],q[1]) for q in rows]
    stress=[(q[0],q[2]) for q in rows]
    left=[(q[0],.73*q[2]+.21*beat(q[0],775,786,793,803)) for q in rows]
    report['hero_finish']=[]
    def pigment(o):
        a=o.data.attributes.get(anatomy.COLOUR)
        if a is None or a.data_type!='FLOAT_COLOR' or a.domain!='POINT':
            return None
        c=np.empty(len(a.data)*4,'f')
        a.data.foreach_get('color',c)
        return c.reshape(-1,4)[:,:3].copy()
    def tune(o,key,mult,extra):
        a=o.data.attributes.get(key)
        if a is None or a.data_type!='FLOAT' or a.domain!='POINT':
            return
        v0=np.empty(len(a.data),'f')
        a.data.foreach_get('value',v0)
        a.data.foreach_set('value',np.ascontiguousarray(np.clip(v0*mult+extra,.0,.871),dtype='f'))
    for o in list(scene.objects):
        if o.type!='MESH' or o.parent!=rig or o.library or o.data.library:
            continue
        typ=anatomy._inspect(o,False,False)
        if typ is None or typ[0]!='live':
            continue
        name=typ[1]
        if name not in {'head','beard','fold','brow','white','lower_lid','lash','limbus',
                        'iris','pupil','body','cavity','teeth','lip','curl','grey','scalp','wisp'}:
            continue
        report['hero_finish'].append(o.name)
        v=anatomy._basis(o.data)
        x,y,z=v.T
        a=np.abs(x)
        side=np.sign(x)
        front=gate(y,-.103,-.218)
        c=pigment(o)
        if name=='cavity':
            # A radial roof with zero slope at the pole, rather than a
            # conical focus. Preserve the irregular leading rim and the
            # original topology. No clearcoat against the posterior throat.
            radial=np.linspace(1.,.002,15)[:,None]
            old=_mouth_wall(v).reshape(15,118,3)
            target=old.copy()
            X0=old[:,:,0]
            Z0=old[:,:,2]
            target[:,:,1]=(-.2924+.0284*(X0/MOUTH_W)**2+.0135*gate(Z0,2.454,2.384)
                          +.0619*np.sqrt(1.-radial*radial)
                          +.00119*np.sin(X0*201.+Z0*137.)*radial*(1.-radial))
            _path_key(o,prefix+'buccal vault',(target-old).reshape(-1,3),
                      bank,openjaw,report,.042)
            mat=bpy.data.materials.new(prefix+'posterior lining')
            mat.use_nodes=True
            mat.diffuse_color=(.0046,.00097,.0016,1.)
            nt=mat.node_tree
            ps=nt.nodes.get('Principled BSDF')
            attr=nt.nodes.new('ShaderNodeAttribute')
            attr.attribute_name=anatomy.COLOUR
            attr.location=(-386,230)
            nt.links.new(attr.outputs['Color'],ps.inputs['Base Color'])
            for k,v0 in [('Specular IOR Level',.046),('Roughness',.843),('Coat Weight',.0),('IOR',1.345)]:
                if ps.inputs.get(k) is not None:
                    ps.inputs[k].default_value=v0
            o.data.materials[0]=mat
            o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),dtype=bool))
            if c is not None:
                c=anatomy.mul(c,.687+.268*np.repeat(radial.ravel(),118))
        elif name=='teeth':
            # Two wider near incisors, a deeper central bite and lower crest
            # catch. The shaded root remains warm and the tips are translucent.
            arch=_dental_mesh(v).reshape(16,200,3)
            delta=np.zeros_like(arch)
            cc=c.reshape(16,200,3) if c is not None else None
            for i,q in enumerate(arch):
                low=i%2==0
                u=(q[:,2]-q[:,2].min())/max(1.e-6,float(np.ptp(q[:,2])))
                t=u if low else 1.-u
                j=i//2
                incisor=g(j-3.57,2.24)
                h=(.00093 if low else -.0026)*(.833+.197*sin(j*5.69))*(.617+.383*incisor)
                delta[i,:,2]=h*t+.00027*np.cos(q[:,0]*214.+j)*t
                delta[i,:,1]=(-.00142 if low else -.00207)*(.53+.47*t)
                delta[i,:,0]=(.061+.031*incisor)*(q[:,0]-q[:,0].mean())
                if cc is not None:
                    brighter=1.121 if low else 1.216+.133*incisor
                    cc[i]=anatomy.mul(cc[i],(.884+.194*gate(t,.113,.779))*brighter)
            _path_key(o,prefix+'incisor extension',delta.reshape(-1,3),bank,openjaw,report,.009)
        elif name in {'head','beard','fold','brow','lip'}:
            def E(A,B,W,H,slope=0.):
                return anatomy.ellipse(a,z,A,B,W,H,slope)
            brow=E(.076,2.633,.047,.023,.146)
            corner=E(.109,2.617,.022,.012,-.294)
            lid=2.592+(a-.068)*.151
            bag=E(.071,2.565,.036,.013,.168)
            groove=g(z-lid+.033+.0042*np.sin(a*48.),.00284)*g(a-.072,.045)
            lip=E(.038,2.48,.039,.012,-.106)
            cheek=E(.093,2.526,.045,.046,.396)
            cord=E(.112,2.478,.019,.065,-.18)
            mouth=E(.076,2.451,.022,.012,-.443)
            ala=E(.037,2.534,.021,.012,.118)
            browfold=g(z-2.639-.263*(a-.061)-.0031*np.sin(x*81.),.00276)*g(a-.061,.037)
            tail=E(.126,2.589,.027,.00218,.37)
            # Independent left and right contraction avoids a stamped mirror
            # expression. Skin, inset folds and bristle roots share the pull.
            dx=side*(.00149*cord+.00125*ala-.0021*corner-.00172*cheek)+.0013*lip
            dy=-.00227*brow-.00166*corner+.00184*browfold+.0016*tail-.00267*cord
            dy+=.00196*groove-.00183*bag-.00135*ala-.00121*lip
            dz=(.00184+.00156*side)*brow+.00185*bag+.00269*cheek+.00183*ala
            dz+=(.0021-.00196*side)*lip+.00237*side*mouth
            if name=='brow':
                dx+=.00071*np.sin(146.*z+31.*x)
                dy-=.0004+.00052*np.sin(171.*x+33.*z)
                dz+=.00186*np.sin(x*163.+z*7.3)*g(a-.08,.046)
            d=anatomy.mul(xyz(dx,dy,dz),front)
            _path_key(o,prefix+'asymmetric levator pull',d,bank,left,report,.023)
            field=anatomy._field(x,z,y,.00921,3498)
            fine=anatomy._field(x,y,z,.00285,1258)
            if c is not None:
                if name=='head':
                    stubble=front*sat(g(z-2.401,.046)+.747*lip+.826*cord)
                    medial=E(.038,2.603,.044,.015,.26)
                    bridge=E(.013,2.628,.009,.033,.431)
                    nose=E(.024,2.529,.010,.0058,.174)
                    c*=np.array([1.021,.947,.906],'f')
                    c=anatomy.mul(c,1.+.122*field+.064*fine-.092*stubble)
                    c=anatomy.mix(c,(.147,.114,.066),front*cheek*(.151+.072*field))
                    c=anatomy.mix(c,(.011,.012,.009),front*(.419*groove+.382*browfold+
                                  .474*tail+.186*medial+.266*bridge+.799*nose))
                    tune(o,anatomy.SHEEN,.767,.032*field+.107*ala)
                    tune(o,anatomy.RELIEF,1.12,.053*cheek+.091*stubble)
                    tune(o,anatomy.WHISKERS,1.13,.136*stubble)
                    tune(o,anatomy.SALT,.926,.076*cheek+.091*brow-.071*lip)
                elif name=='lip':
                    c=anatomy.mul(c,.811+.117*field+.076*fine)
                    tune(o,anatomy.SHEEN,.824,.046*field)
                elif name in ('brow','beard'):
                    c=anatomy.mul(c,1.03+.31*field+.156*fine)
        elif name in {'white','iris','limbus','pupil','lower_lid','lash'}:
            # Lower the left edge on the shout without moving the iris
            # as a flat stamp. The lid wall meets the scleral apron at rest.
            lid=2.592+(a-.068)*.151
            lean=(.223+.114*side)
            dz=(lid-z)*lean
            dx=-.00057+.00041*side
            dy=-.00078*gate(a,.097,.061)
            if name in ('limbus','iris','pupil'):
                dx-=.00016
                dz=.00048+.00051*side-.00043*g(a-.062,.015)
                dy-=.0006
            if name=='lower_lid' and len(v)==2*8*72:
                taper=np.tile(np.repeat([1.,.953,.875,.682,.478,.321,.126,0.],72),2)
                dx*=taper
                dy*=taper
                dz*=taper
            _path_key(o,prefix+'left eye contraction',xyz(dx,dy,dz),bank,stress,report,.018)
            if c is not None and name=='iris':
                c=anatomy.mul(c,1.327+.278*g(z-2.586,.007))
            if c is not None and name=='white':
                c=anatomy.mul(c,.895+.064*g(a-.063,.021))
        elif name=='body':
            # Upper arm fibres catch the light in islands, not a glossy
            # automotive streak all the way from shoulder to wrist.
            field=anatomy._field(x,z,y,.0335,8602)
            upper=gate(z,1.643,2.199)
            if c is not None:
                c=anatomy.mul(c,1.+.116*field-.048*upper)
                c*=np.array([1.012,.954,.936],'f')
            tune(o,anatomy.SHEEN,.671,.084*field)
            tune(o,anatomy.RELIEF,1.19,.073*field)
            tune(o,anatomy.SALT,.739,.116*field)
        elif name in {'curl','grey','scalp','wisp'} and c is not None:
            ash=gate(y,-.029,-.142)*g(a-.146,.038)*g(z-2.659,.079)
            c=anatomy.mix(c,(.088,.086,.079),ash*(.227+.083*np.sin(z*271.+x*92.)))
        if c is not None:
            _point_tint(o,anatomy.COLOUR,c)
    for name,_,_ in report['oral_meshes']:
        o=bpy.data.objects.get(name)
        if o is None or not o.data.materials:
            continue
        mat=o.data.materials[0]
        ps=mat.node_tree.nodes.get('Principled BSDF')
        if not ps:
            continue
        if 'filament' not in name:
            ps.inputs['Coat Weight'].default_value*=.473
            ps.inputs['Specular IOR Level'].default_value*=.776
            ps.inputs['Roughness'].default_value+=.078


class _Mantle:
    """Sample the bind body and painted armature groups just once. Evaluate
    the sparse dual-quaternion upper torso after FK. The cable guide is attached
    to the ribcage and never needs the camera, films, or a depsgraph resample."""
    def __init__(self,pose,scene,bank):
        body=None
        for o in scene.objects:
            if o.type!='MESH' or o.parent!=pose.r.ob:
                continue
            tag=anatomy._inspect(o,False,False)
            if tag is not None and tag[1]=='body':
                body=o
                break
        self.n=0
        if body is None:
            return
        self.body=body
        basis=anatomy._basis(body.data)
        x,y,z=basis.T
        # Include trapezius and the broadest deltoids. The wrists and hands
        # must not pull a body wrap off the ribs when they pass in front.
        mask=(np.abs(x)<.867)&(z>1.528)&(z<2.43)
        sel=np.flatnonzero(mask)
        sel=sel[::max(1,len(sel)//70000)]
        self.n=len(sel)
        self.base=basis[sel]
        self.keys=[]
        kb=body.data.shape_keys
        if kb and kb.use_relative:
            track=bank(kb)
            for k in list(kb.key_blocks)[1:]:
                if k.mute:
                    continue
                delta=np.empty(basis.size,'f')
                k.data.foreach_get('co',delta)
                d=delta.reshape(-1,3)[sel]-self.base
                if np.max(abs(d))<.00007:
                    continue
                self.keys.append((track,k.path_from_id('value'),k.value,d))
        maps={i.index:[i.name,[],[]] for i in body.vertex_groups if i.name in pose.r.rest}
        mesh=body.data.vertices
        for q,idx in enumerate(sel):
            for w in mesh[int(idx)].groups:
                if w.weight>.0001 and w.group in maps:
                    label,ids,weights=maps[w.group]
                    ids.append(q);weights.append(w.weight)
        self.groups=[(name,np.asarray(ids,'i'),np.asarray(w,'f')[:,None])
                     for name,ids,w in maps.values() if ids]

    def skin(self,p):
        # Evaluate the actual actor's DQ skin for contact only. Nothing here
        # is installed on his mesh or replaces the original Armature modifier.
        scale=p.world.to_scale().x
        ref=p.rot('Chest')
        pose=self.base.copy()
        for tr,path,value,d in self.keys:
            f=p.f
            val=tr.writes.get((path,0),{}).get(f)
            if val is None:
                val=tr.read(path,f,(value,))[0]
            if abs(val)>.0001:
                pose+=d*val
        v=pose*scale
        both=np.zeros((self.n,8),'f')
        for name,idx,w in self.groups:
            rot=p.rot(name)
            if rot.dot(ref)<0.:
                rot.negate()
            t=p.at(name)-rot @ (p.r.rest[name].translation*scale)
            # Dual quaternion d = [0,t] * r / 2, without a normalized
            # translation quaternion or a potentially degenerate zero axis.
            rx=np.asarray((rot.x,rot.y,rot.z),'f')
            tx=np.asarray(t,'f')
            dual=.5*(rot.w*tx+np.cross(tx,rx))
            pair=np.array((rot.w,*rx,-.5*float(tx.dot(rx)),*dual),'f')
            both[idx]+=w*pair
        leng=np.linalg.norm(both[:,:4],axis=1)
        both/=np.maximum(leng[:,None],1.e-6)
        rw,rv=both[:,:1],both[:,1:4]
        dw,dv=both[:,4:5],both[:,5:]
        trans=2.*(rw*dv-dw*rv+np.cross(rv,dv))
        return v+2.*np.cross(rv,rw*v+np.cross(rv,v))+trans

    def envelope(self,p):
        anchor=p.at('UpperArm.R')
        lateral=unit(p.at('UpperArm.L')-anchor,X)
        out=m.planar(-Y,lateral)
        up=out.cross(lateral)
        basis=Matrix((lateral,out,up)).transposed()
        shelf=np.full((317,210),-1.,'f')
        if self.n:
            a=self.skin(p)-np.asarray(anchor,'f')
            x,d,z=np.einsum('ni,ij->nj',a,np.asarray(basis,'f')).T
            i=np.rint((x+.679)*120.).astype('i')
            j=np.rint((z+1.195)*120.).astype('i')
            live=(i>=0)&(i<317)&(j>=0)&(j<210)
            np.maximum.at(shelf,(i[live],j[live]),d[live])
            # Close sparsity between adjacent vertices without projecting
            # the rope onto a hidden bicep or the inside of the ribcage.
            for penalty in (.002,.006,.014):
                old=shelf.copy()
                shelf[1:]=np.maximum(shelf[1:],old[:-1]-penalty)
                shelf[:-1]=np.maximum(shelf[:-1],old[1:]-penalty)
                shelf[:,1:]=np.maximum(shelf[:,1:],old[:,:-1]-penalty)
                shelf[:,:-1]=np.maximum(shelf[:,:-1],old[:,1:]-penalty)
        return anchor,basis,shelf


def _guide(q,shelf):
    ix=min(315.99,max(.0,(q.x+.679)*120.))
    iz=min(208.99,max(.0,(q.z+1.195)*120.))
    x,z=int(ix),int(iz)
    u,v=ix-x,iz-z
    w=(1.-u)*((1.-v)*shelf[x,z]+v*shelf[x,z+1])+u*((1.-v)*shelf[x+1,z]+v*shelf[x+1,z+1])
    return float(w)


def _loom_routes(h,env):
    """Find the contact knots on the right shoulder and chest. The same
    knots are shared by ribs and braces; there are no floating cut ends."""
    anchor,B,shelf=env
    f=h.f
    raise_arm=ease(f,814,835)
    strain=beat(f,767,779,801,817)
    away=raise_arm**1.37
    def site(u,w,v,extra=.0):
        q=V(u,w,v)
        support=_guide(q,shelf)
        q.y=(support+.0049 if support>-.082 else max(.042,w))+extra
        return q
    def fixed(vec):
        return B.transposed() @ (vec-anchor)
    # Primary knot, mid sternum, three edge grabs, deep undercut.
    a=site(.157+.0091*strain,.09,.135-.043*away,.001)
    b=site(.208+.018*away,.212,-.159-.136*away)
    c=site(.315,.27,-.26-.134*away)
    d=site(-.112-.132*raise_arm,.147,.086+.042*away)
    e=site(-.071-.12*raise_arm,.178,-.139-.076*away)
    g0=site(.017,.154,-.106-.148*away)
    l=site(.042,.143,.121-.017*away)
    k=site(.564,.227,-.321-.112*away)
    v=site(.899+.052*away,.131,-.117+.179*away)
    w=site(.965+.111*away,.214,-.291+.054*away)
    rgt=site(.347,.26,-.438-.121*away)
    tail=site(.651,.21,-.645-.102*away)
    wal=fixed(V(-1.764,-22.367,2.486))
    high=fixed(V(-1.761,-22.276,2.742))
    side=fixed(V(-1.762,-22.791,1.916))
    star=fixed(V(1.767,-22.015,2.604))
    # Keep the lower fork under the edge of the chin, split toward the
    # chest and the free arm. The long sections have independent release.
    return [
        [wal,l,a], [high,a], [wal,d], [d,l,a], [a,b,c], [b,e,d],
        [d,g0,b], [l,g0], [d,a], [g0,c], [a,g0], [e,side],
        [b,c,k], [k,w,v], [v,star], [b,rgt,tail], [k,tail],
        [c,w], [k,v], [e,rgt], [w,tail]
    ]


def _loom_path(h,env,route,count,branch,j,n):
    """Span knots with taut thread; tangency, local swells and peel-off
    come from the posed shoulder support, never from a camera or bitmap."""
    root,B,shelf=env
    f=h.f
    phase=branch*1.631+5.32*j
    seed=sin(7.921*phase)
    sd=(-1. if j%2 else 1.)*((j+1)//2)/max(1,n//2) if j else 0.
    pull=beat(f,766,780,795,811)
    release=ease(f,812+(branch*3+j)%8,830+(branch+j)%8)
    amp=(.0144 if branch<4 else .0238)*sd
    free=(branch in (0,1,2,11,14))
    p=[]
    for i in range(count):
        t=i/(count-1)
        s=t*(len(route)-1)
        k=min(len(route)-2,int(s))
        u=s-k
        q=route[k].lerp(route[k+1],u)
        cross=sin(pi*u)
        eps=sin(pi*u)
        tension=.072 if free else .018
        # Forks tighten on the first pull, then unzip with staggered inertia.
        q.x+=eps*(amp*cos(phase+t*1.92)+.00271*sin(phase+12.6*t))
        q.z+=eps*(amp+.0113*seed*cross-tension*(1.-.764*pull))
        q.y+=eps*(.0081*abs(sd)+.0042*sin(14.9*t+phase)+.0031*cross)
        q.z+=.00237*eps*sin(19.2*t+phase+f*.309)
        q.y+=.146*eps*release*(.671+.31*seed)
        q.x+=eps*release*(-.094+.144*seed)
        q.z+=eps*release*(.089*sin(phase)+.058*cos(6.29*t+.379*f))
        # Contacts are lifted just off the true envelope. Keep the endpoints
        # coincident and do not let a break-away strand enter the chest.
        if i not in (0,count-1) and abs(eps)>.00001:
            q.y=max(q.y,_guide(q,shelf)+.0063)
        p.append(q)
    # Convex obstacle solve in the inward direction. This allows a tensile
    # line to bridge hollows rather than etching a line into the ribcage.
    for _ in range(6):
        old=[q.y for q in p]
        for i in range(1,len(p)-1):
            if len(route)==3 and i==len(p)//2:
                continue
            p[i].y=max(p[i].y,.5*(old[i-1]+old[i+1])-.00034)
    return [root+B @ q for q in p]


def _loom_mat():
    mat=bpy.data.materials.new('R3.2   /   drawn silk, damp and translucent')
    mat.use_nodes=True
    mat.diffuse_color=(.231,.292,.307,1.)
    nt=mat.node_tree
    sh=nt.nodes.get('Principled BSDF')
    for key,val in [('Base Color',(.244,.302,.308,1.)),('Roughness',.307),('Specular IOR Level',.347),
                    ('Sheen Weight',.099),('Coat Weight',.196),('Coat Roughness',.227),
                    ('Transmission Weight',.113),('IOR',1.417)]:
        if sh.inputs.get(key) is not None:
            sh.inputs[key].default_value=val
    coord=nt.nodes.new('ShaderNodeTexCoord');coord.location=(-987,194)
    grain=nt.nodes.new('ShaderNodeTexNoise')
    grain.location=(-749,163);grain.noise_dimensions='3D'
    grain.inputs['Scale'].default_value=26.1
    grain.inputs['Detail'].default_value=3.52
    grain.inputs['Roughness'].default_value=.693
    tracer=nt.nodes.new('ShaderNodeValToRGB');tracer.location=(-466,202)
    rr=tracer.color_ramp
    rr.elements[0].position=.28;rr.elements[0].color=(.031,.052,.059,1.)
    rr.elements[1].position=.72;rr.elements[1].color=(.367,.442,.457,1.)
    bump=nt.nodes.new('ShaderNodeBump');bump.location=(-286,-131)
    bump.inputs['Distance'].default_value=.00041
    bump.inputs['Strength'].default_value=.48
    nt.links.new(coord.outputs['Generated'],grain.inputs['Vector'])
    nt.links.new(grain.outputs['Fac'],tracer.inputs['Fac'])
    nt.links.new(tracer.outputs['Color'],sh.inputs['Base Color'])
    nt.links.new(grain.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],sh.inputs['Normal'])
    return mat


def _shoulder_webs(scene,locations,bank,first,last,report):
    if last<765 or not locations:
        return
    begin=max(first,765)
    # Replace the old twelve straight-through chest shortcuts only after
    # the heel shot. Earlier casts and all anchors remain in the set.
    masked=0
    for o in list(bpy.data.objects):
        tag=_web_tag(o)
        if tag not in ('restraint','drag'):
            continue
        if tag=='restraint':
            tr=bank(o)
            if tr.ok:
                for f in range(begin,last+1):
                    for key in ('hide_render','hide_viewport'):
                        tr.push(key,f,(1.,),(float(getattr(o,key)),))
                masked+=1
            else:
                report['preserved'].append('blocked original chest track: '+o.name)
        elif o.type=='CURVE' and not o.data.library and o.data.users==1:
            # Let the wall runs recede behind the foreground rupture.
            width=o.data.bevel_depth
            tr=bank(o.data)
            for f in range(begin,last+1):
                tension=1.-.281*ease(f,816,839)
                tr.push('bevel_depth',f,(width*.567*tension,),(width,))
    report['released_chest_chords']=masked
    print('ROAR | released old chest chords',masked,'retargeted strands',report['retargeted_webs'],flush=True)
    where=bpy.data.collections.new('R3.2   /   Restraint • tied contacts and shedding silk')
    scene.collection.children.link(where)
    mat=_loom_mat()
    skin=_Mantle(locations[begin],scene,bank)
    report['web_support_vertices']=skin.n
    guides={}
    for f,h in locations.items():
        env=skin.envelope(h)
        guides[f]=(env,_loom_routes(h,env))
    # Multiplicity, main radius in mm, early loss of secondary glints.
    layout=[(6,2.74,0),(4,1.61,3),(2,.79,0),(2,.93,0),(5,2.51,0),
            (5,1.43,2),(3,1.08,1),(1,.84,0),(1,.71,1),(2,.94,1),
            (1,.76,0),(2,.66,0),(3,1.32,0),(2,1.58,0),(3,1.09,0),
            (3,.81,0),(1,.68,0),(2,.83,0),(1,.79,0),(1,.8,0),(2,.74,0)]
    for branch,(n,width,fade) in enumerate(layout):
        for j in range(n):
            label='R3.2   /   Brace %02d   •   ply %02d'%(branch+1,j+1)
            tube=bpy.data.curves.new(label,'CURVE')
            tube.dimensions='3D';tube.resolution_u=2
            tube.bevel_depth=.001*width*(1. if j==0 else .324+.154*cos(j*3.47+branch*1.96))
            tube.bevel_resolution=1;tube.use_fill_caps=True
            tube.materials.append(mat)
            sp=tube.splines.new('POLY')
            count=23 if branch in (0,1,2,11,14) else 19
            sp.points.add(count-1)
            o=bpy.data.objects.new(label,tube)
            where.objects.link(o)
            # Stagger the shedding of the fine plies. Keep genuine trailing
            # strands at the cut; do not switch off the entire web at once.
            release=839 if j==0 else min(839,825+(branch*3+2*j)%13-fade)
            release=min(last,max(begin,release))
            for f,b in [(begin-1,True),(begin,False),(release,False),(release+1,True)]:
                o.hide_render=b;o.keyframe_insert(data_path='hide_render',frame=f)
                o.hide_viewport=b;o.keyframe_insert(data_path='hide_viewport',frame=f)
            tr=bank(tube)
            paths=[]
            for i,v in enumerate(sp.points):
                u=i/(count-1)
                beaded=.5+.5*sin(i*2.137+branch*1.826+j*6.4)
                v.radius=.398+.373*beaded+.177*sin(pi*u)+.476*abs(cos(pi*u))**9
                paths.append(v.path_from_id('co'))
            for f in range(begin,release+1):
                env,tracks=guides[f]
                span=_loom_path(locations[f],env,tracks[branch],count,branch,j,n)
                for i,q in enumerate(span):
                    tr.push(paths[i],f,(*q,1.),tuple(sp.points[i].co))
            report['new_webs']+=1

def _track_pose(scene,first,last,cast,bank,report):
    marks=sorted([(int(q.frame),q.camera) for q in scene.timeline_markers if q.camera],key=lambda t:t[0])
    locations={};deltas={}
    for f in range(first,last+1):
        s,h=cast[0].pose(f),cast[1].pose(f)
        old=[_anchors(s),_anchors(h)]
        cam=scene.camera
        for frm,target in marks:
            if frm>f:
                break
            cam=target
        camera=m.Camera(cam,bank(cam),bank(cam.data),f) if cam else None
        if not camera or not camera.usable:
            raise ValueError(('camera unavailable',f))
        if f<=710:
            _chase(f,s,h,camera)
        elif f<765:
            _plant(f,h,camera)
        else:
            _break(f,h,camera,report)
            locations[f]=h
        if f in (632,643,650,653,658,665,675,684,696,705):
            def uv(pt):
                q=camera.uv(pt)
                return [round(float(x),3) for x in q] if q is not None else None
            report['shot12'].append(dict(frame=f,spider_head=uv(s.skull()),pelvis=uv(s.at('Pelvis')),
                wrist_R=uv(s.at('Hand.R')),wrist_L=uv(s.at('Hand.L')),giant=uv(_eyes(h))))
        if f in (717,739,747,756,757,764):
            row=dict(frame=f)
            for sd in (-1,1):
                b='Foot'+suf(sd)
                ankle=camera.uv(h.at(b))
                toe=camera.uv(h.end(b))
                row[b]=[None if p is None else [round(float(x),3) for x in p] for p in (ankle,toe)]
            report['shot13'].append(row)
        offset=[]
        for i,p in enumerate((s,h)):
            updated=_anchors(p)
            offset.append({k:updated[k]-v for k,v in old[i].items()})
            if p.dirty:
                p.write()
                report['pose_frames'][p.r.kind]+=1
        deltas[f]=offset
    _separate_web_actions(scene,first,last,report)
    _move_web(scene,bank,deltas,first,last,report)
    _shoulder_webs(scene,locations,bank,first,last,report)


def apply(scene,ctx):
    """Apply after movement and anatomy_hulk, on the same local working copy."""
    report=dict(module='roar',take=str(ctx['take']),actors=[],preserved=[],
                shape_counts=Counter(),largest_delta_mm=0.,oral_meshes=[],retargeted_webs=0,
                new_webs=0,pose_frames=Counter(),shot12=[],shot13=[],shot14=[],keys=0)
    if report['take']!='Corridor':
        report['preserved'].append('not the service gallery')
        return report
    if scene.get(STAMP):
        report['preserved'].append('roar already installed')
        return report
    first=max(int(ctx['start']),int(scene.frame_start),623)
    last=min(int(ctx['end']),int(scene.frame_end),839)
    if first>last:
        report['preserved'].append('no overlap')
        return report
    cuts={int(i.frame) for i in scene.timeline_markers if i.camera}
    banks={}
    def bank(o):
        if o not in banks:
            banks[o]=m.Tracks(o,first,last,cuts)
        return banks[o]
    cast=m.find_cast(scene,bank,report)
    if 0 not in cast or 1 not in cast:
        report['preserved'].append('need the two native FK performers')
        return report
    current=int(scene.frame_current)
    sub=float(scene.frame_subframe)
    _expression(scene,cast[1].ob,bank,first,last,report)
    _gallery_finish(scene,cast[1].ob,bank,first,last,report)
    print('ROAR | anatomy',report['mouth'] if 'mouth' in report else report['preserved'],flush=True)
    _track_pose(scene,first,last,cast,bank,report)
    print('ROAR | staged',report['pose_frames'],'banks',len(banks),flush=True)
    for track in banks.values():
        report['keys']+=track.commit()
    check=[o for o in bpy.data.objects if _web_tag(o)=='restraint']
    def hidden_at(ob,f):
        a=ob.animation_data
        if a and a.action and len(a.action.slots)==1:
            curve=a.action.fcurves.find('hide_render',index=0)
            if curve is not None and not curve.mute:
                return bool(curve.evaluate(f)>.5)
        return bool(ob.hide_render)
    report['original_chest_hidden']={str(t):sum(hidden_at(o,t) for o in check)
                                     for t in (764,765,789,814,839) if first<=t<=last}
    print('ROAR | chest visibility readback',report['original_chest_hidden'],flush=True)
    report['shape_counts']=dict(report['shape_counts'])
    report['pose_frames']=dict(report['pose_frames'])
    scene[STAMP]=True
    scene.frame_set(current,subframe=sub)
    bpy.context.view_layer.update()
    print('ROAR | committed',report['keys'],'samples,',report['shape_counts'],flush=True)
    return report
